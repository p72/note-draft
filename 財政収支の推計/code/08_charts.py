"""記事08の図2枚を作る（白背景）.

使い方: python 08_charts.py <08_budget2035.py の出力csv（scenario.csv）> <出力フォルダ>
図1: 令和9年度予算案の一般会計が前年度当初から29.3兆円増えた内訳（財務省「令和9年度予算のポイント」予算フレーム、億円）
図2: 国・地方のPBと公債等残高（名目GDP比、2026〜2035年度）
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
BLUE, ORANGE, GREEN, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#8a8986"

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

# ---- 図2 ----
df = pd.read_csv(SRC)
# 色＝税収の置き方、実線＝減税は2年で終了、破線＝減税を続ける
DASH, DOT = (0, (5, 2)), (0, (1, 1.3))
LINES = [("budget15", "税収が強い（弾性値1.5）、減税は2年で終了", GREEN, "-"), ("perm15", "税収が強い（弾性値1.5）、減税を続ける", GREEN, DASH),
         ("budget", "控えめ（弾性値ほぼ1.0）、減税は2年で終了", ORANGE, "-"), ("perm", "控えめ（弾性値ほぼ1.0）、減税を続ける", ORANGE, DASH),
         ("base", "7月試算（予算案の前）", GRAY, DOT)]
fig, axs = plt.subplots(1, 2, figsize=(11, 5.6), dpi=200, facecolor="white")
for ax, col, title, nd, off in [(axs[0], "pb", "基礎的財政収支（PB）", 1, {}), (axs[1], "debt", "借金の残高（公債等残高）", 0, {"base": 0.6, "perm": -0.6})]:
    for s, lab, c, ls in LINES:
        y = df[df.scen == s].set_index("year")[col]
        ax.plot(y.index, y, color=c, ls=ls, lw=2, label=lab)
        ax.text(2035.2, y[2035] + off.get(s, 0), f"{y[2035]:+.1f}" if nd else f"{y[2035]:.0f}", va="center", fontsize=10.5, color=INK)
    ax.set_title(title + "　名目GDP比、％", loc="left", fontsize=12, color=INK)
    ax.set_xlim(2025.8, 2036.1)
    ax.set_xticks([2026, 2027, 2029, 2031, 2033, 2035])
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=10, length=2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
axs[1].set_yticks(range(165, 190, 5))
axs[0].axhline(0, color=MUTED, lw=1)
axs[0].text(2030.0, 0.04, "↑黒字", fontsize=9, color=MUTED, va="bottom")
h, lab = axs[0].get_legend_handles_labels()
fig.legend(h, lab, loc="upper left", bbox_to_anchor=(0.015, 0.94), ncol=3, frameon=False, fontsize=9)
fig.suptitle("国と地方の財政はどうなるか（年度）", x=0.02, ha="left", fontsize=14, color=INK)
fig.text(0.02, 0.015, "資料：内閣府「経済財政モデル」のPython再現による試算（内閣府・財務省の試算ではない）。7月試算は内閣府「中長期の経済財政に関する試算」（2026年7月）の再現。\n"
         "復旧・復興、GX、AI・半導体、つなぎ国債の経費と財源を除く。", fontsize=8.5, color=MUTED, linespacing=1.4)
fig.tight_layout(rect=(0, 0.075, 1, 0.85))
fig.savefig(OUT / "08_chart_budget2035.png", facecolor="white")
