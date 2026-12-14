"""ガソリン需要の分析（記事「ガソリン消費はなぜ減ったのか」）。

data/ の保存済みファイルだけで動く。結果は results.txt と data/rolling.csv に書き出す。
必要なもの: pandas, numpy, statsmodels
"""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

H = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(H, "data")
out = []


def p(*s):
    line = " ".join(str(x) for x in s)
    print(line)
    out.append(line)


def tm(t):
    t = str(t)
    return pd.Timestamp(int(t[:4]), int(t[-2:]), 1)


# ---------------------------------------------------------------- 1. 月次データの組み立て
q = pd.read_csv(os.path.join(DATA, "fies_gas_q.csv"), dtype=str)
a = pd.read_csv(os.path.join(DATA, "fies_amt.csv"), dtype=str)
c = pd.read_csv(os.path.join(DATA, "cpi_m.csv"), dtype=str)
for d in (q, a, c):
    d["v"] = pd.to_numeric(d["v"], errors="coerce")
c = c[c.time.str[6:] != "0000"].copy()  # 年平均を除く
c["date"] = c.time.map(tm)
cp = c.pivot(index="date", columns="cat", values="v")
cp.columns = [{"1": "cpi", "0001": "cpi", "7301": "cpi_gas"}[str(x)] for x in cp.columns]


def monthly(df, hh):
    d = df[(df.hh == hh) & (df.time.str[6:] != "0000")].copy()
    d["date"] = d.time.map(tm)
    return d


qq = monthly(q, "03").set_index("date")["v"].rename("q")  # L/世帯/月
aa = monthly(a, "03").pivot(index="date", columns="cat", values="v")
aa = aa.rename(columns={"070230010": "gas_yen", "001100000": "cons", "000300000": "hhsize"})
df = pd.concat([qq, aa, cp], axis=1, sort=True).dropna().loc["2000":]
df.to_csv(os.path.join(DATA, "monthly.csv"))
p("月次データ", df.index.min().date(), "〜", df.index.max().date(), "N =", len(df))

d = pd.DataFrame(index=df.index)
d["lq"] = np.log(df.q)
d["lp"] = np.log(df.cpi_gas / df.cpi)   # 実質ガソリン価格
d["ly"] = np.log(df.cons / df.cpi)      # 実質消費支出（所得・活動量の代理）
d["t"] = np.arange(len(d)) / 12
mon = []
for m in range(2, 13):
    d[f"m{m}"] = (d.index.month == m).astype(int)
    mon.append(f"m{m}")
d["covid"] = ((d.index >= "2020-04-01") & (d.index <= "2020-05-01")).astype(int)
d["covid2"] = ((d.index >= "2020-04-01") & (d.index <= "2021-12-01")).astype(int)


