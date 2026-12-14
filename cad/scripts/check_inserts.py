"""Thin-wall check around every heat-set insert.

For each insert the part must contain a solid shell around the pocket (radius + WALL) over the insert length,
apart from the entry face.  Reports the shell volume that is missing (open to a cavity or outside) for
shells of 0.8 mm and 1.2 mm.

    python check_inserts.py design_v5
"""
import os
import sys
import importlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_parts as cp            # vendor stub (boards are not part of printed parts)
from kern_occ import Kernel, vol

INS = {'M2': (3.2, 4.0), 'M2.5': (3.86, 3.4), 'M3': (4.70, 6.4)}


def main(mod):
    K = Kernel()
    owner = {}
    _comp = Kernel.comp

    def comp_rec(self, name, bodies, parent=None, T=None):
        n = _comp(self, name, bodies, parent, T)
        for item in bodies: owner[id(item[1])] = n.name.split(' ')[0]
        return n
    Kernel.comp = comp_rec
    importlib.import_module(mod).build(K, log=lambda m: None)
    bad = 0
    for r in K.info['inserts']:
        body = r['body']; p = r['p']; a = r['a']
        d, L = INS[r['size']]
        p0 = tuple(p[i] + a[i] * 0.6 for i in range(3))          # skip the entry chamfer zone
        p1 = tuple(p[i] + a[i] * (L + 0.2) for i in range(3))
        res = []
        ri = 1.2 * d / 2 + 0.15                                   # clears the teardrop tip and the taper
        for wall in (0.4, 0.8):                                   # true wall on the round side = wall + ~0.5
            shell = K.D(K.cyl(p0, p1, ri + wall), K.cyl(p0, p1, ri))
            miss = vol(K.D(shell, body).s)
            res.append(miss)
        part = owner.get(id(body), '?')
        flag = 'THIN<~0.9' if res[0] > 0.3 else ('thin<~1.3' if res[1] > 0.5 else '')
        if flag:
            bad += 1
            print('%-9s %-28s %-5s p=(%.1f, %.1f, %.1f) a=(%.0f,%.0f,%.0f)  missing a:%.2f b:%.2f mm3' % (
                flag, part[:28], r['size'], p[0], p[1], p[2], a[0], a[1], a[2], res[0], res[1]))
    print('%d inserts checked, %d flagged' % (len(K.info['inserts']), bad))


if __name__ == '__main__':
    main(sys.argv[1])
