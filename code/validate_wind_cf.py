import csv, os, sys, openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.stdout.reconfigure(encoding='utf-8')

RAW = os.environ.get('QHSI_RAW_DIR', os.path.join(os.getcwd(), 'raw_data'))
OUT = os.environ.get('QHSI_OUT_DIR', os.path.join(os.getcwd(), 'data_build'))
INV = os.path.join(RAW, '输入数据清单.xlsx')
ZONES = ['西宁', '海东', '黄化', '海北', '海南', '海西', '果洛', '玉树']

# --- ledger node-level CF (2025-2027 series) ---
wb = openpyxl.load_workbook(INV, data_only=True)
ws = wb['风电节点']
led = {z: {'cap': 0.0, 'en': 0.0} for z in ZONES}
for r in ws.iter_rows(min_row=4, values_only=True):
    if r[0] is None:
        continue
    z = str(r[2]).strip()
    led[z]['cap'] += float(r[7])
    led[z]['en'] += float(r[8])

# --- our reconstructed zone CF (2023 met-based) ---
pu = {z: [] for z in ZONES}
with open(os.path.join(OUT, 'renewable_zone_pu_2023.csv'), encoding='utf-8-sig') as f:
    rd = csv.DictReader(f)
    for row in rd:
        for z in ZONES:
            pu[z].append(float(row['wind_pu_' + z]))

cap = {}
with open(os.path.join(OUT, 'zone_capacity.csv'), encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        cap[row['zone']] = float(row['wind_capacity_MW'])

rows = []
for z in ZONES:
    cf_led = led[z]['en'] / (led[z]['cap'] * 17544) if led[z]['cap'] else float('nan')
    cf_rec = sum(pu[z]) / len(pu[z])
    rows.append({'zone': z,
                 'ledger_capacity_MW': round(led[z]['cap'], 2),
                 'ledger_annual_GWh': round(led[z]['en'] / 1e3, 1),
                 'ledger_CF': round(cf_led, 4),
                 'recon_capacity_MW': round(cap.get(z, 0.0), 2),
                 'recon_annual_GWh': round(sum(pu[z]) * cap.get(z, 0.0) / 1e3, 1),
                 'recon_CF': round(cf_rec, 4),
                 'ratio_recon_over_ledger': round(cf_rec / cf_led, 3) if cf_led else ''})

p = os.path.join(OUT, 'wind_cf_validation.csv')
with open(p, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print('%-4s %10s %10s %8s %10s %10s %8s %8s' % ('zone', 'led_cap', 'led_GWh', 'led_CF', 'rec_cap', 'rec_GWh', 'rec_CF', 'ratio'))
for r in rows:
    print('%-4s %10.1f %10.1f %8.4f %10.1f %10.1f %8.4f %8s' % (
        r['zone'], r['ledger_capacity_MW'], r['ledger_annual_GWh'], r['ledger_CF'],
        r['recon_capacity_MW'], r['recon_annual_GWh'], r['recon_CF'], r['ratio_recon_over_ledger']))
