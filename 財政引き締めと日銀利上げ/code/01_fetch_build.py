"""
01_fetch_build.py  --  Build quarterly Japan macro dataset 1980Q1-2026Q3
Sources (all fetched live, see econometrics.md for URLs):
  ESRI QE (2020 base, 1994Q1-), ESRI 2015-base retroactive series (1980Q1-1993Q4),
  ESRI household saving rate quarterly (1994Q1-), ESRI consumer confidence (CSI, CI file L6),
  e-Stat CPI core (0003427113, 0161), BOJ call rates (FM02), OECD EO119 (fiscal, saving ratio),
  FRED (unemployment, Nikkei, BIS residential property prices), MOF JGB yields.
"""
import sys, io, time, json, os
import numpy as np, pandas as pd, requests

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw"); os.makedirs(RAW, exist_ok=True)
SK = os.environ.get("SKILLS_DIR", ".")  # esri-data スキルのあるフォルダ
sys.path.insert(0, SK + "/esri-data")
from scripts.esri_data import get_qe_df, get_consumer_sentiment, parse_qe_column, get_latest_qe_info

FRED_KEY = os.environ.get("FRED_API_KEY", "")
UA = {"User-Agent": "research-script/1.0"}

def qidx(df, datecol="date"):
    s = pd.PeriodIndex(pd.to_datetime(df[datecol]), freq="Q")
    return s

# ---------------- 1. GDP & consumption ----------------
qe_info = get_latest_qe_info()
qe = get_qe_df("gaku-jk")                      # real SA, chained 2020 yen, 1994Q1-
qe.index = qidx(qe)
qe = qe[["GDP", "PrivateConsumption"]]
qe.to_csv(os.path.join(RAW, "esri_qe_real_sa.csv"))

url_retro = "https://www.esri.cao.go.jp/jp/sna/data/data_list/h27_retroactive/tables/gaku-jk_2780.csv"
r = requests.get(url_retro, headers=UA, timeout=60); r.raise_for_status()
open(os.path.join(RAW, "esri_retro_gaku-jk_2780.csv"), "wb").write(r.content)
raw = pd.read_csv(io.BytesIO(r.content), header=None, encoding="cp932")
retro = {}
for lab, name in [("GDP", "GDP"), ("民間最終消費支出", "PrivateConsumption")]:
    s = parse_qe_column(raw, lab)
    s.index = pd.PeriodIndex(pd.to_datetime(s["date"]), freq="Q")
    retro[name] = s["value"].astype(float)
retro = pd.DataFrame(retro)
retro.to_csv(os.path.join(RAW, "esri_retro_1980_real_sa.csv"))
# splice: use growth rates of retro (2015 base) before 1994Q1, levels of 2020-base QE after
gdp = pd.DataFrame(index=pd.period_range("1980Q1", qe.index.max(), freq="Q"))
for c in ["GDP", "PrivateConsumption"]:
    lv = qe[c].reindex(gdp.index)
    rr = retro[c].reindex(gdp.index)
    first = qe.index.min()  # 1994Q1
    # retro also covers 1994Q1+ ; ratio at 1994Q1
    ratio = qe.loc[first, c] / rr.loc[first] if not np.isnan(rr.loc[first]) else None
    if ratio is None:  # retro ends 1993Q4 -> use 1993Q4->1994Q1 growth from retro? fall back to level ratio at 1993Q4 using QE growth
        raise RuntimeError("retro series lacks 1994Q1 overlap")
    pre = rr[rr.index < first] * ratio
    lv[pre.index] = pre
    gdp[c] = lv

# ---------------- 2. CPI core (e-Stat) ----------------
cpi = pd.read_csv(os.path.join(RAW, "cpi_core_idx.csv"), dtype=str, encoding="utf-8-sig")
cpi = cpi[cpi["cat01_code"] == "0161"].copy()
cpi = cpi[cpi["time_name"].str.contains("月")]
cpi["date"] = pd.to_datetime(cpi["time_name"].str.replace("年", "-").str.replace("月", ""), format="%Y-%m")
cpi["value"] = pd.to_numeric(cpi["value"], errors="coerce")
cpim = cpi.set_index("date")["value"].sort_index()
cpiq = cpim.groupby(pd.PeriodIndex(cpim.index, freq="Q")).mean()
# seasonal adjust core CPI with simple X-13-free method: ratio to centered moving average? Use YoY (4q log diff) in analyses -> no SA needed

