"""Figures for the note. Matplotlib with Japanese labels."""

import os

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

mpl.rcParams.update(
    {
        "font.family": os.getenv("JP_FONT", "Noto Sans CJK JP"),
        "axes.unicode_minus": False,
        "font.size": 11.3,
        "axes.spines.top": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "axes.labelcolor": "#425466",
        "xtick.color": "#435865",
        "ytick.color": "#435865",
        "text.color": "#122f43",
        "figure.facecolor": "white",
    }
)
ink = "#112e43"
blue = "#1760aa"
ochre = "#c85416"
green = "#007d71"
purple = "#8d3e83"
muted = "#4c6170"
grid = "#d7e1e6"


def sheet(num, topic, title, note, box=(0.085, 0.167, 0.805, 0.56)):
    fig = plt.figure(figsize=(8.4, 5.25), dpi=110)
    fig.text(
        0.046,
        0.922,
        "図" + str(num) + "　｜　" + topic,
        fontsize=11.5,
        color=green,
        weight="bold",
    )
    fig.text(0.046, 0.824, title, fontsize=18.6, weight="bold")
    fig.add_artist(
        Line2D([0.046, 0.955], [0.108, 0.108], c=grid, lw=0.8, transform=fig.transFigure)
    )
    fig.text(0.046, 0.041, note, fontsize=9.4, color=muted, va="bottom", linespacing=1.4)
    ax = fig.add_axes(box)
    ax.tick_params(length=0, pad=6)
    return fig, ax


def export(fig, output):
    fig.savefig(output, dpi=184, facecolor="white", pil_kwargs={"optimize": True})
    plt.close(fig)


def offset(diff, out):
    row = diff.loc["2026-06-30"]
    fig, ax = sheet(
        1,
        "2026年6月末 → 11月末　／　変化幅、bp",
        f"10年金利が{row.mof:.0f}bp上がる間に、何が動いたか",
        "出所　財務省・日本銀行から筆者推計、中島上智氏の日次推計。1bp＝0.01％ポイント。\nACM型では換算差と推計誤差の変化が別に＋"
        + f"{row.other:.1f}bpある。表示値は丸めている。",
        (0.088, 0.215, 0.839, 0.425),
    )
    ax.set_xlim(-57, 57)
    ax.set_ylim(-0.5, 2.26)
    ax.axvline(0, c="#9facb6", lw=0.9)
    ax.set_yticks([])
    ax.set_xticks([-50, -25, 0, 25, 50], ["−50", "−25", "0", "＋25", "＋50"])
    ax.grid(axis="x", color=grid, lw=0.8, zorder=0)
    for x, name, c in [
        (0.28, "タームプレミアムの低下", ochre),
        (0.725, "予想短期金利の上昇", blue),
    ]:
        fig.text(x, 0.712, name, weight="bold", ha="center", color=c, fontsize=12.5)
    for y, a, b, name in [
        (1.52, row.tp, row.expected, "ACM型（本稿）"),
        (0.08, row.tp_nak, row.ex_nak, "金利の下限を考慮（中島推計）"),
    ]:
        ax.text(
            -56.8,
            y + 0.415,
            name,
            va="bottom",
            weight="bold",
            fontsize=11.4,
            color=ink,
            bbox=dict(fc="white", ec="none", pad=0.45),
        )
        for v, color in [(a, ochre), (b, blue)]:
            ax.barh(y, v, height=0.565, color=color, zorder=3)
            ax.text(
                v / 2,
                y,
                f"{v:+.1f}".replace("-", "−"),
                color="white",
                ha="center",
                va="center",
                fontsize=13.5,
                weight="bold",
            )
    export(fig, out / "01_chart_offset.png")


