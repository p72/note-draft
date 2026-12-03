"""
03_local_projections.py -- Jorda (2005) local projections, linear and state-dependent.
HAC (Newey-West, maxlags=h+1) standard errors. Outputs CSV tables + PNG charts.
"""
import os, sys, warnings, numpy as np, pandas as pd, statsmodels.api as sm
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
BASE = os.path.dirname(os.path.abspath(__file__))
NOCOVID = len(sys.argv) > 1 and sys.argv[1] == "nocovid"
OUT = os.path.join(BASE, "out_nocovid" if NOCOVID else "out"); os.makedirs(OUT, exist_ok=True)
d = pd.read_csv(os.path.join(BASE, "dataset_quarterly.csv"), index_col=0)
d.index = pd.PeriodIndex(d.index, freq="Q")
H = 12
RESP = {"ly": "実質GDP (log×100)", "lc": "実質民間消費 (log×100)", "lp": "コアCPI (log×100)",
        "unemp": "失業率 (%pt)", "csi": "消費者態度指数 (pt)", "saving": "家計貯蓄率 (%pt)"}
LAGVARS = ["dy", "dp", "di", "dcsi", "fimp", "dc"]
DUMMIES = ["q2", "q3", "q4", "covid", "ctax"]

def lagmat(df, cols, L=4):
    out = {}
    for c in cols:
        for l in range(1, L + 1):
            out[f"{c}_L{l}"] = df[c].shift(l)
    return pd.DataFrame(out, index=df.index)

def cov_mask(y, h):
    """if NOCOVID: drop obs whose window [t-1, t+h] overlaps 2020Q1-2021Q4"""
    if not NOCOVID: return y
    y = y.copy(); lo, hi = pd.Period("2020Q1", "Q"), pd.Period("2021Q4", "Q")
    for t in y.index:
        if (t - 1 <= hi) and (t + h >= lo): y[t] = np.nan
    return y

LAGS = lagmat(d, LAGVARS + ["call", "unemp", "saving"], 4)

