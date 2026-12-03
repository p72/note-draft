"""
04_var_probit_events.py -- (1) overview chart, (2) recursive VAR + confidence-regime VARs,
(3) probit for recession onset within 4/8 quarters, (4) event-study table and chart.
"""
import os, warnings, numpy as np, pandas as pd, statsmodels.api as sm
from statsmodels.tsa.api import VAR
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
BASE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(BASE, "out")
d = pd.read_csv(os.path.join(BASE, "dataset_quarterly_lp.csv"), index_col=0)
d.index = pd.PeriodIndex(d.index, freq="Q")
rng = np.random.default_rng(0)

# quarterly CAPB: annual (1998 one-off adjusted, see 02_prepare.py) linearly interpolated, anchored at Q2
ann = d.groupby(d.index.year)["capb"].first()
tmp = pd.Series(np.nan, index=d.index)
for y, v in ann.items():
    p = pd.Period(f"{y}Q2", "Q")
    if p in tmp.index: tmp[p] = v
d["capb_q"] = tmp.interpolate(limit_direction="both")

# ---------------- (1) overview chart ----------------
def shade(ax):
    for pk, tr in zip(["1980Q1", "1985Q2", "1991Q1", "1997Q2", "2000Q4", "2008Q1", "2012Q1", "2018Q4"],
                      ["1983Q1", "1986Q4", "1993Q4", "1999Q1", "2002Q1", "2009Q1", "2012Q4", "2020Q2"]):
        ax.axvspan(pd.Period(pk, "Q").to_timestamp(), pd.Period(tr, "Q").to_timestamp(), color="grey", alpha=0.18, lw=0)
x = d.index.to_timestamp()
fig, ax = plt.subplots(5, 1, figsize=(12, 13), sharex=True)
ax[0].plot(x, d["call"], label="コールレート(%)"); ax[0].plot(x, d["jgb2"], label="2年国債(%)", alpha=.7)
for m in d.index[d["hike"] == 1]: ax[0].axvline(m.to_timestamp(), color="C3", lw=.8, alpha=.6)
ax[0].legend(fontsize=8); ax[0].set_title("政策金利（赤線=利上げ四半期）", fontsize=10)
ax[1].plot(x, d["capb_q"], color="C1"); ax[1].bar(x, d["FC"].fillna(0) * 2, width=80, color="C1", alpha=.25, bottom=-9)
ax[1].set_title("OECD 基礎的財政収支（景気調整, %潜在GDP; 1998一時要因調整）／帯=改善年(ΔCAPB≥0.5)", fontsize=10)
ax[2].plot(x, d["saving"], color="C2"); ax[2].set_title("家計貯蓄率（%; 1994Q1–ESRI四半期, それ以前OECD年次を補間・水準調整）", fontsize=10)
ax[3].plot(x, d["csi"], color="C0"); ax[3].set_title("消費者態度指数（ESRI, 四半期平均）", fontsize=10)
ax[4].plot(x, d["ly"] - d["ly"].shift(4), color="k"); ax[4].axhline(0, color="k", lw=.6)
ax[4].set_title("実質GDP 前年比(%)", fontsize=10)
for a in ax: shade(a)
fig.suptitle("日本: 4条件と景気（灰色=内閣府景気後退期）", fontsize=12); fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_overview.png"), dpi=120); plt.close(fig)

# ---------------- (2) VAR ----------------
d["gq"] = 4 * d["dy"]                         # annualized q/q real GDP growth
V = ["capb_q", "gq", "pi4", "csi", "call"]    # Cholesky: fiscal -> GDP -> CPI -> confidence -> rate
LAB = {"capb_q": "CAPB(%GDP)", "gq": "GDP成長率(年率%)", "pi4": "コアCPI前年比(%)", "csi": "消費者態度指数", "call": "コールレート(%)"}
exo = d[["covid", "ctax_win"]]
smp = slice("1981Q1", "2026Q3")
Y = d.loc[smp, V].dropna(); E = exo.loc[Y.index]
sel = VAR(Y, exog=E).select_order(6); p_aic = sel.aic; p_bic = sel.bic
P = 2
res = VAR(Y, exog=E).fit(P)
irf = res.irf(16)
# Monte Carlo error bands (asymptotic) at 68/90%
def irf_bands(r, shock, H=16, n=500):
    draws = np.array(r.irf(H).cum_effects * 0)  # placeholder shape
    sims = r.irf(H).errband_mc(orth=True, repl=n, steps=H, signif=0.10, seed=1)
    return sims
