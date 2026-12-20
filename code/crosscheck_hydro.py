import openpyxl, sys, csv, os, re, json

sys.stdout.reconfigure(encoding='utf-8')

RAW = os.environ.get('QHSI_RAW_DIR', os.path.join(os.getcwd(), 'raw_data'))
SRC = RAW
CAP = os.path.join(SRC, '1 源', '水电', '5 库容上下限、初始水位、死水位、发电效率、多年平均径流量-20260128-郭兴涛.xlsx')
DAT = os.environ.get('QHSI_PUBLIC_HYDRO_XLSX', os.path.join(RAW, 'Final_Hydro_Completed.xlsx'))
OUT = os.path.join(os.environ.get('QHSI_OUT_DIR', os.path.join(os.getcwd(), 'data_build')), 'hydro_asset_crosscheck.csv')

# --- 1) our cascade list (Sheet2 of the reservoir workbook) ---
wb = openpyxl.load_workbook(CAP, data_only=True)
ws = wb['Sheet2']
ours = []
for r in ws.iter_rows(min_row=2, values_only=True):
    if not r[0]:
        continue
    ours.append({'name': str(r[0]).strip(), 'loc': str(r[1]).strip(), 'cap': float(r[11]) if isinstance(r[11], (int, float)) else None})

# --- 2) dataset rows (whole file, then filter Qinghai by province OR by coordinate box) ---
wb2 = openpyxl.load_workbook(DAT, data_only=True, read_only=True)
ws2 = wb2.worksheets[0]
rows = list(ws2.iter_rows(values_only=True))[1:]

def in_qh_box(lat, lon):
    try:
        lat = float(lat); lon = float(lon)
    except Exception:
        return False
    return 30.0 <= lat <= 39.5 and 89.0 <= lon <= 103.5

ds = []
for r in rows:
    pid, name, a1, a2, lat, lon = r[0], r[1], r[2], r[3], r[4], r[5]
    prov_qh = 'inghai' in str(a1)
    box = in_qh_box(lat, lon)
    if prov_qh or box:
        ds.append({'id': pid, 'name': name, 'a1': a1, 'a2': a2, 'lat': lat, 'lon': lon,
                   'type': r[6], 'river': r[8], 'basin': r[9], 'start': r[10], 'cap': r[11],
                   'dam_h': r[12], 'area': r[13], 'vol': r[14], 'head': r[15], 'gen': r[16], 'status': r[17]})

# manual name map (our Chinese name -> dataset English name fragment)
NAME_MAP = {
    '黄河公司龙羊峡': 'Longyangxia', '黄河公司拉西瓦': 'Laxiwa', '黄河公司李家峡': 'Lijiaxia',
    '黄河公司公伯峡': 'Gongboxia', '黄河公司苏只': 'Suzhi', '黄河公司积石峡': 'Jishixia',
    '省投康扬': 'Kangyang', '大唐直岗拉卡': 'Zhiganglaka', '黄河公司班多': 'Banduo',
    '黄河公司纳子峡': 'Nazixia', '水电集团石头峡': 'Shitouxia', '省投清水湾': 'Qingshuiwan',
    '省投黄丰': 'Huangfeng', '国电投金沙峡': 'Jinshaxia', '国家能源集团江源': 'Jiangyuan',
    '海成青崖埂': 'Qingyageng', '富强尕孔': 'Gakong', '水电集团仙米': 'Xianmi',
    '电力物业仙米': 'Xianmi', '格曲河': 'Gequ', '水电集团查隆通': 'Chalongtong',
    '水电集团当卡': 'Dangka', '水电集团小干沟': 'Xiaogangou', '水电集团大干沟': 'Dagangou',
    '昆仑水电一线天': 'Yixiantian', '昆仑水电一线天二级': 'Yixiantian',
    '水电集团奈金河': 'Naijin', '水电集团万宝沟': 'Wanbaogou', '西饶': 'Xirao',
    '水电集团多龙滩': 'Duolongtan', '水电集团玉龙滩': 'Yulongtan', '俄傅图': 'Ebotu',
}

