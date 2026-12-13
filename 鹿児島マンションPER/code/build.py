"""鹿児島の「マンションPER」（新築70㎡価格 ÷ 世帯の手取り）を計算し、図を描く。

データ
- 価格: 東京カンテイ「新築マンション価格の年収倍率」各年版 PDF の鹿児島県の行
  （70㎡換算価格・平均年収・年収倍率）。PDF は表の県名がずれて読めるため、
  北海道からの並び順（46番目）と「価格÷年収＝公表倍率」の検算で行を特定した。
- 手取り: 総務省「家計調査」家計収支編 年次（e-Stat statsDataId 0002070003）、
  鹿児島市（cdArea 46003）・二人以上の世帯のうち勤労者世帯（cdCat02 04）・
  可処分所得（cdCat01 233）の月平均 ×12。全国（00000）も比較用に取る。

使い方
  python3 build.py            # 保存済み CSV から計算・作図
  python3 build.py --fetch    # e-Stat API から取り直す（ESTAT_APP_ID と estat_api.py が必要）
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
CSV = HERE / "estat_disposable_income.csv"

# 東京カンテイ 鹿児島県 新築マンション（70㎡換算価格 万円, 平均年収 万円, 年収倍率 倍）
# 年: (価格, 年収, 倍率, 出典PDF)
KANTEI = {
    2008: (2685, 423, 6.35, "63bairitsu-shuto.pdf"),
    2009: (2708, 423, 6.40, "67bairitsu-chubu.pdf"),
    2010: (2287, 421, 5.43, "67bairitsu-chubu.pdf"),
    2011: (2508, 411, 6.10, "76bairitsu-new.pdf"),
    2012: (2449, 385, 6.36, "80bairitsu-new.pdf"),
    2013: (2785, 391, 7.12, "80bairitsu-new.pdf"),
    2014: (2693, 384, 7.02, "84bairitsu-new.pdf"),
    2015: (2950, 381, 7.74, "92bairitsu-new.pdf"),
    2016: (3042, 383, 7.94, "92bairitsu-new.pdf"),
    2017: (3008, 363, 8.29, "101bairitsu-new.pdf"),
    2018: (3096, 363, 8.53, "101bairitsu-new.pdf"),
    2019: (3416, 372, 9.18, "105bairitsu-new.pdf"),
    2020: (3434, 374, 9.18, "113bairitsu-new.pdf"),
    2021: (3967, 365, 10.87, "113bairitsu-new.pdf"),
    2022: (3941, 389, 10.13, "120bbairitsu-new.pdf"),
    2023: (3972, 401, 9.91, "124bairitsu-new.pdf"),
    2024: (4106, 404, 10.16, "128bairitsu-new.pdf"),
    2025: (4714, 409, 11.53, "128bairitsu-new.pdf"),
}


def fetch():
    sys.path.insert(0, str(HERE))
    from estat_api import get_stats_df  # e-Stat スキルの estat_api.py を同じフォルダに置く
    df = get_stats_df("0002070003", cdCat01="233", cdArea="46003,00000")
    df.to_csv(CSV, index=False)


def load_income():
    d = pd.read_csv(CSV, dtype=str)
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    d = d[d["cat02_code"].isin(["4", "04"])]
    d["year"] = d["time_name"].str[:4].astype(int)
    out = {}
    for code, name in [("46003", "kagoshima"), ("00000", "zenkoku")]:
        s = d[d["area_code"].str.zfill(5) == code].set_index("year")["value"]
        out[name] = s * 12 / 1e4  # 年額・万円
    return pd.DataFrame(out)


def jp_font():
    for f in ["Noto Sans CJK JP", "IPAexGothic", "Hiragino Sans", "Yu Gothic"]:
        if any(f == x.name for x in matplotlib.font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = f
            return


def main():
    if "--fetch" in sys.argv:
        fetch()
    inc = load_income()
    k = pd.DataFrame(KANTEI, index=["price", "kantei_income", "kantei_ratio", "source"]).T
    k.index = k.index.astype(int)
    df = k.join(inc)
    df["price"] = df["price"].astype(float)
    df["per"] = df["price"] / df["kagoshima"]
    df.round(3).to_csv(HERE / "kagoshima_mansion_per.csv", index_label="year")
    print(df[["price", "kagoshima", "per", "kantei_ratio"]].round(2).to_string())

    jp_font()
    # 図1 マンションPER
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(df.index, df["per"], marker=".", label="価格 ÷ 世帯手取り（鹿児島）")
    for v in [7, 10, 15]:
        ax.axhline(v, ls="--", label=f"{v}倍")
    ax.annotate(f"2010年: {df.per[2010]:.1f}倍", (2010, df.per[2010]),
                textcoords="offset points", xytext=(-10, -18))
    ax.annotate(f"2025年: {df.per[2025]:.1f}倍", (2025, df.per[2025]),
                textcoords="offset points", xytext=(-40, 10))
    ax.set_xticks(range(2008, 2026, 2))
    ax.set_ylim(3, 17)
    ax.set_xlabel("年")
    ax.set_ylabel("倍率")
    ax.grid(True)
    ax.set_title("鹿児島 70平米新築マンション価格 / 世帯手取り倍率")
    ax.legend(loc="upper left")
    fig.text(0.01, 0.01, "価格: 東京カンテイ 鹿児島県 新築マンション70㎡換算価格 ／ "
             "手取り: 家計調査 鹿児島市 二人以上・勤労者世帯 可処分所得×12", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "01_chart_per.png", dpi=130)

    # 図2 価格と手取りの分解（2010年＝100）
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(df.index, df["price"] / df.loc[2010, "price"] * 100, marker=".",
            label="新築70㎡価格（鹿児島県）")
    ax.plot(df.index, df["kagoshima"] / df.loc[2010, "kagoshima"] * 100, marker=".",
            label="世帯手取り（鹿児島市）")
    ax.plot(df.index, df["zenkoku"] / df.loc[2010, "zenkoku"] * 100, ls=":",
            label="世帯手取り（全国）")
    ax.axhline(100, color="gray", lw=0.8)
    ax.set_xticks(range(2008, 2026, 2))
    ax.set_xlabel("年")
    ax.set_ylabel("2010年＝100")
    ax.grid(True)
    ax.set_title("価格と手取りの推移（2010年＝100）")
    ax.legend(loc="upper left")
    fig.text(0.01, 0.01, "出所: 東京カンテイ、総務省「家計調査」（二人以上の世帯のうち勤労者世帯、可処分所得）",
             fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "01_chart_decomp.png", dpi=130)


if __name__ == "__main__":
    main()
