"""Patch a copy of design_v3.py into design_v4.py (v3 is left untouched)."""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:90])
    s = s.replace(old, new)


rep("V3_NOTE = 'v3 r1'", "V3_NOTE = 'v4'")
rep('"""SenseCube v3 - five-sense', '"""SenseCube v4 - heat-set inserts everywhere, screwed shell joints (no tie rods), bezel printed into P03,\n'
    'screw-pivot eye cradle.  Derived from v3:\nSenseCube v3 - five-sense')

# ---------- helpers after the constants
rep("    EX, EY, EZ, NX, NY, NZ = (1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)\n",
'''    EX, EY, EZ, NX, NY, NZ = (1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)

    # ================================================================= v4: heat-set inserts + screw joints
    # Insert table: size -> (hole diameter, insert length).  CNC Kitchen / ruthex-style brass inserts; change here if yours differ.
    INS = {'M2': (3.2, 4.0), 'M2.5': (3.6, 4.0), 'M3': (4.0, 4.0), 'M3L': (4.0, 5.7), 'M4': (5.6, 8.1), 'M5': (6.4, 9.5)}
    CLR = {'M2': 2.4, 'M2.5': 2.9, 'M3': 3.4, 'M3L': 3.4, 'M4': 4.5, 'M5': 5.5}      # screw clearance diameters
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
        d, L = INS[size]
        D(body, hole(add(p, mul(a, -0.5)), a, L + SEAT + 0.5, d / 2, up))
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
        for x, y in pts: insert(body, (x, y, z), a, 'M3L', extra=1.0)
''')

# ---------- foot: rod threads -> clearance + counterbore from below (4 screws up into P01)
rep("    for bx, by in BOSS: D(foot, zcyl(bx, by, -1, 9, 1.25))\n",
    "    for bx, by in BOSS: D(foot, zcyl(bx, by, -1, 9, CLR['M3'] / 2), zcyl(bx, by, -1, 3.2, 3.25))   # v4: M3x10 up into P01 inserts\n")

# ---------- P01
rep("""    for bx, by in BOSS: U(low, zcyl(bx, by, Z_FOOT, Z_LOW, BOSS_R))
    for bx, by in BOSS: D(low, zcyl(bx, by, Z_FOOT - 1, Z_LOW + 1, 1.7))
""", "    for bx, by in BOSS: U(low, zcyl(bx, by, Z_FOOT, Z_LOW, COL_R))\n")
rep("""    for fr in (BME_F,):
        for hx, hy in H4:
            p = W(fr, (hx, hy, 0))
            sx = 1 if p[0] > 0 else -1
            U(low, D(xcyl(p[1], p[2], sx * (IN + 0.2), fr[0][0], 2.2), xcyl(p[1], p[2], sx * (IN + 1.5), fr[0][0] - sx * 0.1, 1.05)))
    for hx, hy in H4:
        p = W(SHT_F, (hx, hy, 0))
        U(low, D(xcyl(p[1], p[2], -IN - 0.2, SHT_F[0][0] - 1.57, 2.2), xcyl(p[1], p[2], -IN + 1.0, SHT_F[0][0], 1.05)))
""", """    for hx, hy in H4:                                   # v4: M2.5 inserts pressed in from outside the wall
        p = W(BME_F, (hx, hy, 0))
        wall_boss(low, p, EX)
    for hx, hy in H4:
        p = W(SHT_F, (hx, hy, 0))
        wall_boss(low, (SHT_F[0][0] - 1.57, p[1], p[2]), NX)
""")
rep("    comp('P01_Lower_shell_nose_bay',", """    joint_inserts(low, BOSS, Z_FOOT, EZ)              # v4: foot screws come up into all four corners
    joint_inserts(low, JB, Z_LOW, NZ)                 # P02 screws down into these
    comp('P01_Lower_shell_nose_bay',""")

# ---------- P07
rep("""        U(br, box(x0b, yb, Z_FOOT, x1b, yb + 2.0, gz0 - 0.5))
        D(br, zcyl(sx * 15.75, -7.9, Z_FOOT - 1, Z_FOOT + 7.0, 1.05))      # M2.5 pilot from below
    for hx, hz in ((gx0 + 3.0, gz0 + 3.0), (gx0 + gL - 3.0, gz0 + 3.0), (gx0 + 3.0, gz0 + gW - 3.0), (gx0 + gL - 3.0, gz0 + gW - 3.0)):
        D(br, ycyl(hx, hz, yb - 1, yb + 3, 1.25))
""", """        U(br, box(x0b, yb, Z_FOOT, x1b, yb + 2.0, gz0 - 0.5))
        U(br, box(x0b, -10.9, Z_FOOT, x1b, -4.9, Z_FOOT + 7.0))           # v4: 6 mm foot pad for the insert
        insert(br, (sx * 15.75, -7.9, Z_FOOT), EZ, 'M2.5', extra=1.5)      # M2.5 x 10 up through the foot
    for hx, hz in ((gx0 + 3.0, gz0 + 3.0), (gx0 + gL - 3.0, gz0 + 3.0), (gx0 + 3.0, gz0 + gW - 3.0), (gx0 + gL - 3.0, gz0 + gW - 3.0)):
        U(br, ycyl(hx, hz, yb, yb + 5.0, 2.95))                             # v4: boss behind the plate
        insert(br, (hx, yb, hz), EY, 'M2.5', extra=1.2)                     # pressed in from the front, board screws from the front
""")

