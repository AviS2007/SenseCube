"""SenseCube v6 (from v5): Pi + bonnet turned 180 deg (power micro-USB faces the rear wall, plug opening 12 x 8 mm in P03),
USB-C breakout removed (Pi powered through its own micro-USB), type-K jack moved 18 mm right.
SenseCube v4 - heat-set inserts everywhere, screwed shell joints (no tie rods), bezel printed into P03,
screw-pivot eye cradle.  Derived from v3:
SenseCube v3 - five-sense environment tower with every wire, plug and harness modelled.
Kernel-neutral: build(K) runs on the local OCC kernel (kern_occ.Kernel) and on the Fusion kernel (kern_fusion.Kernel).
Units mm.  World frame: x right, y back (front face at y = -40), z up.
Changes from v2 (see doc): wiring hub on a Perma-Proto Bonnet, 3.3 V sensor rail, SparkFun Qwiic Mux on bracket P11,
air boards re-oriented so every Qwiic plug is reachable, SEN66 wired directly (no breakout), MCP9601 at the TC jack,
camera/thermal swapped on the cradle, ADXL355 turned so its Pmod cable has room, enlarged cable passes and riser,
pod cable strain relief P12, and ~30 cables routed through real gaps.
"""
import math

V3_NOTE = 'v5'


