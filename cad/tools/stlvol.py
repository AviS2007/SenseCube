import sys, re, glob, os, struct
def tris(f):
    d = open(f, 'rb').read()
    if d[:5] == b'solid' and b'facet' in d[:400]:
        v = [tuple(map(float, m.groups())) for m in re.finditer(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)', d)]
        return [v[i:i+3] for i in range(0, len(v), 3)]
    n = struct.unpack('<I', d[80:84])[0]
    return [[struct.unpack('<3f', d[84+50*i+12+12*k:84+50*i+24+12*k]) for k in range(3)] for i in range(n)]
def vol(t):
    s = 0
    for a, b, c in t:
        s += (a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0]) + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6
    return abs(s)
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.stl'))):
    t = tris(f); xs = [p[0] for tr in t for p in tr]; ys=[p[1] for tr in t for p in tr]; zs=[p[2] for tr in t for p in tr]
    print(f"{os.path.basename(f)[:44]:44s} {vol(t):9.1f} mm3  {max(xs)-min(xs):5.1f} x {max(ys)-min(ys):5.1f} x {max(zs)-min(zs):5.1f}")
