"""Printed-part interference check (no vendor STEP files needed).

Imported Adafruit boards are replaced by 25.4 x 17.78 x 1.6 PCB stand-ins with their two STEMMA QT sockets.
Every printed part is checked against every other body (boards, cables, screws, other printed parts) and for
loose pieces (more than one solid).

    python check_parts.py design_v4 [design_v3]     # second module = baseline; only clashes new vs it are flagged
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
from kern_occ import Kernel, Node, bbox, common_vol, solids
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt

ADA_1x07 = ('5046', '5665', '6413', '6426', '4698', '5378')


def _imp_stub(self, name, fn, parent, T, pcb_app=None, body_app=None):
    n = Node(name, parent if parent is not None else self.root, T)
    n.kind = 'comp'
    if any(k in fn for k in ADA_1x07):
        for lab, (x0, y0, z0, x1, y1, z1) in (('PCB', (0, 0, 0, 25.4, 17.78, 1.6)),
                                              ('QT', (0.58, 5.79, 1.6, 5.18, 11.99, 4.56)),
                                              ('QT', (20.22, 5.79, 1.6, 24.82, 11.99, 4.56))):
            b = BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()
            n.bodies.append((lab, BRepBuilderAPI_Transform(b, n.world, True).Shape(), 'pcb', 1.0))
    self.comps.append(n)
    self.info['components'].append(name)
    return n


Kernel.imp = _imp_stub


def build(module):
    K = Kernel()
    importlib.import_module(module).build(K, log=lambda m: None)
    return K


def overlap(b1, b2):
    return not (b1[3] <= b2[0] or b2[3] <= b1[0] or b1[4] <= b2[1] or b2[4] <= b1[1] or b1[5] <= b2[2] or b2[5] <= b1[2])


def check(module):
    K = build(module)
    printed, other = [], []
    for n in K.comps:
        short = n.name.split(' ')[0]
        for bn, shp, ap, op in n.bodies:
            item = (short, bn, shp, bbox(shp))
            (printed if short[:1] == 'P' and short[1:3].isdigit() else other).append(item)
    loose = {}
    for short, bn, shp, bb in printed:
        loose[short] = len(solids(shp))
    res = {}
    for i, (pa, ba, sa, bba) in enumerate(printed):
        for pb, bb_, sb, bbb in other + printed[i + 1:]:
            if pb == pa or bba is None or bbb is None or not overlap(bba, bbb): continue
            v = common_vol(sa, sb)
            if v > 0.05:
                k = (pa, pb + ' [' + bb_[:20] + ']')
                res[k] = res.get(k, 0.0) + v
    return loose, res


def key(k):           # compare v3/v4 under part numbers only (names changed)
    return (k[0][:3], k[1].split('_')[0] + k[1][k[1].find(' '):] if k[1].startswith('P') else k[1])


if __name__ == '__main__':
    mod = sys.argv[1]
    loose, res = check(mod)
    base = {}
    if len(sys.argv) > 2:
        _, b = check(sys.argv[2])
        base = {key(k): v for k, v in b.items()}
    print('solids per printed part:', loose)
    print('clashes (mm3)  [NEW = not in baseline or > baseline + 0.5]')
    for k, v in sorted(res.items(), key=lambda x: -x[1]):
        old = base.get(key(k))
        tag = 'NEW' if (old is None or v > old + 0.5) else 'was %.1f' % old
        print('  %8.2f  %-4s %-10s x %s' % (v, tag, k[0], k[1]))
