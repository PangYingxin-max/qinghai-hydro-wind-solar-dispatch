# -*- coding: utf-8 -*-
import os, sys, csv, json, math, statistics as st
import openpyxl

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.environ.get('QHSI_RAW_DIR', os.path.join(os.getcwd(), 'raw_data'))
OUT = os.environ.get('QHSI_OUT_DIR', os.path.join(os.getcwd(), 'data_build'))
WORK = os.path.dirname(os.path.abspath(__file__))
HOURS = 8760
ZONES = ['西宁', '海东', '黄化', '海北', '海南', '海西', '果洛', '玉树']
H_HUB = 70.0
ALT = 110.0

ZONE_SITES = {
    '西宁': ['WF15'], '海东': ['WF22'], '黄化': ['WF21', 'WF23'], '海北': ['WF16', 'WF17'],
    '海南': ['WF20'],
    '海西': ['WF%02d' % i for i in range(1, 15)] + ['WF18', 'WF19'],
    '果洛': ['WF24'], '玉树': ['WF25'],
}

MODE = 'norm'
for a in sys.argv[1:]:
    if a.startswith('mode='):
        MODE = a.split('=')[1]

if MODE in ('mean', 'p90', 'p95'):
    cache = json.load(open(os.path.join(WORK, 'cache', 'wind_curve_q.json')))
    pts = [(p[0], p[1]) for p in cache['curves'][MODE]]
    plateau = pts[-1][1]
else:
    cache = json.load(open(os.path.join(WORK, 'cache', 'wind_curve_v2.json')))
    pts = [(p[0], p[1]) for p in cache['curve']]
    plateau = pts[-1][1]
    pts = [(v, min(p / plateau, 1.0)) for v, p in pts]

def f_wind(v):
    if v is None or v != v or v < 3.0:
        return 0.0
    if v >= pts[-1][0]:
        return pts[-1][1]
    lo, hi = 0, len(pts) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if pts[mid][0] <= v:
            lo = mid
        else:
            hi = mid
    v0, p0 = pts[lo]
    v1, p1 = pts[hi]
    return p0 if v1 == v0 else p0 + (p1 - p0) * (v - v0) / (v1 - v0)

with open(os.path.join(OUT, 'wind_heights_2023_hourly.csv'), encoding='utf-8-sig') as f:
    rd = csv.reader(f)
    hdr = next(rd)
    rows = list(rd)
idx = {c: i for i, c in enumerate(hdr)}
sites = sorted({c.split('_')[0] for c in hdr[1:]})

def col(s, tag):
    return [float(r[idx[s + '_' + tag]]) if r[idx[s + '_' + tag]] != '' else None for r in rows]

V110 = {s: col(s, 'WS110') for s in sites}
V50 = {s: col(s, 'WS50M') for s in sites}
alpha = {}
for s in sites:
    al = [math.log(a / b) / math.log(110.0 / 50.0) for a, b in zip(V110[s], V50[s]) if a and b and a > 0.3 and b > 0.3]
    alpha[s] = min(max(st.median(al) if al else 0.15, 0.05), 0.35)
VH = {s: [None if v is None else v * (H_HUB / ALT) ** alpha[s] for v in V110[s]] for s in sites}

def cf(zone, V, delta=0.0):
    tot = 0.0
    for h in range(HOURS):
        acc = n = 0
        for s in ZONE_SITES[zone]:
            v = V[s][h]
            if v is None:
                continue
            acc += f_wind(max(0.0, v + delta))
            n += 1
        if n:
            tot += acc / n
    return tot / HOURS

wb = openpyxl.load_workbook(os.path.join(ROOT, '输入数据清单.xlsx'), data_only=True)
ws = wb['风电节点']
led = {z: {'cap': 0.0, 'en': 0.0} for z in ZONES}
for r in ws.iter_rows(min_row=4, values_only=True):
    if r[0] is None:
        continue
    z = str(r[2]).strip()
    led[z]['cap'] += float(r[7])
    led[z]['en'] += float(r[8])
