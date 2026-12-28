"""第5回。製造業の付加価値の分配。入力CSVは第3・4回と共有する。"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt

HERE = Path(__file__).resolve().parent
out = HERE.parent.parent


def save(x, file):
    x.to_csv(HERE / file, encoding="utf-8-sig", float_format="%.8f")


d = pd.read_csv(HERE.parent / "04/input/factors.csv").query("番号==0").set_index("年")
b = pd.read_csv(HERE.parent / "03/SNA.csv").query('業種=="製造業"').set_index("暦年")
assert list(d.index) == list(b.index) == list(range(1994, 2026))
parts = ["固定資本減耗", "雇用者報酬", "営業余剰等", "税等"]
assert (d[parts].sum(axis=1) - d.粗付加価値).abs().max() < 0.3
assert (d.純付加価値 - d.税等 - d.国内要素所得).abs().max() < 0.2
assert (d.粗付加価値 - d.固定資本減耗 - d.純付加価値).abs().max() < 0.2
assert (d.国内要素所得 - d.雇用者報酬 - d.営業余剰等).abs().max() < 0.2
# 十億円÷万時間 → 10万倍して円/時間
hj = d.就業者 * d.時間
he = d.雇用者 * d.時間
hourly = d.loc[:, "粗付加価値":"営業余剰等"].div(hj, axis=0) * 1e5
hourly["雇用者1時間あたり報酬"] = d.雇用者報酬 / he * 1e5
assert np.allclose(hourly.雇用者1時間あたり報酬, b["時間当たり名目雇用者報酬_円"])
save(hourly, "hourly_yen.csv")
shares = d[parts].div(d.粗付加価値, axis=0) * 100
shares["純付加価値に占める雇用者報酬"] = 100 * d.雇用者報酬 / d.純付加価値
shares["国内要素所得に占める雇用者報酬"] = 100 * d.雇用者報酬 / d.国内要素所得
shares["第3回の調整分配率"] = shares.雇用者報酬 * hj / he
assert np.allclose(shares["第3回の調整分配率"], b["調整報酬比率_pct"])
save(shares, "shares_pct.csv")
g = pd.DataFrame(
    {
        "実質生産性": b["時間当たり実質生産性_2020年円"],
        "付加価値価格": b["付加価値デフレーター_2020年100"],
        "名目生産性": hourly.粗付加価値,
        "調整分配率": shares["第3回の調整分配率"],
        "名目時間報酬": hourly.雇用者1時間あたり報酬,
        "家計消費価格": b["消費デフレーター_2020年100"],
        "実質時間報酬": b["時間当たり実質雇用者報酬_2020年円"],
    }
)
g.index.name = "年"
periods = [
    (1994, 2025),
    (1994, 2012),
    (2012, 2025),
    (1994, 2019),
    (2019, 2025),
    (2007, 2012),
    (2012, 2019),
]


def changes(df, log=False):
    r = pd.DataFrame({f"{a}–{z}": df.loc[z] / df.loc[a] for a, z in periods}).T
    r.index.name = "期間"
    return (np.log(r) if log else r - 1) * 100


save(changes(g), "periods_pct.csv")
terms = pd.DataFrame(
    {
        "実質生産性": g.実質生産性,
        "付加価値価格対家計消費価格": g.付加価値価格 / g.家計消費価格,
        "就業者時間対雇用者時間": hj / he,
        "国内要素所得対粗付加価値": d.国内要素所得 / d.粗付加価値,
        "雇用者報酬対国内要素所得": d.雇用者報酬 / d.国内要素所得,
        "実質時間報酬": g.実質時間報酬,
    }
)
delta = changes(terms, True)
assert (delta.iloc[:, :5].sum(axis=1) - delta.iloc[:, 5]).abs().max() < 1e-6
save(delta, "log_decomposition.csv")
print(changes(g).round(2).to_string())
print(shares.loc[[1994, 2009, 2012, 2019, 2025]].round(2).to_string())
print((hourly.iloc[-1] - hourly.iloc[0]).round(2))
print(
    "3年平均の比率",
    shares.iloc[[0, 1, 2, -3, -2, -1]]
    .groupby([0, 0, 0, 1, 1, 1])
    .mean()
    .round(3)
    .to_string(),
)
mpl.rcParams.update(
    {
        "font.family": next(
            (
                f
                for f in ["Noto Sans CJK JP", "Hiragino Sans", "Yu Gothic"]
                if f in mpl.font_manager.get_font_names()
            ),
            "sans-serif",
        ),
        "font.size": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "text.color": "#172b42",
        "xtick.color": "#456075",
        "ytick.color": "#172b42",
        "axes.unicode_minus": False,
    }
)
colors = ["#276b9e", "#218879", "#c97532", "#7b667f"]


def finish(fig, name, note):
    fig.text(0.038, 0.045, note, fontsize=10.5, color="#456075")
    fig.savefig(out / name, dpi=160, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)


fig, ax = plt.subplots(figsize=(10.6, 5.1))
fig.subplots_adjust(left=0.235, right=0.95, bottom=0.215, top=0.747)
fig.text(
    0.038,
    0.895,
    "製造業の1時間あたり名目付加価値は2,692円増えた",
    weight="bold",
    size=19,
)
fig.text(
    0.038,
    0.811,
    "1994年から2025年までの増減額   ／   分母はすべて就業者の推計総労働時間",
    color="#456075",
)
y = np.arange(4)
diff = hourly[parts].iloc[-1] - hourly[parts].iloc[0]
ax.barh(y, diff, height=0.56, color=colors)
for j, v in enumerate(diff):
    ax.text(
        v + (22 if v > 0 else -22),
        j,
        format(v, "+,.0f").replace("-", "−") + "円",
        va="center",
        ha="left" if v > 0 else "right",
        weight="bold",
        size=14,
    )
ax.set_yticks(y, ["固定資本減耗", "雇用者報酬", "営業余剰・混合所得", "税 − 補助金"])
ax.set_xlim(-455, 1510)
ax.invert_yaxis()
ax.axvline(0, color="#7891a4", lw=1)
ax.set_xticks([0, 400, 800, 1200])
ax.tick_params(length=0, pad=6)
ax.grid(axis="x", color="#e0e7eb")
ax.set_axisbelow(True)
finish(
    fig,
    "05_chart_hourly.png",
    "内閣府「2025年度国民経済計算」付表2・3から計算。税は生産・輸入品に課される税。",
)
fig, ax = plt.subplots(figsize=(10.6, 5.9))
fig.subplots_adjust(left=0.084, right=0.715, bottom=0.19, top=0.77)
fig.text(
    0.038, 0.905, "雇用者報酬の割合は、何を分母にするかで変わる", weight="bold", size=19
)
fig.text(
    0.038,
    0.827,
    "製造業   ／   各年の雇用者報酬総額を3通りの分母で割った比率（％）",
    color="#456075",
)
for i, (series, label) in enumerate(
    [
        (shares.iloc[:, 5], "国内要素所得"),
        (shares.iloc[:, 4], "純付加価値"),
        (shares.雇用者報酬, "粗付加価値"),
    ]
):
    ax.plot(series.index, series, lw=2.6, color=colors[i], ls=["-", "--", "-"][i])
    ax.scatter([1994, 2025], series.iloc[[0, -1]], s=24, color=colors[i])
    ax.text(
        2025.65,
        series.iloc[-1] + [2.2, -1.9, 0][i],
        f"{series.iloc[-1]:.1f}％  {label}",
        color=colors[i],
        va="center",
        size=12.5,
        weight="bold",
    )
    ax.text(
        1994,
        series.iloc[0] + 2,
        f"{series.iloc[0]:.1f}",
        color=colors[i],
        size=11,
        weight="bold",
    )
ax.set(
    xlim=(1993.55, 2025.25),
    ylim=(40, 100),
    xticks=[1994, 2000, 2005, 2009, 2012, 2019, 2025],
)
ax.grid(axis="y", color="#dde5eb")
ax.tick_params(length=0, pad=7)
ax.set_axisbelow(True)
finish(
    fig,
    "05_chart_shares.png",
    "内閣府「2025年度国民経済計算」付表2から計算。自営業者等の労働報酬は加算していない。",
)