# ---------- P02
rep("""    for bx, by in BOSS: U(tst, zcyl(bx, by, Z_LOW, Z_TASTE, BOSS_R))
    for bx, by in BOSS: D(tst, zcyl(bx, by, Z_LOW - 1, Z_TASTE + 1, 1.7))
""", "    for bx, by in BOSS: U(tst, zcyl(bx, by, Z_LOW, Z_TASTE, COL_R))\n")
rep("""    for fr in (BMP_F, MLX3_F):                                                # bosses for the two side-slot boards
        for hx, hy in H4:
            p = W(fr, (hx, hy, 0))
            sx = 1 if p[0] > 0 else -1
            U(tst, D(xcyl(p[1], p[2], sx * (IN + 0.2), fr[0][0], 2.2), xcyl(p[1], p[2], sx * (IN + 1.5), fr[0][0] - sx * 0.1, 1.05)))
""", """    for fr in (BMP_F, MLX3_F):                                                # v4: M2.5 inserts from outside
        for hx, hy in H4:
            p = W(fr, (hx, hy, 0))
            wall_boss(tst, p, EX if p[0] > 0 else NX)
""")
rep("        D(tst, ycyl(xk - 4.8, SMA_Z, IN - 1, W2 + 1, 5.0))\n",
    "        D(tst, hole((xk - 4.8, IN - 1, SMA_Z), EY, W2 - IN + 2, 5.0))       # v4: teardrop\n")
rep("    comp('P02_Taste_bay_Atlas_cards',", """    screw_down(tst, JB, Z_LOW, Z_TASTE)               # v4: M3x10 down into P01
    joint_inserts(tst, JA, Z_TASTE, NZ)               # P03 screws down into these
    comp('P02_Taste_bay_Atlas_cards',""")

