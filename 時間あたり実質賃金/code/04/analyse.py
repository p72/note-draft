from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent
RAW = HERE / "input"
fontpath = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
if fontpath.exists():
    fm.fontManager.addfont(str(fontpath))
    plt.rcParams["font.family"] = fm.FontProperties(fname=str(fontpath)).get_name()
else:
    plt.rcParams["font.family"] = [
        "Noto Sans CJK JP",
        "Hiragino Sans",
        "Yu Gothic",
        "sans-serif",
    ]
plt.rcParams.update(
    {
        "axes.unicode_minus": False,
        "font.size": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": "#344054",
        "xtick.color": "#344054",
        "ytick.color": "#344054",
        "text.color": "#172b42",
        "axes.edgecolor": "#9caaba",
        "savefig.facecolor": "white",
    }
)
blue = "#276b9e"
orange = "#c97532"
green = "#218879"
gray = "#708596"
grid = "#dde5eb"

# 1. Official SNA manufacturing deflator, and re-aggregated 13-industry series.
source = pd.read_csv(RAW / "value_added.csv")


def table(k):
    d = source.pivot(index="番号", columns="年", values=k)
    d.index += 12
    return d


N = table("名目")
Q = table("実質")
assert list(N.columns) == list(range(1994, 2026))


def indexed(s):
    return 100 * s / s.iloc[0]


def reaggregate(ids):
    n = N.loc[ids]
    q = Q.loc[ids]
    w = n.div(n.sum()).shift(1, axis=1)
    volume = (w * q.div(q.shift(1, axis=1))).sum(min_count=1).fillna(1).cumprod()
    return 100 * n.sum() / n.sum().iloc[0] / volume


sna = pd.DataFrame(
    {
        "製造業_公表値": indexed(N.loc[12] / Q.loc[12]),
        "製造業_15業種再集計": reaggregate(range(13, 28)),
        "電子2業種除外_13業種": reaggregate(
            [i for i in range(13, 28) if i not in (22, 24)]
        ),
    }
)
assert np.max(abs(sna.iloc[:, 0] - sna.iloc[:, 1])) < 0.015
sna.index.name = "年"
sna.to_csv(HERE / "SNA_deflators.csv", encoding="utf-8-sig")


# 2. BOJ monthly indices, CY arithmetic mean; verify complete coverage
def annual(filename, series_count):
    d = pd.read_csv(RAW / filename, encoding="utf-8-sig")
    assert len(d) == series_count * 9 * 12
    assert set(d.SURVEY_DATES) == {
        y * 100 + j for y in range(2007, 2016) for j in range(1, 13)
    }
    assert not d.duplicated(["SERIES_CODE", "SURVEY_DATES"]).any()
    d["year"] = d.SURVEY_DATES // 100
    g = d.groupby(["SERIES_CODE", "year"]).VALUES.agg(["mean", "count"])
    assert len(g) == series_count * 9 and (g["count"] == 12).all()
    return g["mean"].unstack().T


io = annual("iopi.csv", 16)
cg = annual("cgpi.csv", 6)
w = pd.read_csv(RAW / "weights.csv").set_index("部門")["中間投入比率"]
sectors = [
    ("製造業総合", "製造業総合部門", "6B0000000", "8A0000000"),
    ("飲食料品", "飲食料品", "6B0110001", "8A0110001"),
    ("化学製品", "化学製品", "6B0410001", "8A0410001"),
    ("石油・石炭製品", "石油・石炭製品", "6B0510001", "8A0510001"),
    ("輸送機械", "輸送機械", "6B1710001", "8A1710001"),
    ("電子部品", "電子部品", "6B1410001", "8A1410001"),
    ("情報・通信機器", "情報・通信機器", "6B1610001", "8A1610001"),
]
annual_rows = []
period_rows = []
for label, weight_label, input_id, output_id in sectors:
    i = io["PRIO11_" + input_id]
    o = io["PRIO11_" + output_id]
    s = float(w[weight_label])
    v = (o - s * i) / (1 - s)
    for y in io.index:
        annual_rows.append((y, label, s, i[y], o[y], v[y], 100 * o[y] / i[y]))
    for a, b in [(2007, 2012), (2012, 2014), (2012, 2015)]:
        oc = 100 * (o[b] - o[a]) / (1 - s) / v[a]
        ic = -100 * s * (i[b] - i[a]) / (1 - s) / v[a]
        total = 100 * (v[b] / v[a] - 1)
        assert abs(total - oc - ic) < 1e-9
        period_rows.append(
            (
                label,
                a,
                b,
                100 * (o[b] / o[a] - 1),
                100 * (i[b] / i[a] - 1),
                oc,
                ic,
                total,
            )
        )
