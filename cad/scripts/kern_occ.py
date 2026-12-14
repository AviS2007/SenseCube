"""Local OpenCascade (OCP) kernel with the same helper API as the SenseCube Fusion builds.
All coordinates in mm.  Used to build the assembly in the sandbox, check interferences and render,
independently of Fusion.  The Fusion kernel (kern_fusion.py) exposes the same names.
"""
import math, os
from OCP.gp import gp_Pnt, gp_Dir, gp_Vec, gp_Ax1, gp_Ax2, gp_Ax3, gp_Trsf
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeSphere
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.TopTools import TopTools_ListOfShape
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopLoc import TopLoc_Location
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopoDS import TopoDS


class S(object):
    """mutable solid holder (Fusion's temporary BRep bodies are modified in place by booleans)"""
    __slots__ = ('s',)
    def __init__(self, s): self.s = s


def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class Node(object):
    def __init__(self, name, parent, T):
        self.name = name; self.parent = parent; self.T = T if T is not None else gp_Trsf()
        self.world = (parent.world.Multiplied(self.T) if parent is not None else self.T)
        self.bodies = []          # (name, world shape, appearance, opacity)
        self.children = []
        self.kind = 'group'
        if parent is not None: parent.children.append(self)
    def path(self):
        return (self.parent.path() + '/' if self.parent is not None and self.parent.parent is not None else '') + self.name