def lines(frame, items, num, topic, title, note, events, yticks, out, filename):
    fig, ax = sheet(num, topic, title, note, (0.092, 0.214, 0.773, 0.486))
    frame = frame.loc["2019-12":]
    ax.set_xlim(pd.Timestamp("2019-12-10"), pd.Timestamp("2027-01-01"))
    ax.set_ylim(yticks[0], yticks[-1])
    ax.set_yticks(yticks)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{x:.1f}".replace("-", "−")))
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xticks(pd.to_datetime([f"{i}-01-01" for i in range(2020, 2027)]))
    ax.grid(axis="y", color=grid, linewidth=0.75)
    ax.axhline(0, color="#8499a7", lw=1)
    for date, desc, ha in events:
        when = pd.Timestamp(date)
        ax.axvline(when, color="#92a7b0", dashes=(3, 3), lw=0.85)
        ax.annotate(
            desc,
            (when, yticks[-1]),
            xytext=(-5 if ha == "right" else 5, -7),
            textcoords="offset points",
            color=muted,
            ha=ha,
            va="top",
            fontsize=10,
        )
    for col, label, c, dy, style in items:
        x = frame[col]
        ax.plot(x.index, x, color=c, lw=2.45, label=label, ls=style, solid_capstyle="round")
        y = x.iat[-1]
        ax.scatter([x.index[-1]], [y], s=19, color=c, zorder=5)
        ax.annotate(
            f"{y:.3f}",
            (x.index[-1], y),
            xytext=(12, dy),
            textcoords="offset points",
            va="center",
            ha="left",
            fontsize=11.5,
            weight="bold",
            color=c,
            arrowprops=dict(arrowstyle="-", lw=0.7, color=c, shrinkA=1, shrinkB=2),
        )
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(-0.063, 1.033),
        ncol=3,
        frameon=False,
        handlelength=1.65,
        columnspacing=1.48,
        borderaxespad=0,
        handletextpad=0.5,
        fontsize=11,
    )
    export(fig, out / filename)


def issuance(bonds, out):
    fig, ax = sheet(
        4,
        "カレンダーベース市中発行額に占める1年以下の短期債　／　％",
        "短期債の発行割合は、2020年度に約4割に達した",
        "出所　財務省「令和9年度国債管理政策の概要」5ページから計算。\n2018〜26年度は最終補正ベース。斜線の2027年度は当初計画。国債残高に対する割合とは異なる。",
        (0.084, 0.221, 0.867, 0.51),
    )
    x = np.arange(len(bonds))
    y = bonds.share_pct.values
    ax.set_ylim(0, 46)
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.set_xlim(-0.52, len(x) - 0.48)
    ax.set_xticks(x, [str(i) for i in bonds.index], fontsize=10)
    ax.grid(axis="y", color=grid, linewidth=0.75)
    for i, value in enumerate(y):
        c = green if i in (2, 8, 9) else "#92afbd"
        ax.bar(
            i,
            value,
            color=c if i != 9 else "#e6f3f0",
            width=0.65,
            edgecolor=c,
            hatch="///" if i == 9 else None,
        )
        ax.text(
            i,
            value + 1.2,
            f"{value:.1f}",
            fontsize=10.8,
            ha="center",
            color=ink,
            weight="bold",
        )
    ax.axhline(0, color="#8499a7", lw=1)
    export(fig, out / "01_chart_issuance.png")


def figures(full, b, bonds, diff, out):
    offset(diff, out)
    events = [("2022-12-20", "YCC変動幅拡大", "right"), ("2024-03-19", "YCC終了", "left")]
    lines(
        full,
        [
            ("mof", "10年金利", ink, 0, "-"),
            ("expected", "予想短期金利", blue, 6, "-"),
            ("tp", "タームプレミアム", ochre, -6, (0, (4, 1.6))),
        ],
        2,
        "財務省の10年金利とACM型の推計　／　月末、年率％・％ポイント",
        "2026年夏以降、二つの成分が逆向きに動いた",
        "出所　財務省「国債金利情報」、日銀「無担保コールレート」から筆者推計。右端は2026年11月末。\n予想短期金利は今後10年間の平均に相当する成分。2成分の合計と10年金利には換算差・推計誤差がある。",
        events,
        np.arange(-0.5, 3.6, 0.5),
        out,
        "01_chart_acm.png",
    )
    lines(
        b,
        [
            ("nominal", "名目債", ink, 0, "-"),
            ("real", "物価連動債", green, 0, "-"),
            ("bei", "BEI（両者の差）", purple, 0, (0, (4, 1.6))),
        ],
        3,
        "償還日が近い10年債の比較　／　月末、年率％・％ポイント",
        "YCC終了前後で、物価連動債の動きが変わった",
        "出所　日本証券業協会「公社債店頭売買参考統計値」と財務省の入札結果から計算。右端は2026年11月末。\n各月の最長の物価連動債と償還日が10日違いの名目債を比較。残存期間は一定ではない。",
        events,
        np.arange(-1, 3.6, 0.5),
        out,
        "01_chart_bei.png",
    )
    issuance(bonds, out)
