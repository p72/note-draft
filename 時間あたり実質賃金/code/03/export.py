from analyse import *
from cashcalc import cash, gap
import matplotlib as mpl
import matplotlib.pyplot as plt

mpl.rcParams.update(
    {
        "font.family": "Noto Sans CJK JP",
        "font.size": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "text.color": "#152F44",
        "xtick.color": "#516474",
        "ytick.color": "#516474",
        "axes.unicode_minus": False,
    }
)
col = ["#0764A3", "#C45216"]
gray = "#536C7C"
fig, axes = plt.subplots(1, 2, figsize=(13, 6.9))
fig.subplots_adjust(left=0.067, right=0.965, bottom=0.21, top=0.75, wspace=0.20)
fig.text(
    0.04, 0.907, "製造業の生産性は約2.1倍、実質報酬は約1.2倍", size=24, weight="bold"
)
fig.text(0.04, 0.846, "日本   /   1994〜2025年  ・  1994年＝100", size=13, color=gray)
for i, (ax, t, name) in enumerate(
    zip(axes, [m, s], ["製造業", "サービス業（不動産業を除く）"])
):
    ax.set_title(name, loc="left", fontsize=16, weight="bold", pad=10)
    ax.set(
        ylim=(90, 220),
        xlim=(1994, 2031),
        xticks=[1994, 2000, 2005, 2010, 2015, 2020, 2025],
        yticks=np.arange(100, 221, 20),
    )
    ax.tick_params(length=0, pad=7, labelsize=11)
    for j, k in enumerate(["prod", "rw"]):
        y = t[k] / t[k].iloc[0] * 100
        ax.plot(
            yrs,
            y,
            color=col[j],
            lw=3,
            linestyle="-" if j == 0 else (0, (4, 1.6)),
            zorder=4,
            label=["時間当たり実質労働生産性", "時間当たり実質雇用者報酬"][j],
        )
        ax.scatter(2025, y.iloc[-1], color=col[j], s=35, zorder=5)
        ax.text(
            2025.85,
            y.iloc[-1],
            f"{y.iloc[-1]:.1f}",
            va="center",
            color=col[j],
            weight="bold",
            size=14,
        )
    ax.grid(axis="y", color="#e0e7eb")
    ax.axhline(100, lw=1, color="#94A6B1")
fig.legend(
    *axes[0].get_legend_handles_labels(),
    loc="upper right",
    bbox_to_anchor=(0.97, 0.89),
    ncol=2,
    frameon=False,
    fontsize=13,
)
fig.text(
    0.04,
    0.083,
    "内閣府「2025年度国民経済計算」から試算。実質報酬は雇主負担分を含み、家計消費デフレーター（帰属家賃を除く）で実質化。",
    size=11,
    color=gray,
)
fig.text(
    0.04,
    0.042,
    "サービス業は公務・教育・保健衛生等を含む10業種。自営業者等の労働時間は同じ業種の雇用者と同じと仮定。",
    size=11,
    color=gray,
)
fig.savefig("../../03_chart_productivity.png", dpi=165)
plt.close()


def save(t, f):
    t.to_csv(f + ".csv", encoding="utf-8-sig", float_format="%.8f")


cols = [
    "名目付加価値_十億円",
    "連鎖実質付加価値_十億円",
    "付加価値デフレーター_2020年100",
    "就業者_万人",
    "雇用者_万人",
    "就業者推計総時間_万時間",
    "雇用者総時間_万時間",
    "雇用者時間シェア_pct",
    "雇用者報酬_十億円",
    "時間当たり名目雇用者報酬_円",
    "時間当たり実質雇用者報酬_2020年円",
    "消費デフレーター_2020年100",
    "時間当たり実質生産性_2020年円",
    "時間当たり名目生産性_円",
    "調整ULC",
    "雇用者報酬対実質付加価値",
    "調整報酬比率_pct",
    "就業者当たり実質付加価値_万円",
    "時間当たり実質生産性_自営等時間1.25倍",
]
d = pd.concat(T, names=["業種", "暦年"])
d.columns = cols
save(d, "SNA")
save(cash.rename_axis(["就業形態", "業種"]), "Cash2025")
save(gap(), "Cash_gap")
out = []
for a, b in [
    (1994, 2025),
    (1998, 2025),
    (2000, 2025),
    (1994, 2019),
    (2019, 2025),
    (2012, 2025),
] + [(y, y + 1) for y in yrs[:-1]]:
    for g, title in [
        (two, "製造業とそれ以外"),
        (three, "製造業・サービス11業種・残り"),
        (sixteen, "16業種"),
    ]:
        within, mix = split(g, a, b)
        out.append(
            [
                a,
                b,
                title,
                within.sum(),
                mix.sum(),
                change(total.rw, a, b),
                mix.sum() * total.rw[a] / total.rw[1994],
            ]
        )
save(
    pd.DataFrame(
        out,
        columns=[
            "初年",
            "終年",
            "分類",
            "業種内寄与度_pp",
            "構成寄与度_pp",
            "変化率_pct",
            "構成寄与度_1994年基準pp",
        ],
    ),
    "Shift_share",
)
print("ok", len(d))