class Kernel(object):
    def __init__(self, vendor_dir=None):
        self.vendor = vendor_dir
        self.root = Node('root', None, gp_Trsf())
        self.comps = []
        self._step_cache = {}
        self.info = {'components': [], 'placements': {}}

    # ---------------------------------------------------------------- primitives
    def box(self, x0, y0, z0, x1, y1, z1):
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        return S(BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape())

    def cyl(self, p0, p1, r, r2=None):
        v = [p1[i] - p0[i] for i in range(3)]
        h = math.sqrt(sum(c * c for c in v))
        ax = gp_Ax2(gp_Pnt(*p0), gp_Dir(*v))
        if r2 is None or abs(r2 - r) < 1e-9:
            return S(BRepPrimAPI_MakeCylinder(ax, r, h).Shape())
        return S(BRepPrimAPI_MakeCone(ax, r, r2, h).Shape())
    def zcyl(self, x, y, z0, z1, r, r2=None): return self.cyl((x, y, z0), (x, y, z1), r, r2)
    def ycyl(self, x, z, y0, y1, r, r2=None): return self.cyl((x, y0, z), (x, y1, z), r, r2)
    def xcyl(self, y, z, x0, x1, r, r2=None): return self.cyl((x0, y, z), (x1, y, z), r, r2)
    def sphere(self, p, r): return S(BRepPrimAPI_MakeSphere(gp_Pnt(*p), r).Shape())

    def _bool(self, op, a, bs):
        if not bs: return a
        args = TopTools_ListOfShape(); args.Append(a.s)
        tools = TopTools_ListOfShape()
        for b in bs: tools.Append(b.s)
        o = op(); o.SetArguments(args); o.SetTools(tools); o.SetRunParallel(True); o.Build()
        if not o.IsDone(): raise RuntimeError('boolean failed')
        a.s = o.Shape()
        return a
    def U(self, a, *bs): return self._bool(BRepAlgoAPI_Fuse, a, bs)
    def D(self, a, *bs): return self._bool(BRepAlgoAPI_Cut, a, bs)

    def rbox(self, x0, y0, z0, x1, y1, z1, r):
        r = min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
        if r <= 0.05: return self.box(x0, y0, z0, x1, y1, z1)
        b = self.U(self.box(x0 + r, y0, z0, x1 - r, y1, z1), self.box(x0, y0 + r, z0, x1, y1 - r, z1))
        return self.U(b, *[self.zcyl(cx, cy, z0, z1, r) for cx in (x0 + r, x1 - r) for cy in (y0 + r, y1 - r)])
    def rbox_y(self, x0, y0, z0, x1, y1, z1, r):
        r = min(r, (x1 - x0) / 2 - 0.01, (z1 - z0) / 2 - 0.01)
        if r <= 0.05: return self.box(x0, y0, z0, x1, y1, z1)
        b = self.U(self.box(x0 + r, y0, z0, x1 - r, y1, z1), self.box(x0, y0, z0 + r, x1, y1, z1 - r))
        return self.U(b, *[self.ycyl(cx, cz, y0, y1, r) for cx in (x0 + r, x1 - r) for cz in (z0 + r, z1 - r)])
    def rbox_x(self, x0, y0, z0, x1, y1, z1, r):
        r = min(r, (y1 - y0) / 2 - 0.01, (z1 - z0) / 2 - 0.01)
        if r <= 0.05: return self.box(x0, y0, z0, x1, y1, z1)
        b = self.U(self.box(x0, y0 + r, z0, x1, y1 - r, z1), self.box(x0, y0, z0 + r, x1, y1, z1 - r))
        return self.U(b, *[self.xcyl(cy, cz, x0, x1, r) for cy in (y0 + r, y1 - r) for cz in (z0 + r, z1 - r)])
    def vslot_y(self, xc, z0, z1, y0, y1, w):
        r = w / 2.0
        return self.U(self.box(xc - r, y0, z0 + r, xc + r, y1, z1 - r), self.ycyl(xc, z0 + r, y0, y1, r), self.ycyl(xc, z1 - r, y0, y1, r))
    def vslot_x(self, yc, z0, z1, x0, x1, w):
        r = w / 2.0
        return self.U(self.box(x0, yc - r, z0 + r, x1, yc + r, z1 - r), self.xcyl(yc, z0 + r, x0, x1, r), self.xcyl(yc, z1 - r, x0, x1, r))

    def copy(self, a):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
        return S(BRepBuilderAPI_Copy(a.s).Shape())
    def moved(self, a, T):
        """copy of body a transformed by T"""
        return S(BRepBuilderAPI_Transform(a.s, T, True).Shape())

    # ---------------------------------------------------------------- placement
    def M(self, origin, ex, ey):
        ez = _cross(ex, ey)
        T = gp_Trsf()
        T.SetDisplacement(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1), gp_Dir(1, 0, 0)),
                          gp_Ax3(gp_Pnt(*origin), gp_Dir(*ez), gp_Dir(*ex)))
        return T
    def rot(self, deg, axis, point):
        T = gp_Trsf(); T.SetRotation(gp_Ax1(gp_Pnt(*point), gp_Dir(*axis)), math.radians(deg)); return T
    def I(self): return gp_Trsf()
    def apply(self, T, p):
        q = gp_Pnt(*p).Transformed(T); return (q.X(), q.Y(), q.Z())
    @staticmethod
    def to_world(origin, ex, ey, p):
        ez = _cross(ex, ey)
        return tuple(origin[i] + p[0] * ex[i] + p[1] * ey[i] + p[2] * ez[i] for i in range(3))

    @staticmethod
    def bez(p0, p1, p2, p3, n):
        pts = []
        for i in range(n + 1):
            t = i / float(n); s = 1.0 - t
            pts.append(tuple(s ** 3 * p0[k] + 3 * s * s * t * p1[k] + 3 * s * t * t * p2[k] + t ** 3 * p3[k] for k in range(3)))
        return pts
    def tube(self, pts, r):
        segs = []
        for i in range(len(pts) - 1):
            if sum((pts[i + 1][k] - pts[i][k]) ** 2 for k in range(3)) < 1e-6: continue
            segs.append(self.cyl(pts[i], pts[i + 1], r))
            if i > 0: segs.append(self.sphere(pts[i], r))
        return self.U(segs[0], *segs[1:])
    def ribbon(self, pts, w, t, up):
        """flat cable (FFC / ribbon) along a polyline; 'up' gives the in-plane width direction per segment"""
        segs = []
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            d = [p1[k] - p0[k] for k in range(3)]
            L = math.sqrt(sum(c * c for c in d))
            if L < 1e-6: continue
            ex = [c / L for c in d]
            u = up[i] if isinstance(up[0], (tuple, list)) else up
            ey = _cross(_cross(ex, u), ex)            # width direction, orthogonal to ex
            n = math.sqrt(sum(c * c for c in ey)); ey = [c / n for c in ey]
            T = self.M(p0, tuple(ex), tuple(ey))
            b = self.box(0, -w / 2, -t / 2, L, w / 2, t / 2)
            segs.append(self.moved(b, T))
        return self.U(segs[0], *segs[1:])

    # ---------------------------------------------------------------- assembly
    def group(self, name, parent=None, T=None):
        n = Node(name, parent if parent is not None else self.root, T)
        return n
    def comp(self, name, bodies, parent=None, T=None):
        n = Node(name, parent if parent is not None else self.root, T)
        n.kind = 'comp'
        for item in bodies:
            bn, b, ap = item[0], item[1], item[2]
            op = item[3] if len(item) > 3 else 1.0
            n.bodies.append((bn, BRepBuilderAPI_Transform(b.s, n.world, True).Shape(), ap, op))
        self.comps.append(n)
        self.info['components'].append(name)
        return n

    def _load_step(self, fn):
        if fn in self._step_cache: return self._step_cache[fn]
        from OCP.STEPCAFControl import STEPCAFControl_Reader
        from OCP.TDocStd import TDocStd_Document
        from OCP.TCollection import TCollection_ExtendedString
        from OCP.XCAFDoc import XCAFDoc_DocumentTool
        from OCP.TDF import TDF_LabelSequence, TDF_Label
        from OCP.TDataStd import TDataStd_Name
        from OCP.IFSelect import IFSelect_RetDone
        doc = TDocStd_Document(TCollection_ExtendedString('d'))
        r = STEPCAFControl_Reader(); r.SetNameMode(True)
        assert r.ReadFile(os.path.join(self.vendor, fn)) == IFSelect_RetDone, fn
        r.Transfer(doc)
        st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
        out = []
        def nm(lab):
            n = TDataStd_Name()
            return n.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), n) else '?'
        def walk(lab, loc):
            comps = TDF_LabelSequence(); st.GetComponents_s(lab, comps)
            if comps.Length() > 0:
                for i in range(1, comps.Length() + 1):
                    c = comps.Value(i); ref = TDF_Label(); st.GetReferredShape_s(c, ref)
                    walk(ref, loc.Multiplied(st.GetLocation_s(c)))
            else:
                out.append((nm(lab), st.GetShape_s(lab).Moved(loc)))
        free = TDF_LabelSequence(); st.GetFreeShapes(free)
        for i in range(1, free.Length() + 1): walk(free.Value(i), TopLoc_Location())
        self._step_cache[fn] = out
        return out

    def imp(self, name, fn, parent, T, pcb_app=None, body_app=None):
        n = Node(name, parent if parent is not None else self.root, T)
        n.kind = 'comp'
        parts = self._load_step(fn)
        big = max(range(len(parts)), key=lambda i: vol(parts[i][1])) if parts else -1
        for i, (pn, shp) in enumerate(parts):
            if body_app: ap = body_app
            elif i == big and pcb_app: ap = pcb_app
            elif 'JST' in pn or 'CONN' in pn: ap = 'white'
            else: ap = 'chip'
            n.bodies.append((pn, BRepBuilderAPI_Transform(shp, n.world, True).Shape(), ap, 1.0))
        self.comps.append(n)
        self.info['components'].append(name)
        return n


