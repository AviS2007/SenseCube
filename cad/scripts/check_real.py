"""Interference check with the REAL vendor models (Adafruit, DFRobot SEN0473, SEN66 from the Fusion assembly).

    python check_real.py <vendor_dir> design_v5 [design_v4]

Every printed part (P..) is checked against every other body: real boards, modelled boards, mated plugs,
cables, screws, other printed parts.  Also checks every board against every other board / cable (non-printed
clashes, e.g. a cable routed through a connector).  Missing vendor files fall back to the 1x0.7 in stand-in.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, importlib.util
import check_parts as cp
from kern_occ import Kernel, bbox, common_vol, solids

VENDOR = sys.argv[1]
_real_imp = Kernel.imp.__wrapped__ if hasattr(Kernel.imp, '__wrapped__') else None
import kern_occ
_orig = kern_occ.Kernel.__dict__.get('_orig_imp')


def _imp(self, name, fn, parent, T, pcb_app=None, body_app=None):
    if os.path.exists(os.path.join(VENDOR, fn)):
        self.vendor = VENDOR
        return ORIG_IMP(self, name, fn, parent, T, pcb_app, body_app)
    print('  (no model for %s - stand-in)' % fn)
    return cp._imp_stub(self, name, fn, parent, T, pcb_app, body_app)


import inspect
src = inspect.getsource(kern_occ)
# check_parts replaced Kernel.imp with the stub at import; recover the original from a fresh module copy
spec = importlib.util.spec_from_file_location('kern_fresh', kern_occ.__file__)
kf = importlib.util.module_from_spec(spec); spec.loader.exec_module(kf)
ORIG_IMP = kf.Kernel.imp
Kernel.imp = _imp


def short(n): return n.split(' ')[0]


def run(mod):
    K = Kernel()
    importlib.import_module(mod).build(K, log=lambda m: None)
    items = []
    for n in K.comps:
        s = short(n.name)
        for bn, shp, ap, op in n.bodies:
            items.append((s, n.name, bn, shp, bbox(shp)))
    printed = [i for i in items if i[0][:1] == 'P' and i[0][1:3].isdigit()]
    res = {}
    loose = {i[0]: len(solids(i[3])) for i in printed}
    for a in range(len(items)):
        sa, na, ba, ha, bba = items[a]
        for b in range(a + 1, len(items)):
            sb, nb, bb_, hb, bbb = items[b]
            if sa == sb or bba is None or bbb is None or not cp.overlap(bba, bbb): continue
            pa = sa[:1] == 'P' and sa[1:3].isdigit(); pb = sb[:1] == 'P' and sb[1:3].isdigit()
            # skip expected contacts: screws in their parts, PCBs sitting on bosses (face contact gives ~0 volume anyway)
            v = common_vol(ha, hb)
            if v > 0.05:
                k = (sa if pa or not pb else sb, (sb + ' [' + bb_[:28] + ']') if pa or not pb else (sa + ' [' + ba[:28] + ']'))
                if not pa and not pb: k = (sa + ' [' + ba[:20] + ']', sb + ' [' + bb_[:28] + ']')
                res[k] = res.get(k, 0.0) + v
    return loose, res


if __name__ == '__main__':
    loose, res = run(sys.argv[2])
    base = {}
    if len(sys.argv) > 3:
        _, base = run(sys.argv[3])
    print('solids per printed part:', loose)
    for k, v in sorted(res.items(), key=lambda x: -x[1]):
        old = base.get(k)
        tag = 'NEW' if old is None else 'was %.1f' % old
        print('  %8.2f  %-9s %-34s x %s' % (v, tag, k[0][:34], k[1]))