# ---------- P03
rep("""    for bx, by in BOSS: U(up, zcyl(bx, by, Z_TASTE, Z_UP, BOSS_R))
    for bx, by in BOSS: D(up, zcyl(bx, by, Z_TASTE - 3, Z_UP + 1, 1.7))
""", "    for bx, by in BOSS: U(up, zcyl(bx, by, Z_TASTE, Z_UP, COL_R))\n")
rep("""    for hx, hy in H4:
        p = W(STHS_F, (hx, hy, 0))
        U(up, D(ycyl(p[0], p[2], -IN - 0.2, STHS_F[0][1] - 1.57, 2.2), ycyl(p[0], p[2], -IN + 1.0, STHS_F[0][1], 1.05)))
""", """    for hx, hy in H4:                                   # v4: inserts from outside the front face
        p = W(STHS_F, (hx, hy, 0))
        wall_boss(up, (p[0], STHS_F[0][1] - 1.57, p[2]), NY)
""")
rep("""        D(up, xcyl(PIV[1], PIV[2], sx * (W2 + 1), sx * (IN - 1), 1.3))
""", """        D(up, hole((sx * (W2 + 1), PIV[1], PIV[2]), (-sx, 0, 0), W2 - IN + 2, CLR['M2'] / 2))   # v4: M2 pivot screw clearance
""")
rep("""    for hx, hy in PI_H:
        U(up, D(zcyl(PI_O[0] + hx, PI_O[1] + hy, FLOOR - 0.5, PI_O[2], 2.6), zcyl(PI_O[0] + hx, PI_O[1] + hy, FLOOR - 1, PI_O[2] + 1, 1.05)))
    for hx in (2.54, 17.78):
        U(up, D(zcyl(USB_O[0] + hx, USB_O[1] + 11.43, FLOOR - 0.5, USB_O[2], 2.4), zcyl(USB_O[0] + hx, USB_O[1] + 11.43, FLOOR - 1, USB_O[2] + 1, 1.05)))
    for hx, hy in ((2.54, 15.24), (22.86, 15.24)):                    # MCP9601 bosses on the rear wall (M2.5 self-tapping)
        p = W(MCP_F, (hx, hy, 0))
        U(up, D(ycyl(p[0], p[2], MCP_F[0][1], IN + 0.2, 2.4), ycyl(p[0], p[2], MCP_F[0][1] - 0.5, IN + 1.2, 1.05)))
""", """    for hx, hy in PI_H:                                 # v4: M2.5 inserts from above; standoff threads pass on through the floor
        x, y = PI_O[0] + hx, PI_O[1] + hy
        U(up, zcyl(x, y, FLOOR - 0.5, PI_O[2], 3.3))
        insert(up, (x, y, PI_O[2]), NZ, 'M2.5', extra=8.0)
    for hx in (2.54, 17.78):                            # USB-C breakout: insert through the 4 mm boss + floor (press on a flat table)
        x, y = USB_O[0] + hx, USB_O[1] + 11.43
        U(up, zcyl(x, y, FLOOR - 0.5, USB_O[2], 3.2))
        insert(up, (x, y, USB_O[2]), NZ, 'M2.5', extra=0.0)
    for hx, hy in ((2.54, 15.24), (22.86, 15.24)):    # MCP9601 on the rear wall: inserts from outside
        p = W(MCP_F, (hx, hy, 0))
        wall_boss(up, (p[0], MCP_F[0][1], p[2]), EY)
""")
rep("""    comp('P03_Upper_shell_brain_bay', [('Upper shell', up, 'shell')], cube)
    band = D(rbox_y(-34.0, -W2 - 0.8, 73.0 + DZ, 34.0, -W2 + 0.0, 99.6 + DZ, 7.0), rbox_y(-30.0, -W2 - 1, 76.5 + DZ, 30.0, -W2 + 1, 98.5 + DZ, 5.0))
    comp('P04_Face_bezel', [('Bezel', band, 'face')], cube)
""", """    # v4: P04 bezel printed as part of P03 - a 0.8 mm raised frame that follows the rounded corners and is rooted in the wall
    band = rbox_y(-34.0, -W2 - 0.8, 73.0 + DZ, 34.0, -IN, 99.6 + DZ, 7.0)
    skin = rbox(-W2 - 0.8, -W2 - 0.8, 60.0 + DZ, W2 + 0.8, W2 + 0.8, 110.0 + DZ, R + 0.8)
    D(band, D(box(-60, -60, 55.0 + DZ, 60, 60, 115.0 + DZ), skin))
    D(band, rbox_y(-30.0, -W2 - 2, 76.5 + DZ, 30.0, -IN + 1, 98.5 + DZ, 5.0))
    U(up, band)
    screw_down(up, JA, Z_TASTE, Z_UP)                 # v4: M3x10 down into P02
    joint_inserts(up, JB, Z_UP, NZ)                   # lid screws down into these
    comp('P03_Upper_shell_brain_bay (bezel included)', [('Upper shell', up, 'shell')], cube)
""")

# ---------- P11
rep("""    for p in mux_holes_w:
        U(p11, D(zcyl(p[0], p[1], P11_Z + 2.0, P11_Z + 5.0, 2.7), zcyl(p[0], p[1], P11_Z, P11_Z + 6, 1.25)))
""", """    for p in mux_holes_w:                               # v4: M3 inserts from above
        U(p11, zcyl(p[0], p[1], P11_Z, P11_Z + 5.0, 3.4))
        insert(p11, (p[0], p[1], P11_Z + 5.0), NZ, 'M3', extra=1.0)
""")

# ---------- P05
rep("""    for sx in (-1, 1):
        U(cr, box(sx * 30.0, YF, ZE - 4.0, sx * 31.6, YF + 6.0, ZE + 4.0))
        U(cr, xcyl(PIV[1], ZE, sx * 31.6, sx * (IN + 1.8), 1.2))
        U(cr, xcyl(PIV[1], ZE, sx * 30.0, sx * 31.6, 2.4))
    CAM_O = (28.0, YF, ZE + 11.93)
    D(cr, rbox_y(3.5, YF - 1, ZE - 12.0, 27.5, YF + 3.5, ZE - 4.5, 1.0))
    for sx_, sz_ in ((2.0, 2.0), (2.0, 23.0), (14.5, 2.0), (14.5, 23.0)):
        D(cr, ycyl(CAM_O[0] - sz_, CAM_O[2] - sx_, YF - 1, YF + 3.5, 0.85))
    THM_O = (-27.4, YF, ZE - 12.7)
    D(cr, rbox_y(THM_O[0] + 9.0, YF - 1, ZE - 4.0, THM_O[0] + 16.4, YF + 3.5, ZE + 4.0, 1.5))
    for hx in (2.54, 22.86):
        for hy in (2.54, 22.86):
            D(cr, ycyl(THM_O[0] + hx, THM_O[2] + hy, YF - 1, YF + 3.5, 1.25))
""", """    UPC = EY                                            # v4: P05 prints front face down, so 'up' in the print is +y
    for sx in (-1, 1):                                  # v4: solid ears, M2 insert from the outer face; M2x8 screw through the wall = pivot
        U(cr, box(sx * 30.0, YF, ZE - 4.0, sx * (IN - 0.3), YF + 7.0, ZE + 4.0))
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
""")

