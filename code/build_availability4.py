import os, re, csv, math, json
import openpyxl

RAW = os.environ.get("QHSI_RAW_DIR", os.path.join(os.getcwd(), "raw_data"))
SRC = os.path.join(RAW, "1 源", "气象与新能源数据")
WPAIR = os.path.join(SRC, "风电场气象及功率")
PPAIR = os.path.join(SRC, "光伏站气象及功率")
OUT = os.environ.get("QHSI_OUT_DIR", os.path.join(os.getcwd(), "data_build"))
BAD = -99.0
HOURS = 8760
ZONES = ["西宁", "海东", "黄化", "海北", "海南", "海西", "果洛", "玉树"]
NMAX = 70177

def bad(v):
    if v is None: return True
    try: f = float(v)
    except (TypeError, ValueError): return True
    return abs(f - BAD) < 1e-6

def cap_of(fn):
    m = re.search(r"capacity-(\d+)MW", fn)
    return float(m.group(1)) if m else None

# ---------- 1. 质量筛选：标签容量与实测峰值是否一致 ----------
def scan(d, gcol, pcol):
    out = []
    for fn in sorted(os.listdir(d)):
        cap = cap_of(fn)
        if cap is None: continue
        wb = openpyxl.load_workbook(os.path.join(d, fn), read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        n = 0; sp = 0.0; pmx = 0.0; sg = 0.0
        for row in ws.iter_rows(min_row=2, max_row=NMAX, min_col=min(gcol,pcol), max_col=max(gcol,pcol), values_only=True):
            g = row[gcol-min(gcol,pcol)]; p = row[pcol-min(gcol,pcol)]
            if bad(g) or bad(p): continue
            g = float(g); p = float(p); n += 1; sp += p; sg += g; pmx = max(pmx, p)
        wb.close()
        out.append({"file": fn, "cap": cap, "n": n, "meanP": sp/n if n else 0.0,
                    "maxPU": pmx/cap, "CF": (sp/n)/cap if n else 0.0, "meanG": sg/n if n else 0.0})
    return out

winfo = scan(WPAIR, 8, 13)
pinfo = scan(PPAIR, 2, 7)
print("[quality] wind paired sites:")
for x in winfo:
    print("   %-46s cap=%4.0f CF=%.3f maxPU=%.3f meanDriver=%.2f" % (x["file"][:46], x["cap"], x["CF"], x["maxPU"], x["meanG"]))
print("[quality] pv paired sites:")
for x in pinfo:
    print("   %-46s cap=%4.0f CF=%.3f maxPU=%.3f meanDriver=%.1f" % (x["file"][:46], x["cap"], x["CF"], x["maxPU"], x["meanG"]))

w_ok = [x for x in winfo if 0.85 <= x["maxPU"] <= 1.05]
p_ok = [x for x in pinfo if 0.85 <= x["maxPU"] <= 1.05]
print("[quality] reliable wind sites=%d/%d, pv sites=%d/%d" % (len(w_ok), len(winfo), len(p_ok), len(pinfo)))

# ---------- 2. 光伏标准模型：仅用可靠站点拟合 k 与 gamma ----------
G_STC, NOCT = 1000.0, 45.0
pairs = []
for x in p_ok:
    wb = openpyxl.load_workbook(os.path.join(PPAIR, x["file"]), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    for row in ws.iter_rows(min_row=2, max_row=NMAX, min_col=2, max_col=7, values_only=True):
        g, t, pw = row[0], row[3], row[5]
        if bad(g) or bad(t) or bad(pw): continue
        pu = float(pw)/x["cap"]
        if pu < -0.02 or pu > 1.05: continue
        pairs.append((float(g), float(t), pu))
    wb.close()
print("[pv] calibration records=%d" % len(pairs), flush=True)

best = None
for gi in range(-60, 21, 2):
    gam = gi/10000.0
    num = den = 0.0
    for g, t, pu in pairs:
        tc = t + (NOCT-20.0)/800.0*g
        xv = (g/G_STC)*(1.0+gam*(tc-25.0))
        num += xv*pu; den += xv*xv
    k = num/den if den else 0.0
    err = sum((k*(g/G_STC)*(1.0+gam*((t+(NOCT-20.0)/800.0*g)-25.0)) - pu)**2 for g, t, pu in pairs)
    if best is None or err < best[0]: best = (err, gam, k)
err, gamma, k = best
mu = sum(p[2] for p in pairs)/len(pairs)
r2 = 1.0 - err/sum((p[2]-mu)**2 for p in pairs)
print("[pv model] gamma=%.4f k=%.4f RMSE=%.4f R2=%.4f mean_pu=%.4f" % (gamma, k, math.sqrt(err/len(pairs)), r2, mu))

# ---------- 3. 风电功率曲线：仅用可靠站点 ----------
V_BIN, V_MAX = 0.5, 30.0
nb = int(V_MAX/V_BIN)+1
wsum, wcnt = [0.0]*nb, [0]*nb
for x in w_ok:
    wb = openpyxl.load_workbook(os.path.join(WPAIR, x["file"]), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    for row in ws.iter_rows(min_row=2, max_row=NMAX, min_col=8, max_col=13, values_only=True):
        v, pw = row[0], row[5]
        if bad(v) or bad(pw): continue
        v = float(v); pu = float(pw)/x["cap"]
        if pu < -0.02 or pu > 1.05 or v < 0 or v > V_MAX: continue
        b = min(int(v/V_BIN), nb-1)
        wsum[b] += pu; wcnt[b] += 1
    wb.close()
mono, run = [], 0.0
for i in range(nb):
    if wcnt[i] >= 30:
        run = max(run, wsum[i]/wcnt[i])
        mono.append([(i+0.5)*V_BIN, run])
w_top = max(p for _, p in mono)
curve = [[v, min(p/w_top, 1.0)] for v, p in mono]
print("[wind model] reliable sites=%d plateau_raw=%.4f bins=%d" % (len(w_ok), w_top, len(curve)))

def f_wind(v):
    if v is None or v != v or v < 0: return 0.0
    if v < 3.0: return 0.0
    if v >= curve[-1][0]: return curve[-1][1]
    for i in range(1, len(curve)):
        if v <= curve[i][0]:
            v0, p0 = curve[i-1]; v1, p1 = curve[i]
            return p0 if v1 == v0 else p0 + (p1-p0)*(v-v0)/(v1-v0)
    return curve[-1][1]

def f_pv(g, t):
    if g is None or g != g or g <= 0: return 0.0
    if t is None or t != t: t = 10.0
    tc = t + (NOCT-20.0)/800.0*g
    return max(0.0, min(1.0, (g/G_STC)*(1.0+gamma*(tc-25.0))))

# ---------- 4. 2023 年可用出力 ----------
drv = {}; cols = []
with open(os.path.join(OUT, "drivers_2023_hourly.csv"), encoding="utf-8-sig") as f:
    rd = csv.reader(f); hdr = next(rd); cols = hdr[1:]
    for row in rd: drv[row[0]] = [float(x) if x != "" else None for x in row[1:]]
idx = {c: i for i, c in enumerate(cols)}
hours = list(drv.keys())
zmap = {}
with open(os.path.join(OUT, "site_zone_mapping.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f): zmap[(r["tech"], r["site_id"])] = r["zone"]
w_sites = sorted({k[1] for k in zmap if k[0] == "wind"})
p_sites = sorted({k[1] for k in zmap if k[0] == "pv"})

acc_w = {z: [0.0]*HOURS for z in ZONES}; cnt_w = {z: [0]*HOURS for z in ZONES}
acc_p = {z: [0.0]*HOURS for z in ZONES}; cnt_p = {z: [0]*HOURS for z in ZONES}
for s in w_sites:
    z = zmap[("wind", s)]; c1 = idx[s + "_WS110"]
    for h, ts in enumerate(hours):
        v = drv[ts][c1]
        if v is None: continue
        acc_w[z][h] += f_wind(v); cnt_w[z][h] += 1
for s in p_sites:
    z = zmap[("pv", s)]; c1, c2 = idx[s + "_IRR"], idx[s + "_T2M"]
    for h, ts in enumerate(hours):
        g = drv[ts][c1]
        if g is None: continue
        acc_p[z][h] += f_pv(g, drv[ts][c2]); cnt_p[z][h] += 1
print("[convert] done", flush=True)

# ---------- 5. 缺站点区域的邻近替代 ----------
CENT = {"西宁": (36.62,101.78), "海东": (36.50,102.10), "黄化": (35.52,102.02),
        "海北": (36.90,100.90), "海南": (36.28,100.62), "海西": (37.37,97.37),
        "果洛": (34.48,100.24), "玉树": (33.00,97.01)}
have = [z for z in ZONES if sum(cnt_w[z]) > 0]
proxy = {}
for z in ZONES:
    if sum(cnt_w[z]) > 0: continue
    best, bd = None, 1e18
    for z2 in have:
        d = (CENT[z][0]-CENT[z2][0])**2 + (CENT[z][1]-CENT[z2][1])**2
        if d < bd: bd, best = d, z2
    proxy[z] = best; acc_w[z] = list(acc_w[best]); cnt_w[z] = list(cnt_w[best])

cap = {}
with open(os.path.join(OUT, "zone_capacity.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f): cap[r["zone"]] = (float(r["wind_capacity_MW"]), float(r["pv_capacity_MW"]))

f1 = open(os.path.join(OUT, "renewable_zone_pu_2023.csv"), "w", newline="", encoding="utf-8-sig")
f2 = open(os.path.join(OUT, "renewable_zone_available_MW_2023.csv"), "w", newline="", encoding="utf-8-sig")
w1, w2 = csv.writer(f1), csv.writer(f2)
w1.writerow(["timestamp"] + [c for z in ZONES for c in ("wind_pu_"+z, "pv_pu_"+z)])
w2.writerow(["timestamp"] + [c for z in ZONES for c in ("wind_avail_MW_"+z, "pv_avail_MW_"+z)])
cfw = {z: 0.0 for z in ZONES}; cfp = {z: 0.0 for z in ZONES}
for h, ts in enumerate(hours):
    r1, r2 = [ts], [ts]
    for z in ZONES:
        vw = acc_w[z][h]/cnt_w[z][h] if cnt_w[z][h] else 0.0
        vp = acc_p[z][h]/cnt_p[z][h] if cnt_p[z][h] else 0.0
        cfw[z] += vw; cfp[z] += vp
        r1 += [round(vw, 6), round(vp, 6)]
        r2 += [round(vw*cap[z][0], 3), round(vp*cap[z][1], 3)]
    w1.writerow(r1); w2.writerow(r2)
f1.close(); f2.close()

json.dump({"pv_gamma": gamma, "pv_k": k, "pv_R2": r2, "pv_sites_used": [x["file"] for x in p_ok],
           "wind_sites_used": [x["file"] for x in w_ok], "wind_plateau_raw": w_top,
           "wind_proxy": proxy, "quality_rule": "paired sites with max per-unit output in [0.85,1.05]"},
          open(os.path.join(OUT, "model_calibration.json"), "w"), ensure_ascii=False, indent=1)

print("[result] zone | wind_CF | pv_CF | wind_MW | pv_MW | wind_TWh | pv_TWh")
tw = tp = 0.0
for z in ZONES:
    cw = cfw[z]/HOURS; cp = cfp[z]/HOURS
    ew = cw*cap[z][0]*HOURS/1e6; ep = cp*cap[z][1]*HOURS/1e6
    tw += ew; tp += ep
    print("  %-4s | %.4f | %.4f | %7.1f | %8.1f | %6.2f | %6.2f" % (z, cw, cp, cap[z][0], cap[z][1], ew, ep))
print("[result] total wind=%.1f TWh/yr pv=%.1f TWh/yr" % (tw, tp))