an = pd.DataFrame(
    annual_rows,
    columns=[
        "年",
        "部門",
        "中間投入比率",
        "投入物価",
        "産出物価",
        "単位付加価値",
        "交易条件",
    ],
)
per = pd.DataFrame(
    period_rows,
    columns=[
        "部門",
        "開始年",
        "終了年",
        "産出物価変化率_pct",
        "投入物価変化率_pct",
        "産出寄与_pp",
        "投入寄与_pp",
        "単位付加価値変化率_pct",
    ],
)
an.to_csv(HERE / "IOPI_annual.csv", index=False, encoding="utf-8-sig")
per.to_csv(HERE / "IOPI_periods.csv", index=False, encoding="utf-8-sig")
cg = cg.rename(
    columns={
        "PRCG20_2400000000": "輸出総平均_円",
        "PRCG20_2300000000": "輸出総平均_契約通貨",
        "PRCG20_2400620001": "輸出輸送用機器_円",
        "PRCG20_2300620001": "輸出輸送用機器_契約通貨",
        "PRCG20_2600000000": "輸入総平均_円",
        "PRCG20_2500000000": "輸入総平均_契約通貨",
    }
)
cg.index.name = "年"
cg.to_csv(HERE / "CGPI_annual.csv", encoding="utf-8-sig")
cgrows = []
for a, b in [(2007, 2012), (2012, 2014), (2012, 2015)]:
    cgrows.append(
        dict(開始年=a, 終了年=b, **(100 * (cg.loc[b] / cg.loc[a] - 1)).to_dict())
    )
pd.DataFrame(cgrows).to_csv(
    HERE / "CGPI_periods.csv", index=False, encoding="utf-8-sig"
)

# 3. Link back to episode 03's same-vintage SNA calculations.
base = (
    pd.read_csv(HERE.parent / "03" / "SNA.csv")
    .query("業種=='製造業'")
    .set_index("暦年")
)
cols = [
    "時間当たり実質生産性_2020年円",
    "付加価値デフレーター_2020年100",
    "時間当たり名目生産性_円",
    "時間当たり名目雇用者報酬_円",
    "消費デフレーター_2020年100",
    "時間当たり実質雇用者報酬_2020年円",
    "調整報酬比率_pct",
]
assert np.allclose(indexed(base[cols[1]]), sna.iloc[:, 0])
r = []
for a, b in [(1994, 2012), (2007, 2012), (2012, 2014), (2012, 2015), (2012, 2025)]:
    rat = base.loc[b, cols].astype(float) / base.loc[a, cols].astype(float)
    assert (
        abs(rat.iloc[0] * rat.iloc[1] * rat.iloc[6] / rat.iloc[4] - rat.iloc[5]) < 1e-7
    )
    r.append(dict(開始年=a, 終了年=b, **(100 * (rat - 1)).to_dict()))
pd.DataFrame(r).to_csv(
    HERE / "SNA_wages_periods.csv", index=False, encoding="utf-8-sig"
)

