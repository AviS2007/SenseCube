"""Export selected non-printed components (world coordinates) to STEP: python export_extra.py <out_dir> <module> <prefix>..."""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_parts as c
from run_parts import compound
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
out, mod, prefs = sys.argv[1], sys.argv[2], tuple(sys.argv[3:])
K = c.build(mod)
os.makedirs(out, exist_ok=True)
for n in K.comps:
    if n.name.startswith(prefs) and n.bodies:
        fn = re.sub(r'[^A-Za-z0-9_.-]+', '_', n.name)[:60]
        w = STEPControl_Writer(); w.Transfer(compound([b[1] for b in n.bodies]), STEPControl_AsIs); w.Write(os.path.join(out, fn + '.step'))
        print(fn, len(n.bodies))
