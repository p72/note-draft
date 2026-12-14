"""記事の図を作る。先に analyze.py を実行して data/rolling.csv と data/decomp.csv を作っておく。"""
import os

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

H = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(H, "data")
OUT = os.path.dirname(H)
for name in ["Noto Sans CJK JP", "IPAexGothic", "Hiragino Sans", "Yu Gothic", "Meiryo"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False


def save(fig, name, src):
    fig.text(0.01, 0.01, src, fontsize=8, color="dimgray")
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(os.path.join(OUT, name), dpi=130)
    plt.close(fig)


# 図1 家計調査：購入数量と実質価格
df = pd.read_csv(os.path.join(DATA, "monthly.csv"), index_col=0, parse_dates=True)
Y = df.groupby(df.index.year).agg(q=("q", "sum"), cpi=("cpi", "mean"), g=("cpi_gas", "mean"), hh=("hhsize", "mean"))
Y = Y.loc[:2025]
Y["rp"] = Y.g / Y.cpi
I = Y / Y.loc[2019] * 100
fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(I.index, I.q, "o-", color="#1f77b4", label="ガソリン購入数量（L／世帯）")
ax.plot(I.index, I.rp, "s-", color="#d62728", label="実質ガソリン価格（ガソリンCPI÷総合CPI）")
ax.plot(I.index, I.hh, "^-", color="gray", label="世帯人員")
ax.axhline(100, color="k", lw=0.5)
ax.set_ylim(55, 118)
ax.legend(fontsize=9, loc="lower right")
ax.grid(alpha=0.3)
ax.set_title("図1　家計のガソリン購入数量と実質価格（2019年＝100）")
save(fig, "01_chart_fies.png", "出典：総務省「家計調査」（二人以上の世帯）、「消費者物価指数」より作成")

# 図2 自動車燃料消費量調査：燃料＝走行キロ×原単位
m = pd.read_csv(os.path.join(DATA, "mlit_gasoline_total.csv"), index_col=0)
m["lkm"] = m.fuel_kl / m.vkt_1000km
J = m / m.loc[2019] * 100
fig, ax = plt.subplots(figsize=(9, 5))
for col, lab, c in [("fuel_kl", "燃料消費量", "#1f77b4"), ("vkt_1000km", "走行キロ", "#2ca02c"),
                    ("lkm", "1kmあたり燃料（L/km）", "#ff7f0e")]:
    ax.plot(J.index, J[col], "o-", label=lab, color=c)
ax.axhline(100, color="k", lw=0.5)
ax.legend(fontsize=9)
ax.grid(alpha=0.3)
ax.set_xlabel("年度")
ax.set_title("図2　ガソリン車の燃料消費量・走行キロ・燃料原単位（2019年度＝100）")
save(fig, "01_chart_mlit.png", "出典：国土交通省「自動車燃料消費量調査」総括表（ガソリン、営業用＋自家用）より作成")

# 図3 自家用乗用車の車種別走行キロ
pp = pd.read_csv(os.path.join(DATA, "mlit_passenger.csv"), header=[0, 1], index_col=0)
K = pp["vkt_billion_km"]
fig, ax = plt.subplots(figsize=(9, 5))
lab = {"普通": "普通車", "小型": "小型車", "HV": "ハイブリッド車", "軽": "軽自動車"}
col = {"普通": "#8c564b", "小型": "#9467bd", "HV": "#2ca02c", "軽": "#ff7f0e"}
for k in K.columns:
    ax.plot(K.index, K[k], "o-", label=lab[k], color=col[k])
ax.legend(fontsize=9, ncol=4)
ax.grid(alpha=0.3)
ax.set_ylabel("十億km")
ax.set_xlabel("年度")
ax.set_title("図3　自家用乗用車（ガソリン）の車種別走行キロ")
save(fig, "01_chart_hv.png", "出典：国土交通省「自動車燃料消費量調査」総括表（自家用・旅客）より作成。ハイブリッド車は乗用車（ハイブリッド）")

# 図4 ローリング弾力性
r = pd.read_csv(os.path.join(DATA, "rolling.csv"))
fig, ax = plt.subplots(figsize=(9, 5))
ax.errorbar(r.end, r.elasticity, yerr=1.96 * r.se, fmt="o-", color="#9467bd", capsize=3)
ax.axhline(0, color="k", lw=0.6)
ax.axhline(-0.09, color="gray", ls="--", lw=0.8)
ax.text(r.end.min(), -0.085, "メタ分析（公表バイアス補正後）の短期弾力性 −0.09", fontsize=8, color="gray")
ax.set_xlabel("推計期間（10年）の最終年")
ax.grid(alpha=0.3)
ax.set_title("図4　ガソリン購入数量の短期価格弾力性（前年同月比モデル、95%信頼区間）")
save(fig, "01_chart_rolling.png", "出典：総務省「家計調査」「消費者物価指数」より筆者推計。メタ分析は Havranek, Irsova and Janda (2012)")

# 図5 要因分解
dc = pd.read_csv(os.path.join(DATA, "decomp.csv"), index_col=0)["log_pt"]
labels = {"実質価格": "実質価格", "実質消費支出": "実質消費支出\n（所得・活動量）", "トレンド": "トレンド\n（燃費・保有構造）", "残差": "残差"}
fig, ax = plt.subplots(figsize=(9, 5))
ax.bar([labels[k] for k in dc.index], dc.values, color=["#d62728", "#2ca02c", "#1f77b4", "gray"])
for i, v in enumerate(dc.values):
    ax.text(i, v - 0.2, f"{v:+.1f}", ha="center", va="top", fontsize=10)
ax.axhline(0, color="k", lw=0.6)
ax.set_ylim(-8, 1)
ax.grid(axis="y", alpha=0.3)
ax.set_title(f"図5　世帯当たりガソリン購入数量の変化の要因分解（2019→2024年、合計 {dc.sum():+.1f}）")
ax.set_ylabel("対数差×100")
save(fig, "01_chart_decomp.png", "出典：総務省「家計調査」「消費者物価指数」より筆者推計。価格・消費支出は前年同月比モデル、トレンドは水準モデルの推計値を組み合わせた参考値")
print("charts done")