# 1994年＝100の価格変化に対する、前年価格評価による年次寄与。
v = N.iloc[1:].T
q = Q.iloc[1:].T
prev = v.shift() * q / q.shift()
total_prev = N.loc[12].shift() * Q.loc[12] / Q.loc[12].shift()
contrib = (v - prev).mul(sna.iloc[:, 0].shift() / total_prev, axis=0).iloc[1:]
contrib.columns = source.loc[source.年 == 1994, "部門"].tolist()[1:]
assert contrib.columns[[9, 11]].tolist() == ["電子部品・デバイス", "情報・通信機器"]
contrib["残差"] = sna.iloc[:, 0].diff() - contrib.sum(axis=1)
assert contrib["残差"].abs().max() < 0.002
contrib.to_csv(HERE / "price_contributions_pp.csv", encoding="utf-8-sig")
print(contrib.sum().round(4))
factors = pd.read_csv(RAW / "factors.csv")
factors["就業時間計"] = factors.就業者 * factors.時間
factors["雇用時間計"] = factors.雇用者 * factors.時間
comparison = {}
for label, excluded in [
    ("製造業", []),
    ("電子関連2業種を除く", [10, 12]),
    ("電気機械も除く", [10, 11, 12]),
]:
    if not excluded:
        h = factors.loc[factors.番号 == 0].set_index("年")
        nominal = N.loc[12]
        price = sna.iloc[:, 0]
    else:
        ids = [i for i in range(13, 28) if i - 12 not in excluded]
        nominal = N.loc[ids].sum()
        price = reaggregate(ids)
        h = (
            factors.loc[~factors.番号.isin([0] + excluded)]
            .groupby("年")
            .sum(numeric_only=True)
        )
    assert abs(nominal - h.粗付加価値).max() < 1
    wage = h.雇用者報酬 / h.雇用時間計
    out = pd.DataFrame(
        {
            "付加価値価格": price,
            "実質労働生産性": indexed(nominal / price / h.就業時間計),
            "名目労働生産性": indexed(nominal / h.就業時間計),
            "名目時間報酬": indexed(wage),
            "実質時間報酬": indexed(wage / base[cols[4]]),
        }
    )
    assert not out.isna().any().any()
    comparison[label] = out
pd.concat(comparison, names=["対象", "年"]).to_csv(
    HERE / "sector_indices.csv", encoding="utf-8-sig"
)
print(pd.DataFrame({k: t.iloc[-1] - 100 for k, t in comparison.items()}).round(3))


def chart_finish(fig, filename):
    fig.savefig(OUT / filename, dpi=170, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def grid_y(ax):
    ax.grid(axis="y", color=grid, linewidth=0.8)
    ax.set_axisbelow(True)


# Figure 1: long-run context.
fig, ax = plt.subplots(figsize=(9.3, 4.9), layout="constrained")
ax.plot(sna.index, sna.iloc[:, 0], color=blue, lw=2.8, label="製造業全体")
ax.plot(
    sna.index, sna.iloc[:, 2], color=orange, lw=2.8, label="電子関連2業種を除く（試算）"
)
ax.axvspan(2007, 2012, color="#dfe9f2", alpha=0.6, zorder=0)
for y in [1994, 2012, 2025]:
    for col, colr, dy in [(0, blue, -12), (2, orange, 9)]:
        v = sna.loc[y].iloc[col]
        ax.scatter(y, v, color=colr, s=24, zorder=5)
        if y != 1994:
            ax.annotate(
                f"{v:.1f}",
                (y, v),
                xytext=(6 if y == 2025 else 0, dy - 4 if col == 0 else dy),
                textcoords="offset points",
                ha="center",
                color=colr,
                fontsize=11,
                weight="bold",
            )
ax.set_title(
    "電子関連を除くと、長期の価格低下はほぼ消える",
    loc="left",
    fontweight="bold",
    fontsize=16,
    pad=13,
)
ax.set_ylabel("付加価値デフレーター（1994年＝100）")
ax.set_xlim(1993.6, 2026.6)
ax.set_ylim(60, 105)
ax.set_xticks([1994, 2000, 2007, 2012, 2020, 2025])
ax.legend(loc="lower left", frameon=False, fontsize=10)
grid_y(ax)
chart_finish(fig, "04_chart_sna.png")

# Figure 2: FX conversion, with separate unit value-added chart for like industry comparison.
fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 4.7), layout="constrained", sharex=True)
trans = an[an.部門 == "輸送機械"].set_index("年")
for c, color, label in [
    ("輸出輸送用機器_円", blue, "円建て"),
    ("輸出輸送用機器_契約通貨", orange, "契約通貨建て"),
]:
    ax.plot(
        cg.index,
        indexed(cg[c]),
        color=color,
        lw=2.6,
        marker="o",
        markersize=3,
        label=label,
    )
