"""記事08の図3枚を作る（白背景）.

使い方: python 08_charts.py <08_budget2040.py の出力csv（scenario.csv）> <出力フォルダ>
図1: 令和9年度予算案の一般会計が前年度当初から29.3兆円増えた内訳（財務省「令和9年度予算のポイント」予算フレーム、億円）
図2・図3: 国・地方のPBと公債等残高（名目GDP比、2026〜2040年度）。図2は食料品の減税が2年で終わる場合、図3はずっと続ける場合
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import pandas as pd

SRC, OUT = sys.argv[1], Path(sys.argv[2])
HAVE = {f.name for f in fm.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ["Noto Sans JP", "Noto Sans CJK JP", "IPAPGothic", "IPAGothic"] if f in HAVE]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, GREEN = "#2a78d6", "#eb6834", "#1baf7a"

# ---- 図1 ----
SPEND = [("「強く豊かな日本」投資枠", 79080), ("地方に配るお金（交付税など）", 49118), ("防衛", 43537), ("予備費", 35000),
         ("国債費（利払いなど）", 33900), ("社会保障", 18305), ("新しい特別会計への繰入れ", 9565)]
SPEND.append(("その他", 293495 - sum(v for _, v in SPEND)))
FUND = [("税収", 160260), ("新規国債", 99280), ("その他収入（基金の返納など）", 33955)]
assert SPEND[-1][1] == 235634 - 210645 + 1 and sum(v for _, v in FUND) == 293495

fig, axs = plt.subplots(2, 1, figsize=(9, 6.6), dpi=200, facecolor="white", height_ratios=[len(SPEND), len(FUND)], sharex=True)
for ax, rows, c, title in [(axs[0], SPEND, BLUE, "何に増えたか"), (axs[1], FUND, ORANGE, "何でまかなったか")]:
    ax.barh([r[0] for r in rows], [r[1] / 1e4 for r in rows], color=c, height=0.6)
    for i, (_, v) in enumerate(rows):
        ax.text(v / 1e4 + 0.2, i, f"+{v / 1e4:.1f}", va="center", fontsize=10.5, color=INK)
    ax.invert_yaxis()
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.set_xlim(0, 18)
    ax.set_xticks([])
    ax.tick_params(length=0, labelsize=10.5, labelcolor=INK)
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(MUTED)
fig.suptitle("令和9年度予算案は前年度の当初予算より29.3兆円多い（内訳、兆円）", x=0.02, ha="left", fontsize=14, color=INK)
fig.text(0.02, 0.012, "資料：財務省「令和9年度予算のポイント」。社会保障と防衛は投資枠の分を除く。", fontsize=8.5, color=MUTED)
fig.tight_layout(rect=(0, 0.03, 1, 0.985))
fig.savefig(OUT / "08_chart_budget2027.png", facecolor="white")

# ---- 図2・図3 ----
df = pd.read_csv(SRC)
# 色＝成長の前提、実線＝控えめな税収、破線＝税収弾性値1.5。2枚で目盛りをそろえる
DASH = (0, (5, 2))
LINES = [("15_s1", "成長戦略実現①：税収が強い（弾性値1.5）", BLUE, DASH), ("_s1", "成長戦略実現①：控えめ（ほぼ1.0）", BLUE, "-"),
         ("15_s2", "成長戦略実現②：税収が強い（弾性値1.5）", GREEN, DASH), ("_s2", "成長戦略実現②：控えめ（ほぼ1.0）", GREEN, "-"),
         ("_gen", "現状投影（参考）：控えめ（ほぼ1.0）", ORANGE, "-")]
PANELS = [("pb", "基礎的財政収支（PB）", (-0.8, 4.8)), ("debt", "借金の残高（公債等残高）", (145, 196))]
OFF = {("_s1", "pb"): 0.06, ("_s2", "pb"): -0.06, ("_gen", "pb"): 0.12}      # 右端の数字が重ならないようずらす


def forecast(policy, title, note, name):
    fig, axs = plt.subplots(1, 2, figsize=(12, 6), dpi=200, facecolor="white")
    for ax, (col, head, ylim) in zip(axs, PANELS):
        for s, lab, c, ls in LINES:
            y = df[df.scen == policy + s].set_index("year")[col]
            v = y[2040]
            ax.plot(y.index, y, color=c, ls=ls, lw=2.1, label=lab)
            txt = f"{v:.0f}" if col == "debt" else "±0.0" if abs(v) < 0.05 else f"{v:+.1f}".replace("-", "▲")
            ax.text(2040.2, v + OFF.get((s, col), 0), txt, va="center", fontsize=10.5, color=c)
        ax.set_title(head + "　名目GDP比、％", loc="left", fontsize=12, color=INK)
        ax.set_xlim(2025.8, 2041.5)
        ax.set_ylim(*ylim)
        ax.set_xticks(range(2026, 2041, 2))
        ax.grid(axis="y", color=GRID, lw=0.7)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, labelsize=10, length=2)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(MUTED)
    axs[0].axhline(0, color=MUTED, lw=1)
    h, lab = axs[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper left", bbox_to_anchor=(0.015, 0.94), ncol=3, frameon=False, fontsize=9.5)
    fig.suptitle(title, x=0.02, ha="left", fontsize=14, color=INK)
    fig.text(0.02, 0.015, "資料：内閣府「経済財政モデル」のPython再現による試算（内閣府・財務省の試算ではない）。土台は内閣府「中長期の経済財政に関する試算」（2026年7月）の再現。\n"
             + note + "復旧・復興、GX、AI・半導体、つなぎ国債の経費と財源を除く。残高の縦軸は0から始まらない。", fontsize=8.5, color=MUTED, linespacing=1.4)
    fig.tight_layout(rect=(0, 0.075, 1, 0.9))
    fig.savefig(OUT / name, facecolor="white")


forecast("budget", "食料品の減税が2年で終わる場合、国と地方の財政はどうなるか（年度）", "食料品の消費税1％は2027・2028年度。", "08_chart_budget2040.png")
forecast("perm", "食料品の減税をずっと続ける場合、国と地方の財政はどうなるか（年度）", "食料品の消費税1％は2040年度まで続く。", "08_chart_budget2040_perm.png")