# ---------------- 3. BOJ call rates ----------------
def boj(db, code, start="195001"):
    u = f"https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db={db}&code={code}&startDate={start}"
    d = requests.get(u, headers=UA, timeout=60).json()
    time.sleep(1.5)
    out = {}
    for s in d["RESULTSET"]:
        v = s["VALUES"]
        out[s["SERIES_CODE"]] = pd.Series(v["VALUES"], index=v["SURVEY_DATES"])
    return out, u
bo, boj_url = boj("FM02", "STRACLUCON,STRACLCOON", "196001")
call = pd.DataFrame(bo)
call.index = pd.PeriodIndex(pd.to_datetime(call.index.astype(str), format="%Y%m"), freq="M")
call = call.apply(pd.to_numeric, errors="coerce")
call.to_csv(os.path.join(RAW, "boj_call_monthly.csv"))
callm = call["STRACLUCON"].combine_first(call["STRACLCOON"])  # uncollat O/N from 1985/7, collateralized before
callq = callm.groupby(callm.index.asfreq("Q")).mean()
callq_end = callm.groupby(callm.index.asfreq("Q")).last()

# ---------------- 4. Consumer confidence (ESRI) ----------------
csi = get_consumer_sentiment()
csi.to_csv(os.path.join(RAW, "esri_csi_monthly.csv"), index=False)
csis = csi.set_index(pd.PeriodIndex(pd.to_datetime(csi["date"]), freq="M"))["CSI"].astype(float)
csiq = csis.groupby(csis.index.asfreq("Q")).mean()

# ---------------- 5. Household saving rate ----------------
k = pd.read_excel(os.path.join(RAW, "kakei_26q2.xlsx"), "季調系列 Seasonally adjusted series", header=None)
rows = k.iloc[8:, [0, 13]].copy(); rows.columns = ["lab", "sr"]
rows = rows[rows["sr"].apply(lambda x: isinstance(x, (int, float)) and not pd.isna(x))]
rows = rows.iloc[: len(rows)]
n = len(rows)
idx = pd.period_range("1994Q1", periods=n, freq="Q")
srq = pd.Series(rows["sr"].astype(float).values, index=idx)
srq.to_csv(os.path.join(RAW, "esri_saving_rate_q.csv"))

# ---------------- 6. OECD Economic Outlook (annual) ----------------
eo_url = ("https://sdmx.oecd.org/public/rest/data/OECD.ECO.MAD,DSD_EO@DF_EO,/"
          "JPN.NLGQ+NLGQA+NLGXQA+NLGXQ+SRATIO+GGFLQ.A?startPeriod=1975&format=csvfilewithlabels")
r = requests.get(eo_url, headers=UA, timeout=120); r.raise_for_status()
open(os.path.join(RAW, "oecd_eo119_jpn_annual.csv"), "wb").write(r.content)
eo = pd.read_csv(io.BytesIO(r.content)).pivot(index="TIME_PERIOD", columns="MEASURE", values="OBS_VALUE")

# ---------------- 7. FRED ----------------
def fred(sid):
    u = f"https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={FRED_KEY}&file_type=json"
    d = requests.get(u, timeout=60).json()["observations"]
    s = pd.Series({o["date"]: o["value"] for o in d}); s.index = pd.to_datetime(s.index)
    s = pd.to_numeric(s, errors="coerce"); time.sleep(0.5)
    s.to_csv(os.path.join(RAW, f"fred_{sid}.csv"))
    return s
