"""SenseCube v3.1 purchase list. Canadian storefront links wherever one was found (CAD); otherwise the maker's own store (USD/EUR, ships to Canada).
Prices read 2026-11-02. Totals convert at 1 USD = 1.38 CAD, 1 EUR = 1.50 CAD."""
import json, csv
J = {}
for p, f in (('A', '../sourcing/tower_A.json'), ('B', '../sourcing/interconnect_B.json'), ('N', '../sourcing/v3_new_parts.json')):
    for r in json.load(open(f)): J[p + ':' + r['id']] = r
FX = {'CAD': 1.0, 'USD': 1.38, 'EUR': 1.50}
def num(v):
    try: return float(v)
    except Exception: return float(str(v).split()[0])
def cur(r): return str(r['currency']).split()[0] if r.get('currency') else 'CAD'
rows = []
def add(group, item, qty, src=None, price=None, ccy='CAD', vendor='', link='', where='', note=''):
    if src:
        r = J[src]; price = num(r['unit_price']); ccy = cur(r); vendor = r['vendor'].split(' (')[0]; link = r['link']
        if not note and 'stock' in r: note = ''
    rows.append(dict(group=group, item=item, qty=qty, unit=price, ccy=ccy, vendor=vendor, link=link, where=where, note=note))
T, TB, CAL, POD, CAB, MEC = 'Tower electronics', 'Taste bay and probes', 'Probe calibration and storage', 'Skin pod', 'Cables, connectors and power parts', 'Mechanical and consumables'
add(T, 'Raspberry Pi Zero 2 W', 0, price=0.0, vendor='on hand', where='Brain bay', note='You have these; buy the 2x20 header below only if yours has none')
add(T, 'microSD 32 GB, SanDisk Extreme Pro', 1, 'A:25', where='Pi')
add(T, 'Raspberry Pi 15 W USB-C supply, 5.1 V 3 A', 1, 'A:24', where='Rear USB-C')
add(T, 'USB-C power breakout (Adafruit 4090)', 1, 'A:23', where='Brain floor, rear')
add(T, 'Perma-Proto Bonnet Mini kit (Adafruit 3203)', 1, 'B:6', where='On the Pi: wiring hub')
add(T, '2x20 male header for the Pi', 1, 'B:7a', where='Pi GPIO', note='Only if your Pi has no header')
add(T, 'Pololu D24V22F3 3.3 V 2.6 A buck (U1, 3V3S rail)', 1, 'A:26', where='Bonnet', note='RobotShop restocking; alternative Pololu direct US$26.95')
add(T, 'SparkFun Qwiic Mux 8-channel TCA9548A (BOB-16784)', 1, 'N:N1', where='P11 bracket')
add(T, 'Adafruit MCP9601 thermocouple amplifier (5165)', 1, 'N:N2', where='Rear wall, above the type-K jack')
add(T, 'Camera Module 3 Wide', 1, 'A:1', where='Eye cradle')
add(T, 'Pi Zero camera cable 22-15 pin, 150 mm', 1, 'A:2-150mm', where='C07')
add(T, 'MLX90640 thermal camera 110 deg (SparkFun SEN-14843)', 1, 'A:3', where='Eye cradle', note='RobotShop restocking; SparkFun direct US$39.95 in stock (same part)')
add(T, 'AS7341 spectral sensor (Adafruit 4698)', 1, 'A:4', where='Lid')
add(T, 'VEML7700 lux sensor (Adafruit 4162)', 1, 'A:5', where='Lid')
add(T, 'LTR390 UV sensor (Adafruit 4831)', 1, 'A:6', where='Lid')
add(T, 'STHS34PF80 IR presence (Adafruit 6426)', 1, 'A:7', where='Front wall', note='No Canadian stockist found')
add(T, 'C4001 24 GHz presence radar (DFRobot SEN0610)', 1, 'A:8', where='Behind the radome')
add(T, 'SPH0645 I2S microphone (Adafruit 3421)', 2, 'A:9', where='Side walls')
add(T, 'Sensirion SEN66 (PM, RH, T, VOC, NOx, CO2)', 1, 'A:10', where='Nose bay')
add(T, 'BME688 (Adafruit 5046)', 1, 'A:12', where='Nose bay, right wall')
add(T, 'SHT45 (Adafruit 5665)', 1, 'A:13', where='Nose bay, left wall')
add(T, 'BMP580 (Adafruit 6411)', 1, 'A:14', where='Taste bay, left slot', note='No Canadian stockist found')
add(T, 'Electrochemical gas sensor H2 (DFRobot SEN0473)', 1, 'A:15-H2', where='Nose bay, front', note='O2 SEN0465 CA$121.29 or CO SEN0466 CA$95.57 fit the same bracket')
add(T, 'ADXL355 accelerometer (EVAL-ADXL355-PMDZ)', 1, 'A:16', where='Foot (bonded)')
add(T, 'TMP117 (Adafruit 4821)', 1, 'A:17', where='Foot (thermal tape)')
add(T, 'MLX90393 magnetometer (Adafruit 4022)', 1, 'A:18', where='Taste bay, right slot')
add(T, 'Type-K probe, 1 m (Adafruit 3245)', 1, 'A:20', where='Hotplate or bath')
add(T, 'Mini type-K panel jack (Omega MPJ-K-F)', 1, 'A:21-jack', where='Rear wall')
add(T, 'Mini type-K plug (Omega SMPW-K-M)', 1, 'A:21-plug', where='On the probe lead')
add(T, 'Type-K extension wire 24 AWG, 25 ft (Omega EXPP-K-24-25)', 1, 'A:21-wire', where='C08 (only 60 mm used)')
for nm, k in (('pH', 'EZO-pH'), ('EC', 'EZO-EC'), ('DO', 'EZO-DO'), ('RTD', 'EZO-RTD')):
    add(TB, 'Atlas %s circuit' % k, 1, 'A:31-' + k, where='Taste bay', note='No Canadian stockist in stock; set to I2C on the bench')
