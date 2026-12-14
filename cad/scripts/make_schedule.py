"""SenseCube v3 cable schedule (CSV) from the routed harness (occ/cables_v3.json) plus endpoint/pinout data.
Rule: cut length = routed + allowance; the purchased cable must be at least that long (checked below)."""
import json, csv, re, sys
R = {c['id']: c for c in json.load(open('../occ/cables_v3.json'))}
Q = 'Qwiic 4-wire: black GND, red 3V3S, blue SDA, yellow SCL'
# id: (function, from, to, conductors, purchase length mm or None, preparation, route, check)
S = {
 'C01': ('5 V power in', 'Adafruit 4090 USB-C breakout: VBUS, GND pads', 'Bonnet J1 screw terminal: +5V, GND',
         '2 x 22 AWG silicone: red VBUS, black GND', None, 'Solder at the 4090; crimp 0.34 mm2 ferrules for J1',
         'Up the right wall inside the right standoffs', '5.0-5.2 V at J1 with the Pi running'),
 'C02': ('I2C1 + 3V3S to the mux', 'Bonnet: 3V3S (U1 out), GND, GPIO2 SDA1 (pin 3), GPIO3 SCL1 (pin 5)', 'Mux main J2',
         Q, 200, 'Cut the 200 mm cable at 100 mm; plug end into J2; strip 3 mm and solder the bare end to the bonnet',
         'Leaves the bonnet between the left standoffs, up the left wall to J2', 'i2cdetect -y 1 shows 0x70'),
 'C02R': ('Mux reset', 'Bonnet: GPIO17 (pin 11)', 'Mux !RST pad', '1 x 26 AWG silicone, white', None,
          'Solder both ends', 'With C02', 'Mux answers after pinctrl set 17 dl; pinctrl set 17 dh'),
 'C03': ('Soft I2C (bus 3) + 3V3S', 'Bonnet: GPIO23 SDA (pin 16), GPIO24 SCL (pin 18), 3V3S, GND', 'MCP9601 right-hand Qwiic port (rear wall)',
         Q, 100, 'Plug end into the MCP9601; strip 3 mm and solder the bare end to the bonnet',
         'Over the bonnet rear edge, up to the rear wall', 'i2cdetect -y 3 shows 0x67'),
 'C04': ('Soft I2C to SEN66', 'MCP9601 left-hand Qwiic port (rear wall)', 'SEN66 JST GH 6-pin socket',
         'Qwiic plug end spliced to the GH lead: 3 SDA = blue, 4 SCL = yellow, 2 GND = black (+ C04P black); 1 VDD from C04P only (Qwiic red cut back); GH 5-6 insulated',
         400, 'Cut the 400 mm cable at 180 mm (plug end) and the GH lead at 45 mm (GH end); 4 solder sleeves, then 6 mm heat-shrink over the bundle',
         'Rear-left drop through P03 and P02, across the top of the nose bay, down the right wall', 'i2cdetect -y 3 shows 0x6B; SEN66 fan spins'),
 'C04P': ('SEN66 supply', 'Bonnet: U1 3V3S out and GND', 'GH splice: SEN66 pins 1 (VDD) and 2 (GND)', '2 x 24 AWG silicone, red + black, twisted', None,
          'Solder at U1; solder sleeves at the GH splice; the Qwiic red wire is cut back there, its black joins GND', 'With C04 through the rear-left drop', '>= 3.15 V at the SEN66 during fan start (meter on min-hold)'),
 'C05a': ('SPI0 + DRDY, bonnet half', 'Bonnet: GPIO8 CE0 (pin 24), GPIO10 MOSI (19), GPIO9 MISO (21), GPIO11 SCLK (23), GND (25), 3V3 (17), GPIO25 DRDY (22)',
         'Join on the brain floor in front of the Pi (female ends)', '7 x Pololu premium M-F jumpers, female ends kept, bare ends soldered to the bonnet', 150,
         'Cut 7 jumpers to 60 mm (female end kept); solder the bare ends; leave over the bonnet front edge at x -8', 'Over the bonnet front edge, down to the floor', 'Continuity bonnet pin to join'),
 'C05b': ('SPI0 + DRDY, foot half', 'Join on the brain floor (male ends, one per wire, keep the 1x1 shells)', 'ADXL355 Pmod P1 via a 2x6 housing: CS 1, MOSI 2, MISO 3, SCLK 4, GND 5, VDD 6, DRDY 10',
         '7 x Pololu premium M-F jumpers, uncut', 150, 'Pop the 7 female terminals out of their 1x1 shells and seat them in the Pololu 2x6 housing at positions 1-6 and 10; plug onto the ADXL before P01 goes on; thread the male ends up through PASS_L and the riser as each bay is stacked; mate the 7 pairs, sleeve them, tape the block to the floor',
         'PASS_L, chamber, riser', 'Device ID reads 0xAD 0x1D 0xED over SPI'),
 'C06': ('I2S trunk', 'Bonnet J5 (XH 5-pin, side entry)', 'Y-split behind J5',
         '5 pre-crimped XH leads (22 AWG): 1 3V, 2 GND, 3 BCLK, 4 LRCL, 5 DOUT', None,
         'Cut 3 double-ended XH leads in half; seat 5 ends in the XHP-5 housing; solder each stub to the two branch wires; heat-shrink each joint',
         'Straight out of J5 to the split', 'Continuity J5 pin to both mic pads'),
 'C06L': ('I2S branch, left mic', 'Y-split', 'Left SPH0645: 3V, GND, BCLK, LRCL, DOUT pads (SEL bridged to GND)',
          '5 x 26 AWG silicone', None, 'Solder at the mic; twist the five wires', 'Along the front of the brain bay to the left wall', 'arecord shows the left channel'),
 'C06R': ('I2S branch, right mic', 'Y-split', 'Right SPH0645: 3V, GND, BCLK, LRCL, DOUT pads (SEL bridged to 3V)',
          '5 x 26 AWG silicone', None, 'Solder at the mic; twist the five wires', 'Along the front of the brain bay to the right wall', 'arecord shows the right channel'),
 'C07': ('Camera CSI-2', 'Pi Zero CSI 22-pin', 'Camera Module 3 Wide 15-pin', 'FFC 22-to-15 pin, 150 mm', 150,
         'Contacts face the board on both ends', 'Right wall, behind the radar, up into the cradle; one S-fold on the right wall', 'rpicam-hello --list-cameras lists imx708_wide'),
 'C08': ('Thermocouple', 'MPJ-K-F panel jack rear terminals (+, -)', 'MCP9601 terminal block (+, -)',
         'Type-K extension wire, 24 AWG: yellow +, red -', None, 'Strip 5 mm; wire jack and block on the bench before fitting either',
         'Straight up from the jack terminals into the block from below', 'Room temperature within 2 C of the TMP117'),
 'C10': ('Mux ch0', 'Mux ch0', 'BMP580 front port (taste-bay left slot)', Q, 200, 'Plug both ends', 'Riser, chamber, left slot', 'ch0 shows 0x47'),
 'C11': ('Mux ch0 chain', 'BMP580 rear port', 'MLX90393 rear port (taste-bay right slot)', Q, 200, 'Plug both ends', 'Over the Atlas cards', 'ch0 shows 0x18'),
 'C12': ('Mux ch1', 'Mux ch1', 'BME688 front port (nose bay)', Q, 200, 'Plug both ends', 'Riser, front-right pass, nose bay', 'ch1 shows 0x77'),
 'C13': ('Mux ch1 chain', 'SHT45 pads VIN, GND, SCL, SDA (board faces the louvres)', 'BME688 rear port', Q, 200,
         'Cut the 200 mm cable at 120 mm; plug end into the BME688; solder the bare end to the SHT45 pads', 'Across the nose bay floor', 'ch1 shows 0x44'),
 'C14': ('Mux ch2', 'MLX90640 0.1 in pads (3V3, GND, SDA, SCL)', 'Mux ch2', Q, 200,
         'Cut the 200 mm cable at 90 mm; plug end into the mux; solder the bare end to the pads', 'Under the eye cradle', 'ch2 shows 0x33'),
 'C15': ('Mux ch3', 'Mux ch3', 'C4001 radar Gravity socket', 'Qwiic to Gravity PH2.0 4-pin', 200, 'Plug both ends', 'Down the front of the brain bay', 'ch3 shows 0x2A'),
 'C16': ('Mux ch4', 'Mux ch4', 'Skin pod NAU7802 Qwiic port', 'Flexible Qwiic, 500 mm', 500, 'Splice a Bourns MF-R050 (0.5 A PTC) into the red wire 30 mm from the mux plug; heat-shrink; clamp in P12',
         'Rear wall through P12, outside to the pod', 'ch4 shows 0x2A and 0x48'),
 'C17': ('Mux ch5', 'STHS34PF80 pads (flipped, pads at the top)', 'Mux ch5', Q, 300,
         'Cut the 300 mm cable at 180 mm; plug end into the mux; solder the bare end to the pads', 'Around the left end of the mux', 'ch5 shows 0x5A'),
 'C18': ('Mux ch6', 'Mux ch6', 'TMP117 right port (foot)', Q, 300, 'Plug both ends', 'Left wall, riser, front passes, down to the foot', 'ch6 shows 0x48'),
 'C19': ('Mux ch6 chain', 'TMP117 left port', 'Gas sensor Gravity socket', 'Qwiic to Gravity PH2.0 4-pin', 200, 'Plug both ends', 'Across the foot to the P07 bracket', 'ch6 shows 0x74'),
 'C20': ('Mux ch7 trunk', 'Mux ch7', 'Taste splice in the chamber', Q, 400,
         'Cut the 400 mm cable at 190 mm (plug end); pre-make the 5-way splice per conductor on the bench with the four drops; heat-shrink', 'Left wall, riser, chamber', 'ch7 shows 0x61 0x63 0x64 0x66'),
}
for nm in ('DO', 'pH', 'EC', 'RTD'):
    S['C21-' + nm] = ('EZO-%s drop' % nm, 'Taste splice', 'EZO-%s carrier header pads: VCC, GND, TX (SDA), RX (SCL); OFF left open' % nm,
                      '4 x 26 AWG silicone: black, red, blue, yellow', None, 'Solder at the carrier; route through the comb notch', 'Chamber to the card', 'LED blue (I2C mode)')
