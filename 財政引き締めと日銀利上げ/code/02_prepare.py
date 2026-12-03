"""
02_prepare.py -- transform raw quarterly data into analysis variables and condition indicators.
Output: dataset_quarterly.csv
"""
import os, numpy as np, pandas as pd
BASE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(BASE, "dataset_quarterly_raw.csv"), index_col=0)
d.index = pd.PeriodIndex(d.index, freq="Q")

# ---- logs / growth ----
d["ly"] = 100 * np.log(d["gdp"]); d["lc"] = 100 * np.log(d["cons"]); d["lp"] = 100 * np.log(d["cpi_core"])
d["dy"] = d["ly"].diff(); d["dc"] = d["lc"].diff(); d["dp"] = d["lp"].diff()
d["pi4"] = d["lp"] - d["lp"].shift(4)               # core CPI YoY (log %)
d["di"] = d["call"].diff()
d["dcsi"] = d["csi"].diff()
d["lnk"] = 100 * np.log(d["nikkei"]); d["lhp"] = 100 * np.log(d["house_real"])

# ---- fiscal: OECD EO119 underlying primary balance (% potential GDP) NLGXQA, 1985-; NLGXQ before ----
eo = pd.read_csv(os.path.join(BASE, "raw", "oecd_eo119_jpn_annual.csv")).pivot(
    index="TIME_PERIOD", columns="MEASURE", values="OBS_VALUE")
capb = eo["NLGXQA"].copy()
# 1980-84: no cyclically adjusted series -> splice changes of unadjusted primary balance (NLGXQ)
for y in range(1984, 1974, -1):
    capb.loc[y] = capb.loc[y + 1] - (eo.loc[y + 1, "NLGXQ"] - eo.loc[y, "NLGXQ"])
# 1998 one-off: assumption of JNR Settlement Corp. & National Forest debts (~5% of GDP capital transfer).
ONE_OFF_1998 = 5.0
capb.loc[1998] = capb.loc[1998] + ONE_OFF_1998
capb = capb.sort_index()
dcapb = capb.diff()                                   # annual change, pp of potential GDP
yrs = np.array([p.year for p in d.index])
d["capb"] = [capb.get(y, np.nan) for y in yrs]
d["dcapb_yr"] = [dcapb.get(y, np.nan) for y in yrs]
d["FC"] = (d["dcapb_yr"] >= 0.5).astype(float)        # consolidation year (all 4 quarters)
d["FC10"] = (d["dcapb_yr"] >= 1.0).astype(float)
d["FC0"] = (d["dcapb_yr"] > 0.0).astype(float)
d.loc[d["dcapb_yr"].isna(), ["FC", "FC10", "FC0"]] = np.nan
q = np.array([p.quarter for p in d.index])
d["fimp"] = np.where(q == 1, d["dcapb_yr"], 0.0)      # fiscal impulse dated in Q1 of the calendar year
d["fimp_d"] = np.where(q == 1, d["FC"], 0.0)
d["capb_proj"] = (yrs >= 2026).astype(int)            # EO119 2026-27 are projections

# ---- BOJ tightening dates (data-derived: discount/basic-loan-rate increases; plus call-rate jumps 2000/8, 2024/3) ----
dr = pd.read_csv(os.path.join(BASE, "raw", "boj_discount_rate_monthly.csv"), index_col=0).iloc[:, 0]
dr.index = pd.PeriodIndex(pd.to_datetime(dr.index.astype(str), format="%Y%m"), freq="M")
hike_m = list(dr.index[dr.diff() > 0])
hike_m += [pd.Period("2000-08", "M"), pd.Period("2024-03", "M")]   # ZIRP exit 2000/8; NIRP exit 2024/3 (call rate jump)
hike_m = sorted(set(hike_m))
hq = pd.Series(0.0, index=d.index)
for m in hike_m:
    p = m.asfreq("Q")
    if p in hq.index: hq[p] = 1.0
d["hike"] = hq
d["H4"] = d["hike"].rolling(4, min_periods=1).max()  # hike within last 4 quarters (incl. current)

# ---- consumer confidence deterioration & saving-rate rise ----
d["dcsi4"] = d["csi"] - d["csi"].shift(4)
d["CC"] = (d["dcsi4"] <= -2.0).astype(float)          # CSI down >=2 pts y/y
d["sav4"] = d["saving"].rolling(4).mean()
d["dsav4"] = d["sav4"] - d["sav4"].shift(4)
d["SR"] = (d["dsav4"] >= 1.0).astype(float)           # 4q-avg saving rate up >=1pp y/y
for c, src in [("CC", "dcsi4"), ("SR", "dsav4")]:
    d.loc[d[src].isna(), c] = np.nan
d["DT"] = d["H4"] * d["FC"]                           # double tightening
d["LC"] = ((d["CC"] == 1) | (d["SR"] == 1)).astype(float)
d["N4"] = d[["H4", "FC", "CC", "SR"]].sum(axis=1, min_count=4)

# ---- dummies ----
d["ctax"] = 0.0
for p in ["1989Q2", "1997Q2", "2014Q2", "2019Q4"]:
    d.loc[pd.Period(p, "Q"), "ctax"] = 1.0
d["ctax_win"] = d["ctax"].rolling(4, min_periods=1).max()  # YoY CPI affected for 4 quarters
d["covid"] = 0.0
for p in ["2020Q2", "2020Q3"]:
    d.loc[pd.Period(p, "Q"), "covid"] = 1.0
for k in [2, 3, 4]:
    d[f"q{k}"] = (q == k).astype(float)

# ---- recession: ESRI reference dates (peaks/troughs, quarters) ----
peaks = ["1980Q1", "1985Q2", "1991Q1", "1997Q2", "2000Q4", "2008Q1", "2012Q1", "2018Q4"]
troughs = ["1983Q1", "1986Q4", "1993Q4", "1999Q1", "2002Q1", "2009Q1", "2012Q4", "2020Q2"]
d["peak"] = 0.0; d["rec"] = 0.0
for pk, tr in zip(peaks, troughs):
    pk, tr = pd.Period(pk, "Q"), pd.Period(tr, "Q")
    if pk in d.index: d.loc[pk, "peak"] = 1.0
    d.loc[(d.index > pk) & (d.index <= tr), "rec"] = 1.0
d.loc[d.index > pd.Period("2020Q2", "Q"), "rec"] = np.nan   # not yet determined after last trough
d.to_csv(os.path.join(BASE, "dataset_quarterly.csv"))
pd.Series({"hike_months": [str(m) for m in hike_m]}).to_json(os.path.join(BASE, "hike_months.json"))
print("hike months:", [str(m) for m in hike_m])
print(d[["H4", "FC", "CC", "SR", "DT", "N4"]].describe().T)
print(pd.DataFrame({"capb": capb, "dcapb": dcapb}).loc[1980:].round(2).T.to_string())
print("FC years:", [y for y in dcapb.index if dcapb[y] >= 0.5 and y >= 1980])
print(d.loc[d.DT == 1].index.astype(str).tolist())