add(TB, 'Atlas isolated carrier ISCCB-2 (pH, EC, DO)', 3, 'A:31-ISCCB-2', where='Taste bay')
add(TB, 'Atlas carrier SCCB (RTD), SMA version', 1, 'A:31-SCCB', where='Taste bay')
for k, t in (('31-pH-probe', 'Lab-grade pH probe ENV-40-pH'), ('31-EC-probe', 'Conductivity probe K 1.0'), ('31-DO-probe', 'Dissolved-oxygen probe ENV-40-DOX'), ('31-PT1000', 'PT-1000 temperature probe')):
    add(TB, t, 1, 'A:' + k, where='In the sample')
for t, p, u in (('pH 4/7/10 calibration solutions', 23.99, 'https://atlas-scientific.com/calibration-solutions/ph-4-00-7-00-10-00-calibration-solutions/'),
                ('Conductivity calibration set K 1.0', 15.99, 'https://atlas-scientific.com/calibration-solutions/conductivity-set-k-1-0/'),
                ('Zero dissolved-oxygen calibration set', 22.99, 'https://atlas-scientific.com/calibration-solutions/zero-dissolved-oxygen-calibration-solution-set/'),
                ('pH probe storage solution 125 mL', 13.99, 'https://atlas-scientific.com/calibration-solutions/ph-storage-solution/')):
    add(CAL, t, 1, price=p, ccy='USD', vendor='Atlas Scientific', link=u, where='Probes')
add(POD, 'TAL221 mini load cell 100 g (SparkFun SEN-14727)', 1, 'A:30-loadcell', where='Pod pedestal', note='No Canadian stockist found')
add(POD, 'SparkFun Qwiic Scale NAU7802 (SEN-15242)', 1, 'A:30-scale', where='Pod floor', note='Backorder; set AVDD to 2.7 V')
add(POD, 'Modern Device Wind Sensor Rev P', 1, 'A:28', where='Pod posts', note='EU reseller; maker sold out')
add(POD, 'ADS1115 16-bit ADC (Adafruit 1085)', 1, 'A:29', where='Pod side wall')
add(POD, 'Pololu U3V16F12 12 V boost', 1, 'A:27', where='Pod side wall (foam tape)', note='Restocking; BC Robotics REG-026 CA$5.95 in stock as fallback')
add(POD, '1N4148 diode (Rev P supply drop)', 2, price=0.144, vendor='Mouser.ca', link='https://www.mouser.ca/en/ProductDetail/onsemi/1N4148?qs=i4Fj9T%2FoRm8RMUhj5DeFQg%3D%3D', where='P03 lead')
for k, q, w in (('1-50', 2, 'C23, C24'), ('1-100', 2, 'C03, P01'), ('1-200', 7, 'C02, C10, C11, C12, C13, C14, C22'), ('1-300', 2, 'C17, C18'), ('1-400', 2, 'C04, C20'), ('1-500', 1, 'C16 (pod)')):
    add(CAB, J['B:' + k]['item'], q, 'B:' + k, where=w)
