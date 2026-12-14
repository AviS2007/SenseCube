"""Export chosen components (world coordinates, real vendor models) to STEP.
    python export_world.py <vendor_dir> design_v5 <out_dir> <name prefix> [...]"""
import os, sys, re
vendor, mod, out = sys.argv[1], sys.argv[2], sys.argv[3]
prefixes = sys.argv[4:]
sys.argv = ['x', vendor]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_real                      # installs the real-model imp
import importlib
from kern_occ import Kernel
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
K = Kernel(); importlib.import_module(mod).build(K, log=lambda m: None)
os.makedirs(out, exist_ok=True)
for n in K.comps:
    if not any(n.name.startswith(p) for p in prefixes): continue
    w = STEPControl_Writer()
    for bn, shp, ap, op in n.bodies: w.Transfer(shp, STEPControl_AsIs)
    fn = os.path.join(out, re.sub(r'[^A-Za-z0-9_.-]+', '_', n.name)[:60] + '.step')
    w.Write(fn); print(fn, len(n.bodies))