for c, color, label, ls in [
    ("単位付加価値", blue, "単位付加価値指数", "-"),
    ("産出物価", orange, "産出物価", "--"),
    ("投入物価", green, "投入物価", ":"),
]:
    bx.plot(
        trans.index,
        indexed(trans[c]),
        color=color,
        lw=2.5,
        ls=ls,
        marker="o" if ls == "-" else None,
        markersize=3,
        label=label,
    )
for a in (ax, bx):
    a.axhline(100, color=gray, lw=0.8)
    a.axvspan(2007, 2012, color="#dfe9f2", alpha=0.6, zorder=0)
    a.set_xticks([2007, 2010, 2012, 2014, 2015])
    a.legend(loc="best", frameon=False, fontsize=10)
    grid_y(a)
ax.set_ylabel("年平均（2007年＝100）")
ax.set_title("輸送用機器の輸出物価", loc="left", fontsize=14, fontweight="bold")
bx.set_title("輸送機械の投入と産出", loc="left", fontsize=14, fontweight="bold")
fig.suptitle(
    "円高期に落ちた円建て輸出物価、2012年以降に反転",
    fontsize=16,
    fontweight="bold",
    x=0.02,
    ha="left",
)
chart_finish(fig, "04_chart_transport.png")

# Figure 3: decomposition across industries, symmetric layout with signed contributions.
labels = [z[0] for z in sectors]
fig, axs = plt.subplots(
    1, 2, figsize=(11.2, 5.45), layout="constrained", sharey=True, sharex=True
)
yy = np.arange(len(labels))
for ax, (a, b) in zip(axs, [(2007, 2012), (2012, 2014)]):
    z = per[(per.開始年 == a) & (per.終了年 == b)].set_index("部門").loc[labels]
    ax.barh(yy - 0.18, z["産出寄与_pp"], 0.33, color=blue, label="産出物価の寄与")
    ax.barh(yy + 0.18, z["投入寄与_pp"], 0.33, color=orange, label="投入物価の寄与")
    ax.scatter(
        z["単位付加価値変化率_pct"],
        yy,
        marker="D",
        color="#102c40",
        s=27,
        zorder=6,
        label="合計",
    )
    ax.axvline(0, color=gray, lw=0.8)
    ax.set_title(f"{a}〜{b}年", fontsize=14, fontweight="bold")
    ax.grid(axis="x", color=grid, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("寄与（ポイント）／合計（%）")
axs[0].set_yticks(yy, labels)
axs[0].invert_yaxis()
axs[1].legend(loc="lower right", frameon=False, fontsize=10)
fig.suptitle(
    "産出と投入の価格変化を分けると、業種の違いが見える",
    x=0.02,
    ha="left",
    fontsize=16,
    fontweight="bold",
)
chart_finish(fig, "04_chart_contributions.png")
print(
    "All 22 BOJ series: complete monthly coverage; contribution sums reconcile; SNA index verified."
)
print(sna.loc[[1994, 2007, 2012, 2014, 2025]].round(3))
print(per.round(2).to_string(index=False))