add(CAB, 'Qwiic to Gravity cable 200 mm (SparkFun CAB-28768)', 2, 'B:4', where='C15, C19')
add(CAB, 'JST GH 6-pin lead (Adafruit 5754)', 1, 'A:11-cable', where='C04 at the SEN66')
add(CAB, 'Pololu premium jumper wires M-F 6 in, 10-pack', 2, 'N:N4b-alt', where='C05a (7, cut) and C05b (7)')
add(CAB, 'Pololu 0.1 in crimp housing 2x6, 5-pack (1914)', 1, 'N:N4a-alt', where='C05b at the ADXL355 Pmod')
add(CAB, 'JST XH 5-pin side-entry header S5B-XH-A (J5)', 2, 'N:N3', where='Bonnet J5')
add(CAB, 'JST XHP-5 housing', 1, 'B:11d', where='C06')
add(CAB, 'JST XH pre-crimped lead 22 AWG, 305 mm', 3, 'B:11e', where='C06 (cut in half)')
add(CAB, 'Bourns MF-R250 PTC 2.5 A (F1)', 2, 'B:9', where='Bonnet')
add(CAB, 'Bourns MF-R050 PTC 0.5 A (pod branch)', 2, price=0.576, vendor='Mouser.ca', link='https://www.mouser.ca/en/ProductDetail/Bourns/MF-R050?qs=A6omU7D3gEWzJRzbTsuTwA%3D%3D', where='Spliced into C16 red wire')
add(CAB, 'Panasonic EEU-FR1C471 470 uF 16 V (C1)', 2, 'B:10', where='Bonnet')
add(CAB, '2-pin 5.08 mm screw terminal (J1)', 2, 'B:13', where='Bonnet')
add(CAB, 'Wire ferrules 0.34 mm2 (Phoenix AI 0,34-8 TQ)', 4, 'B:17-alt', where='C01 at J1')
add(CAB, '22 AWG silicone wire, red + black', 1, 'B:14a-alt', where='C01, C04P')
add(CAB, '26 AWG silicone wire, 6 colours', 1, 'B:14b', where='C02R, C06L/R, C21, P02-P04')
add(CAB, 'Solder-seal splice kit (26-24 and 22-18 AWG)', 1, 'N:N7', where='C04/C04P GH splice, C16 PTC')
add(CAB, 'Heat-shrink assortment, 530 pcs', 1, 'B:15', where='All splices')
add(CAB, 'Cable ties 100 mm, 100-pack', 1, 'B:16a', where='Trunk bundles')
add(CAB, 'Wire marker kit', 1, 'B:16b', where='Cable IDs')
add(MEC, 'Brass M2.5 x 11 mm M/F standoffs, pack of 2', 2, 'B:8-alt', where='Pi to bonnet')
add(MEC, 'Brass M2.5 x 12 mm standoff set (4)', 1, 'N:N8a', where='Bonnet to P11')
add(MEC, 'M2.5 stainless pan-head screw kit', 1, 'N:N8b', where='Boards into printed bosses')
add(MEC, 'M3 stainless pan-head screw kit', 1, 'N:N8c', where='Mux, gas board, load cell')
add(MEC, 'Thermal tape 3M 8810, 80 x 80 mm (Adafruit 1468)', 1, 'N:N5', where='TMP117 to the foot')
add(MEC, 'Loctite 454 gel, 3 g', 1, 'N:N6-alt', where='ADXL355 to the foot')
add(MEC, 'Disc magnet 9.52 x 3.17 mm N52 (K&J D62-N52)', 4, price=0.92, ccy='USD', vendor='K&J Magnetics', link='https://www.kjmagnetics.com/d62-n52-neodymium-disc-magnet', where='Foot pockets')
for t in ('6061 plate 8 mm (foot C01) and round bar 50 mm (pan C02), or machining shop stock', 'M3 threaded rod A2, 1 m (cut 4 x 144 mm) + 4 M3 acorn nuts', 'PTFE skived film 0.5 mm (light diffusers)',
          'IP67 acoustic membranes 8 mm (2), EPDM foam tape 1 mm, double-sided foam tape (mics, boost)', 'ASA filament 1 kg (P01-P07, P11) and PETG 1 kg (P08-P10, P12)'):
    add(MEC, t, 1, price=None, vendor='generic', where='')
with open('SenseCube_v3_purchase_list.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Group', 'Item', 'Qty', 'Unit price', 'Currency', 'Line (CAD)', 'Vendor', 'Link', 'Goes to', 'Note'])
    for r in rows:
        line = None if r['unit'] is None else round(r['qty'] * r['unit'] * FX[r['ccy']], 2)
        w.writerow([r['group'], r['item'], r['qty'], '' if r['unit'] is None else r['unit'], r['ccy'], '' if line is None else line, r['vendor'], r['link'], r['where'], r['note']])
tot = {}
for r in rows:
    if r['unit'] is None: continue
    tot[r['group']] = tot.get(r['group'], 0) + r['qty'] * r['unit'] * FX[r['ccy']]
json.dump(rows, open('rows.json', 'w'), indent=0)
for g, v in tot.items(): print('%-38s %9.2f' % (g, v))
print('TOTAL CAD %.2f; without taste bay+probes+calibration %.2f' % (sum(tot.values()), sum(v for g, v in tot.items() if g not in (TB, CAL))))
print(len(rows), 'lines')