def cap_eq(a, b):
    try:
        return abs(float(a) - float(b)) <= max(0.6, 0.005 * float(a))
    except Exception:
        return False

recs = []
for o in ours:
    frag = NAME_MAP.get(o['name'])
    hit, how = None, ''
    if frag:
        cand = [d for d in ds if frag.lower() in str(d['name']).lower()]
        if o['cap'] is not None:
            cand2 = [d for d in cand if cap_eq(o['cap'], d['cap'])]
            if cand2:
                cand = cand2
        if cand:
            hit, how = cand[0], 'name'
    if hit is None and o['cap'] is not None:
        cand = [d for d in ds if cap_eq(o['cap'], d['cap']) and str(d['a1']).strip() == 'Qinghai']
        if len(cand) == 1:
            hit, how = cand[0], 'capacity'
        elif len(cand) > 1:
            hit, how = cand[0], 'capacity(ambiguous n=%d)' % len(cand)
    conf = {'name': 'verified(name)', '': 'none'}.get(how.split('(')[0] if how else '', 'candidate(capacity)')
    rec = {'cascade_name': o['name'], 'location': o['loc'], 'capacity_MW_ledger': o['cap'],
           'dataset_ID': hit['id'] if hit else '', 'dataset_name': hit['name'] if hit else '',
           'dataset_admin1': hit['a1'] if hit else '', 'dataset_admin2': hit['a2'] if hit else '',
           'lat': hit['lat'] if hit else '', 'lon': hit['lon'] if hit else '',
           'type': hit['type'] if hit else '', 'start_year': hit['start'] if hit else '',
           'capacity_MW_dataset': hit['cap'] if hit else '', 'dam_height_m': hit['dam_h'] if hit else '',
           'res_area_km2': hit['area'] if hit else '', 'res_vol_Mm3': hit['vol'] if hit else '',
           'head_m': hit['head'] if hit else '', 'status': hit['status'] if hit else '',
           'match_rule': how, 'confidence': conf if hit else 'none'}
    recs.append(rec)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
    w.writeheader()
    w.writerows(recs)

matched = [r for r in recs if r['dataset_ID']]
ver = [r for r in recs if r['confidence'].startswith('verified')]
ver.sort(key=lambda r: -(float(r['capacity_MW_ledger'] or 0)))
VOUT = OUT.replace('hydro_asset_crosscheck.csv', 'hydro_asset_metadata_verified.csv')
with open(VOUT, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
    w.writeheader()
    w.writerows(ver)
print('verified(name) matches = %d, capacity = %.1f MW' % (
    len(ver), sum(float(r['capacity_MW_ledger'] or 0) for r in ver)))
print('stations=%d matched=%d  capacity matched=%.1f MW of %.1f MW' % (
    len(recs), len(matched), sum(float(r['capacity_MW_ledger'] or 0) for r in matched),
    sum(float(r['capacity_MW_ledger'] or 0) for r in recs)))
for r in recs:
    print(r['cascade_name'], '|', r['capacity_MW_ledger'], '->', r['dataset_ID'], r['dataset_name'],
          '|', r['dataset_admin1'], r['dataset_admin2'], '|', r['lat'], r['lon'], '|', r['start_year'],
          '| dam', r['dam_height_m'], '| area', r['res_area_km2'], '| vol', r['res_vol_Mm3'],
          '| head', r['head_m'], '|', r['status'], '|', r['match_rule'])

# unmatched dataset-side Qinghai records (potential extra info)
used = {r['dataset_ID'] for r in matched}
extra = [d for d in ds if d['id'] not in used and str(d['a1']).strip() == 'Qinghai']
print('\n--- dataset Qinghai records not matched to a cascade entry: %d ---' % len(extra))
for d in sorted(extra, key=lambda x: -(x['cap'] if isinstance(x['cap'], (int, float)) else 0))[:40]:
    print(' ', d['id'], d['name'], d['a1'], d['a2'], d['cap'], d['start'], d['status'])