def lp(resp, shock, contemp=(), state=None, sample=None, h_max=H, extra=()):
    """y_{t+h}-y_{t-1} = a + b*shock_t (+ state interactions) + lags + contemp + dummies.
       Returns DataFrame h, b, se (and b_s1, se_s1, b_s0, se_s0, p_diff if state)."""
    rows = []
    for h in range(h_max + 1):
        y = cov_mask(d[resp].shift(-h) - d[resp].shift(1), h)
        X = pd.concat([LAGS, d[list(contemp) + DUMMIES + list(extra)]], axis=1)
        if state is None:
            X = X.assign(shock=d[shock])
        else:
            s = d[state]
            X = X.assign(shock_s1=d[shock] * s, shock_s0=d[shock] * (1 - s), state=s)
        Z = pd.concat([y.rename("y"), X], axis=1)
        if sample is not None:
            Z = Z.loc[sample[0]:sample[1]]
        Z = Z.dropna()
        Z = Z.loc[:, (Z != 0).any(axis=0) | (Z.columns == "y")]
        m = sm.OLS(Z["y"], sm.add_constant(Z.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": h + 1})
        r = {"h": h, "n": int(m.nobs), "start": str(Z.index.min()), "end": str(Z.index.max())}
        if state is None:
            r.update(b=m.params["shock"], se=m.bse["shock"], p=m.pvalues["shock"])
        else:
            r.update(b_s1=m.params["shock_s1"], se_s1=m.bse["shock_s1"], b_s0=m.params["shock_s0"], se_s0=m.bse["shock_s0"])
            t = m.t_test("shock_s1 - shock_s0 = 0")
            r.update(diff=float(np.squeeze(t.effect)), p_diff=float(np.squeeze(t.pvalue)))
        rows.append(r)
    return pd.DataFrame(rows)

def plot_irfs(res, title, fname, keys=None, scale=1.0, state_labels=None):
    keys = keys or list(res.keys())
    n = len(keys); ncol = 3 if n > 4 else 2; nrow = int(np.ceil(n / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(5 * ncol, 3.4 * nrow))
    axes = np.atleast_1d(axes).ravel()
    for ax, k in zip(axes, keys):
        r = res[k]
        if "b" in r:
            b, se = r["b"] * scale, r["se"] * scale
            ax.fill_between(r.h, b - 1.645 * se, b + 1.645 * se, color="C0", alpha=0.15, label="90% CI")
            ax.fill_between(r.h, b - se, b + se, color="C0", alpha=0.3, label="68% CI")
            ax.plot(r.h, b, color="C0", lw=2)
        else:
            for sfx, col, lab in [("s1", "C3", state_labels[0]), ("s0", "C0", state_labels[1])]:
                b, se = r[f"b_{sfx}"] * scale, r[f"se_{sfx}"] * scale
                ax.fill_between(r.h, b - 1.645 * se, b + 1.645 * se, color=col, alpha=0.12)
                ax.plot(r.h, b, color=col, lw=2, label=lab)
        ax.axhline(0, color="k", lw=0.8); ax.set_title(RESP.get(k, k), fontsize=10); ax.set_xlabel("四半期 h")
    for ax in axes[n:]: ax.axis("off")
    axes[0].legend(fontsize=8)
    fig.suptitle(title, fontsize=11); fig.tight_layout()
    fig.savefig(os.path.join(OUT, fname), dpi=130); plt.close(fig)

def save(res, fname):
    t = pd.concat({k: v.set_index("h") for k, v in res.items()}, axis=1)
    t.round(4).to_csv(os.path.join(OUT, fname))
    return t

summary = {}
# ============ A. Monetary policy shock (recursive: rate ordered last) ============
MON_CONTEMP = ["dy", "dp", "dcsi", "fimp"]
for tag, smp in [("full", ("1981Q1", "2026Q3")), ("pre2008", ("1981Q1", "2008Q4"))]:
    res = {k: lp(k, "di", MON_CONTEMP, sample=smp) for k in RESP}
    save(res, f"lp_mon_linear_{tag}.csv")
    plot_irfs(res, f"LP: コールレート+1%pt ショック（再帰的識別）{smp[0]}–{smp[1]}", f"fig_lp_mon_linear_{tag}.png")
    summary[f"mon_{tag}"] = res
# robustness: 2-year JGB yield as policy indicator (captures forward guidance / YCC partially)
d["djgb2"] = d["jgb2"].diff()
res = {k: lp(k, "djgb2", MON_CONTEMP, sample=("1981Q1", "2026Q3")) for k in RESP}
save(res, "lp_mon_jgb2_full.csv"); plot_irfs(res, "LP: 2年国債利回り+1%pt（頑健性）", "fig_lp_mon_jgb2.png")
summary["mon_jgb2"] = res

d["dlnk"] = d["lnk"].diff(); d["dunemp"] = d["unemp"].diff()
res = {k: lp(k, "di", MON_CONTEMP + ["dlnk", "dunemp", "dc"], sample=("1981Q1", "2026Q3")) for k in RESP}
save(res, "lp_mon_richinfo_full.csv"); plot_irfs(res, "LP: コールレート+1%pt（同時点に株価・失業・消費も制御）", "fig_lp_mon_richinfo.png")
summary["mon_rich"] = res
# hike-only (positive changes) shock
d["di_pos"] = d["di"].clip(lower=0)
res = {k: lp(k, "di_pos", MON_CONTEMP, sample=("1981Q1", "2026Q3"), extra=("di",)) for k in ["ly", "lc", "lp", "unemp"]}
save(res, "lp_mon_hikeonly_full.csv"); summary["mon_hikeonly"] = res
# narrative tax-based consolidation: consumption-tax hike quarters (1989Q2, 1997Q2, 2014Q2, 2019Q4)
DUMMIES_NT = [x for x in DUMMIES if x != "ctax"]
def lp_ctax(resp):
    rows = []
    for h in range(H + 1):
        y = cov_mask(d[resp].shift(-h) - d[resp].shift(1), h)
        X = pd.concat([LAGS, d[DUMMIES_NT + ["ctax"]]], axis=1)
        Z = pd.concat([y.rename("y"), X], axis=1).loc["1981Q1":"2026Q3"].dropna()
        Z = Z.loc[:, (Z != 0).any(axis=0) | (Z.columns == "y")]
        if "ctax" not in Z: rows.append({"h": h, "b": np.nan, "se": np.nan, "p": np.nan, "n": len(Z), "start": "", "end": ""}); continue
        m = sm.OLS(Z["y"], sm.add_constant(Z.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": h + 1})
        rows.append({"h": h, "b": m.params["ctax"], "se": m.bse["ctax"], "p": m.pvalues["ctax"], "n": int(m.nobs), "start": str(Z.index.min()), "end": str(Z.index.max())})
    return pd.DataFrame(rows)
res = {k: lp_ctax(k) for k in RESP}
save(res, "lp_ctax_narrative.csv"); plot_irfs(res, "LP: 消費税率引上げ四半期ダミー（1989Q2,1997Q2,2014Q2,2019Q4）", "fig_lp_ctax.png")
summary["ctax"] = res

# ============ B. Monetary shock, state-dependent ============
d["FC_l"] = d["FC"]                                       # fiscal-consolidation year (known at budget time)
d["weakconf"] = (d["dcsi4"].shift(1) < 0).astype(float)    # CSI falling y/y in t-1
d.loc[d["dcsi4"].shift(1).isna(), "weakconf"] = np.nan
d["savup"] = (d["dsav4"].shift(1) > 0).astype(float)
d.loc[d["dsav4"].shift(1).isna(), "savup"] = np.nan
for st, lab in [("FC_l", ("財政改善年 (ΔCAPB≥0.5)", "それ以外")),
                ("weakconf", ("消費者態度 前年比低下", "それ以外")),
                ("savup", ("貯蓄率 前年比上昇", "それ以外"))]:
    res = {k: lp(k, "di", MON_CONTEMP, state=st, sample=("1981Q1", "2026Q3")) for k in ["ly", "lc", "lp", "unemp"]}
    save(res, f"lp_mon_state_{st}.csv")
    big = d["di"].abs() > 0.1
    print(st, "quarters |di|>0.1 in state=1:", int((big & (d[st] == 1)).sum()), " state=0:", int((big & (d[st] == 0)).sum()),
          " hikes(di>0.1) s1/s0:", int(((d["di"] > 0.1) & (d[st] == 1)).sum()), int(((d["di"] > 0.1) & (d[st] == 0)).sum()))
    plot_irfs(res, f"状態依存LP: コールレート+1%pt × 状態={lab[0]}", f"fig_lp_mon_state_{st}.png", state_labels=lab)
    summary[f"monstate_{st}"] = res

# robustness: FC-state monetary LP on 1985Q1+ (drops 1980-84 disinflation/rate-cut period)
res = {k: lp(k, "di", MON_CONTEMP, state="FC_l", sample=("1985Q1", "2026Q3")) for k in ["ly", "lc", "lp", "unemp"]}
save(res, "lp_mon_state_FC_l_from1985.csv")
plot_irfs(res, "状態依存LP（1985Q1–）: コールレート+1%pt × 財政改善年", "fig_lp_mon_state_FC_l_from1985.png", state_labels=("財政改善年", "それ以外"))
summary["monstate_FC_l_1985"] = res
big = (d["di"].abs() > 0.1) & (d.index >= pd.Period("1985Q1", "Q"))
print("FC 1985+: |di|>0.1 s1/s0", int((big & (d.FC_l == 1)).sum()), int((big & (d.FC_l == 0)).sum()),
      "quarters s1:", [str(i) for i in d.index[big & (d.FC_l == 1)]])

# ============ C. Fiscal impulse (ΔCAPB, dated Q1 of calendar year; ordered first) ============
for tag, sh in [("cont", "fimp"), ("dummy", "fimp_d")]:
    res = {k: lp(k, sh, (), sample=("1981Q1", "2026Q3")) for k in RESP}
    save(res, f"lp_fiscal_{tag}.csv")
    plot_irfs(res, f"LP: 財政改善インパルス ({'ΔCAPB +1%pt' if tag=='cont' else 'ΔCAPB≥0.5 ダミー'}), Q1日付", f"fig_lp_fiscal_{tag}.png")
    summary[f"fis_{tag}"] = res
d["H4_l"] = d["H4"].shift(1)
res = {k: lp(k, "fimp", (), state="H4_l", sample=("1981Q1", "2026Q3")) for k in ["ly", "lc", "lp", "unemp"]}
save(res, "lp_fiscal_state_H4.csv")
plot_irfs(res, "状態依存LP: 財政改善 ΔCAPB+1%pt × 直前4四半期に日銀利上げ", "fig_lp_fiscal_state_H4.png",
          state_labels=("利上げ後", "それ以外"))
summary["fisstate_H4"] = res

# ============ D. Indicator LP: conditions, double tightening and interactions ============
def lp_ind(resp, regs, sample=("1981Q1", "2026Q3"), hs=range(0, H + 1)):
    out = []
    for h in hs:
        y = cov_mask(d[resp].shift(-h) - d[resp].shift(1), h)
        X = pd.concat([LAGS, d[DUMMIES + regs]], axis=1)
        Z = pd.concat([y.rename("y"), X], axis=1).loc[sample[0]:sample[1]].dropna()
        Z = Z.loc[:, (Z != 0).any(axis=0) | (Z.columns == "y")]
        m = sm.OLS(Z["y"], sm.add_constant(Z.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": h + 1})
        r = {"h": h, "n": int(m.nobs)}
        for g in regs:
            if g in m.params:
                r[g] = m.params[g]; r[g + "_se"] = m.bse[g]; r[g + "_p"] = m.pvalues[g]
        out.append(r)
    return pd.DataFrame(out)
d["DTxLC"] = d["DT"] * d["LC"]
d["H4xCC"] = d["H4"] * d["CC"]; d["FCxCC"] = d["FC"] * d["CC"]; d["H4xSR"] = d["H4"] * d["SR"]; d["FCxSR"] = d["FC"] * d["SR"]
d["N2"] = (d["N4"] >= 2).astype(float); d.loc[d["N4"].isna(), "N2"] = np.nan
specs = {
    "four": ["H4", "FC", "CC", "SR"],
    "count": ["N4"],
    "N2": ["N2"],
    "DT_LC": ["H4", "FC", "LC", "DT", "DTxLC"],
    "pairs": ["H4", "FC", "CC", "SR", "H4xCC", "FCxCC", "H4xSR", "FCxSR"],
}
ind = {}
for sname, regs in specs.items():
    for k in ["ly", "lc", "lp", "unemp"]:
        t = lp_ind(k, regs); t.insert(0, "resp", k); t.insert(0, "spec", sname)
        ind[(sname, k)] = t
indt = pd.concat(ind.values()); indt.round(4).to_csv(os.path.join(OUT, "lp_indicators.csv"), index=False)

fig, axes = plt.subplots(2, 4, figsize=(18, 7))
for j, k in enumerate(["ly", "lc", "lp", "unemp"]):
    t = ind[("four", k)]
    ax = axes[0, j]
    for g, col, lab in [("H4", "C3", "日銀利上げ(4Q内)"), ("FC", "C1", "財政改善≥0.5"), ("CC", "C0", "消費者態度↓≥2pt"), ("SR", "C2", "貯蓄率↑≥1pt")]:
        ax.plot(t.h, t[g], color=col, lw=2, label=lab)
        ax.fill_between(t.h, t[g] - 1.645 * t[g + "_se"], t[g] + 1.645 * t[g + "_se"], color=col, alpha=0.08)
    ax.axhline(0, color="k", lw=.8); ax.set_title(RESP[k] + "：各条件（同時推定）", fontsize=9)
    t = ind[("count", k)]; ax = axes[1, j]
    ax.plot(t.h, t["N4"], color="k", lw=2, label="条件数 +1")
    ax.fill_between(t.h, t["N4"] - 1.645 * t["N4_se"], t["N4"] + 1.645 * t["N4_se"], color="k", alpha=0.12)
    t2 = ind[("DT_LC", k)]
    ax.plot(t2.h, t2["DT"] + t2["DTxLC"], color="C3", lw=2, ls="--", label="二重引き締め×(信頼↓or貯蓄↑) 追加効果")
    ax.axhline(0, color="k", lw=.8); ax.set_title(RESP[k] + "：条件数／重複", fontsize=9); ax.set_xlabel("四半期 h")
axes[0, 0].legend(fontsize=7); axes[1, 0].legend(fontsize=7)
fig.suptitle("指標LP: 条件ダミーとその後の累積変化（90%CI, HAC）1981Q1–2026Q3", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_lp_indicators.png"), dpi=130); plt.close(fig)

# ---- compact key-number table ----
rows = []
def pick(name, res, k, hs=(4, 8, 12)):
    r = res[k].set_index("h")
    for h in hs:
        if "b" in r:
            rows.append([name, k, h, r.loc[h, "b"], r.loc[h, "se"], r.loc[h, "p"], r.loc[h, "n"], r.loc[h, "start"] + "–" + r.loc[h, "end"]])
        else:
            rows.append([name + " [state=1]", k, h, r.loc[h, "b_s1"], r.loc[h, "se_s1"], np.nan, r.loc[h, "n"], ""])
            rows.append([name + " [state=0]", k, h, r.loc[h, "b_s0"], r.loc[h, "se_s0"], r.loc[h, "p_diff"], r.loc[h, "n"], "p=diff test"])
for nm in ["mon_full", "mon_pre2008", "mon_jgb2", "mon_rich", "mon_hikeonly", "fis_cont", "fis_dummy", "ctax"]:
    for k in ["ly", "lc", "lp", "unemp"]:
        pick(nm, summary[nm], k)
for nm in ["monstate_FC_l", "monstate_FC_l_1985", "monstate_weakconf", "monstate_savup", "fisstate_H4"]:
    for k in ["ly", "lc", "lp", "unemp"]:
        pick(nm, summary[nm], k)
kt = pd.DataFrame(rows, columns=["model", "resp", "h", "coef", "se", "p", "n", "sample/notes"])
kt.round(3).to_csv(os.path.join(OUT, "lp_key_numbers.csv"), index=False)
pd.set_option("display.width", 200)
print(kt.round(3).to_string())
ki = indt[indt.h.isin([4, 8, 12])]
cols = ["spec", "resp", "h", "n"] + [c for c in ki.columns if c not in ("spec", "resp", "h", "n")]
print(ki[cols].round(3).to_string())
d.to_csv(os.path.join(BASE, "dataset_quarterly_lp.csv"))