S.update({
 'C22': ('Main bus to the lid', 'Mux main J3', 'LTR390 right port', Q, 200, 'Plug both ends; coil the spare as a service loop', 'Up the right wall into the lid', 'i2cdetect -y 1 shows 0x53'),
 'C23': ('Lid chain', 'LTR390 left port', 'VEML7700 front port', Q, 50, 'Plug both ends', 'Under the lid, front', 'i2cdetect -y 1 shows 0x10'),
 'C24': ('Lid chain', 'VEML7700 rear port', 'AS7341 rear port', Q, 50, 'Plug both ends', 'Under the lid, rear', 'i2cdetect -y 1 shows 0x39'),
})
POD = [  # pod internals: not routed in the model, estimated
 ('P01', 'Pod Qwiic chain', 'NAU7802 left Qwiic port', 'ADS1115 STEMMA QT port', Q, 60, 30, 100, 'Plug both ends', 'Pod floor to the side wall', 'ch4 shows 0x48'),
 ('P02', 'Boost input', 'ADS1115 VDD, GND pins (3V3S)', 'U3V16F12 VIN, GND', '2 x 26 AWG: red, black', 55, 25, None, 'Solder both ends', 'Across the pod floor', '3.2-3.3 V at VIN'),
 ('P03', 'Rev P supply', 'U3V16F12 VOUT, GND', 'Wind Sensor Rev P +V, GND', '2 x 26 AWG: orange 12 V, black', 45, 25, None, 'Solder both ends; 1N4148 in series in the 12 V lead (keeps the Rev P under 12 V)', 'Along the pod floor to the posts', '11.0-11.9 V at the Rev P'),
 ('P04', 'Rev P outputs', 'Wind Sensor Rev P OUT, TMP', 'ADS1115 A0, A1', '2 x 26 AWG: white OUT, green TMP', 40, 25, None, 'Solder both ends', 'Posts to the side wall', 'A0 and A1 below 3.3 V at full fan'),
 ('P05', 'Load cell', 'TAL221 leads: red E+, black E-, white A-, green A+', 'NAU7802 load-cell header', 'Integral leads', 40, 30, None, 'Trim and solder', 'Pedestal to the floor', 'Reading changes with a 20 g weight'),
]
PIECE = {'C02': 100, 'C03': 95, 'C04': 225, 'C13': 120, 'C14': 90, 'C17': 180, 'C20': 190, 'C05a': 60}
rows = []; bad = []
for cid, c in R.items():
    f = S[cid]
    need = c['routed_mm'] + c['alloc']
    buy = f[4]
    use = PIECE.get(cid, buy)
    ok = '' if use is None else ('ok' if use >= need else 'SHORT')
    if ok == 'SHORT': bad.append(cid)
    rows.append([cid, f[0], f[1], f[2], f[3], c['routed_mm'], c['alloc'], need, c['part'], '' if buy is None else buy, '' if use is None else use, f[5], f[6], f[7], ok])
for p in POD:
    need = p[5] + p[6]
    ok = '' if p[7] is None else ('ok' if p[7] >= need else 'SHORT')
    rows.append([p[0], p[1], p[2], p[3], p[4], '%d (est.)' % p[5], p[6], need, 'Qwiic 100 mm (Adafruit 4210)' if p[0] == 'P01' else ('SparkFun TAL221 leads' if p[0] == 'P05' else '26 AWG silicone'),
                 '' if p[7] is None else p[7], '' if p[7] is None else p[7], p[8], p[9], p[10], ok])
hdr = ['Cable', 'Function', 'From', 'To', 'Conductors', 'Routed (mm)', 'Allowance (mm)', 'Cut length (mm)', 'Purchase', 'Purchased length (mm)', 'Piece used (mm)',
       'Preparation', 'Route', 'Check after fitting', 'Length check']
with open('SenseCube_v3_cable_schedule.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(hdr); w.writerows(rows)
print(len(rows), 'rows; short:', bad)
