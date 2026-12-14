"""Full interference check for SenseCube v3: every body against every other, cables exploded into their solids.
An overlap is 'expected' when it is the foot/rod thread, or lies within END mm of a cable end (the cable terminates in a plug,
a pad, a splice or a join there). Everything else is reported with its location."""
import sys, time, json, math
sys.path.insert(0, '.')
from run_check import build
from kern_occ import common_vol, bbox, solids
END = 4.5
K = build('design_v3')
cab = {c['id']: c for c in K.info['cables']}
items = []
for n in K.comps:
    p = n.path()
    cid = None
    if '/W_' in p:
        cid = p.split('/W_')[1].split(' ')[0]
    for bn, shp, ap, op in n.bodies:
        if 'Probe_leads' in p or 'SMA_plugs' in p: continue
        parts = solids(shp) if cid else [shp]
        for k, s in enumerate(parts):
            b = bbox(s)
            if b is None: continue
            items.append((p, bn, s, b, cid))
print('bodies/pieces', len(items))
def ov(b1, b2):
    return not (b1[3] <= b2[0] or b2[3] <= b1[0] or b1[4] <= b2[1] or b2[4] <= b1[1] or b1[5] <= b2[2] or b2[5] <= b1[2])
def near_end(cid, c):
    if cid is None or cid not in cab: return False
    for q in (cab[cid]['p0'], cab[cid]['p1']):
        if math.dist(q, c) <= END + cab[cid]['r']: return True
    return False
t = time.time(); res = {}
# sort by xmin for a sweep
items.sort(key=lambda it: it[3][0])
for i in range(len(items)):
    a = items[i]
    for j in range(i + 1, len(items)):
        b = items[j]
        if b[3][0] >= a[3][3]: break
        if a[0] == b[0]: continue
        if not ov(a[3], b[3]): continue
        if 'C01_Foot' in a[0] + b[0] and 'threaded_rod' in a[0] + b[0]: continue
        v = common_vol(a[2], b[2])
        if v <= 0.05: continue
        bb = bbox(K.__class__.__mro__[0] and __import__('OCP.BRepAlgoAPI', fromlist=['BRepAlgoAPI_Common']).BRepAlgoAPI_Common(a[2], b[2]).Shape())
        c = [(bb[k] + bb[k + 3]) / 2 for k in range(3)] if bb else [0, 0, 0]
        exp = near_end(a[4], c) or near_end(b[4], c)
        if ('splice' in a[1].lower() and b[4]) or ('splice' in b[1].lower() and a[4]): exp = True   # cables run through their own splice sleeve
        if a[4] and b[4]:
            exp = near_end(a[4], c) and near_end(b[4], c)   # cable-cable: only where both end (splice/join)
            if {a[4], b[4]} == {'C04', 'C04P'} and math.dist(c, (34.8, 21.9, 35.5)) < 8: exp = True   # C04P joins C04 at the GH splice
        key = (a[0].split('/')[-1][:48], a[1][:26], b[0].split('/')[-1][:48], b[1][:26], exp)
        r = res.setdefault(key, [0.0, c])
        r[0] += v
print('pair time %.0fs' % (time.time() - t))
real = sorted([(v[0], k, v[1]) for k, v in res.items() if not k[4]], key=lambda x: -x[0])
expd = sorted([(v[0], k, v[1]) for k, v in res.items() if k[4]], key=lambda x: -x[0])
print('REAL clashes', len(real))
for v, k, c in real:
    print('  %7.2f  %-48s [%s]  x  %-48s [%s]  at %s' % (v, k[0], k[1], k[2], k[3], [round(x, 1) for x in c]))
print('expected (cable terminations)', len(expd))
json.dump([dict(vol=round(v, 2), a=k[0], ab=k[1], b=k[2], bb=k[3], at=[round(x, 1) for x in c]) for v, k, c in real], open('clash_v3.json', 'w'), indent=1)
json.dump(K.info['cables'], open('cables_v3.json', 'w'), indent=1)