ur = fred("LRUNTTTTJPQ156S"); urq = ur.groupby(pd.PeriodIndex(ur.index, freq="Q")).mean()
nk = fred("NIKKEI225"); nkq = nk.groupby(pd.PeriodIndex(nk.index, freq="Q")).mean()
hp = fred("QJPR628BIS"); hpq = hp.groupby(pd.PeriodIndex(hp.index, freq="Q")).mean()

# ---------------- 8. MOF JGB yields (robustness policy indicator) ----------------
mof_url = "https://www.mof.go.jp/jgbs/reference/interest_rate/data/jgbcm_all.csv"
r = requests.get(mof_url, headers=UA, timeout=60); r.raise_for_status()
open(os.path.join(RAW, "mof_jgbcm_all.csv"), "wb").write(r.content)
j = pd.read_csv(io.BytesIO(r.content), encoding="cp932", skiprows=1)
j = j.rename(columns={j.columns[0]: "date"})
def wareki(s):
    era = {"S": 1925, "H": 1988, "R": 2018}
    s = str(s)
    try:
        y, m, d = s[1:].split(".")
        return pd.Timestamp(era[s[0]] + int(y), int(m), int(d))
    except Exception:
        return pd.NaT
j["date"] = j["date"].map(wareki)
j = j.dropna(subset=["date"]).set_index("date")
j = j.apply(pd.to_numeric, errors="coerce")
jq = j.groupby(pd.PeriodIndex(j.index, freq="Q")).mean()
jgb2 = jq["2年"] if "2年" in jq else jq.iloc[:, 1]
jgb10 = jq["10年"] if "10年" in jq else None

# ---------------- assemble ----------------
Q = pd.period_range("1980Q1", "2026Q3", freq="Q")
df = pd.DataFrame(index=Q)
df["gdp"] = gdp["GDP"]; df["cons"] = gdp["PrivateConsumption"]
df["cpi_core"] = cpiq
df["call"] = callq; df["call_end"] = callq_end
df["csi"] = csiq
df["saving_q"] = srq
df["unemp"] = urq
df["nikkei"] = nkq
df["house_real"] = hpq
df["jgb2"] = jgb2; df["jgb10"] = jgb10
# annual EO -> quarterly (step: each quarter of year y gets the year-y value); also linear interpolation version
for m in ["NLGQ", "NLGXQ", "NLGQA", "NLGXQA", "SRATIO", "GGFLQ"]:
    a = eo[m]; a.index = a.index.astype(int)
    df[m + "_step"] = [a.get(p.year, np.nan) for p in Q]
    # linear interpolation, annual value anchored at Q2/Q3 midpoint
    pts = pd.Series(a.values, index=[pd.Period(f"{y}Q2", "Q") for y in a.index])
    tmp = pd.Series(np.nan, index=pd.period_range("1975Q1", "2027Q4", freq="Q"))
    tmp.loc[pts.index] = pts.values
    tmp = tmp.astype(float).interpolate(limit_area="inside")
    df[m + "_lin"] = tmp.reindex(Q).values
# household saving: quarterly ESRI from 1994, OECD EO annual (step) spliced before
df["saving"] = df["saving_q"]
pre = df.index < pd.Period("1994Q1", "Q")
# level-adjust EO annual to ESRI using 1994-1998 overlap average gap
sr_ann = df["saving_q"].groupby(df.index.year).mean()
gap = (sr_ann.loc[1994:1998] - df["SRATIO_step"].groupby(df.index.year).first().loc[1994:1998]).mean()
df.loc[pre, "saving"] = df.loc[pre, "SRATIO_lin"] + gap
df.attrs["saving_gap"] = gap
df.to_csv(os.path.join(BASE, "dataset_quarterly_raw.csv"))
meta = {"qe": qe_info["label"], "qe_url": qe_info["menu_url"], "boj_url": boj_url, "eo_url": eo_url,
        "retro_url": url_retro, "mof_url": mof_url, "saving_gap_EO_to_ESRI": float(gap)}
json.dump(meta, open(os.path.join(BASE, "dataset_meta.json"), "w"), ensure_ascii=False, indent=1)
print(meta)
print(df.describe().T[["count", "mean", "min", "max"]])
print(df.tail(6).T)
