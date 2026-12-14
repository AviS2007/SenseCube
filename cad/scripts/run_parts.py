"""Build only the printed (and machined) parts of SenseCube v3 and write one STL / STEP per part.

The original package's run_check.py / export_glb.py and the vendor board STEP files are not in the
download, so imported vendor boards are skipped here (they are not part of any printed part).

    python run_parts.py <out_dir> [design_module]
"""
import importlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kern_occ
from kern_occ import Kernel, Node, vol
from OCP.BRep import BRep_Builder
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.StlAPI import StlAPI_Writer
from OCP.TopoDS import TopoDS_Compound


def _imp_stub(self, name, fn, parent, T, pcb_app=None, body_app=None):
    n = Node(name, parent if parent is not None else self.root, T)
    n.kind = 'comp'
    self.comps.append(n)
    self.info['components'].append(name)
    return n


Kernel.imp = _imp_stub

PRINTED = ('P01_', 'P02_', 'P03_', 'P04_', 'P05_', 'P06_', 'P07_', 'P08_', 'P09_', 'P10_', 'P11_', 'P12_', 'P13_', 'P14_', 'P15_')
MACHINED = ('C01_', 'C02_')


def compound(shapes):
    bb = BRep_Builder(); c = TopoDS_Compound(); bb.MakeCompound(c)
    for s in shapes: bb.Add(c, s)
    return c


def build(module='design_v3'):
    K = Kernel()
    mod = importlib.import_module(module)
    mod.build(K, log=lambda m: None)
    return K


def main():
    out = sys.argv[1]
    module = sys.argv[2] if len(sys.argv) > 2 else 'design_v3'
    K = build(module)
    os.makedirs(os.path.join(out, 'print_STL'), exist_ok=True)
    os.makedirs(os.path.join(out, 'parts_STEP'), exist_ok=True)
    for n in K.comps:
        if not n.name.startswith(PRINTED + MACHINED) or not n.bodies:
            continue
        shp = compound([b[1] for b in n.bodies])
        fn = re.sub(r'[^A-Za-z0-9_.-]+', '_', n.name)[:60]
        sw = STEPControl_Writer(); sw.Transfer(shp, STEPControl_AsIs)
        sw.Write(os.path.join(out, 'parts_STEP', fn + '.step'))
        if n.name.startswith(PRINTED):
            BRepMesh_IncrementalMesh(shp, 0.02, False, 0.2, True)
            StlAPI_Writer().Write(shp, os.path.join(out, 'print_STL', fn + '.stl'))
        print(f'{fn:48s} {vol(shp):9.1f} mm3')


if __name__ == '__main__':
    main()
