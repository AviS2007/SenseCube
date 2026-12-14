"""List every heat-set insert in a design (part, size, world entry point, press direction) -> JSON.

    python export_inserts.py design_v4 out.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_parts as c          # installs the vendor-STEP stub
from kern_occ import Kernel

owner = {}
_comp = Kernel.comp


def _comp_rec(self, name, bodies, parent=None, T=None):
    n = _comp(self, name, bodies, parent, T)
    for item in bodies:
        owner[id(item[1])] = n
    return n


Kernel.comp = _comp_rec
mod, out = sys.argv[1], sys.argv[2]
K = c.build(mod)
rows = []
for r in K.info['inserts']:
    n = owner[id(r['body'])]
    p = K.apply(n.world, r['p'])
    q = K.apply(n.world, tuple(r['p'][i] + r['a'][i] for i in range(3)))
    rows.append(dict(part=n.name, size=r['size'], p=[round(v, 3) for v in p], a=[round(q[i] - p[i], 4) for i in range(3)]))
json.dump(rows, open(out, 'w'), indent=1)
from collections import Counter
print(len(rows), Counter(r['size'] for r in rows))
for k, v in sorted(Counter((r['part'].split(' ')[0], r['size']) for r in rows).items()): print(k, v)