# ---------- P06 lid
rep("""    for bx, by in BOSS:
        U(lid, zcyl(bx, by, Z_UP, Z_LID, BOSS_R))
        D(lid, zcyl(bx, by, Z_UP - 1, Z_LID + 1, 1.7), zcyl(bx, by, Z_LID - 3.0, Z_LID + 1, 3.3))
""", """    for bx, by in BOSS: U(lid, zcyl(bx, by, Z_UP, Z_LID, COL_R))
    for bx, by in JB:                                   # v4: M3x8 down into P03 inserts, head in a 3 mm counterbore
        D(lid, zcyl(bx, by, Z_UP - 1, Z_LID + 1, CLR['M3'] / 2), zcyl(bx, by, Z_LID - 3.0, Z_LID + 1, HEAD_R))
""")
rep("""            U(lid, D(zcyl(wx, wy, LZ + 1.62, Z_LID - 2.0, 2.2), zcyl(wx, wy, LZ, Z_LID - 3.0, 1.05)))
""", """            U(lid, zcyl(wx, wy, LZ + 1.62, Z_LID - 2.0, 3.0))                  # v4: M2.5 insert from below
            insert(lid, (wx, wy, LZ + 1.62), EZ, 'M2.5', extra=0.5, up=NZ)
""")
rep("""    rods = []
    for bx, by in BOSS:
        rods.append(('Rod M3', zcyl(bx, by, 0.4, Z_LID + 0.5, 1.5), 'metal'))
        rods.append(('Acorn nut', U(zcyl(bx, by, Z_LID - 3.0, Z_LID + 1.6, 3.1), zcyl(bx, by, Z_LID + 1.6, Z_LID + 3.0, 2.6, 1.6)), 'metal'))
    comp('H_M3_threaded_rod_144mm_acorn_nuts_x4', rods, cube)
""", """    scr = []                                            # v4: screws replace the tie rods
    def shcs(x, y, zh, L, nm):                          # head top at zh, pointing down
        return (nm, U(zcyl(x, y, zh - 3.0, zh, 2.75), zcyl(x, y, zh - 3.0 - L, zh - 3.0, 1.5)), 'metal')
    def shcs_up(x, y, zh, L, nm):                       # head bottom at zh, pointing up
        return (nm, U(zcyl(x, y, zh, zh + 3.0, 2.75), zcyl(x, y, zh + 3.0, zh + 3.0 + L, 1.5)), 'metal')
    for bx, by in BOSS: scr.append(shcs_up(bx, by, 0.2, 10.0, 'M3x10 foot -> P01'))
    for bx, by in JB: scr.append(shcs(bx, by, Z_LOW + FLANGE + 3.0, 10.0, 'M3x10 P02 -> P01'))
    for bx, by in JA: scr.append(shcs(bx, by, Z_TASTE + FLANGE + 3.0, 10.0, 'M3x10 P03 -> P02'))
    for bx, by in JB: scr.append(shcs(bx, by, Z_LID, 8.0, 'M3x8 lid -> P03'))
    comp('H_M3_SHCS_shell_screws_x10', scr, cube)
""")

# ---------- P08 NAU bosses, board raised to 5.5
rep("    for hx, hy in NAU['holes']:\n        U(pod,", "    NAU_Z = 5.5\n    for hx, hy in NAU['holes']:\n        U(pod,")
rep("""        U(pod, D(zcyl(PX0 + 6.0 + hx, PY0 - 17.78 + hy, 1.0, 2.5, 2.4), zcyl(PX0 + 6.0 + hx, PY0 - 17.78 + hy, 1.5, 3.0, 1.25)))
""", """        U(pod, zcyl(PX0 + 6.0 + hx, PY0 - 17.78 + hy, 1.0, NAU_Z, 3.4))       # v4: M3 inserts, board raised to 5.5 mm
        insert(pod, (PX0 + 6.0 + hx, PY0 - 17.78 + hy, NAU_Z), NZ, 'M3', extra=0.5)
""")
rep("M((PX0 + 6.0, PY0 - 17.78, 2.5), EX, EY), NAU['L']", "M((PX0 + 6.0, PY0 - 17.78, NAU_Z), EX, EY), NAU['L']")

open(dst, 'w', encoding='utf-8').write(s)
print('wrote', dst)
