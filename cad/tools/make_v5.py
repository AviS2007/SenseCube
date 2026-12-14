import sys, re
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, (c, old[:80])
    s = s.replace(old, new)

rep("V3_NOTE = 'v4'", "V3_NOTE = 'v5'")

# ---------------------------------------------------------------- gas sensor: real SEN0473, probe faces the front louvres
i0 = s.index("    cell_r = GAS['cell_d'] / 2")
i1 = s.index("    comp('P07_Gas_sensor_bracket'")
new_gas = '''    # v5: real DFRobot SEN0473 model (adapter board 37 x 32, holes 30 x 25 on 3.1 mm, probe 23.5 sq x 24.5 on the BACK of the board,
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
        U(br, box(x0b, -8.9, 15.0, x1b, PLY1, 18.5))                       # shelf back to the plate
        U(br, D(box(x0b, -10.9, Z_FOOT, x1b, -4.9, Z_FOOT + 7.0),
                box(sx * 12.5, -5.7, 9.4, sx * 14.4, -4.0, 13.4)))
        insert(br, (sx * 15.75, -7.9, Z_FOOT), EZ, 'M2.5', extra=1.5)
'''
s = s[:i0] + new_gas + s[i1:]

# Gravity plug: side entry at the board's -x edge
rep("""    PL.append(('Gravity PH2.0 plug', wbox(GAS_F, (2.0, 2.0, 1.6 + 6.0, 9.0, 8.0, 1.6 + 12.0)), 'plug'))
    gpe = W(GAS_F, (5.5, 5.0, 1.6 + 12.0))
    cable('C19', 'TMP117 -> gas sensor (Qwiic to Gravity)', [tl[0], lead(tl[0], tl[1], 2.5), (-19.5, -3.0, 16.0), (-20.5, -6.0, 24.0), (-20.5, -26.0, 25.0),
                                                              (gpe[0], gpe[1] - 4.5, gpe[2]), gpe], part='SparkFun CAB-28768 Qwiic-Gravity 200 mm', alloc=30)""",
"""    PL.append(('Gravity PH2.0 plug (side entry)', wbox(GAS_F, (-10.5, 18.0, 0.3, -3.56, 7.0, 5.2)), 'plug'))
    gpe = W(GAS_F, (-10.5, 12.5, 2.75))
    cable('C19', 'TMP117 -> gas sensor (Qwiic to Gravity)', [tl[0], lead(tl[0], tl[1], 2.5), (-22.5, -2.5, 13.5), (-29.0, -5.0, 21.0), (-30.0, gpe[1], 30.0),
                                                              (gpe[0] - 4.0, gpe[1], gpe[2]), gpe], part='SparkFun CAB-28768 Qwiic-Gravity 200 mm', alloc=30)""")

# ---------------------------------------------------------------- mics: real 3421 holes, screwed seats with M2 inserts from outside
rep("    MIC = dict(y0=-18.0, z0=84.0 + DZ, L=16.51, W=12.70, port=(8.26, 7.8), holes=[(2.54, 10.16), (13.97, 10.16)])",
    "    MIC = dict(y0=-18.0, z0=84.0 + DZ, L=16.7, W=12.70, port=(8.35, 7.8), holes=[(2.5, 10.35), (14.2, 10.35)], pad=2.4)   # v5: Adafruit photo-measured; seat pad 2.4")
rep("""    for sx in (-1, 1):
        py, pz = MIC['y0'] + MIC['port'][0], MIC['z0'] + MIC['port'][1]
        if sx > 0: py = MIC['y0'] + MIC['L'] - MIC['port'][0]
        for dy, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
            D(up, xcyl(py + dy, pz + dz, sx * (W2 + 1), sx * (IN - 1), 0.5))
        D(up, xcyl(py, pz, sx * (IN + 0.6), sx * (IN - 1), 4.2))""",
"""    MPI = IN - MIC['pad']                               # v5: mic seat face
    for sx in (-1, 1):
        py, pz = MIC['y0'] + MIC['port'][0], MIC['z0'] + MIC['port'][1]
        if sx > 0: py = MIC['y0'] + MIC['L'] - MIC['port'][0]
        xa, xb = sorted((sx * MPI, sx * (IN + 0.2)))
        U(up, box(xa, MIC['y0'] - 1.0, MIC['z0'] - 1.0, xb, MIC['y0'] + MIC['L'] + 1.0, MIC['z0'] + MIC['W'] + 1.0))
        for dy, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
            D(up, xcyl(py + dy, pz + dz, sx * (W2 + 1), sx * (IN - 1), 0.5))
        D(up, xcyl(py, pz, sx * (IN + 0.6), sx * (MPI - 1), 4.2))          # acoustic chamber up to the board (sealed by the board + foam ring)
        for hx, hy in MIC['holes']:
            hy_w = MIC['y0'] + (MIC['L'] - hx if sx > 0 else hx)
            insert(up, (sx * W2, hy_w, MIC['z0'] + hy), (-sx, 0, 0), 'M2', extra=0.0)   # M2 x 6 from inside through the board""")
rep("""        if sx > 0: fr = ((IN, MIC['y0'] + MIC['L'], MIC['z0']), NY, EZ)
        else: fr = ((-IN, MIC['y0'], MIC['z0']), EY, EZ)""",
"""        if sx > 0: fr = ((MPI, MIC['y0'] + MIC['L'], MIC['z0']), NY, EZ)
        else: fr = ((-MPI, MIC['y0'], MIC['z0']), EY, EZ)""")
rep("board(nm, cube, T_of(fr), MIC['L'], MIC['W'], pcb='pcb_ada', holes=MIC['holes'] + [(MIC['port'][0], MIC['port'][1], 1.0)], parts=mic_parts)",
    "board(nm, cube, T_of(fr), MIC['L'], MIC['W'], pcb='pcb_ada', holes=MIC['holes'] + [(MIC['port'][0], MIC['port'][1], 1.0)], parts=mic_parts)")
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