wb.close()

print('MODE=%s plateau_raw=%.4f' % (MODE, plateau))
print('%-4s %7s %8s %8s %7s %7s %7s' % ('zone', 'target', 'c110', 'c70', 'r110', 'r70', 'delta70'))
rows_out = []
deltas = {}
for z in ZONES:
    tgt = led[z]['en'] / (led[z]['cap'] * 17544.0)
    c110 = cf(z, V110)
    c70 = cf(z, VH)
    lo, hi = -3.0, 3.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if cf(z, VH, mid) < tgt:
            lo = mid
        else:
            hi = mid
    d = (lo + hi) / 2
    deltas[z] = round(d, 4)
    fin = cf(z, VH, d)
    rows_out.append({'zone': z, 'target_CF': round(tgt, 5), 'raw_CF_110m': round(c110, 5),
                     'raw_CF_70m': round(c70, 5), 'ratio_110': round(c110 / tgt, 4),
                     'ratio_70': round(c70 / tgt, 4), 'speed_bias_mps': round(d, 4),
                     'final_CF': round(fin, 5), 'final_ratio': round(fin / tgt, 5)})
    print('%-4s %7.4f %8.4f %8.4f %7.3f %7.3f %7.3f' % (z, tgt, c110, c70, c110 / tgt, c70 / tgt, d))

json.dump({'mode': MODE, 'h_hub_m': H_HUB, 'alpha_site': {k: round(v, 4) for k, v in alpha.items()},
           'zone_speed_bias_mps': deltas},
          open(os.path.join(OUT, 'wind_calibration_v2.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(rows_out, open(os.path.join(OUT, 'wind_cf_validation_v2.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
with open(os.path.join(OUT, 'wind_cf_validation.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
    w.writeheader()
    w.writerows(rows_out)
with open(os.path.join(OUT, 'wind_curve_v2.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['wind_speed_ms_at_70m', 'power_pu'])
    for v, p in pts:
        w.writerow([round(v, 3), round(p, 4)])

pu_path = os.path.join(OUT, 'renewable_zone_pu_2023.csv')
with open(pu_path, encoding='utf-8-sig') as f:
    rd = csv.reader(f)
    phdr = next(rd)
    prows = list(rd)
pidx = {c: i for i, c in enumerate(phdr)}

capz = {}
with open(os.path.join(OUT, 'zone_capacity.csv'), encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        capz[r['zone']] = (float(r['wind_capacity_MW']), float(r['pv_capacity_MW']))

win = {z: [0.0] * HOURS for z in ZONES}
for z in ZONES:
    d = deltas[z]
    for h in range(HOURS):
        acc = n = 0
        for s in ZONE_SITES[z]:
            v = VH[s][h]
            if v is None:
                continue
            acc += f_wind(max(0.0, v + d))
            n += 1
        win[z][h] = acc / n if n else 0.0

with open(pu_path, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(phdr)
    totw = totp = 0.0
    for h, r in enumerate(prows):
        rec = list(r)
        for z in ZONES:
            rec[pidx['wind_pu_' + z]] = round(win[z][h], 6)
            totw += win[z][h] * capz[z][0]
            totp += float(r[pidx['pv_pu_' + z]]) * capz[z][1]
        w.writerow(rec)
with open(os.path.join(OUT, 'renewable_zone_available_MW_2023.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['timestamp'] + [c for z in ZONES for c in ('wind_avail_MW_' + z, 'pv_avail_MW_' + z)])
    for h, r in enumerate(prows):
        rec = [r[0]]
        for z in ZONES:
            rec += [round(win[z][h] * capz[z][0], 3),
                    round(float(r[pidx['pv_pu_' + z]]) * capz[z][1], 3)]
        w.writerow(rec)

print()
print('[energy] wind %.2f TWh/yr ; pv %.2f TWh/yr' % (totw / 1e6, totp / 1e6))
print('[check] max |final_ratio-1| = %.5f' % max(abs(r['final_ratio'] - 1) for r in rows_out))