def ols(y, X, data, lags=12):
    return sm.OLS(data[y], sm.add_constant(data[X]), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": lags})


def show(name, r, keys):
    p(f"--- {name}  N={int(r.nobs)}  R2={r.rsquared:.3f}")
    for k in keys:
        p(f"  {k:8s} {r.params[k]: .4f} (SE {r.bse[k]:.4f}, p={r.pvalues[k]:.3f})")


# ---------------------------------------------------------------- 2. 推計
# (A) 前年同月比（12か月対数差）モデル：季節性・トレンドを差分で除く
D = d[["lq", "lp", "ly"]].diff(12).add_prefix("d")
D["covid"] = d.covid
D["c2"] = ((d.index >= "2020-04-01") & (d.index <= "2021-05-01")).astype(int)
D["reb"] = ((d.index >= "2021-04-01") & (d.index <= "2022-05-01")).astype(int)
rA = ols("dlq", ["dlp", "dly", "covid", "c2", "reb"], D, 13)
show("A 前年比モデル（全期間）", rA, ["dlp", "dly"])
# 実質消費支出からガソリン支出を除いた仕様（説明変数に被説明変数の支出が混ざる影響の確認）
D["dlyx"] = np.log((df.cons - df.gas_yen) / (df.cpi / 100)).diff(12)
rAx = ols("dlq", ["dlp", "dlyx", "covid", "c2", "reb"], D, 13)
show("A-x 前年比モデル（消費支出からガソリン支出を除く）", rAx, ["dlp", "dlyx"])
for name, r in [("含む", rA), ("除く", rAx)]:
    lo, hi = r.conf_int().loc["dlp"]
    p(f"  価格弾力性（ガソリン支出を{name}） {r.params.dlp: .4f}  95%区間 [{lo: .3f}, {hi: .3f}]  p={r.pvalues.dlp:.3f}")
rA2 = ols("dlq", ["dlp", "dly"], D.loc[:"2019-12"], 13)
show("A' 前年比モデル（2019年まで）", rA2, ["dlp", "dly"])
D["dlp_up"] = D.dlp.clip(lower=0)
D["dlp_dn"] = D.dlp.clip(upper=0)
rA3 = ols("dlq", ["dlp_up", "dlp_dn", "dly", "covid", "c2", "reb"], D, 13)
show("A'' 非対称モデル", rA3, ["dlp_up", "dlp_dn", "dly"])

# (B) 水準＋線形トレンド（静学）
rB = ols("lq", ["lp", "ly", "t", "covid", "covid2"] + mon, d)
show("B 水準＋トレンド", rB, ["lp", "ly", "t"])
# (C) 部分調整（ラグ付き従属変数）
d["lq_1"] = d.lq.shift(1)
rC = ols("lq", ["lq_1", "lp", "ly", "t", "covid", "covid2"] + mon, d)
show("C 部分調整", rC, ["lq_1", "lp", "ly", "t"])
p(f"  長期 価格 {rC.params.lp / (1 - rC.params.lq_1): .3f}  所得 {rC.params.ly / (1 - rC.params.lq_1): .3f}")

# (D) 10年ローリング（前年比モデル）
roll = []
for end in range(2010, df.index.max().year + 1):
    s = D.loc[str(end - 9):str(end)].dropna()
    X = ["dlp", "dly"] + [k for k in ["covid", "c2", "reb"] if s[k].sum() > 0]
    r = ols("dlq", X, s, 13)
    roll.append((end, r.params.dlp, r.bse.dlp))
roll = pd.DataFrame(roll, columns=["end", "elasticity", "se"])
roll.to_csv(os.path.join(DATA, "rolling.csv"), index=False)
p("--- D ローリング（10年窓、終了年）")
for _, r in roll.iterrows():
    lo, hi = r.elasticity - 1.96 * r.se, r.elasticity + 1.96 * r.se
    p(f"  {int(r.end)} {r.elasticity: .3f} (SE {r.se:.3f})  95%区間 [{lo: .3f}, {hi: .3f}]{'  ゼロを含む' if hi > 0 else ''}")

# ---------------------------------------------------------------- 3. 2019→2024年の要因分解
A = d[["lq", "lp", "ly"]].groupby(d.index.year).mean()
ch = A.loc[2024] - A.loc[2019]
parts = {"実質価格": rA.params.dlp * ch.lp, "実質消費支出": rA.params.dly * ch.ly, "トレンド": rB.params.t * 5}
parts["残差"] = ch.lq - sum(parts.values())
p("--- 要因分解 2019→2024（対数差×100）  合計", round(ch.lq * 100, 1))
for k, v in parts.items():
    p(f"  {k} {v * 100: .1f}")
pd.Series(parts).mul(100).to_csv(os.path.join(DATA, "decomp.csv"), header=["log_pt"])
Y = df.groupby(df.index.year).agg(q=("q", "sum"), cpi=("cpi", "mean"), cpi_gas=("cpi_gas", "mean"))
p("--- 年間購入数量（L/世帯）", Y.q.loc[[2000, 2005, 2010, 2015, 2019, 2020, 2022, 2024, 2025]].round(0).to_dict())
p("  実質価格 2024/2019", round((Y.cpi_gas / Y.cpi).loc[2024] / (Y.cpi_gas / Y.cpi).loc[2019] * 100 - 100, 1), "%")

# ---------------------------------------------------------------- 4. 自動車燃料消費量調査（走行キロ×原単位）
m = pd.read_csv(os.path.join(DATA, "mlit_gasoline_total.csv"), index_col=0)
for a0, b0 in [(2017, 2019), (2019, 2024), (2019, 2025), (2024, 2025)]:
    fa, fb = m.loc[a0], m.loc[b0]
    p(f"--- 自動車燃料消費量調査 ガソリン {a0}→{b0}年度")
    p(f"  燃料 {(fb.fuel_kl / fa.fuel_kl - 1) * 100: .1f}%  走行キロ {(fb.vkt_1000km / fa.vkt_1000km - 1) * 100: .1f}%  "
      f"L/km {((fb.fuel_kl / fb.vkt_1000km) / (fa.fuel_kl / fa.vkt_1000km) - 1) * 100: .1f}%")
pp = pd.read_csv(os.path.join(DATA, "mlit_passenger.csv"), header=[0, 1], index_col=0)
F, K = pp["fuel_million_kl"], pp["vkt_billion_km"]
sh = K.div(K.sum(axis=1), axis=0)
u = F / K
tot = F.sum(axis=1) / K.sum(axis=1)
for a0, b0 in [(2017, 2019), (2019, 2024), (2019, 2025)]:
    mix = ((sh.loc[b0] - sh.loc[a0]) * (u.loc[a0] + u.loc[b0]) / 2).sum()
    within = ((u.loc[b0] - u.loc[a0]) * (sh.loc[a0] + sh.loc[b0]) / 2).sum()
    p(f"  自家用乗用車 L/km {a0}→{b0}: {(tot[b0] / tot[a0] - 1) * 100: .1f}%  構成変化 {mix / tot[a0] * 100: .1f}  車種内 {within / tot[a0] * 100: .1f}")
p("  HV走行キロのシェア", sh.HV.round(3).to_dict())

# ---------------------------------------------------------------- 5. SNA付表1の石油製品を CPI で実質化
# 内閣府「2024年度国民経済計算年次推計」付表1 国内家計最終消費支出（名目、暦年、10億円）
n19, n24 = 7877.6, 8511.1
ci = pd.read_csv(os.path.join(DATA, "cpi_annual_items.csv"), index_col=0)
ci.index = ci.index.astype(str).str.zfill(4)
r = ci.iloc[:, 1] / ci.iloc[:, 0]
pr = (2 * r["7301"] + r["3701"]) / 3  # ガソリン2：灯油1（仮定）
p(f"--- SNA 石油製品 名目 {(n24 / n19 - 1) * 100: .1f}%  価格 {(pr - 1) * 100: .1f}%  実質 {(n24 / pr / n19 - 1) * 100: .1f}%")

with open(os.path.join(H, "results.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