lo90, hi90 = irf.errband_mc(orth=True, repl=500, signif=0.10, seed=1)
lo68, hi68 = irf.errband_mc(orth=True, repl=500, signif=0.32, seed=1)
oirf = irf.orth_irfs
shocks_of_interest = {"call": "金融引き締め（コール 1SD）", "capb_q": "財政改善（CAPB 1SD）", "csi": "消費者態度悪化（-1SD）"}
fig, axes = plt.subplots(3, 4, figsize=(16, 10))
var_tab = []
for i, (sv, sl) in enumerate(shocks_of_interest.items()):
    j = V.index(sv); sign = -1 if sv == "csi" else 1
    for k, rv in enumerate(["gq", "pi4", "csi", "call"] if sv != "csi" else ["gq", "pi4", "capb_q", "call"]):
        m = V.index(rv); ax = axes[i, k]
        ax.fill_between(range(17), sign * lo90[:, m, j], sign * hi90[:, m, j], alpha=.15, color="C0")
        ax.fill_between(range(17), sign * lo68[:, m, j], sign * hi68[:, m, j], alpha=.3, color="C0")
        ax.plot(sign * oirf[:, m, j], color="C0", lw=2); ax.axhline(0, color="k", lw=.7)
        ax.set_title(f"{sl} → {LAB[rv]}", fontsize=9)
        for h in (4, 8, 12):
            a, b = sign * lo90[h, m, j], sign * hi90[h, m, j]; var_tab.append([sl, LAB[rv], h, sign * oirf[h, m, j], min(a, b), max(a, b)])
