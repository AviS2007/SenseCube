"""SenseCube v3 wiring block diagram: one box per board, one line per cable (IDs match the cable schedule)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

C = {'i2c': '#2463c4', 'soft': '#7d48be', 'spi': '#d67820', 'i2s': '#209678', 'pwr': '#c82828', 'ffc': '#a8873c',
     'ink': '#1d2330', 'mute': '#5b6475'}
X0, X1, Y0, Y1 = 0, 155, 9, 86
U = 0.098                                   # inches per unit, same on both axes
fig = plt.figure(figsize=((X1 - X0) * U / 0.98, (Y1 - Y0) * U / 0.98), dpi=130)
ax = fig.add_axes([0.01, 0.01, 0.98, 0.98]); ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.axis('off')
PAD, LH = 0.25, 1.6
B = {}


def box(key, x, top, w, title, lines=(), fs=8.6, kv=None, kw=6.2):
    n = len(kv) if kv else len(lines)
    h = 5.4 + (n - 1) * LH
    y = top - h
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=%g,rounding_size=0.9' % PAD, fc='#ffffff', ec=C['ink'], lw=1.1))
    ax.text(x + 0.9, top - 1.1, title, fontsize=fs, weight='bold', color=C['ink'], va='top')
    if kv:
        ax.text(x + 0.9, top - 3.4, '\n'.join(k for k, v in kv), fontsize=7.0, color=C['ink'], va='top', linespacing=1.35)
        ax.text(x + 0.9 + kw, top - 3.4, '\n'.join(v for k, v in kv), fontsize=7.0, color=C['mute'], va='top', linespacing=1.35)
    elif lines:
        ax.text(x + 0.9, top - 3.4, '\n'.join(lines), fontsize=7.0, color=C['mute'], va='top', linespacing=1.35)
    B[key] = dict(l=x - PAD, r=x + w + PAD, b=y - PAD, t=top + PAD, cx=x + w / 2, cy=y + h / 2)
    return B[key]


def line(pts, col, lw=2.4, ls='-'):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle='butt', dash_capstyle='butt', solid_joinstyle='miter')


def tag(x, y, t, col, ha='left'):
    ax.text(x, y, t, fontsize=7.0, color=col, ha=ha, va='center', weight='bold')


ax.text(1, 85.0, 'SenseCube v3 wiring', fontsize=13, weight='bold', color=C['ink'], va='top')
ax.text(1, 81.9, 'One line per cable; the IDs match the cable schedule. Qwiic devices run on the separate 3.3 V rail (3V3S); '
        'the Pi’s own 3V3 feeds only the ADXL355 and the mics.', fontsize=8.0, color=C['mute'], va='top')

# grid: columns A-D, rows R1-R4 (tops)
XA, WA = 1, 22
XB, WB = 31, 28
XC, WC = 67, 25.5
XD, WD = 104, 50
R1, R2, R3, R4 = 77.0, 61.27, 37.54, 21.8

# ---- column A: power
usb = box('usb', XA, R1, WA, 'USB-C supply, 5.1 V 3 A', ['Raspberry Pi 15 W PSU', 'Adafruit 4090 breakout, rear wall'])
bon = box('bon', XA, R2, WA, 'Perma-Proto Bonnet Mini', ['J1 screw terminal, F1 PTC 2.5 A', 'C1 470 µF on the 5 V rail', '5 V to Pi pins 2 and 4',
                                                           'U1 Pololu D24V22F3 → 3V3S'])
v3s = box('v3s', XA, R3, WA, '3V3S rail (2.5 A buck)', ['C02 to the mux, C03 to MCP9601', 'C04P 24 AWG pair straight to SEN66',
                                                         '~0.5 A typical, ~0.9 A peak', 'pod 175, EZO 140, radar 100 mA'])
p33 = box('p33', XA, R4, WA, 'Pi 3V3 (Pi regulator)', ['ADXL355 and both mics only', 'together < 2 mA'])

# ---- column B: the Pi and its direct peripherals
cam = box('cam', XB, R1, WB, 'Camera Module 3 Wide', ['C07 22-to-15 pin FFC, 150 mm', 'one S-fold on the right wall'])
pi = box('pi', XB, R2, WB, 'Raspberry Pi Zero 2 W', fs=9.5, kv=[
    ('I2C1', 'GPIO2 SDA, GPIO3 SCL'), ('RST', 'GPIO17 → mux !RST'), ('soft I2C', 'GPIO23 SDA, GPIO24 SCL (bus 3)'),
    ('SPI0', 'GPIO8 CE0, 9, 10, 11'), ('DRDY', 'GPIO25'), ('I2S', 'GPIO18 BCLK, 19 LRCL, 20 DIN'), ('CSI-2', '22-pin FFC socket')])
adx = box('adx', XB, R3, WB, 'ADXL355 (EVAL-ADXL355-PMDZ)', ['C05a + C05b, joined on the brain floor', 'SPI0 + DRDY, powered from Pi 3V3'])
mic = box('mic', XB, R4, WB, '2 × SPH0645 I2S mics', ['C06 from J5 (XH-5), Y-split to L and R', 'SEL: left to GND, right to 3V'])

# ---- column C: key, mux, soft-I2C bus
mux = box('mux', XC, R2, WC, 'SparkFun Qwiic Mux', fs=9.5, lines=[
    'TCA9548A 0x70, BOB-16784, on P11', 'J2 in from C02, !RST from C02R', 'J3 passes the main bus to the lid',
    '3V3S reaches all ports by trace', '4.7 k pull-ups on every channel', 'cut JP4 (the Pi already has 1.8 k)'])
mcp = box('mcp', XC, R3, WC, 'MCP9601  0x67', ['on the rear wall, above the type-K jack', 'soft I2C bus 3 (clock stretching)',
                                                'C08 type-K wire, 10 mm, into the block'])
sen = box('sen', XC, R4, WC, 'SEN66  0x6B', ['data: C04, Qwiic spliced to GH 6-pin', 'power: C04P from U1 (needs ≥ 3.15 V)'])

# line key in the free slot (column C, row 1)
kx, ktop = XC, R1
ax.add_patch(FancyBboxPatch((kx, ktop - 7.0), WC, 7.0, boxstyle='round,pad=%g,rounding_size=0.9' % PAD, fc='#f6f7f9', ec='#c9ced6', lw=0.9))
keys = [('5 V power', C['pwr'], '-'), ('3V3S power', C['pwr'], '--'), ('I2C1 / mux channels', C['i2c'], '-'), ('soft I2C (bus 3)', C['soft'], '-'),
        ('SPI0', C['spi'], '-'), ('I2S', C['i2s'], '-'), ('CSI-2 FFC', C['ffc'], '-')]
for i, (t, col, ls) in enumerate(keys):
    cx = kx + 0.9 + (i // 4) * 14.6
    cy = ktop - 1.2 - (i % 4) * 1.55
    line([(cx, cy), (cx + 2.4, cy)], col, 2.2, ls)
    ax.text(cx + 3.0, cy, t, fontsize=6.8, color=C['ink'], va='center')

# ---- column D: mux channels + J3
chans = [('ch0', 'BMP580 0x47 → MLX90393 0x18', 'taste-bay side slots  ·  C10, C11'),
         ('ch1', 'BME688 0x77 → SHT45 0x44 (pigtail)', 'nose bay  ·  C12, C13'),
         ('ch2', 'MLX90640 0x33 (pigtail)', 'eye cradle  ·  C14'),
         ('ch3', 'C4001 radar 0x2A (Gravity)', 'brain bay front  ·  C15'),
         ('ch4', 'NAU7802 0x2A + ADS1115 0x48', 'skin pod  ·  C16, 500 mm, 0.5 A PTC in its red wire'),
         ('ch5', 'STHS34PF80 0x5A (pigtail)', 'front wall  ·  C17'),
         ('ch6', 'TMP117 0x48 → gas sensor 0x74 (Gravity)', 'foot + nose bay  ·  C18, C19'),
         ('ch7', 'EZO DO 0x61, pH 0x63, EC 0x64, RTD 0x66', 'taste bay  ·  C20 trunk, 5-way splice, C21 drops'),
         ('J3', 'LTR390 0x53 → VEML7700 0x10 → AS7341 0x39', 'lid chain on the main bus (not a mux channel)  ·  C22, C23, C24')]
PITCH = 7.1
ys = []
for i, (ch, dev, where) in enumerate(chans):
    top = R1 - i * PITCH
    b = box(ch, XD, top, WD, '%s     %s' % (ch, dev), [where], fs=8.2)
    ys.append(b['cy'])

# ---- connections
# power
line([(12, usb['b']), (12, bon['t'])], C['pwr']); tag(12.8, (usb['b'] + bon['t']) / 2, 'C01', C['pwr'])
line([(12, bon['b']), (12, v3s['t'])], C['pwr'], ls='--'); tag(12.8, (bon['b'] + v3s['t']) / 2, '3V3S', C['pwr'])
y5 = 57.5
line([(bon['r'], y5), (pi['l'], y5)], C['pwr']); tag(bon['r'] + 0.8, y5 + 1.3, '5 V', C['pwr'])
# Pi direct
xf = 45.0
line([(xf, pi['t']), (xf, cam['b'])], C['ffc']); tag(xf + 0.8, (pi['t'] + cam['b']) / 2, 'C07', C['ffc'])
xs_ = 38.0
line([(xs_, pi['b']), (xs_, adx['t'])], C['spi']); tag(xs_ + 0.8, (pi['b'] + adx['t']) / 2, 'C05a/b', C['spi'])
ym = 18.3; xi = 27.0; yo = 48.4
line([(pi['l'], yo), (xi, yo), (xi, ym), (mic['l'], ym)], C['i2s']); tag(xi + 0.6, (yo + ym) / 2, 'C06', C['i2s'])
# I2C1 to the mux
line([(pi['r'], y5), (mux['l'], y5)], C['i2c']); tag(pi['r'] + 0.6, y5 + 1.3, 'C02, C02R', C['i2c'])
# soft I2C
xc3 = 63.0; yc3 = mcp['cy'] + 1.5
line([(pi['r'], yo), (xc3, yo), (xc3, yc3), (mcp['l'], yc3)], C['soft']); tag(xc3 + 0.6, (yo + yc3) / 2, 'C03', C['soft'])
xc4 = 79.0
line([(xc4, mcp['b']), (xc4, sen['t'])], C['soft']); tag(xc4 + 0.8, (mcp['b'] + sen['t']) / 2, 'C04', C['soft'])
line([(v3s['r'], v3s['b'] + 1.2), (64.0, v3s['b'] + 1.2), (64.0, sen['cy'] - 1.5), (sen['l'], sen['cy'] - 1.5)], C['pwr'], 1.8, '--'); tag(24.0, v3s['b'] + 2.4, 'C04P', C['pwr'])
# mux channels: one bus, one feeder per channel
xbus = 98.0; ybus = 56.0
line([(mux['r'], ybus), (xbus, ybus)], C['i2c'])
line([(xbus, ys[0]), (xbus, ys[7])], C['i2c'], 2.0)
for y in ys[:8]:
    line([(xbus, y), (B['ch0']['l'], y)], C['i2c'], 2.0)
tag(mux['r'] + 0.6, ybus + 1.3, 'ch0-7', C['i2c'])
# J3: main-bus pass-through, routed left of the channel bus so nothing crosses
xj = 95.5; yj = 50.0
line([(mux['r'], yj), (xj, yj), (xj, ys[8]), (B['J3']['l'], ys[8])], C['i2c'], 2.0)
tag(xbus + 0.6, ys[8] + 1.3, 'J3', C['i2c'])

ax.text(1, 11.0, 'Addresses are unique within each mux channel, on I2C1 (mux 0x70 + lid chain) and on bus 3 (MCP9601 0x67, SEN66 0x6B). '
        'I2C1 runs at 100 kHz for the 500 mm pod cable (the EZO cards accept 100–400 kHz).', fontsize=7.6, color=C['mute'], va='center')
fig.savefig('fig_v3_wiring.png', dpi=130)
print('ok', fig.get_size_inches())