def build(K, log=print):
    box, cyl, zcyl, ycyl, xcyl, sphere = K.box, K.cyl, K.zcyl, K.ycyl, K.xcyl, K.sphere
    U, D, rbox, rbox_y, vslot_y, vslot_x = K.U, K.D, K.rbox, K.rbox_y, K.vslot_y, K.vslot_x
    M, to_world, comp, group, imp = K.M, K.to_world, K.comp, K.group, K.imp
    info = K.info
    CAB = []
    info['cables'] = CAB
    def step(msg): log('  ' + msg)

    def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    def add(a, b): return tuple(a[i] + b[i] for i in range(3))
    def sub(a, b): return tuple(a[i] - b[i] for i in range(3))
    def mul(a, s): return tuple(a[i] * s for i in range(3))
    def nrm(a): return math.sqrt(sum(c * c for c in a))
    def unit(a):
        n = nrm(a); return tuple(c / n for c in a)
    def dot(a, b): return sum(a[i] * b[i] for i in range(3))

    # ------------------------------------------------------------------ board / connector helpers
    def board(name, parent, T, L, W, t=1.6, pcb='pcb_ada', holes=(), hole_d=2.5, parts=(), corner_r=0.0, outline=None):
        b = outline if outline is not None else (rbox(0, 0, 0, L, W, t, corner_r) if corner_r > 0 else box(0, 0, 0, L, W, t))
        for h in holes:
            D(b, zcyl(h[0], h[1], -1, t + 1, (h[2] if len(h) > 2 else hole_d) / 2.0))
        bodies = [('PCB', b, pcb)]
        for p in parts:
            lab, kind = p[0], p[1]
            if kind == 'box':
                x0, y0, x1, y1, h, ap = p[2:8]
                zb = p[8] if len(p) > 8 else t
                bodies.append((lab, box(x0, y0, zb, x1, y1, zb + h), ap))
            elif kind == 'cyl':
                cx, cy, r, h, ap = p[2:7]
                zb = p[7] if len(p) > 7 else t
                bodies.append((lab, zcyl(cx, cy, zb, zb + h, r), ap))
            elif kind == 'xcyl':
                cy, cz, r, x0, x1, ap = p[2:8]
                bodies.append((lab, xcyl(cy, cz, x0, x1, r), ap))
            elif kind == 'ycyl':
                cx, cz, r, y0, y1, ap = p[2:8]
                bodies.append((lab, ycyl(cx, cz, y0, y1, r), ap))
        return comp(name, bodies, parent, T)
    H4 = [(2.54, 2.54), (2.54, 15.24), (22.86, 2.54), (22.86, 15.24)]
    QT_L = (0.58, 5.79, 5.18, 11.99)            # Adafruit 1.0 x 0.7 in boards: STEMMA QT at each short end (Eagle files)
    QT_R = (20.22, 5.79, 24.82, 11.99)
    def qt_parts(extra=()):
        return [('JST-SH QT', 'box', QT_L[0], QT_L[1], QT_L[2], QT_L[3], 2.96, 'white'),
                ('JST-SH QT', 'box', QT_R[0], QT_R[1], QT_R[2], QT_R[3], 2.96, 'white')] + list(extra)
    def pads(x0, n, y=2.54, pitch=2.54):
        return [('Header pads', 'box', x0 - 0.8, y - 0.8, x0 + (n - 1) * pitch + 0.8, y + 0.8, 0.05, 'gold')]

    def W(fr, p): return to_world(fr[0], fr[1], fr[2], p)
    def wvec(fr, v):
        ez = cross(fr[1], fr[2]); return tuple(v[0] * fr[1][i] + v[1] * fr[2][i] + v[2] * ez[i] for i in range(3))
    def wbox(fr, b):
        c1 = W(fr, (b[0], b[1], b[2])); c2 = W(fr, (b[3], b[4], b[5]))
        return box(c1[0], c1[1], c1[2], c2[0], c2[1], c2[2])
    def T_of(fr): return M(fr[0], fr[1], fr[2])

    def plug(fr, conn, opening, t=1.62, h=2.9, out=1.8):
        """mated JST-SH plug outside a side-entry receptacle (conn = local x0,y0,x1,y1).
        Returns (plug body, cable exit point, exit direction) in world coordinates."""
        x0, y0, x1, y1 = conn
        if opening == '-x': b, e, d = (x0 - out, y0, t, x0, y1, t + h), (x0 - out, (y0 + y1) / 2, t + h / 2), (-1, 0, 0)
        elif opening == '+x': b, e, d = (x1, y0, t, x1 + out, y1, t + h), (x1 + out, (y0 + y1) / 2, t + h / 2), (1, 0, 0)
        elif opening == '-y': b, e, d = (x0, y0 - out, t, x1, y0, t + h), ((x0 + x1) / 2, y0 - out, t + h / 2), (0, -1, 0)
        else: b, e, d = (x0, y1, t, x1, y1 + out, t + h), ((x0 + x1) / 2, y1 + out, t + h / 2), (0, 1, 0)
        return wbox(fr, b), W(fr, e), wvec(fr, d)

    def fillet(pts, r, seg=12.0):
        out = [tuple(pts[0])]
        for i in range(1, len(pts) - 1):
            a, b, c = pts[i - 1], pts[i], pts[i + 1]
            if nrm(sub(b, a)) < 1e-6 or nrm(sub(c, b)) < 1e-6: continue
            u = unit(sub(b, a)); v = unit(sub(c, b))
            ang = math.acos(max(-1.0, min(1.0, dot(u, v))))
            if ang < 0.03: out.append(tuple(b)); continue
            t = r * math.tan(ang / 2)
            t = min(t, 0.49 * nrm(sub(b, a)), 0.49 * nrm(sub(c, b)))
            rr = t / math.tan(ang / 2)
            p1 = sub(b, mul(u, t))
            n = unit(sub(v, mul(u, dot(u, v))))
            ctr = add(p1, mul(n, rr))
            k = max(2, int(math.degrees(ang) / seg))
            for j in range(k + 1):
                th = ang * j / k
                out.append(add(ctr, add(mul(n, -rr * math.cos(th)), mul(u, rr * math.sin(th)))))
        out.append(tuple(pts[-1]))
        return out
    def plen(p): return sum(nrm(sub(p[i + 1], p[i])) for i in range(len(p) - 1))

    cab = group('Harness_v3')
    def cable(cid, name, pts, r=1.1, app='w_i2c', bend=3.5, extra=(), part='', note='', alloc=0.0):
        path = fillet(pts, bend)
        L = plen(path)
        body = K.pipe(path, r) if hasattr(K, 'pipe') else K.tube(path, r)
        comp('W_%s %s' % (cid, name), [('Cable', body, app)] + list(extra), cab)
        CAB.append(dict(id=cid, name=name, routed_mm=round(L), part=part, note=note, alloc=alloc,
                        p0=[round(v, 2) for v in path[0]], p1=[round(v, 2) for v in path[-1]], r=r,
                        pts=[[round(v, 2) for v in q] for q in pts]))
        return L
    def lead(e, d, L=3.0): return add(e, mul(d, L))     # straight cable exit from a plug

    # ================================================================= constants (v2 + v3)
    W2 = 40.0; R = 10.0; WALL = 2.2; IN = W2 - WALL
    Z_FOOT, Z_LOW, Z_TASTE, Z_UP, Z_LID = 8.0, 50.0, 88.0, 138.0, 144.0
    DZ = Z_TASTE - Z_LOW
    TFLOOR = Z_LOW + 2.0
    FLOOR = Z_TASTE + 2.0
    ROD = 33.0; BOSS_R = 3.6
    BOSS = [(sx * ROD, sy * ROD) for sx in (-1, 1) for sy in (-1, 1)]
    PIV = (0.0, -26.0, 88.0 + DZ); TILT = 15.0
    EX, EY, EZ, NX, NY, NZ = (1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)

    # ================================================================= v4: heat-set inserts + screw joints
    # Insert table: size -> (hole diameter, insert length, hole taper included angle in deg; 0 = straight hole)
    #   M2.5  McMaster 94180A321  tapered, 3.4 mm installed length, max hole 0.152 in (3.86 mm), 8 deg taper, min material 4.17 mm
    #   M3    McMaster 94180A333  tapered, 6.4 mm installed length, max hole 0.185 in (4.70 mm), 8 deg taper, min material 7.17 mm
    #   M2    3.2 mm hole (given); length not given -> 4.0 mm assumed
    #   M4    McMaster 94180A351  not used in the design; dimensions not looked up (placeholder)
    #   M5    7.9 mm hole (given); not used in the design; length placeholder
    INS = {'M2': (3.2, 4.0, 0.0), 'M2.5': (3.86, 3.4, 8.0), 'M3': (4.70, 6.4, 8.0), 'M4': (5.6, 8.0, 8.0), 'M5': (7.9, 10.0, 0.0)}
    CLR = {'M2': 2.4, 'M2.5': 2.9, 'M3': 3.4, 'M4': 4.5, 'M5': 5.5}      # screw clearance diameters
    SEAT = 0.2          # insert finishes 0.2 mm below the face it is pressed in from
    HZ_ADD = 0.1        # extra radius on holes that are horizontal in the print (layer squash)
    def hole(p0, a, L, r, up=EZ):
        """cutter: hole from p0 along unit a, length L.  Horizontal in print (axis not along 'up') -> +HZ_ADD and a
        flat-topped teardrop pointing up, so the roof prints as 45 deg overhangs instead of sagging into the hole."""
        a = unit(a)
        u = sub(up, mul(a, dot(up, a)))
        if nrm(u) < 0.2:
            return cyl(p0, add(p0, mul(a, L)), r)
        r = r + HZ_ADD
        u = unit(u); x = cross(u, a)
        loc = cyl((0, 0, 0), (0, 0, L), r)
        sq = K.moved(box(-r, -r, 0, r, r, L), K.rot(45.0, (0, 0, 1), (0, 0, 0)))
        D(sq, box(-2 * r, -2 * r, -1, 2 * r, r / math.sqrt(2), L + 1), box(-2 * r, 1.15 * r, -1, 2 * r, 3 * r, L + 1))
        U(loc, sq)
        return K.moved(loc, M(p0, x, u))
    def insert(body, p, a, size, extra=1.0, up=EZ):
        """pocket for a heat-set insert pressed in at surface point p along unit a (into the material),
        then a screw-clearance bore 'extra' mm beyond it for the screw tip"""
        d, L, tap = INS[size]
        info.setdefault('inserts', []).append(dict(body=body, size=size, p=tuple(p), a=tuple(a)))
        D(body, hole(add(p, mul(a, -0.5)), a, L + SEAT + 0.5, d / 2, up))
        if tap > 0:                                     # McMaster tapered inserts: straight hole, top half opened up to the taper
            h = (L + SEAT) / 2
            rt = d / 2 + h * math.tan(math.radians(tap / 2))
            D(body, cyl(add(p, mul(a, -0.5)), add(p, mul(a, h)), rt + 0.5 * math.tan(math.radians(tap / 2)), d / 2))
        if extra > 0:
            D(body, hole(add(p, mul(a, L + SEAT - 0.1)), a, extra + 0.1, CLR[size] / 2, up))
        return body
    def wall_boss(body, p, n, size='M2.5', rb=3.2):
        """side-wall board mount: p = board hole on the face that touches the boss, n = outward wall normal.
        Solid boss from the board to the outer skin; insert pressed in from OUTSIDE (iron never near the inside)."""
        s = W2 - dot(p, n)
        po = add(p, mul(n, s))
        U(body, cyl(p, po, rb))
        insert(body, po, mul(n, -1), size, extra=s - INS[size][1] - SEAT + 0.5)
    # shell joints: two diagonal M3 screws per joint, alternating diagonals so a driver bore never sits under an insert
    JA = [(33.0, 33.0), (-33.0, -33.0)]
    JB = [(-33.0, 33.0), (33.0, -33.0)]
    COL_R, HEAD_R, FLANGE = 4.0, 3.1, 4.0
    def screw_down(body, pts, zbot, ztop):
        """4 mm flange at the bottom with a clearance hole; open bore above it for the screw head and a long hex key"""
        for x, y in pts:
            D(body, zcyl(x, y, zbot - 1, zbot + FLANGE + 0.1, CLR['M3'] / 2), zcyl(x, y, zbot + FLANGE, ztop + 1, HEAD_R))
    def joint_inserts(body, pts, z, a):
        for x, y in pts: insert(body, (x, y, z), a, 'M3', extra=1.0)

    # ---- nose bay (v3: air boards re-oriented; SEN66 wired directly)
    SEN_T = (0.0, 13.5, 22.8)
    GAS = dict(L=37.0, W=32.0, x0=-18.5, z0=18.0, y_back=-8.9, cell_d=23.5, cell_h=24.5)   # 2 mm higher than v2: the ADXL housing passes under its plug
    BME_F = ((35.6, 3.4, 17.0), NY, EZ)                 # nose right wall, parts face -x (inward): both plugs clear of the rod boss
    SHT_F = ((-33.0, 28.9, 15.0), NY, EZ)               # nose left wall rear, chip faces the wall louvres (pigtail)
    BMP_F = ((-35.6, 0.5, 58.0), EZ, NY)                # v6 (P02 fix): taste-bay left wall, turned upright (ports top/bottom) and forward of the DO card's EZO
    MLX3_F = ((35.6, 9.4, 62.0), NY, EZ)                # taste-bay right slot: ~70 mm from the foot magnets (was 8 mm in v2)
    SEN_GH = dict(x0=27.95, y0=16.5, y1=25.0, z0=21.0, z1=29.5)   # SEN66 GH socket at the end face next to the outlet
    # ---- foot
    ADXL = dict(L=25.0, W=25.0)
    ADXL_F = ((-12.0, -36.5, Z_FOOT), EX, EY)           # bonded; Pmod header on the -x edge, 2x6 housing toward the front-left pass
    TMP_F = ((-12.7, -11.0, Z_FOOT + 0.3), EX, EY)      # bonded on thermal tape in the centre (true contact reading), ports +/-x
    # ---- taste bay
    CARD = dict(L=56.2, W=32.0); CARD_REAR = 36.2; CARD_ZB = TFLOOR + 0.2
    CARD_PITCH = 15.5                                   # v6 (P02 fix): was 14.0; real EZO circuits did not fit (user fit test, +1.5 mm per gap)
    CARDS = [(nm, 26.5 - (3 - k) * CARD_PITCH) for k, nm in enumerate(('DO', 'pH', 'EC', 'RTD'))]   # RTD stays at 26.5 (MLX90393 + rear boss)
    # v6 (P02 fix): Adafruit 5625 Qwiic 5-port hub (Eagle file) on the taste-bay front wall replaces the soldered 5-way splice.
    #   25.4 x 17.78, M2.5 holes = H4, five JST-SH right-angle ports in a row (centres x 2.921 .. 23.241, y 8.89), all opening to local -x.
    HUB_F = ((12.7, -35.6, 60.0), NX, EZ)              # local x -> world -x, parts face +y (into the bay); ports open to world +x
    HUB_CONN = {'in': 23.241, 'DO': 18.161, 'pH': 13.081, 'EC': 8.001, 'RTD': 2.921}
    def hub_conn(cx): return (cx - 2.25, 5.89, cx + 0.6, 11.99)
    EZO_H, TAIL_H = 12.4, 1.0                           # v6 (P02 fix): EZO stack above the carrier and solder tails below (set from the fit test: 15.0 total)
    SMA_Z = CARD_ZB + CARD['W'] / 2
    COMB_Y0, COMB_Y1, COMB_TOP = -24.0, -20.0, 80.0
    EZO_PAD = dict(x=53.0, y0=9.65, n=5)                # 5-pin carrier header near the front end (VCC GND TX RX OFF)
    PASS_R = (6.0, -37.0, 28.5, -26.5)                  # taste-floor cable passes (v2: two 12 x 9.5 mm)
    PASS_L = (-28.5, -37.0, -14.0, -26.5)
    RISER = (-29.0, -33.0, -4.0, -22.5)                 # brain-floor riser (v2: 23 x 7.5 mm)
    # ---- brain bay
    PI_O = (-32.5, -6.0, FLOOR + 4.0)
    PI_H = [(3.5, 3.5), (61.5, 3.5), (3.5, 26.5), (61.5, 26.5)]
    BON_Z = PI_O[2] + 1.0 + 11.0                        # Perma-Proto Bonnet Mini on 11 mm standoffs: 106.0
    P11_Z = BON_Z + 1.6 + 12.0                          # mux bracket on 12 mm standoffs: 119.6
    # v6: Pi + bonnet turned 180 deg about the stack centre (holes are symmetric: standoffs, inserts and P11 unchanged).
    #     Frames: origin at the far corner, local x -> world -x, local y -> world -y.
    PI_F = ((PI_O[0] + 65.0, PI_O[1] + 30.0, PI_O[2]), NX, NY)
    BON_W = ((PI_O[0], PI_O[1], BON_Z), EX, EY)          # v5 bonnet frame: kept only to place the lead exits at the same world points
    PWR_USB = (PI_O[0] + 65.0 - 54.0, PI_O[1] + 30.0 + 1.0, PI_O[2] + 1.0 + 1.3)   # power micro-USB centre (x 54 on the Pi), mouth at y = 25
    PLUG = dict(w=12.0, h=8.0, r=1.5, drop=3.0, dz=-1.5) # v6: 11 x 7 mm plug overmould + 0.5 mm clearance each side; opening extended 3 mm down, then the whole opening moved 1.5 mm down (user fit tests)
    TCJ_DX = 18.0                                       # v6: type-K jack moved right, clear of the plug opening
    STHS_F = ((-3.2, -33.0, 55.0 + DZ + 17.78), NX, NZ) # flipped 180 deg: header pads at the top edge
    STHS_CHIP = (12.45, 9.65)
    RADOME = 3.6
    RAD = dict(x0=-0.6, z0=FLOOR, L=30.0, H=22.0)
    RAD['y_ant'] = -W2 + RADOME + 6.2
    # v5: Adafruit 5626 PCA9548 8-ch STEMMA QT (Eagle file): 40.64 x 20.32, input QT at the left end, ch0-3 along the
    #     front edge (left -> right), ch4-7 along the rear edge (right -> left), 5-pin header (V+ GND SCL SDA RST) at the right end.
    #     Holes: 2x M2.5 plated at the input end, 2x 2.03 mm unplated at the header end.  local x -> +x, local y -> +y.
    MUX_F = ((-20.32, -1.4, P11_Z + 2.0 + 3.0), EX, EY)
    MUX = dict(L=40.64, W=20.32, holes=[(2.54, 2.54), (2.54, 17.907)], pegs=[(38.1, 2.54), (38.1, 17.78)])
    MUX_CH = {c: (0, x) for c, x in zip((0, 1, 2, 3), (8.89, 16.51, 24.13, 31.75))}
    MUX_CH.update({c: (1, x) for c, x in zip((4, 5, 6, 7), (31.75, 24.13, 16.51, 8.89))})
    MUX_IN = (0.58, 7.06, 4.83, 13.16)                  # input QT (CONN4), opens to -x
    MUX_JP1 = [(38.1, 5.08 + 2.54 * k) for k in range(5)]   # V+, GND, SCL, SDA, RST
    def mux_conn(ch):
        side, cx = MUX_CH[ch]
        return (cx - 3.0, 0.45, cx + 3.1, 4.70) if side == 0 else (cx - 3.1, 15.62, cx + 3.0, 19.87)
    MCP_F = ((-1.6, 35.0, 123.8), NX, NZ)               # v3.1: MCP9601 upright on the rear wall above the type-K jack; terminal block at the bottom, entries face down
    MIC = dict(y0=-18.0, z0=84.0 + DZ, L=16.7, W=12.70, port=(8.35, 7.8), holes=[(2.5, 10.35), (14.2, 10.35)], pad=2.4)   # v5: Adafruit photo-measured; seat pad 2.4
    LZ = 98.0 + DZ; LY0 = -20.0
    LIGHT = []
    for k, (nm, chip) in enumerate([('AS7341', (12.7, 8.51)), ('VEML7700', (12.69, 16.1)), ('LTR390', (12.7, 8.89))]):
        LIGHT.append((nm, -27.0 + 17.78 + k * 19.38, chip))
    def light_chip_world(X0, chip): return (X0 - chip[1], LY0 + chip[0])
    # ---- skin pod
    NAU = dict(L=25.4, W=35.56, holes=[(2.54, 2.54), (22.86, 2.54), (2.54, 33.02), (22.86, 33.02)])
    LCELL = dict(L=47.0, W=12.0, H=6.0)
    REVP = dict(W=31.4, L=56.6)
    BOOST = dict(name='Pololu U3V16F12 3.3 V to 12 V', L=13.1, W=8.1, hole=None)   # Pololu: 13.1 x 8.1 mm, no holes -> foam tape

    cube = group('SenseCube')
    # ================================================================= C01 FOOT (machined 6061-T6)
    foot = rbox(-W2, -W2, 0, W2, W2, Z_FOOT, R)
    for sx in (-1, 1):
        cx = sx * 25.2
        D(foot, U(box(cx - 0.4, -3.4, -1, cx + 0.4, 3.4, 9), zcyl(cx - 0.4, 0, -1, 9, 3.4), zcyl(cx + 0.4, 0, -1, 9, 3.4)))
        D(foot, U(box(cx - 0.4, -5.75, 3.5, cx + 0.4, 5.75, 9), zcyl(cx - 0.4, 0, 3.5, 9, 5.75), zcyl(cx + 0.4, 0, 3.5, 9, 5.75)))
    D(foot, zcyl(0, 0, -1, 6.5, 2.55))
    for bx, by in BOSS: D(foot, zcyl(bx, by, -1, 9, CLR['M3'] / 2), zcyl(bx, by, -1, 3.2, 3.25))   # v4: M3x10 up into P01 inserts
    for mx in (-16, 16):
        for my in (-24, 24):
            D(foot, zcyl(mx, my, -1, 3.3, 4.85))
    fpads = [(-15.75, -7.9), (15.75, -7.9)]                             # P07 legs: M2.5 x 10 from below, c-bore 4.6 x 2.6
    for hx, hy in fpads: D(foot, zcyl(hx, hy, -1, 9, 1.45), zcyl(hx, hy, -1, 2.6, 2.3))
    info['placements']['foot_leg_holes'] = fpads
    comp('C01_Foot_6061_machined', [('Foot', foot, 'alu')], cube)
    # v4: printable stand-in for C01 until the aluminium foot is made (same geometry; shown 130 mm in front of the cube)
    comp('P13_Foot_stand-in_printed (temporary, replaces C01)', [('Foot stand-in', K.copy(foot), 'shell')],
         group('Printed_foot_stand-in (beside the cube)', None, M((0.0, -130.0, 0.0), EX, EY)))
    comp('H_Magnets_D62-N52_x4', [('Magnet', zcyl(mx, my, 0.05, 3.22, 4.76), 'magnet') for mx in (-16, 16) for my in (-24, 24)], cube)
    step('foot')

    # ================================================================= P01 NOSE BAY
    low = D(rbox(-W2, -W2, Z_FOOT, W2, W2, Z_LOW, R), rbox(-IN, -IN, Z_FOOT - 1, IN, IN, Z_LOW + 1, R - WALL))
    for bx, by in BOSS: U(low, zcyl(bx, by, Z_FOOT, Z_LOW, COL_R))
    for k in range(-5, 6):
        D(low, vslot_y(k * 4.6, 13.0, 41.0, -W2 - 1, -IN + 1, 2.4))
    for yc in (-21.5, -17.2, -12.9, 6.6, 10.9):                       # right louvres (BME688 front, SEN66 cable side rear)
        D(low, vslot_x(yc, 13.0, 41.0, W2 + 1, IN - 1, 2.4))
    for yc in (-21.5, -17.2, -12.9, 8.0, 12.3, 16.6, 20.9):           # left louvres (BMP580 front, SHT45 rear)
        D(low, vslot_x(yc, 13.0, 41.0, -W2 - 1, -IN + 1, 2.4))
    sen_out = (14.8, SEN_T[2])
    for k in range(4):
        D(low, vslot_y(-24.6 + k * 2.4, 13.6, 31.6, IN - 1, W2 + 1, 1.6))
    for k in range(-3, 4):
        dx = k * 3.0
        hh = math.sqrt(max(9.8 ** 2 - dx ** 2, 0.0))
        if hh > 2.0:
            D(low, vslot_y(sen_out[0] + dx, sen_out[1] - hh, sen_out[1] + hh, IN - 1, W2 + 1, 1.8))
    face_y = SEN_T[1] + 21.3
    rib_in = D(box(-27.0, face_y + 1.0, 10.6, -14.8, IN + 0.2, 33.4), box(-25.8, face_y, 11.8, -16.0, IN + 1, 32.2))
    rib_out = D(ycyl(sen_out[0], sen_out[1], face_y + 1.0, IN + 0.2, 12.0), ycyl(sen_out[0], sen_out[1], face_y, IN + 1, 10.8))
    U(low, rib_in, rib_out)
    U(low, box(-29.0, SEN_T[1] - 1.9, Z_FOOT, 29.0, IN, Z_FOOT + 2.0))
    for sx in (-1, 1):
        U(low, box(sx * 27.8, SEN_T[1] - 1.9, Z_FOOT, sx * 29.0, IN, 30.0) if sx < 0 else box(27.95, SEN_T[1] - 1.9, Z_FOOT, 29.0, SEN_T[1] + 1.5, 30.0))
        U(low, box(sx * 22.0, SEN_T[1] - 1.9, Z_FOOT, sx * 27.8, SEN_T[1] - 0.4, 18.0))
    # bosses: inward boards (BMP580 left, BME688 right) stand 2.2 mm off the wall; SHT45 faces the wall (v2 style)
    for hx, hy in H4:                                   # v4: M2.5 inserts pressed in from outside the wall
        p = W(BME_F, (hx, hy, 0))
        wall_boss(low, p, EX)
    for hx, hy in H4:
        p = W(SHT_F, (hx, hy, 0))
        wall_boss(low, (SHT_F[0][0] - 1.57, p[1], p[2]), NX)
    # cable tie anchors (2 mm bridges) on the front corners for the trunks coming down the passes
    for ax, ay in ((-25.5, -36.3), (25.5, -36.3)):
        U(low, D(box(ax - 2.0, -IN - 0.2, 42.0, ax + 2.0, ay + 1.6, 46.0), box(ax - 3.0, ay - 0.6, 43.0, ax + 3.0, ay + 0.6, 45.0)))
    joint_inserts(low, BOSS, Z_FOOT, EZ)              # v4: foot screws come up into all four corners
    joint_inserts(low, JB, Z_LOW, NZ)                 # P02 screws down into these
    D(low, box(-35.3 - 0.0, 24.36 - 0.5, 27.18 - 0.5, -34.57 + 0.1, 26.32 + 0.5, 27.97 + 0.5))      # v5: relief for the SHT45 LED (board faces the wall)
    D(low, box(-36.0, 24.36 - 0.5, 27.18 - 0.5, -34.4, 26.32 + 0.5, 27.97 + 0.5))
    comp('P01_Lower_shell_nose_bay', [('Lower shell', low, 'shell')], cube)
    gasket = U(D(box(-27.0, face_y, 10.6, -14.8, face_y + 1.0, 33.4), box(-25.8, face_y - 1, 11.8, -16.0, face_y + 2, 32.2)),
               D(ycyl(sen_out[0], sen_out[1], face_y, face_y + 1.0, 12.0), ycyl(sen_out[0], sen_out[1], face_y - 1, face_y + 2, 10.8)))
    comp('M_SEN6x_foam_gaskets_1mm', [('Gaskets', gasket, 'foam')], cube)
    step('lower shell')

    # ---- nose electronics
    imp('E_SEN66_Sensirion (PM, RH, T, VOC, NOx, CO2)', 'sen6x.step', cube, M(SEN_T, EX, EY), body_app='sen66')
    # v5: real DFRobot SEN0473 model (adapter board 37 x 32, holes 30 x 25 on 3.1 mm, probe 23.5 sq x 24.5 on the BACK of the board,
    #     sockets 5.75 mm and the side-entry Gravity PH2.0 on the front).  Probe points at the front louvres; the bracket plate sits
    #     behind the component side on four standoffs.  STEP origin = hole (0,0) on the component face.
    GAS_Y = -9.5                                        # component face of the adapter board (probe tip at GAS_Y - 26.1 = -35.6)
    GAS_F = ((-15.0, GAS_Y, 46.5), EX, NZ)              # local x -> +x, local y -> down, local z (component side) -> +y (rear)
    imp('E_Gas_DFRobot_SEN0473 (adapter + H2 probe; probe faces the front louvres)', 'dfr_sen0473.step', cube, T_of(GAS_F), pcb_app='pcb_dfr')
    GAS_H = [(0.0, 0.0), (30.0, 0.0), (0.0, 25.0), (30.0, 25.0)]
    PLY0 = GAS_Y + 6.5; PLY1 = PLY0 + 2.5               # plate: 0.75 mm behind the socket tops
    br = box(-18.5, PLY0, 18.0, 18.5, PLY1, 50.0)
    D(br, rbox_y(-10.5, PLY0 - 1, 24.5, 10.5, PLY1 + 1, 43.5, 3.0))
    for hx, hy in GAS_H:
        p = W(GAS_F, (hx, hy, 0))
        U(br, ycyl(p[0], p[2], GAS_Y, PLY1, 3.0))       # standoff, 6.5 mm (clears sockets, Gravity socket, DIP switch)
        insert(br, p, EY, 'M2.5', extra=1.5)            # pressed in from the board end; M2.5 x 6 from the probe side
    for sx in (-1, 1):
        x0b, x1b = (13.0, 18.5) if sx > 0 else (-18.5, -13.0)
        U(br, box(x0b, -8.9, Z_FOOT, x1b, -6.9, 18.5))                     # legs (same foot holes as v4)
        U(br, box(x0b, -8.9, 16.3, x1b, PLY1, 18.5))                       # shelf back to the plate
        U(br, D(box(x0b if sx > 0 else -19.5, -10.9, Z_FOOT, 19.5 if sx > 0 else x1b, -4.9, Z_FOOT + 7.0),   # v5: pad 1 mm wider outward (insert wall)
                box(sx * 12.5, -5.5, 9.6, sx * 14.2, -4.0, 13.2)))   # v5: notch trimmed to the TMP117 plug + 0.3 mm (insert wall)
        insert(br, (sx * 15.75, -7.9, Z_FOOT), EZ, 'M2.5', extra=1.5)
    comp('P07_Gas_sensor_bracket', [('Bracket', br, 'face')], cube)
    imp('E_BME688_gas_RH_T_p (Adafruit 5046) - faces inward', 'ada_5046_BME688.step', cube, T_of(BME_F), pcb_app='pcb_ada')
    imp('E_SHT45_reference_RH_T (Adafruit 5665) - faces the louvres', 'ada_5665_SHT45.step', cube, T_of(SHT_F), pcb_app='pcb_ada')
    adxl_parts = [('ADXL355', 'box', 9.5, 9.5, 15.5, 15.5, 1.45, 'chip'),
                  ('Pmod 2x6 right-angle header body', 'box', -0.5, 4.2, 2.0, 20.8, 7.6, 'black')]
    board('E_ADXL355_low-noise_accelerometer (EVAL-ADXL355-PMDZ, bonded)', cube, T_of(ADXL_F), ADXL['L'], ADXL['W'], pcb='pcb_adi', parts=adxl_parts)
    board('E_TMP117_contact_temperature (Adafruit 4821) - on thermal tape', cube, T_of(TMP_F), 25.4, 17.78, pcb='pcb_ada', holes=H4,
          parts=qt_parts([('TMP117', 'box', 11.7, 7.9, 13.7, 9.9, 0.8, 'chip')] + pads(6.35, 6)))
    comp('M_Thermal_tape_0.25mm (TMP117) and adhesive (ADXL355)', [('Tape', box(-12.7, -11.0, Z_FOOT, 12.7, 6.78, Z_FOOT + 0.3), 'foam')], cube)
    step('nose electronics')

    # ================================================================= P02 TASTE BAY
    tst = D(rbox(-W2, -W2, Z_LOW, W2, W2, Z_TASTE, R), rbox(-IN, -IN, TFLOOR, IN, IN, Z_TASTE + 1, R - WALL))
    for bx, by in BOSS: U(tst, zcyl(bx, by, Z_LOW, Z_TASTE, COL_R))
    for ps in (PASS_L, PASS_R, (-37.0, 23.8, -30.0, 28.8)):
        D(tst, rbox(ps[0], ps[1], Z_LOW - 1, ps[2], ps[3], TFLOOR + 1, 1.5 if ps[0] < -36 else 2.0))
    comb = box(CARDS[0][1] - 6.5, COMB_Y0, TFLOOR - 0.1, 28.5, COMB_Y1, COMB_TOP)      # side slots open to the chamber for cables
    for fr in (BMP_F, MLX3_F):                                                # v4: M2.5 inserts from outside
        for hx, hy in H4:
            p = W(fr, (hx, hy, 0))
            wall_boss(tst, p, EX if p[0] > 0 else NX)
    for nm, xk in CARDS:
        D(comb, box(xk - 1.75, COMB_Y0 + 2.0, TFLOOR, xk + 0.15, COMB_Y1 + 0.2, COMB_TOP + 1))
        D(comb, box(xk - 1.75 - 4.5, COMB_Y0 - 1, CARD_ZB + EZO_PAD['y0'] - 2.0, xk - 1.75, COMB_Y1 + 1, CARD_ZB + EZO_PAD['y0'] + 12.2))  # pigtail notch
        U(tst, D(U(box(xk - 2.95, -17.0, TFLOOR - 0.1, xk - 1.75, 33.0, TFLOOR + 3.0),
                   box(xk + 0.15, -17.0, TFLOOR - 0.1, xk + 1.35, 33.0, TFLOOR + 3.0)), box(xk - 4, -18, TFLOOR - 2, xk + 3, 34, TFLOOR - 0.05)))
        D(tst, hole((xk - 4.8, IN - 1, SMA_Z), EY, W2 - IN + 2, 5.0))       # v4: teardrop
    U(tst, comb)
    for hx, hy in H4:                                   # v6 (P02 fix): hub bosses on the front wall, M2.5 inserts from outside
        wall_boss(tst, W(HUB_F, (hx, hy, 0)), NY)
    screw_down(tst, JB, Z_LOW, Z_TASTE)               # v4: M3x10 down into P01
    joint_inserts(tst, JA, Z_TASTE, NZ)               # P03 screws down into these
    comp('P02_Taste_bay_Atlas_cards', [('Taste bay', tst, 'shell')], cube)
    for nm, xk in CARDS:
        T = M((xk, CARD_REAR, CARD_ZB), NY, EZ)
        card_parts = [('EZO-%s circuit' % nm, 'box', 20.0, 8.0, 34.0, 28.2, EZO_H, 'black'),
                      ('Solder tails', 'box', 20.0, 8.0, 34.0, 28.2, TAIL_H, 'gold', -TAIL_H),
                      ('SMA base', 'box', 0.0, CARD['W'] / 2 - 3.2, 2.0, CARD['W'] / 2 + 3.2, 6.4, 'brass'),
                      ('SMA female', 'xcyl', CARD['W'] / 2, 4.8, 3.15, -5.8, 0.0, 'brass'),
                      ('5-pin header pads', 'box', EZO_PAD['x'] - 0.8, EZO_PAD['y0'] - 0.8, EZO_PAD['x'] + 0.8, EZO_PAD['y0'] + 4 * 2.54 + 0.8, 0.05, 'gold')]
        if nm != 'RTD': card_parts.append(('Isolation module', 'box', 38.0, 6.0, 50.0, 16.0, 6.0, 'chip'))
        board('E_Atlas_EZO-%s_on_%s_carrier' % (nm, 'SCCB' if nm == 'RTD' else 'ISCCB-2'), cube, T, CARD['L'], CARD['W'], pcb='pcb_atlas',
              holes=[(7.1, 4.0), (49.1, 4.0), (7.1, 28.0), (49.1, 28.0)], hole_d=3.2, parts=card_parts)
    board('E_Qwiic_5-port_hub (Adafruit 5625) - Atlas taste bus', cube, T_of(HUB_F), 25.4, 17.78, pcb='pcb_ada', holes=H4,
          parts=[('JST-SH QT', 'box', cx - 2.25, 5.89, cx + 0.6, 11.99, 2.9, 'white') for cx in HUB_CONN.values()])
    info['placements']['sma_jacks'] = [(nm, round(xk - 4.8, 2), round(SMA_Z, 2)) for nm, xk in CARDS]
    imp('E_BMP580_barometer (Adafruit 6411; 6413 model) - taste-bay left slot', 'ada_6413_BMP58x.step', cube, T_of(BMP_F), pcb_app='pcb_ada')
    board('E_MLX90393_magnetometer (Adafruit 4022, STEMMA QT rev) - taste-bay right slot', cube, T_of(MLX3_F), 25.4, 17.78, pcb='pcb_ada', holes=H4,
          parts=qt_parts([('MLX90393', 'box', 11.07, 6.76, 14.07, 9.76, 1.0, 'chip')] + pads(6.35, 6) + pads(6.35, 6, y=15.24)))
    step('taste bay')

    # ================================================================= P03 BRAIN BAY
    up = D(rbox(-W2, -W2, Z_TASTE, W2, W2, Z_UP, R), rbox(-IN, -IN, FLOOR, IN, IN, Z_UP + 1, R - WALL))
    for bx, by in BOSS: U(up, zcyl(bx, by, Z_TASTE, Z_UP, COL_R))
    D(up, rbox(RISER[0], RISER[1], Z_TASTE - 3, RISER[2], RISER[3], FLOOR + 1, 2.0))
    U(up, box(RAD['x0'] - 1.4, -IN - 0.2, FLOOR - 0.5, RAD['x0'] + RAD['L'] + 1.4, -W2 + RADOME, RAD['z0'] + RAD['H'] + 1.0))
    D(up, rbox_y(-30.0, -W2 - 1, 76.5 + DZ, 30.0, -IN + 1, 98.5 + DZ, 5.0))
    sc = W(STHS_F, (STHS_CHIP[0], STHS_CHIP[1], 0))
    D(up, ycyl(sc[0], sc[2], -IN + 0.3, -W2 - 0.3, 2.4, 4.5))
    info['placements']['sths_ir_port'] = (round(sc[0], 2), round(sc[2], 2))
    for hx, hy in H4:                                   # v4: inserts from outside the front face
        p = W(STHS_F, (hx, hy, 0))
        wall_boss(up, (p[0], STHS_F[0][1] - 1.57, p[2]), NY)
    ya = RAD['y_ant']
    for xa, xb in ((RAD['x0'] - 2.4, RAD['x0'] + 1.2), (RAD['x0'] + RAD['L'] - 1.2, RAD['x0'] + RAD['L'] + 2.4)):
        g = box(xa, ya - 1.5, FLOOR - 0.5, xb, ya + 1.6 + 1.5, RAD['z0'] + RAD['H'] - 2.0)
        D(g, box(xa - 1 if xa < RAD['x0'] else RAD['x0'] + RAD['L'] - 1.25, ya - 0.05, FLOOR, RAD['x0'] + 1.25 if xa < RAD['x0'] else xb + 1, ya + 1.65, RAD['z0'] + RAD['H'] + 1))
        U(up, g)
    MPI = IN - MIC['pad']; MEM_DZ = 0.75                               # v5: mic seat face
    for sx in (-1, 1):
        py, pz = MIC['y0'] + MIC['port'][0], MIC['z0'] + MIC['port'][1]
        if sx > 0: py = MIC['y0'] + MIC['L'] - MIC['port'][0]
        xa, xb = sorted((sx * MPI, sx * (IN + 0.2)))
        U(up, box(xa, MIC['y0'] - 1.0, MIC['z0'] - 1.0, xb, MIC['y0'] + MIC['L'] + 1.0, MIC['z0'] + MIC['W'] + 1.0))
        for dy, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
            D(up, xcyl(py + dy, pz + dz, sx * (W2 + 1), sx * (IN - 1), 0.5))
        D(up, xcyl(py, pz, sx * (IN - 0.3), sx * (MPI - 1), 2.5))         # sound chamber through the seat to the mic port
        D(up, xcyl(py, pz - MEM_DZ, sx * (MPI + 0.3), sx * (MPI - 1), 4.2)) # 8 mm membrane: 0.3 mm recess in the seat face, clamped by the mic board
        for hx, hy in MIC['holes']:
            hy_w = MIC['y0'] + (MIC['L'] - hx if sx > 0 else hx)
            insert(up, (sx * W2, hy_w, MIC['z0'] + hy), (-sx, 0, 0), 'M2', extra=0.0)   # M2 x 6 from inside through the board
    # v6: power plug opening in the rear wall, centred on the Pi's power micro-USB (replaces the USB-C slot)
    D(up, rbox_y(PWR_USB[0] - PLUG['w'] / 2, IN - 1, PWR_USB[2] - PLUG['h'] / 2 - PLUG['drop'] + PLUG['dz'], PWR_USB[0] + PLUG['w'] / 2, W2 + 1, PWR_USB[2] + PLUG['h'] / 2 + PLUG['dz'], PLUG['r']))
    D(up, rbox_y(-28.4 + TCJ_DX, IN - 1, 61.0 + DZ, -15.6 + TCJ_DX, W2 + 1, 66.6 + DZ, 0.8))
    D(up, rbox_y(13.0, IN - 1, 62.0 + DZ, 22.0, W2 + 1, 66.0 + DZ, 2.0))
    for k in range(-5, 6):
        D(up, vslot_y(k * 4.6, 72.0 + DZ, 94.0 + DZ, IN - 1, W2 + 1, 2.4))
    for sx in (-1, 1):
        D(up, hole((sx * (W2 + 1), PIV[1], PIV[2]), (-sx, 0, 0), W2 - IN + 2, CLR['M2'] / 2))   # v4: M2 pivot screw clearance
    for hx, hy in PI_H:                                 # v4: M2.5 inserts from above; standoff threads pass on through the floor
        x, y = PI_O[0] + hx, PI_O[1] + hy
        U(up, zcyl(x, y, FLOOR - 0.5, PI_O[2], 3.3))
        insert(up, (x, y, PI_O[2]), NZ, 'M2.5', extra=8.0)
    for hx, hy in ((2.54, 15.24), (22.86, 15.24)):    # MCP9601 on the rear wall: inserts from outside
        p = W(MCP_F, (hx, hy, 0))
        wall_boss(up, (p[0], MCP_F[0][1], p[2]), EY)
    D(up, rbox(-37.0, 23.8, Z_TASTE - 3, -30.0, 28.8, FLOOR + 1, 1.5))   # rear-left drop for C04 + C04P (SEN66 data + power)
    # P12 seat: two ribs either side of the Qwiic pass-through that the strain-relief clamp snaps between
    for xr in (11.0, 24.0):
        U(up, box(xr - 1.0, IN - 6.0, 96.0 + 0.0, xr + 1.0, IN + 0.2, 108.0))
    # v4: P04 bezel printed as part of P03 - a 0.8 mm raised frame that follows the rounded corners and is rooted in the wall
    band = rbox_y(-34.0, -W2 - 0.8, 73.0 + DZ, 34.0, -IN, 99.6 + DZ, 7.0)
    skin = rbox(-W2 - 0.8, -W2 - 0.8, 60.0 + DZ, W2 + 0.8, W2 + 0.8, 110.0 + DZ, R + 0.8)
    D(band, D(box(-60, -60, 55.0 + DZ, 60, 60, 115.0 + DZ), skin))
    D(band, rbox_y(-30.0, -W2 - 2, 76.5 + DZ, 30.0, -IN + 1, 98.5 + DZ, 5.0))
    U(up, band)
    screw_down(up, JA, Z_TASTE, Z_UP)                 # v4: M3x10 down into P02
    joint_inserts(up, JB, Z_UP, NZ)                   # lid screws down into these
    D(up, box(-7.74 - 0.5, -36.0, 97.81 - 0.5, -5.78 + 0.5, -34.4, 98.6 + 0.5))      # v5: relief for the STHS34PF80 LED (board faces the wall)
    comp('P03_Upper_shell_brain_bay (bezel included)', [('Upper shell', up, 'shell')], cube)
    mem = []
    for sx in (-1, 1):
        py = MIC['y0'] + (MIC['L'] - MIC['port'][0] if sx > 0 else MIC['port'][0])
        mem.append(('Membrane', xcyl(py, MIC['z0'] + MIC['port'][1] - MEM_DZ, sx * (MPI + 0.3), sx * (MPI + 0.05), 4.0), 'white'))
    comp('M_Acoustic_membranes_8mm', mem, cube)
    step('upper shell')

    # ---- brain stack: Pi Zero 2 W + Perma-Proto Bonnet Mini (wiring hub) + P11 + SparkFun Qwiic Mux
    pi_parts = [('RP3A0 SiP', 'box', 26.0, 8.5, 39.0, 21.5, 1.3, 'metal'),
                ('Wi-Fi/BT module', 'box', 7.0, 10.0, 16.0, 19.0, 1.2, 'metal'),
                ('CSI-2 22-pin FPC', 'box', 61.0, 6.0, 65.0, 24.0, 1.2, 'white'),
                ('micro-USB (data)', 'box', 37.4, -1.0, 45.4, 4.0, 2.6, 'metal'),
                ('micro-USB (power)', 'box', 50.0, -1.0, 58.0, 4.0, 2.6, 'metal'),
                ('mini-HDMI', 'box', 6.8, -0.5, 18.0, 7.0, 3.2, 'metal'),
                ('microSD', 'box', -1.5, 7.0, 13.0, 22.0, 1.4, 'metal', -1.4),
                ('2x20 male header base (pins go into the bonnet header)', 'box', 7.1, 24.0, 57.9, 29.0, 2.5, 'black', 1.0)]
    board('E_Raspberry_Pi_Zero_2W (turned 180 deg, power micro-USB to the rear)', cube, T_of(PI_F), 65.0, 30.0, t=1.0, pcb='pcb_rpi', holes=PI_H, hole_d=2.75, parts=pi_parts, corner_r=3.0)
    BON_F = ((PI_F[0][0], PI_F[0][1], BON_Z), NX, NY)
    bon_parts = [('2x20 female header (underside)', 'box', 7.1, 24.0, 57.9, 29.0, 8.5, 'black', -8.5),
                 ('U1 Adafruit 4683 MPM3610 3.3 V buck (3V3S rail)', 'box', 7.0, 6.0, 17.16, 23.145, 1.6, 'pcb_ada', 1.6 + 2.5),
                 ('U1 MPM3610 module', 'box', 9.6, 12.0, 14.6, 17.0, 1.7, 'chip', 1.6 + 4.1),
                 ('C1 470 uF 16 V (laid flat)', 'xcyl', 5.0, 1.6 + 4.0, 4.0, 27.0, 38.5, 'cap'),
                 ('Lead exits (soldered: mux, RST)', 'box', 53.0, 12.0, 64.0, 22.0, 0.6, 'gold')]   # v6: J1, F1, J5 dropped (5 V from the Pi header)
    board('E_Perma-Proto_Bonnet_Mini (Adafruit 3203) - wiring hub', cube, T_of(BON_F), 65.0, 30.0, t=1.6, pcb='pcb_ada',
          holes=[(3.5, 3.5), (3.5, 26.5), (61.5, 26.5), (61.5, 3.5)], hole_d=2.8, parts=bon_parts, corner_r=3.0)
    st = []
    for hx, hy in PI_H:
        x, y = PI_O[0] + hx, PI_O[1] + hy
        st.append(('Standoff 11 mm M/F', D(zcyl(x, y, PI_O[2] + 1.0, BON_Z, 2.5), zcyl(x, y, PI_O[2], BON_Z + 1, 1.0)), 'brass'))
        st.append(('Standoff 12 mm M/F', D(zcyl(x, y, BON_Z + 1.6, P11_Z, 2.5), zcyl(x, y, BON_Z, P11_Z + 1, 1.0)), 'brass'))
        st.append(('Screw M2.5', zcyl(x, y, P11_Z + 2.0, P11_Z + 3.7, 2.25), 'metal'))
    comp('H_Pi_stack_standoffs_M2.5_11mm_12mm', st, cube)
    # P11 mux bracket (printed): plate on the four 12 mm standoffs, bosses for the mux M3 holes
    p11 = rbox(-31.8, -12.0, P11_Z, 31.8, 29.5, P11_Z + 2.0, 3.0)
    for hx, hy in PI_H:
        D(p11, zcyl(PI_O[0] + hx, PI_O[1] + hy, P11_Z - 1, P11_Z + 3, 1.4))
    for hx, hy in MUX['holes']:                         # v5: two M2.5 inserts at the input end (plated holes)
        p = W(MUX_F, (hx, hy, 0))
        U(p11, zcyl(p[0], p[1], P11_Z, P11_Z + 5.0, 3.3))
        insert(p11, (p[0], p[1], P11_Z + 5.0), NZ, 'M2.5', extra=1.0)
    for hx, hy in MUX['pegs']:                          # v5: header end rests on two posts with locating pegs (no screws:
        p = W(MUX_F, (hx, hy, 0))                       #     an M2 head would sit on the V+ and RST header pads)
        pc = (p[0], p[1] + (-0.55 if hy < 10 else 0.55))    # post offset outward, 0.5 mm clear of the header solder joints
        U(p11, zcyl(pc[0], pc[1], P11_Z, P11_Z + 5.0, 1.6))
        U(p11, zcyl(p[0], p[1], P11_Z + 4.9, P11_Z + 6.2, 0.85))      # 1.7 mm peg into the 2.03 mm hole, 1.2 mm engagement
    D(p11, rbox(-14.0, -2.0, P11_Z - 1, 14.0, 16.0, P11_Z + 3, 3.0))       # lightening / airflow window
    comp('P11_Mux_bracket', [('Bracket', p11, 'bracket')], cube)
    mux_parts = [('PCA9548 TSSOP-24', 'box', 19.0, 7.96, 26.7, 12.36, 1.2, 'chip'),
                 ('Vlogic switch SW1 (EG1390)', 'box', 28.15, 8.41, 35.35, 11.91, 1.5, 'metal'),
                 ('Vlogic switch actuator', 'box', 31.0, 8.0, 32.5, 9.0, 1.0, 'black', 1.6 + 1.5),
                 ('JP1 header pads V+ GND SCL SDA RST', 'box', 37.2, 4.2, 39.0, 16.1, 0.05, 'gold'),
                 ('JST-SH input (CONN4)', 'box', MUX_IN[0], MUX_IN[1], MUX_IN[2], MUX_IN[3], 2.95, 'white')]
    for ch in MUX_CH:
        c = mux_conn(ch)
        mux_parts.append(('JST-SH ch%d' % ch, 'box', c[0], c[1], c[2], c[3], 2.95, 'white'))
    board('E_I2C_Mux_8ch_PCA9548 (Adafruit 5626, STEMMA QT)', cube, T_of(MUX_F), MUX['L'], MUX['W'], pcb='pcb_ada',
          holes=[(h[0], h[1], 2.5) for h in MUX['holes']] + [(h[0], h[1], 2.03) for h in MUX['pegs']], parts=mux_parts, corner_r=1.0)
    mcp_parts = qt_parts([('MCP9601', 'box', 9.5, 5.0, 14.5, 9.0, 1.0, 'chip'),
                          ('Type-K terminal block 3.5 mm', 'box', 9.1, 10.57, 16.1, 17.57, 8.0, 'accent')] + pads(2.67, 9))
    board('E_MCP9601_thermocouple_amp (Adafruit 5165, STEMMA QT)', cube, T_of(MCP_F), 25.4, 17.78, pcb='pcb_ada',
          holes=[(2.54, 15.24), (22.86, 15.24)], parts=mcp_parts)
    imp('E_STHS34PF80_IR_presence (Adafruit 6426) - flipped, pads up', 'ada_6426_STHS34PF80.step', cube, T_of(STHS_F), pcb_app='pcb_ada')
    rad_parts = [('Patch antennas', 'box', 6.0, 4.0, 24.0, 18.0, 0.1, 'gold'),
                 ('Radar IC', 'box', 11.0, 7.0, 19.0, 15.0, 1.0, 'chip', -1.0),
                 ('Gravity PH2.0 4-pin', 'box', 2.0, 5.0, 6.0, 15.0, 6.0, 'white', -6.0)]
    RAD_F = ((RAD['x0'], ya + 1.6, RAD['z0']), EX, EZ)
    board('E_mmWave_presence_radar (DFRobot C4001 SEN0610)', cube, T_of(RAD_F), RAD['L'], RAD['H'], pcb='pcb_dfr', parts=rad_parts)
    MICS = {}
    for sx, nm in ((-1, 'E_Mic_L_I2S_MEMS (Adafruit 3421, SEL to 3V)'), (1, 'E_Mic_R_I2S_MEMS (Adafruit 3421, SEL to GND)')):
        if sx > 0: fr = ((MPI, MIC['y0'] + MIC['L'], MIC['z0']), NY, EZ)
        else: fr = ((-MPI, MIC['y0'], MIC['z0']), EY, EZ)
        MICS[sx] = fr
        mic_parts = [('SPH0645LM4H', 'box', MIC['port'][0] - 1.75, MIC['port'][1] - 1.3, MIC['port'][0] + 1.75, MIC['port'][1] + 1.3, 1.0, 'metal')] + pads(1.91, 6)
        board(nm, cube, T_of(fr), MIC['L'], MIC['W'], pcb='pcb_ada', holes=MIC['holes'] + [(MIC['port'][0], MIC['port'][1], 1.0)], parts=mic_parts)
    tx = TCJ_DX
    tcj = [('Jack body', box(-28.0 + tx, IN - 12.0, 61.2 + DZ, -16.0 + tx, IN, 66.4 + DZ), 'tc'), ('Face plate', box(-30.4 + tx, W2, 59.8 + DZ, -13.6 + tx, W2 + 1.6, 67.8 + DZ), 'tc'),
           ('Pin sockets', box(-25.0 + tx, W2 + 1.6, 62.8 + DZ, -19.0 + tx, W2 + 2.0, 64.8 + DZ), 'black'),
           ('Rear screw terminals', box(-26.0 + tx, IN - 14.0, 62.0 + DZ, -18.0 + tx, IN - 12.0, 65.6 + DZ), 'metal')]
    # v6: the micro-USB power plug, mated (11 x 7 overmould, metal tip in the port), cable straight out the back
    pu = PWR_USB
    comp('M_Micro-USB_power_plug (mated)', [('Plug tip', box(pu[0] - 3.4, pu[1] - 5.6, pu[2] - 0.9, pu[0] + 3.4, pu[1] + 0.6, pu[2] + 0.9), 'metal'),
                                            ('Overmould', rbox_y(pu[0] - 5.5, pu[1] + 0.6, pu[2] - 3.5, pu[0] + 5.5, pu[1] + 0.6 + 18.0, pu[2] + 3.5, 1.5), 'black'),
                                            ('Cable', ycyl(pu[0], pu[2], pu[1] + 18.6, W2 + 15.0, 1.75), 'black')], cube)
    comp('E_Mini_TC_panel_jack_type_K (Omega MPJ-K-F)', tcj, cube)
    for nm, X0, chip in LIGHT:
        T = M((X0, LY0, LZ), EY, NX)
        if nm == 'AS7341':
            imp('E_AS7341_11ch_spectral (Adafruit 4698)', 'ada_4698_AS7341.step', cube, T, pcb_app='pcb_ada')
        elif nm == 'VEML7700':
            imp('E_VEML7700_lux (Adafruit 4162; 5378 model)', 'ada_5378_VEML7700.step', cube, T, pcb_app='pcb_ada')
        else:
            board('E_LTR390_UV (Adafruit 4831)', cube, T, 25.4, 17.78, pcb='pcb_ada', holes=H4,
                  parts=[('LTR390', 'box', chip[0] - 1.0, chip[1] - 1.0, chip[0] + 1.0, chip[1] + 1.0, 0.65, 'chip')] + qt_parts())
    # P12 strain-relief clamp for the pod cable (printed, snaps between the two ribs)
    p12 = D(box(12.1, IN - 6.0, 97.0, 22.9, IN - 0.3, 107.0), ycyl(17.5, 102.0, IN - 7, IN + 1, 1.15))
    D(p12, box(17.5 - 1.15, IN - 7, 102.0, 17.5 + 1.15, IN + 1, 108.0))
    comp('P12_Pod_cable_strain_relief', [('Clamp', p12, 'face')], cube)
    step('brain electronics')

    # ================================================================= P05 EYE CRADLE (camera right, thermal left)
    ZE = PIV[2]; YF = PIV[1] - 2.5
    Tt = K.rot(TILT, (1, 0, 0), PIV)
    eye = group('Eye_cradle_assembly (tilt %d deg)' % TILT, cube, Tt)
    cr = rbox_y(-30.0, YF, ZE - 10.5, 30.0, YF + 2.5, ZE + 10.5, 3.0)
    UPC = EY                                            # v4: P05 prints front face down, so 'up' in the print is +y
    for sx in (-1, 1):                                  # v4: solid ears, M2 insert from the outer face; M2x8 screw through the wall = pivot
        U(cr, box(sx * 30.0, YF, ZE - 2.5, sx * (IN - 0.3), YF + 5.5, ZE + 4.0))     # bottom kept above the STHS34PF80 cable
    CAM_O = (28.0, YF, ZE + 11.93)
    cam_h = [(CAM_O[0] - sz_, CAM_O[2] - sx_) for sx_, sz_ in ((2.0, 2.0), (2.0, 23.0), (14.5, 2.0), (14.5, 23.0))]
    THM_O = (-27.4, YF, ZE - 12.7)
    thm_h = [(THM_O[0] + hx, THM_O[2] + hy) for hx in (2.54, 22.86) for hy in (2.54, 22.86)]
    for hx, hz in cam_h: U(cr, ycyl(hx, hz, YF, YF + 5.0, 2.6 if hz > ZE else 2.4))     # bosses behind the plate
    for hx, hz in thm_h: U(cr, ycyl(hx, hz, YF, YF + 5.0, 3.0))
    D(cr, rbox_y(3.5, YF - 1, ZE - 12.0, 27.5, YF + 5.5, ZE - 4.8, 1.0))               # camera FPC connector pocket
    D(cr, rbox_y(THM_O[0] + 9.0, YF - 1, ZE - 4.0, THM_O[0] + 16.4, YF + 3.5, ZE + 4.0, 1.5))
    for hx, hz in cam_h: insert(cr, (hx, YF, hz), EY, 'M2', extra=1.0, up=UPC)
    for hx, hz in thm_h: insert(cr, (hx, YF, hz), EY, 'M2.5', extra=1.0, up=UPC)
    for sx in (-1, 1):
        insert(cr, (sx * (IN - 0.3), PIV[1], ZE), (-sx, 0, 0), 'M2', extra=1.5, up=UPC)
        D(cr, K.moved(zcyl(sx * 33.0, -33.0, ZE - 20, ZE + 20, COL_R + 0.4), K.rot(-TILT, (1, 0, 0), PIV)))   # clear the corner columns
    comp('P05_Eye_cradle', [('Cradle', cr, 'face')], eye)
    cpcb = box(0, 0, -0.7, 23.86, 25.0, 0.0)
    for hx, hy in ((2.0, 2.0), (2.0, 23.0), (14.5, 2.0), (14.5, 23.0)):
        D(cpcb, zcyl(hx, hy, -1.0, 1.0, 1.1))
    cam_b = [('PCB', cpcb, 'pcb_rpi'),
             ('Sensor module', box(1.7, 7.1, -2.79, 19.8, 18.25, -0.7), 'black'),
             ('Lens holder', box(10.15, 8.25, -5.2, 18.65, 16.75, -2.79), 'black'),
             ('Lens barrel', zcyl(14.4, 12.5, -8.6, -5.2, 4.2), 'black'),
             ('Front lens', zcyl(14.4, 12.5, -8.81, -8.6, 3.47), 'lens'),
             ('FPC connector', box(17.0, 1.0, 0.0, 23.5, 24.0, 2.6), 'white')]
    comp('E_Raspberry_Pi_Camera_Module_3_Wide (120 deg)', cam_b, eye, M(CAM_O, NZ, NX))
    thm_parts = [('MLX90640 TO-39 can', 'cyl', 12.7, 12.7, 4.6, 4.4, 'metal'),
                 ('Lens window', 'cyl', 12.7, 12.7, 2.0, 0.6, 'lens', 1.6 + 4.4),
                 ('Qwiic (unused)', 'box', 0.5, 9.7, 5.0, 15.7, 2.9, 'black'), ('Qwiic (unused)', 'box', 20.4, 9.7, 24.9, 15.7, 2.9, 'black'),
                 ('0.1 in pads GND 3V3 SDA SCL', 'box', 8.1, 1.0, 17.3, 2.6, 0.05, 'gold')]
    board('E_MLX90640_thermal_camera_110deg (SparkFun SEN-14843)', eye, M(THM_O, EX, EZ), 25.4, 25.4, pcb='pcb_sfe',
          holes=[(2.54, 2.54), (22.86, 2.54), (2.54, 22.86), (22.86, 22.86)], hole_d=3.3, parts=thm_parts)
    def eyew(p): return K.apply(Tt, p)                 # eye-local point -> world
    step('eye')

    # ================================================================= P06 LID + diffusers + rods
    lid = rbox(-W2, -W2, Z_UP, W2, W2, Z_LID, R)
    D(lid, rbox(-IN, -IN, Z_UP - 1, IN, IN, Z_LID - 2.4, R - WALL))
    for bx, by in BOSS: U(lid, zcyl(bx, by, Z_UP, Z_LID, COL_R))
    for bx, by in JB:                                   # v4: M3x10 (stocked length) down into P03 inserts, head in a 3 mm counterbore
        D(lid, zcyl(bx, by, Z_UP - 1, Z_LID + 1, CLR['M3'] / 2), zcyl(bx, by, Z_LID - 3.0, Z_LID + 1, HEAD_R))
    for nm, X0, chip in LIGHT:
        cx, cy = light_chip_world(X0, chip)
        D(lid, zcyl(cx, cy, Z_UP, Z_LID + 1, 3.5), zcyl(cx, cy, Z_LID - 0.6, Z_LID + 1, 5.1))
        for hx, hy in [(2.54, 2.54), (22.86, 15.24)]:
            wx, wy, _ = to_world((X0, LY0, LZ), EY, NX, (hx, hy, 0))
            U(lid, zcyl(wx, wy, LZ + 1.62, Z_LID - 2.0, 3.15))                 # v4: M2.5 insert from below (3.2 max: QT sockets)
            insert(lid, (wx, wy, LZ + 1.62), EZ, 'M2.5', extra=0.5, up=NZ)
    for k in range(-4, 5):
        D(lid, rbox(k * 4.8 - 1.2, 10.0, Z_UP - 1, k * 4.8 + 1.2, 30.0, Z_LID + 1, 1.2))
    comp('P06_Lid', [('Lid', lid, 'shell')], cube)
    dif = []
    for nm, X0, chip in LIGHT:
        cx, cy = light_chip_world(X0, chip)
        dif.append(('PTFE diffuser %s' % nm, zcyl(cx, cy, Z_LID - 0.55, Z_LID - 0.05, 5.0), 'ptfe'))
    comp('M_PTFE_diffuser_discs_0.5mm', dif, cube)
    scr = []                                            # v4: screws replace the tie rods
    def shcs(x, y, zh, L, nm):                          # head top at zh, pointing down
        return (nm, U(zcyl(x, y, zh - 3.0, zh, 2.75), zcyl(x, y, zh - 3.0 - L, zh - 3.0, 1.5)), 'metal')
    def shcs_up(x, y, zh, L, nm):                       # head bottom at zh, pointing up
        return (nm, U(zcyl(x, y, zh, zh + 3.0, 2.75), zcyl(x, y, zh + 3.0, zh + 3.0 + L, 1.5)), 'metal')
    for bx, by in BOSS: scr.append(shcs_up(bx, by, 0.2, 10.0, 'M3x10 foot -> P01'))
    for bx, by in JB: scr.append(shcs(bx, by, Z_LOW + FLANGE + 3.0, 10.0, 'M3x10 P02 -> P01'))
    for bx, by in JA: scr.append(shcs(bx, by, Z_TASTE + FLANGE + 3.0, 10.0, 'M3x10 P03 -> P02'))
    for bx, by in JB: scr.append(shcs(bx, by, Z_LID, 10.0, 'M3x10 lid -> P03'))
    comp('H_M3_SHCS_shell_screws_x10', scr, cube)
    step('lid')

    # ================================================================= SKIN POD (v2 + 3.3 -> 12 V boost)
    PX0, PY0 = 120.0, 55.0
    HX, HY, PH = 38.0, 24.0, 46.0
    Tpod = K.rot(180.0, (0, 0, 1), (PX0, PY0, 0))
    pod_g = group('Skin_pod_draft_and_evaporation', None, Tpod)
    pod = D(rbox(PX0 - HX, PY0 - HY, 0, PX0 + HX, PY0 + HY, PH, 6.0), rbox(PX0 - HX + 2, PY0 - HY + 2, 2.0, PX0 + HX - 2, PY0 + HY - 2, PH + 1, 4.0))
    # v6 (load-cell fix, 2026-12-03): TAL221 holes per the HT Sensor drawing. 47 x 12 x 6 bar, holes vertical.
    #   Wire (fixed) end: 2 x M3 THREADED; load end: 2 x dia 3.2 clearance. At each end the pair is 6 mm apart
    #   ACROSS the width, 3.5 mm from the end. The middle 33 mm flexes, so only the 7 mm end blocks may touch.
    #   (v3-v5 had 2 holes 8 mm apart along the length, and a pedestal reaching 16 mm under the beam.)
    LC_X0, LC_X1 = PX0 - 26.0, PX0 - 26.0 + LCELL['L']
    LC_DX, LC_DY, LC_BLOCK = 3.5, 3.0, 7.0
    U(pod, box(LC_X0 - 2.0, PY0 - 8.0, 1.0, LC_X0 + 16.0, PY0 + 8.0, 29.0))           # pedestal, 1 mm below the beam
    U(pod, box(LC_X0, PY0 - 6.0, 28.9, LC_X0 + LC_BLOCK, PY0 + 6.0, 30.0))            # contact pad: fixed end block only
    for sy in (-1, 1):
        xh, yh = LC_X0 + LC_DX, PY0 + sy * LC_DY
        # M3x15 pan head from under the pod: 9 mm of pedestal, then the cell's 6 mm thread
        D(pod, zcyl(xh, yh, -1, 31, CLR['M3'] / 2), zcyl(xh, yh, -1, 21.0, 3.1))
    RB0, RB1 = PX0 - 31.6, PX0 - 30.0
    for sy in (-1, 1):
        ye = PY0 + sy * REVP['W'] / 2
        post = box(RB0 - 2.4, ye - 3.0, 1.0, RB1 + 2.4, ye + 3.0, 16.0)
        D(post, box(RB0 - 0.15, ye - 3.1 if sy > 0 else ye - 1.0, 5.0, RB1 + 0.15, ye + 1.0 if sy > 0 else ye + 3.1, 16.1))
        U(pod, post)
    NAU_Z = 5.5
    for hx, hy in NAU['holes']:
        U(pod, zcyl(PX0 + 6.0 + hx, PY0 - 17.78 + hy, 1.0, NAU_Z, 3.4))       # v4: M2.5 inserts (fit the 3.3 mm holes), board raised to 5.5 mm
        insert(pod, (PX0 + 6.0 + hx, PY0 - 17.78 + hy, NAU_Z), NZ, 'M2.5', extra=0.5)
    D(pod, box(PX0 + HX - 3.0, PY0 - 4.0, 8.0, PX0 + HX + 1.0, PY0 + 4.0, 13.0))
    comp('P08_Skin_pod_housing', [('Housing', pod, 'shell')], pod_g)
    plid = rbox(PX0 - HX, PY0 - HY, PH, PX0 + HX, PY0 + HY, PH + 2.4, 6.0)
    U(plid, D(rbox(PX0 - HX + 2.2, PY0 - HY + 2.2, PH - 2.0, PX0 + HX - 2.2, PY0 + HY - 2.2, PH + 0.1, 3.8),
              rbox(PX0 - HX + 3.4, PY0 - HY + 3.4, PH - 3.0, PX0 + HX - 3.4, PY0 + HY - 3.4, PH + 0.2, 2.6)))
    D(plid, zcyl(PX0 + 16.0, PY0, PH - 3, PH + 3.4, 6.5))         # v6: dia 13 for the P15 pan's dia 10 socket stem (was dia 8)
    D(plid, box(RB0 - 0.6, PY0 - 5.6, PH - 3, RB1 + 0.6, PY0 + 5.6, PH + 3.4))
    comp('P09_Skin_pod_lid', [('Lid', plid, 'face')], pod_g)
    # v6: Rev P wind sensor, ADS1115 and 12 V boost never bought - models removed (P08/P09 keep their posts/slots as printed)
    lc = [('Load cell TAL221', box(PX0 - 26.0, PY0 - LCELL['W'] / 2, 30.0, PX0 - 26.0 + LCELL['L'], PY0 + LCELL['W'] / 2, 30.0 + LCELL['H']), 'metal'),
          ('Strain-gauge label', box(PX0 - 5.0, PY0 - LCELL['W'] / 2 + 1.0, 30.0 + LCELL['H'], PX0 + 5.0, PY0 + LCELL['W'] / 2 - 1.0, 30.0 + LCELL['H'] + 0.1), 'white')]
    comp('E_Load_cell_100g_TAL221 (SparkFun SEN-14727)', lc, pod_g)
    board('E_Qwiic_Scale_NAU7802 (SparkFun SEN-15242)', pod_g, M((PX0 + 6.0, PY0 - 17.78, NAU_Z), EX, EY), NAU['L'], NAU['W'], pcb='pcb_sfe',
          holes=NAU['holes'], hole_d=3.3, parts=[('NAU7802', 'box', 10.0, 12.0, 15.0, 17.0, 1.0, 'chip'),
                                                ('Load-cell terminal', 'box', 4.0, 28.0, 21.0, 34.0, 4.0, 'white'),
                                                ('Qwiic', 'box', 0.5, 15.0, 5.0, 21.0, 2.9, 'white'), ('Qwiic', 'box', 20.4, 15.0, 24.9, 21.0, 2.9, 'white')])
    # v6 (load-cell fix): the TAL221 has no centre hole, so the old single-stem C02 pan could not attach.
    # P14 adapter: ONE M3 heat-set insert pressed in from below, on one of the load end's dia 3.2 holes;
    # M3x10 pan head up through the cell (6 mm) gives 4 mm of insert engagement. Two M3 inserts 6 mm apart
    # would leave a 1.3 mm web, and M2.5x10 isn't in stock (only M2.5x6, too short). Two side lips hug the
    # end block so the adapter can't swing about the single screw. It bolts on at the bench, before the cell
    # goes onto the pedestal. Its post carries the pan, which lifts off for filling and cleaning.
    PCX = PX0 + 16.0
    LC_TOP = 30.0 + LCELL['H']
    ADP_TOP = 44.0                                       # 2 mm under the P09 lid plate (PH - 2.0)
    POST_R, CLEAR = 3.0, 0.15                            # pan socket = post + CLEAR per side
    LIP_GAP = 0.2                                        # lip-to-cell side clearance
    adp = box(LC_X1 - LC_BLOCK, PY0 - 8.0, LC_TOP, LC_X1, PY0 + 8.0, LC_TOP + 0.8)       # pad: load end block only
    U(adp, box(PCX - 5.0, PY0 - 8.0, LC_TOP + 0.8, LC_X1 + 1.0, PY0 + 8.0, ADP_TOP))     # 0.8 mm over the flexure
    for sy in (-1, 1):                                   # side lips, end block only, 3 mm down the cell's sides
        y0, y1 = sorted((PY0 + sy * (LCELL['W'] / 2 + LIP_GAP), PY0 + sy * 8.0))
        U(adp, box(LC_X1 - LC_BLOCK, y0, LC_TOP - 3.0, LC_X1, y1, LC_TOP + 0.1))
    U(adp, zcyl(PCX, PY0, ADP_TOP, PH + 3.8, POST_R))
    insert(adp, (LC_X1 - LC_DX, PY0 - LC_DY, LC_TOP), EZ, 'M3', extra=0.5)
    comp('P14_Pan_adapter_load_cell (PETG)', [('Adapter', adp, 'face')], pod_g)
    # P15 pan, PETG (replaces the machined C02): same dish, plus a dia 10 socket stem that sits on the adapter.
    # Print upright with supports under the dish; the underside finish does not matter.
    stem = D(zcyl(PCX, PY0, ADP_TOP, PH + 4.4, 5.0), zcyl(PCX, PY0, ADP_TOP - 1, PH + 4.0, POST_R + CLEAR))
    pan = D(zcyl(PCX, PY0, PH + 4.4, PH + 10.4, 22.0), zcyl(PCX, PY0, PH + 5.6, PH + 11.4, 20.8))
    comp('P15_Evaporation_pan_printed (PETG, replaces C02)', [('Socket stem', stem, 'face'), ('Pan', pan, 'face')], pod_g)
    comp('M_Water_reference_load', [('Water', zcyl(PCX, PY0, PH + 5.6, PH + 9.0, 20.8), 'liquid', 0.55)], pod_g)
    step('skin pod')

    # ================================================================= LIQUID PROBES + P10 rack (unchanged from v2)
    BX, BY = -110.0, 120.0
    Tbk = K.rot(90.0, (0, 0, 1), (BX, BY, 0))
    liq = group('Liquid_probes_and_rack', None, Tbk)
    RIM = 95.0
    # 2026-12-04: the lab's beakers are flanged (measured): flange OD 75.6, body OD 68.2, flare 7 mm deep.
    BK_R, FL_R, FL_H, BK_T = 68.2 / 2, 75.6 / 2, 7.0, 1.6
    beaker = U(zcyl(BX, BY, 0, RIM - FL_H, BK_R), zcyl(BX, BY, RIM - FL_H, RIM, BK_R, FL_R))
    D(beaker, zcyl(BX, BY, 2.0, RIM + 1, BK_R - BK_T))
    probes = [(-20.0, 0.0, 8.25, 'DO'), (-2.5, 0.0, 6.0, 'pH'), (12.5, 0.0, 6.0, 'EC'), (25.0, 0.0, 3.0, 'RTD')]
    liquid = zcyl(BX, BY, 2.2, 60.0, BK_R - BK_T - 0.2)
    for dx, dy, r, nm in probes: D(liquid, zcyl(BX + dx, BY + dy, 20.0, 70.0, r))
    comp('M_250mL_Griffin_beaker_reference_liquid (purchased)', [('Beaker', beaker, 'glass', 0.35), ('Reference liquid', liquid, 'liquid', 0.45)], liq)
    # Tabs locate on the outside of the flange lip (0.4 mm clearance), 5 mm deep so they stay on the 7 mm flare.
    TAB_IN, TAB_T = FL_R + 0.4, 2.4
    RACK_HX = TAB_IN + TAB_T + 2.0
    rack = rbox(BX - RACK_HX, BY - 11.0, RIM, BX + RACK_HX, BY + 11.0, RIM + 8.0, 4.0)
    for sx in (-1, 1):
        x0, x1 = sorted((BX + sx * TAB_IN, BX + sx * (TAB_IN + TAB_T)))
        U(rack, box(x0, BY - 8.0, RIM - 5.0, x1, BY + 8.0, RIM))
    for dx, dy, r, nm in probes:                        # v4: 5 mm pad on the front face, M3 insert for a probe set screw
        U(rack, rbox_y(BX + dx - 4.0, BY - 16.0, RIM, BX + dx + 4.0, BY - 10.0, RIM + 8.0, 1.5))
    for dx, dy, r, nm in probes:
        D(rack, zcyl(BX + dx, BY + dy, RIM - 1, RIM + 9, r + 0.3))
        insert(rack, (BX + dx, BY - 16.0, RIM + 4.0), EY, 'M3', extra=8.0)
    comp('P10_Probe_rack_250mL_beaker (accessory)', [('Rack', rack, 'face')], liq)
    pb = []; TOPS = {}
    for dx, dy, r, nm in probes:
        top = 175.0 if nm != 'DO' else 150.0
        TOPS[nm] = (BX - dy, BY + dx, top)
        pb.append((nm, zcyl(BX + dx, BY + dy, 28.0, top, r), 'probe'))
        pb.append((nm + ' tip', zcyl(BX + dx, BY + dy, 24.0, 28.0, r * 0.75), 'glass' if nm == 'pH' else 'metal'))
        pb.append((nm + ' strain relief', zcyl(BX + dx, BY + dy, top, top + 8.0, min(r * 0.7, 3.2), 2.2), 'black'))
    comp('E_Atlas_probes_pH_EC_DO_RTD (purchased)', pb, liq)
    step('probes')

    # ================================================================= HARNESS (every wire, routed through real gaps)
    # --- connector frames
    mux_fr = MUX_F
    def mux_port(ch):
        return plug(mux_fr, mux_conn(ch), '-y' if MUX_CH[ch][0] == 0 else '+y', h=2.95)
    def mux_main(which):
        return plug(mux_fr, MUX_IN, '-x', h=2.95)
    PL = []   # all mated plug bodies (one component)
    def P(pl):
        PL.append(('Plug', pl[0], 'plug')); return pl[1], pl[2]

    # --- power: USB-C VBUS/GND pads -> J1 screw terminal (22 AWG pair), inside the right standoffs
    # v6: no C01 - the Pi takes 5 V on its own micro-USB; U1 is fed from the 5 V header pins through the bonnet
    # --- v3.1 lanes. Left corridor along the wall at x -33: C17 z 130.3, C20 z 132.8, C18 z 135.5 (stacked, above J2 and C02).
    #     Riser lanes at y -26.5: C05b -26.5, C10 -21, C20 -16.5, C18 -12.5, C12 -8.
    # --- mux input: bonnet (3V3S, GND, SDA1, SCL1) -> over the bonnet's left edge between the standoffs -> up the wall -> J2
    e, d = P(mux_main('J2'))
    b0 = W(BON_W, (2.5, 12.0, 1.6 + 1.8))
    cable('C02', 'Bonnet I2C1 + 3V3S -> mux main J2', [b0, (-33.0, 6.5, 109.6), (-35.0, 7.5, 112.0), (-35.0, e[1], 124.5), (-33.5, e[1], e[2]), (-31.0, e[1], e[2]), e],
          part='Qwiic 200 mm, cut; bare end soldered to the bonnet', alloc=40)
    rst = W(mux_fr, MUX_JP1[4] + (0.0,))                # v5: header RST pin, wire pushed up from underneath, soldered on top
    b1 = W(BON_W, (2.5, 8.5, 1.6 + 1.2))
    zr = P11_Z + 3.5                                    # under the mux board (plate top +1.5, board bottom -1.5)
    cable('C02R', 'GPIO17 -> mux header RST pin (26 AWG, under the mux board)', [b1, (-33.2, 4.0, 109.3), (-33.6, 3.5, 118.0), (-33.6, 3.5, zr), (-24.0, 9.0, zr),
                                                      (12.0, 9.0, zr), (rst[0], rst[1], zr), (rst[0], rst[1], rst[2] - 0.1)], r=0.5, app='w_soft', part='26 AWG silicone', alloc=20)
    # --- soft I2C: bonnet rear edge (GPIO23 SDA, GPIO24 SCL, 3V3S, GND) -> MCP9601 right-hand port on the rear wall
    mt = P(plug(MCP_F, QT_L, '-x'))                     # local -x = world +x (right end)
    b2 = W(BON_W, (33.5, 29.0, 1.6 + 1.2))
    cable('C03', 'Bonnet soft-I2C (GPIO23, GPIO24) -> MCP9601', [b2, (1.0, 25.2, 109.6), (1.6, 27.5, 111.5), (2.6, mt[0][1], mt[0][2]), (mt[0][0] + 1.0, mt[0][1], mt[0][2]), mt[0]],
          app='w_soft', part='Qwiic 200 mm, cut; bare end soldered to the bonnet', alloc=30)
    # --- TC: panel jack rear terminals -> up past the jack body -> into the terminal block from below (8 mm)
    tb = W(MCP_F, (12.6, 17.57, 1.6 + 4.0))
    cable('C08', 'Mini TC jack -> MCP9601 (type-K wire, up into the block)', [(-22.0 + TCJ_DX, 25.2, 103.0), (-22.0 + TCJ_DX, 25.2, 105.35), (tb[0] + 0.6, 27.5, 105.35), (tb[0], tb[1], 105.4), (tb[0], tb[1], tb[2])],
          r=0.9, app='w_tc', part='Omega EXPP-K-24 (type-K, 24 AWG)', alloc=40)
    # --- SEN66: MCP9601 left-hand port -> rear-left drop through P03 and P02 -> across the top of the nose bay -> GH splice -> SEN66
    mb = P(plug(MCP_F, QT_R, '+x'))                     # local +x = world -x (left end)
    gh_body = box(SEN_GH['x0'], SEN_GH['y0'], SEN_GH['z0'], SEN_GH['x0'] + 4.6, SEN_GH['y1'], SEN_GH['z1'])
    PL.append(('GH 6-pin plug', gh_body, 'plug'))
    ghe = (SEN_GH['x0'] + 4.6, (SEN_GH['y0'] + SEN_GH['y1']) / 2, (SEN_GH['z0'] + SEN_GH['z1']) / 2)
    gsp = (34.8, 21.9, 35.5)                            # GH-lead splice (4 data/ground splices; VDD/GND joined to the C04P pair)
    PL.append(('SEN66 splice (heat-shrink over solder sleeves)', zcyl(gsp[0], gsp[1], gsp[2] - 2.5, gsp[2] + 2.5, 2.2), 'black'))
    cable('C04', 'MCP9601 -> SEN66 (Qwiic spliced to JST GH 6-pin; soft-I2C)',
          [mb[0], lead(mb[0], mb[1], 1.5), (-29.0, 29.0, 112.0), (-35.0, 27.0, 104.0), (-35.0, 26.3, 92.0), (-35.0, 26.3, 52.0), (-34.0, 25.8, 46.0),
           (-30.0, 25.3, 43.0), (30.0, 25.3, 43.0), (34.4, 23.0, 40.0), (34.8, 20.75, 31.0), (ghe[0] + 2.5, ghe[1], ghe[2]), ghe],
          app='w_soft', part='Qwiic 200 mm + SparkFun CAB-23353 GH 6-pin, cut, splices', alloc=40)
    b4p = W(BON_W, (12.5, 29.0, 1.6 + 1.6))             # U1 output / GND, over the bonnet's rear edge
    cable('C04P', 'SEN66 power pair: U1 3V3S and GND -> GH splice (24 AWG)',
          [b4p, (-20.0, 24.8, 109.0), (-29.5, 26.2, 106.6), (-31.8, 26.3, 100.0), (-31.8, 26.3, 52.0), (-30.5, 26.5, 46.5), (30.0, 26.5, 46.5), (34.0, 24.5, 43.0), gsp],
          r=1.3, app='w_pwr', part='24 AWG silicone, red + black (dedicated SEN66 supply)', alloc=40)
    # --- SPI (v3.1): two pluggable halves joined by a mated pair lying on the brain floor in front of the Pi.
    #     Every trunk that crosses a bay floor now has a free plug at its top end, so the bays can be stacked one at a time.
    hb = wbox(ADXL_F, (-14.5, 4.2, 1.6 + 0.5, -0.5, 20.8, 1.6 + 8.1))
    PL.append(('Dupont 2x6 housing (ADXL355 Pmod)', hb, 'black'))
    ahe = W(ADXL_F, (-14.5, 12.5, 1.6 + 4.3))
    JN = dict(x0=-29.0, xm=-15.0, x1=-1.0, y0=-18.0, y1=-18.0 + 10.16, z0=FLOOR, z1=FLOOR + 5.08)
    jy, jz = (JN['y0'] + JN['y1']) / 2, (JN['z0'] + JN['z1']) / 2
    PL.append(('C05 join: male ends (C05b)', box(JN['x0'], JN['y0'], JN['z0'], JN['xm'], JN['y1'], JN['z1']), 'black'))
    PL.append(('C05 join: female ends (C05a)', box(JN['xm'], JN['y0'], JN['z0'], JN['x1'], JN['y1'], JN['z1']), 'black'))
    info['placements']['C05_join'] = JN
    b5 = W(BON_W, (24.5, 1.5, 1.6 + 2.1))
    b5e = W(BON_W, (24.5, -3.0, 1.6 + 2.1))                  # over the bonnet's front edge, then down
    cable('C05a', 'SPI 7 wires: bonnet -> join (female ends)',
          [b5, b5e, (b5[0], -10.5, 103.0), (-4.0, jy, 98.0), (1.5, jy, jz + 1.0), (JN['x1'] + 1.0, jy, jz), (JN['x1'], jy, jz)],
          r=2.0, app='w_spi', part='7 x Pololu premium M-F jumper 150 mm, cut; female ends kept', alloc=20)
    cable('C05b', 'SPI 7 wires: join (male ends) -> ADXL355 (2x6 housing)',
          [(JN['x0'], jy, jz), (JN['x0'] - 1.0, jy, jz), (-32.0, jy - 0.5, jz + 0.5), (-31.5, -19.0, 94.5), (-28.0, -23.0, 94.0), (-26.5, -26.5, 89.0),
           (-26.0, -29.5, 80.0), (-26.0, -30.5, 54.0), (-26.5, -28.0, 40.0), (-29.5, -25.0, 25.0), (-29.5, -24.0, 17.0), (-29.0, -24.0, ahe[2]), ahe],
          r=2.0, app='w_spi', part='7 x Pololu premium M-F jumper 150 mm; female ends re-housed in a 2x6 housing (ADXL)', alloc=30)
    # --- I2S: J5 (front, opens forward) -> Y split -> both mics (5 wires each, soldered to the mic pads)
    j5 = W(BON_W, (48.45, -6.0, 1.6 + 3.0))          # v6: no J5 - the 5 I2S wires are soldered to the bonnet's front (header) edge
    j5s = W(BON_W, (48.45, 1.0, 1.6 + 0.8))
    mic_pad = {sx: W(MICS[sx], (8.26, 2.54, 1.6 + 1.5)) for sx in (-1, 1)}
    split = (j5[0], -14.0, j5[2])
    cable('C06', 'Bonnet I2S (soldered) -> trunk to the split (5 wires)', [j5s, (j5[0], -3.0, j5[2]), j5, split], r=1.5, app='w_i2s', part='26 AWG silicone x5', alloc=10)
    cable('C06L', 'I2S branch -> left mic (5 wires)', [split, (12.0, -14.0, 116.0), (5.0, -10.0, 117.0), (-25.0, -10.0, 116.5), (-31.5, -10.0, 117.5), (-34.0, -10.0, 121.0), mic_pad[-1]],
          r=1.3, app='w_i2s', part='26 AWG silicone x5', alloc=25)
    cable('C06R', 'I2S branch -> right mic (5 wires)', [split, (27.0, -15.0, 113.5), (33.4, -11.0, 119.5), mic_pad[1]],
          r=1.3, app='w_i2s', part='26 AWG silicone x5', alloc=25)
    # --- FFC: Pi CSI (right end) -> right wall -> behind the radar -> camera (camera on the right of the cradle)
    csi = W(PI_F, (65.0, 15.0, 1.0 + 0.6))           # v6: CSI now at the left end, opening -x
    cam_c = eyew((15.5, YF + 2.6 + 0.3, ZE - 11.93))
    cam_c2 = eyew((15.5, YF + 2.6 + 0.3, ZE - 14.0))
    ffc_pts = [csi, (-34.8, csi[1], csi[2]), (-34.8, csi[1], FLOOR + 1.0), (34.8, csi[1], FLOOR + 1.0), (34.8, csi[1], 103.0),   # v6: folded under the Pi, flat on the floor
                (34.8, 4.0, 110.0), (34.8, -14.0, 110.0), (30.0, -21.0, 110.0), (17.0, -21.5, 110.0),
               (15.5, cam_c2[1], cam_c2[2] - 3.0), cam_c2, cam_c]
    fp = fillet(ffc_pts, 2.5)
    fups = []
    for i in range(len(fp) - 1):
        q = mul(add(fp[i], fp[i + 1]), 0.5)
        tz = abs(fp[i + 1][2] - fp[i][2]) / max(1e-6, nrm(sub(fp[i + 1], fp[i])))
        if q[2] < 105.0: fups.append(EY)                          # v6: CSI exit, under the Pi, rise beside the Pi: width along y
        elif q[0] > 16.5 or tz < 0.5: fups.append(EZ)            # run along the right wall and behind the radar: width along z
        else: fups.append(EX)                                  # last rise into the camera connector: width along x
    ffc = K.ribbon(fp, 12.0, 0.4, fups)
    comp('W_C07 Camera FFC 22-15 pin (Pi CSI -> Camera Module 3 Wide)', [('FFC', ffc, 'w_ffc')], cab)
    CAB.append(dict(id='C07', name='Camera FFC 22-15 pin', routed_mm=round(plen(fp)), part='Pi Zero camera cable 150 mm (PiShop 407)', note='fold the excess as one S-fold on the right wall', alloc=10,
                    p0=[round(v, 2) for v in fp[0]], p1=[round(v, 2) for v in fp[-1]], r=0.2, pts=[[round(v, 2) for v in q] for q in ffc_pts]))
    # --- mux ch0: BMP580 + MLX90393 in the taste-bay side slots (riser lane -21 -> chamber -> left slot; over the cards to the right slot)
    e0, d0 = P(mux_port(0))
    bf = P(plug(BMP_F, (0.7, 5.89, 5.65, 11.89), '-x'))       # BMP580 lower port (v6: board upright, local -x = world -z)
    cable('C10', 'mux ch0 -> BMP580 (taste-bay left slot)', [e0, lead(e0, d0, 3.0), (e0[0], -15.5, 123.0), (-17.5, -19.0, 114.0), (-21.0, -24.0, 98.0), (-21.0, -26.5, 89.0),
                                                              (-21.5, -25.8, 84.0), (-27.0, -27.0, 72.0), (-32.0, -16.0, bf[0][2] - 1.5), lead(bf[0], bf[1], 1.5), bf[0]],
          part='Qwiic 200 mm', alloc=30)
    br_ = P(plug(BMP_F, (19.75, 5.89, 24.7, 11.89), '+x'))     # BMP580 upper port (v6: local +x = world +z)
    mlr = P(plug(MLX3_F, QT_L, '-x'))                           # MLX90393 rear port (local -x = world +y)
    cable('C11', 'BMP580 -> MLX90393 (over the cards)', [br_[0], lead(br_[0], br_[1], 1.0), (-28.0, br_[0][1], 85.5), (31.0, 14.0, 85.5), (mlr[0][0], mlr[0][1] + 3.0, mlr[0][2]), mlr[0]],
          part='Qwiic 200 mm', alloc=20)
    # --- mux ch1: nose trunk (riser lane -8 -> chamber -> PASS_R) -> BME688 front port; SHT45 pigtail -> BME688 rear port
    e1, d1 = P(mux_port(1))
    mf = P(plug(BME_F, (20.38, 5.89, 25.34, 11.89), '+x'))      # local +x = world -y (front end)
    cable('C12', 'mux ch1 -> BME688 (nose trunk)', [e1, lead(e1, d1, 3.0), (e1[0] - 0.3, -15.5, 123.0), (-6.5, -19.5, 113.0), (-8.0, -24.0, 98.0), (-8.0, -26.5, 89.0),
                                                    (-6.0, -33.6, 86.5), (12.0, -33.6, 86.0), (15.5, -33.6, 80.0), (15.5, -33.6, 52.0), (24.0, -33.0, 40.0), (29.5, -28.5, 31.0),
                                                    (mf[0][0], mf[0][1] - 3.5, mf[0][2]), mf[0]], part='Qwiic 200 mm', alloc=30)
    mr = P(plug(BME_F, (0.06, 5.89, 5.02, 11.89), '-x'))       # local -x = world +y (rear end)
    shp = W(SHT_F, (12.7, 2.54, -0.6))
    cable('C13', 'SHT45 pigtail (soldered: VIN GND SCL SDA) -> BME688', [shp, add(shp, (2.0, 0, 0)), (-29.5, 10.0, 18.5), (-24.0, 1.5, 20.0), (24.0, 1.5, 20.0),
                                                                            (29.0, 6.0, 24.0), (mr[0][0], mr[0][1] + 3.0, mr[0][2]), mr[0]],
          part='Qwiic 200 mm, cut (plug end used)', alloc=20)
    # --- mux ch2: MLX90640 pigtail from its 0.1 in pads: right in front of the trunk descents, under the camera connector, up to ch2
    e2, d2 = P(mux_port(2))
    tp = eyew((THM_O[0] + 12.7, YF + 0.6, ZE - 12.7 + 1.0))
    tp2 = eyew((THM_O[0] + 12.7, YF + 1.8, ZE - 12.7 - 0.6))
    cable('C14', 'MLX90640 pigtail (soldered) -> mux ch2', [tp, tp2, (-3.0, -23.5, 111.5), (0.5, -21.5, 116.0), (4.5, -16.5, 122.0), (e2[0], e2[1] - 6.0, e2[2] - 1.2), lead(e2, d2, 3.0), e2],
          part='Qwiic 200 mm, cut (plug end used)', alloc=30)
    # --- mux ch3: radar (Qwiic-Gravity) to the Gravity socket on the radar's back
    e3, d3 = P(mux_port(3))
    rpl = wbox(RAD_F, (2.0, 5.0, -12.0, 6.0, 15.0, -6.0))
    PL.append(('Gravity PH2.0 plug', rpl, 'plug'))
    rpe = W(RAD_F, (4.0, 10.0, -12.0))
    cable('C15', 'mux ch3 -> C4001 radar (Qwiic to Gravity)', [e3, lead(e3, d3, 3.0), (e3[0], -15.5, 122.0), (19.0, -17.6, 114.0), (11.0, -16.6, 106.0), (4.5, -14.5, 101.5), (rpe[0], rpe[1] + 4.0, rpe[2]), rpe],
          part='SparkFun CAB-28768 Qwiic-Gravity 200 mm', alloc=30)
    # --- mux ch4: pod through the P12 clamp (stays behind P11's rear edge)
    e4, d4 = P(mux_port(4))
    pod_gl = K.apply(Tpod, (PX0 + HX - 1.0, PY0, 10.5))
    cable('C16', 'mux ch4 -> skin pod NAU7802 (through P12)', [e4, lead(e4, d4, 3.0), (e4[0] + 0.2, 32.4, 122.0), (17.5, 33.0, 108.0), (17.5, IN - 5.0, 102.0), (17.5, W2 + 6.0, 102.0),
                                                               (17.5, W2 + 40.0, 60.0), (pod_gl[0] - 40.0, pod_gl[1], 12.0), (pod_gl[0] - 6.0, pod_gl[1], pod_gl[2]), pod_gl],
          part='SparkFun PRT-17257 flexible Qwiic 500 mm', alloc=0)
    # --- mux ch5: STHS34PF80 pigtail: left along the front, up the front-left corner beside the cradle pin, back along the wall (lane z 130.3)
    e5, d5 = P(mux_port(5))
    sp = W(STHS_F, (12.7, 2.54, -0.6))
    cable('C17', 'STHS34PF80 pigtail (soldered) -> mux ch5', [sp, add(sp, (0, 2.8, 0.2)), (-30.5, -29.0, 110.0), (-34.6, -23.6, 113.0), (-34.6, -21.4, 121.5), (-33.5, -20.5, 125.0),   # v4: 1 mm further back, clear of the cradle ear
                                                              (-31.0, -17.0, 130.3), (-31.0, 1.5, 130.3), (-33.0, 6.0, 130.3), (-33.0, 24.0, 130.3), (-27.0, 31.0, 130.0), (-25.0, 35.0, 129.0), (4.0, 35.0, 128.5),
                                                              (e5[0], e5[1] + 4.5, e5[2]), lead(e5, d5, 3.0), e5],
          part='Qwiic 200 mm, cut (plug end used)', alloc=30)
    # --- mux ch6: foot trunk (top lane z 135.5, over ch0 at z 134) -> riser lane -12.5 -> PASS_R -> TMP117 right port; TMP117 left port -> gas
    e6, d6 = P(mux_port(6))
    tf = P(plug(TMP_F, QT_R, '+x'))          # TMP117 right port
    cable('C18', 'mux ch6 -> TMP117 (foot trunk)', [e6, lead(e6, d6, 3.0), (e6[0], 32.0, 131.0), (e6[0] - 2.0, 32.0, 135.5), (-27.0, 31.0, 135.5), (-33.0, 24.0, 135.5),
                                                    (-33.0, -2.0, 135.5), (-28.0, -13.5, 134.0), (-10.0, -16.5, 134.0), (-9.0, -19.5, 124.0), (-11.5, -21.0, 111.0),
                                                    (-12.5, -24.0, 98.0), (-12.5, -26.5, 89.0), (-11.0, -31.0, 83.0), (15.0, -31.0, 83.0), (17.0, -33.5, 78.0), (17.0, -33.5, 52.0),   # v6 (P02 fix): down beside the hub
                                                    (16.5, -28.0, 44.0), (21.0, -20.0, 30.0), (21.0, -4.0, 17.0), (tf[0][0] + 3.0, tf[0][1], tf[0][2] + 0.5), tf[0]],
          part='NEEDS >= 300 mm Qwiic (263 mm routed; 200 mm too short)', alloc=30)
    tl = P(plug(TMP_F, QT_L, '-x'))          # TMP117 left port
    PL.append(('Gravity PH2.0 plug (side entry)', wbox(GAS_F, (-10.5, 18.0, 0.3, -3.56, 7.0, 5.2)), 'plug'))
    gpe = W(GAS_F, (-10.5, 12.5, 2.75))
    cable('C19', 'TMP117 -> gas sensor (Qwiic to Gravity)', [tl[0], lead(tl[0], tl[1], 2.5), (-22.5, -2.5, 13.5), (-29.0, -5.0, 21.0), (-30.0, gpe[1], 30.0),
                                                              (gpe[0] - 4.0, gpe[1], gpe[2]), gpe], part='SparkFun CAB-28768 Qwiic-Gravity 200 mm', alloc=30)
    # --- mux ch7: taste trunk (middle lane z 132.8, over ch0 at z 131) -> riser lane -16.5 -> 5-port hub on the front wall -> 4 carrier leads
    e7, d7 = P(mux_port(7))
    hp = {nm: P(plug(HUB_F, hub_conn(cx), '-x')) for nm, cx in HUB_CONN.items()}   # v6 (P02 fix): hub ports (plug exits, world +x)
    ein = hp['in'][0]
    cable('C20', 'mux ch7 -> taste splice (trunk)', [e7, lead(e7, d7, 3.0), (e7[0], 32.0, 129.5), (e7[0] - 2.0, 32.0, 132.8), (-27.0, 30.0, 132.8), (-33.0, 23.0, 132.8),
                                                     (-33.0, -2.0, 132.8), (-26.0, -12.0, 131.0), (-13.0, -14.5, 131.0), (-12.0, -18.5, 122.0), (-15.0, -20.5, 111.0),
                                                     (-16.5, -24.0, 98.0), (-16.5, -26.5, 89.0), (-14.5, -28.5, 82.0),
                                                     (ein[0] + 0.6, ein[1] + 4.5, ein[2] + 1.5), lead(ein, hp['in'][1], 0.4), ein], part='Qwiic 200 mm', alloc=30)
    for k, (nm, xk) in enumerate(CARDS):
        pz = CARD_ZB + EZO_PAD['y0'] + 5.0
        pdw = (xk - 1.6 - 0.8, CARD_REAR - EZO_PAD['x'], pz)
        zl = (73.5, 67.5, 67.5, 73.5)[k]                      # DO and RTD arrive high, pH and EC low
        he, hd = hp[nm]
        cable('C21-%s' % nm, 'hub -> EZO-%s carrier (VCC GND TX RX)' % nm,
              [pdw, (pdw[0] - 2.5, pdw[1] - 1.0, pz), (xk - 4.0, COMB_Y0 - 2.0, pz), (xk - 4.0, -26.6, zl), (he[0] + 0.6, he[1] + 4.5, he[2]), lead(he, hd, 0.4), he],
              r=1.0, part='Adafruit 4397 JST-SH to socket 150 mm', alloc=50)
    # --- lid chain on the mux main bus J3 (unique addresses), with a service loop
    jp = W(mux_fr, (38.1, 8.89, 1.6 + 0.6))             # v5: cut Qwiic soldered into header V+ GND SCL SDA (main bus, upstream of the switches)
    e8, d8 = jp, (0.0, 0.0, 1.0)
    ltr = [L for L in LIGHT if L[0] == 'LTR390'][0]; vml = [L for L in LIGHT if L[0] == 'VEML7700'][0]; asl = [L for L in LIGHT if L[0] == 'AS7341'][0]
    def lfr(Lx): return ((Lx[1], LY0, LZ), EY, NX)
    lr = P(plug(lfr(ltr), QT_R, '+x')); lf = P(plug(lfr(ltr), QT_L, '-x'))
    vf = P(plug(lfr(vml), (0.19, 5.89, 5.14, 11.89), '-x')); vr = P(plug(lfr(vml), (20.26, 5.89, 25.21, 11.89), '+x'))
    ar = P(plug(lfr(asl), (20.38, 5.89, 25.34, 11.89), '+x'))
    cable('C22', 'mux header (main bus) -> LTR390 (lid chain, service loop)', [e8, lead(e8, d8, 3.5), (24.0, 9.0, 131.0), (33.0, 14.0, 134.0), (26.0, 15.0, 137.5),
                                                                     (lr[0][0], lr[0][1] + 4.0, lr[0][2] - 0.6), lead(lr[0], lr[1], 1.5), lr[0]], part='Qwiic 200 mm (coil the spare as a loop)', alloc=150)
    cable('C23', 'LTR390 -> VEML7700 (front loop)', [lf[0], lead(lf[0], lf[1], 1.5), (lf[0][0], -24.5, 137.6), (vf[0][0], -24.5, 137.6), lead(vf[0], vf[1], 1.5), vf[0]],
          part='Qwiic 200 mm (coil the spare)', alloc=5)
    cable('C24', 'VEML7700 -> AS7341 (rear loop)', [vr[0], lead(vr[0], vr[1], 1.5), (vr[0][0], 9.5, 137.6), (ar[0][0], 9.5, 137.6), lead(ar[0], ar[1], 1.5), ar[0]],
          part='Qwiic 200 mm (coil the spare)', alloc=5)
    # --- probe leads (v2) and pod internals
    sma = {nm: (xk - 4.8, SMA_Z) for nm, xk in CARDS}
    plugs = []; leads = []
    lane = {'DO': 18.0, 'pH': 34.0, 'EC': 50.0, 'RTD': 66.0}
    for nm in ('DO', 'pH', 'EC', 'RTD'):
        xs, zs = sma[nm]
        plugs.append((nm + ' SMA coupling nut', ycyl(xs, zs, W2 + 2.1, W2 + 6.0, 4.2), 'brass'))
        plugs.append((nm + ' SMA plug body', ycyl(xs, zs, W2 + 6.0, W2 + 9.0, 3.4), 'brass'))
        plugs.append((nm + ' SMA boot', ycyl(xs, zs, W2 + 9.0, W2 + 17.0, 2.6, 2.2), 'black'))
        tx, ty, tz = TOPS[nm]
        c0 = (xs, W2 + 17.2, zs); c3 = (tx, ty, tz + 8.2)
        leads.append((nm + ' lead', K.tube(K.bez(c0, (xs, c0[1] + lane[nm], zs), (tx, ty, tz + 28.0 + 0.5 * lane[nm]), c3, 30), 2.0), 'cable'))
    comp('E_SMA_plugs_on_probe_leads', plugs, cab)
    comp('M_Probe_leads_1m', leads, cab)
    comp('M_Mated_plugs_and_sockets', PL, cab)
    step('harness')
    info['placements'].update({'SEN_T': SEN_T, 'GAS': GAS, 'RAD': RAD, 'PIV': PIV, 'LIGHT': LIGHT, 'pod': (PX0, PY0), 'beaker': (BX, BY),
                               'probe_tops': TOPS, 'P11_Z': P11_Z, 'BON_Z': BON_Z})
    return info