fig.suptitle(f"再帰VAR({P}) 1981Q1–2026Q3, 順序: CAPB→GDP成長→コアCPI→消費者態度→コール, 外生: COVID・消費税ダミー (90/68% MC帯)", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_var_full.png"), dpi=120); plt.close(fig)
sd = np.sqrt(np.diag(res.sigma_u)); chol = np.linalg.cholesky(res.sigma_u)
vt = pd.DataFrame(var_tab, columns=["shock", "response", "h", "irf", "lo90", "hi90"])
vt.round(3).to_csv(os.path.join(OUT, "var_full_irf.csv"), index=False)
var_info = {"lag_aic": int(p_aic), "lag_bic": int(p_bic), "lag_used": P, "nobs": int(res.nobs),
            "start": str(Y.index[P]), "end": str(Y.index[-1]),
            "shock_size_call_pp": float(chol[V.index("call"), V.index("call")]),
            "shock_size_capb_pp": float(chol[V.index("capb_q"), V.index("capb_q")]),
            "shock_size_csi_pt": float(chol[V.index("csi"), V.index("csi")])}

# --- regime VAR (threshold on lagged CSI gap vs 20q trailing mean) ---
d["csi_gap"] = d["csi"] - d["csi"].rolling(20, min_periods=12).mean()
d["lowconf"] = (d["csi_gap"].shift(1) < 0).astype(float)
def ols_var(Yd, reg, p, exo_cols):
    """OLS VAR coefficients using only observations t with reg_t==1; lags taken from full data."""
    Ylag = pd.concat([Yd.shift(l).add_suffix(f"_L{l}") for l in range(1, p + 1)], axis=1)
    X = pd.concat([pd.Series(1.0, index=Yd.index, name="c"), Ylag, d[exo_cols]], axis=1)
    Z = pd.concat([Yd, X, reg.rename("reg")], axis=1).dropna()
    Z = Z[Z["reg"] == 1]
    Xm = Z[X.columns].values; Ym = Z[Yd.columns].values
    Xm = Xm[:, Xm.any(axis=0)]  # drop all-zero dummies
    XtXi = np.linalg.pinv(Xm.T @ Xm); B = XtXi @ Xm.T @ Ym
    U = Ym - Xm @ B; S = U.T @ U / (len(Ym) - Xm.shape[1])
    return B, S, XtXi, len(Ym)
def irf_from(B, S, p, k, H=16):
    A = [B[1 + l * k: 1 + (l + 1) * k, :].T for l in range(p)]
    Pc = np.linalg.cholesky(S)
    Phi = [np.eye(k)]
    for h in range(1, H + 1):
        Phi.append(sum(A[l] @ Phi[h - 1 - l] for l in range(min(p, h))))
    return np.array([ph @ Pc for ph in Phi])
def regime_irfs(regval, p=2, H=16, n=500):
    Yd = d.loc[smp, V]
    reg = (d.loc[smp, "lowconf"] == regval).astype(float).where(d.loc[smp, "lowconf"].notna())
    B, S, XtXi, nobs = ols_var(Yd, reg, p, ["covid", "ctax_win"])
    k = len(V); base = irf_from(B, S, p, k, H)
    sims = []
    covB = np.kron(S, XtXi)
    vecB = B.flatten(order="F")
    for _ in range(n):
        Bd = rng.multivariate_normal(vecB, covB).reshape(B.shape, order="F")
        try:
            sims.append(irf_from(Bd, S, p, k, H))
        except np.linalg.LinAlgError:
            pass
    sims = np.array(sims)
    return base, np.percentile(sims, 5, axis=0), np.percentile(sims, 95, axis=0), nobs, S
# normalise shocks to common size: call +0.25pp, capb +0.5pp, csi -1pt
reg_out = {}
for rv, nm in [(1, "低信頼(CSI<5年平均)"), (0, "高信頼")]:
    reg_out[nm] = regime_irfs(rv)
fig, axes = plt.subplots(3, 3, figsize=(14, 10))
regtab = []
for i, (sv, size, sl) in enumerate([("call", 0.25, "コール+0.25%pt"), ("capb_q", 0.5, "CAPB+0.5%pt"), ("csi", -1.0, "消費者態度-1pt")]):
    j = V.index(sv)
    for kk, rv in enumerate(["gq", "pi4", "call" if sv != "call" else "csi"]):
        m = V.index(rv); ax = axes[i, kk]
        for (nm, (base, lo, hi, nobs, S)), col in zip(reg_out.items(), ["C3", "C0"]):
            scale = size / base[0, j, j]
            ax.fill_between(range(17), lo[:, m, j] * scale, hi[:, m, j] * scale, color=col, alpha=.12)
            ax.plot(base[:, m, j] * scale, color=col, lw=2, label=f"{nm} (n={nobs})")
            for h in (4, 8, 12):
                a, b = lo[h, m, j] * scale, hi[h, m, j] * scale; regtab.append([sl, LAB[rv], nm, nobs, h, base[h, m, j] * scale, min(a, b), max(a, b)])
        ax.axhline(0, color="k", lw=.7); ax.set_title(f"{sl} → {LAB[rv]}", fontsize=9)
axes[0, 0].legend(fontsize=8)
fig.suptitle("閾値（レジーム別）VAR(2): 消費者態度が5年平均を下回る局面 vs 上回る局面（90%帯, 係数MC）", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_var_regimes.png"), dpi=120); plt.close(fig)
rt = pd.DataFrame(regtab, columns=["shock", "response", "regime", "nobs", "h", "irf", "lo90", "hi90"])
rt.round(3).to_csv(os.path.join(OUT, "var_regime_irf.csv"), index=False)
# cumulative GDP-level effect (sum of annualized growth /4) for call shock by regime
cum = []
for nm, (base, lo, hi, nobs, S) in reg_out.items():
    j = V.index("call"); m = V.index("gq"); scale = 0.25 / base[0, j, j]
    cum.append([nm, nobs] + [base[: h + 1, m, j].sum() / 4 * scale for h in (4, 8, 12)])
cumt = pd.DataFrame(cum, columns=["regime", "nobs", "GDP level h4", "h8", "h12"])
cumt.round(3).to_csv(os.path.join(OUT, "var_regime_cum_gdp_callshock.csv"), index=False)

# ---------------- (3) Probit: recession onset ----------------
d["call_chg4"] = d["call"] - d["call"].shift(4)
prob_rows = []; pred = {}
for hz in (4, 8):
    fut = sum(d["peak"].shift(-k) for k in range(1, hz + 1))
    d[f"onset{hz}"] = (fut > 0).astype(float)
    last_t = pd.Period("2020Q2", "Q") - hz          # labels fully known only up to here
    m = (d.index >= pd.Period("1980Q2", "Q")) & (d.index <= last_t) & (d["rec"] == 0)
    S = d.loc[m]
    specs = {"4dummies": ["H4", "FC", "CC", "SR"], "count": ["N4"], "DT+LC": ["DT", "LC"],
             "continuous": ["call_chg4", "dcapb_yr", "dcsi4", "dsav4"]}
    for nm, regs in specs.items():
        Z = S[[f"onset{hz}"] + regs].dropna()
        try:
            mod = sm.Probit(Z[f"onset{hz}"], sm.add_constant(Z[regs])).fit(disp=0, cov_type="HAC", cov_kwds={"maxlags": hz})
            me = mod.get_margeff(at="mean")
            for g in regs:
                i = list(Z[regs].columns).index(g)
                if Z[g].nunique() <= 2 and min((Z[g] == 1).sum(), (Z[g] == 0).sum()) < 5:
                    g_flag = g + " [SEPARATION: <5 obs=1, unreliable]"
                else:
                    g_flag = g
                prob_rows.append([hz, nm, g_flag, mod.params[g], mod.bse[g], mod.pvalues[g], me.margeff[i], int(mod.nobs),
                                  int(Z[f"onset{hz}"].sum()), mod.prsquared, str(Z.index.min()) + "–" + str(Z.index.max())])
            if nm in ("count", "4dummies"):
                Xall = sm.add_constant(d[regs], has_constant="add")
                pred[(hz, nm)] = pd.Series(mod.predict(Xall.dropna()), index=Xall.dropna().index)
        except Exception as e:
            prob_rows.append([hz, nm, "ERROR", np.nan, np.nan, np.nan, np.nan, 0, 0, np.nan, str(e)[:60]])
    # simple frequency table by number of conditions
pt = pd.DataFrame(prob_rows, columns=["horizon_q", "spec", "var", "coef", "se_HAC", "p", "dP/dx(at mean)", "n", "n_onset1", "pseudoR2", "sample"])
pt.round(4).to_csv(os.path.join(OUT, "probit_recession_onset.csv"), index=False)
freq = []
for hz in (4, 8):
    last_t = pd.Period("2020Q2", "Q") - hz
    m = (d.index >= pd.Period("1980Q2", "Q")) & (d.index <= last_t) & (d["rec"] == 0)
    g = d.loc[m].groupby("N4")[f"onset{hz}"].agg(["mean", "count"])
    g["horizon"] = hz; freq.append(g)
    g2 = d.loc[m].groupby("DT")[f"onset{hz}"].agg(["mean", "count"]); g2["horizon"] = hz; g2.index = ["DT=" + str(int(i)) for i in g2.index]; freq.append(g2)
    S = d.loc[m]
    for nm_, mask in {"H4": S.H4 == 1, "FC": S.FC == 1, "CC": S.CC == 1, "SR": S.SR == 1,
                      "H4&FC(DT)": (S.H4 == 1) & (S.FC == 1), "H4&CC": (S.H4 == 1) & (S.CC == 1),
                      "FC&CC": (S.FC == 1) & (S.CC == 1), "FC&SR": (S.FC == 1) & (S.SR == 1), "none": S.N4 == 0}.items():
        freq.append(pd.DataFrame({"mean": [S.loc[mask, f"onset{hz}"].mean()], "count": [int(mask.sum())], "horizon": [hz]}, index=["cond:" + nm_]))
ft = pd.concat(freq); ft.round(3).to_csv(os.path.join(OUT, "probit_freq_table.csv"))
fig, ax = plt.subplots(figsize=(12, 4))
for (hz, nm), s in pred.items():
    if nm == "4dummies":
        ax.plot(s.index.to_timestamp(), s, label=f"P(景気の山 within {hz}Q) — 4ダミーprobit")
shade(ax); ax.set_ylim(0, 1); ax.legend(fontsize=8)
ax.axvline(pd.Period("2018Q2", "Q").to_timestamp(), color="k", ls=":", lw=1)
ax.set_title("Probit予測確率（推計は2018/2019年まで、以降は外挿）", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_probit.png"), dpi=120); plt.close(fig)
pred_recent = pd.DataFrame({f"{hz}_{nm}": s for (hz, nm), s in pred.items()}).loc["2023Q1":]
pred_recent.round(3).to_csv(os.path.join(OUT, "probit_pred_recent.csv"))

# ---------------- (4) Event study ----------------
EV = {"1989Q2 消費税導入+利上げ開始": "1989Q2", "1997Q2 消費税5%+財政構造改革": "1997Q2",
      "2000Q3 ゼロ金利解除": "2000Q3", "2006Q3 量的緩和・ゼロ金利解除": "2006Q3",
      "2014Q2 消費税8%": "2014Q2", "2019Q4 消費税10%": "2019Q4", "2024Q1 マイナス金利解除〜利上げ": "2024Q1"}
d["gdp_trend20"] = d["dy"].rolling(20).mean().shift(1)   # prior-5y average q/q growth
d["cons_trend20"] = d["dc"].rolling(20).mean().shift(1)
rows = []; paths = {}
for nm, t0 in EV.items():
    t0 = pd.Period(t0, "Q"); base_y = d.loc[t0 - 1, "ly"]; base_c = d.loc[t0 - 1, "lc"]
    r = {"episode": nm, "t0": str(t0),
         "BOJ hike within 4Q (H4)": d.loc[t0, "H4"], "ΔCAPB that year (pp)": d.loc[t0, "dcapb_yr"],
         "ΔCSI y/y (pt)": d.loc[t0, "dcsi4"], "Δsaving 4qMA y/y (pp)": d.loc[t0, "dsav4"],
         "call rate at t0": d.loc[t0, "call"], "N conditions": d.loc[t0, "N4"]}
    # also max over t0..t0+3 of conditions (episodes unfold over the year)
    w = d.loc[t0:t0 + 3]
    r["max N over t0..t0+3"] = w["N4"].max()
    for h in (4, 8, 12):
        if t0 + h <= d.index[-1]:
            r[f"GDP h{h} (%)"] = d.loc[t0 + h, "ly"] - base_y
            r[f"GDP h{h} vs prior-5y trend (pp)"] = r[f"GDP h{h} (%)"] - (h + 1) * d.loc[t0, "gdp_trend20"]
            r[f"Cons h{h} (%)"] = d.loc[t0 + h, "lc"] - base_c
            r[f"Cons h{h} vs trend (pp)"] = r[f"Cons h{h} (%)"] - (h + 1) * d.loc[t0, "cons_trend20"]
            r[f"Unemp h{h} chg (pp)"] = d.loc[t0 + h, "unemp"] - d.loc[t0 - 1, "unemp"]
    hh = [h for h in range(-4, 13) if t0 + h <= d.index[-1]]
    paths[nm] = (pd.Series([d.loc[t0 + h, "ly"] - base_y for h in hh], index=hh),
                 pd.Series([d.loc[t0 + h, "lc"] - base_c for h in hh], index=hh))
    rows.append(r)
# unconditional average (all t0 in 1981Q1–2023Q3)
allr = {}
for h in (4, 8, 12):
    g = (d["ly"].shift(-h) - d["ly"].shift(1)).loc["1981Q1":"2023Q3"]
    c = (d["lc"].shift(-h) - d["lc"].shift(1)).loc["1981Q1":"2023Q3"]
    gt = g - (h + 1) * d["gdp_trend20"].loc["1981Q1":"2023Q3"]
    ct = c - (h + 1) * d["cons_trend20"].loc["1981Q1":"2023Q3"]
    allr.update({f"GDP h{h} (%)": g.mean(), f"GDP h{h} vs prior-5y trend (pp)": gt.mean(),
                 f"Cons h{h} (%)": c.mean(), f"Cons h{h} vs trend (pp)": ct.mean(),
                 f"Unemp h{h} chg (pp)": (d["unemp"].shift(-h) - d["unemp"].shift(1)).loc["1981Q1":"2023Q3"].mean()})
allr["episode"] = "全期間平均 (t0=1981Q1–2023Q3)"
rows.append(allr)
et = pd.DataFrame(rows).set_index("episode")
et.round(2).to_csv(os.path.join(OUT, "event_study_table.csv"))
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
for nm, (gy, gc) in paths.items():
    ax[0].plot(gy.index, gy, lw=2 if "2024" in nm else 1.3, label=nm); ax[1].plot(gc.index, gc, lw=2 if "2024" in nm else 1.3, label=nm)
avg_y = [(d["ly"].shift(-h) - d["ly"].shift(1)).loc["1981Q1":"2023Q3"].mean() for h in range(0, 13)]
avg_c = [(d["lc"].shift(-h) - d["lc"].shift(1)).loc["1981Q1":"2023Q3"].mean() for h in range(0, 13)]
ax[0].plot(range(0, 13), avg_y, "k--", lw=2, label="全期間平均"); ax[1].plot(range(0, 13), avg_c, "k--", lw=2, label="全期間平均")
for a, t in zip(ax, ["実質GDP（t0-1=0, %）", "実質民間消費（t0-1=0, %）"]):
    a.axhline(0, color="k", lw=.6); a.axvline(0, color="grey", lw=.6); a.set_title(t); a.set_xlabel("t0からの四半期")
ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_event_study.png"), dpi=120); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
print("VAR info", var_info); print(vt.round(3).to_string()); print(rt.round(3).to_string()); print(cumt.round(3))
print(pt.round(3).to_string()); print(ft.round(3)); print(pred_recent.round(3).to_string())
print(et.round(2).T.to_string())
import json; json.dump(var_info, open(os.path.join(OUT, "var_info.json"), "w"), indent=1)
d.to_csv(os.path.join(BASE, "dataset_quarterly_final.csv"))