# ---------------------------------------------------------------- analysis helpers
def bbox(shape, tol=0.0):
    b = Bnd_Box(); BRepBndLib.Add_s(shape, b, True)
    if b.IsVoid(): return None
    return b.Get()

def vol(shape):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, g); return abs(g.Mass())

def common_vol(a, b):
    c = BRepAlgoAPI_Common(a, b)
    if not c.IsDone(): return -1.0
    return vol(c.Shape())

def solids(shape):
    ex = TopExp_Explorer(shape, TopAbs_SOLID); out = []
    while ex.More():
        out.append(TopoDS.Solid_s(ex.Current())); ex.Next()
    return out


# ---------------------------------------------------------------- smooth cable sweep (local kernel only; Fusion uses tube)
def _pipe(self, pts, r):
    from OCP.TColgp import TColgp_Array1OfPnt
    from OCP.GeomAPI import GeomAPI_PointsToBSpline
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Circ
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    # drop near-duplicate points
    q = [pts[0]]
    for p in pts[1:]:
        if sum((p[k] - q[-1][k]) ** 2 for k in range(3)) > 0.04: q.append(p)
    if len(q) < 2: q = [pts[0], pts[-1]]
    if len(q) == 2:
        return self.cyl(q[0], q[1], r)
    arr = TColgp_Array1OfPnt(1, len(q))
    for i, p in enumerate(q): arr.SetValue(i + 1, gp_Pnt(*p))
    crv = GeomAPI_PointsToBSpline(arr, 3, 8, GeomAbs_C2, 0.02).Curve()
    wire = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(crv).Edge()).Wire()
    p0 = crv.Value(crv.FirstParameter()); v = gp_Vec(); pp = gp_Pnt()
    crv.D1(crv.FirstParameter(), pp, v)
    circ = gp_Circ(gp_Ax2(p0, gp_Dir(v)), r)
    prof = BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(circ).Edge()).Wire()).Face()
    mp = BRepOffsetAPI_MakePipe(wire, prof)
    mp.Build()
    return S(mp.Shape())
Kernel.pipe = _pipe


def _pipe_compound(self, pts, r):
    """robust cable body: a compound of cylinders with spheres at the joints (no booleans; OCC sweeps can segfault)"""
    from OCP.TopoDS import TopoDS_Compound
    from OCP.BRep import BRep_Builder
    bb = BRep_Builder(); c = TopoDS_Compound(); bb.MakeCompound(c)
    q = [pts[0]]
    for p in pts[1:]:
        if sum((p[k] - q[-1][k]) ** 2 for k in range(3)) > 0.01: q.append(p)
    for i in range(len(q) - 1):
        bb.Add(c, self.cyl(q[i], q[i + 1], r).s)
        if 0 < i: bb.Add(c, self.sphere(q[i], r).s)
    return S(c)
Kernel.pipe = _pipe_compound
