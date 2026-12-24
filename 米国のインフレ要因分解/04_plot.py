"""2つの方法による需要・供給の寄与を比べる図（04_chart_compare.png）。入力は 04_data.csv"""
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from pathlib import Path
H = Path(__file__).resolve().parent
have = {f.name for f in fm.fontManager.ttflist}
plt.rcParams['font.family'] = next(f for f in ('Noto Sans CJK JP', 'IPAGothic', 'IPAexGothic', 'Hiragino Sans') if f in have)
plt.rcParams['axes.unicode_minus'] = False
d = pd.read_csv(H / '04_data.csv', index_col=0).loc['2022-01':]
D, S, INK, SUB = '#e34948', '#2a78d6', '#0b0b0b', '#52514e'
fig, axes = plt.subplots(2, 1, figsize=(11, 9), dpi=150, sharex=True, sharey=True, facecolor='white')
x = range(len(d))
for ax, k, t in ((axes[0], '品目別', '品目別の分解（生鮮食品を除く総合）：供給が需要を上回る時期が多い'),
                 (axes[1], '2変数', '生産と物価の2変数モデル（総合）：2022年7月以降は需要が供給を上回る')):
    for c, n in ((D, '需要'), (S, '供給')):
        v = d[f'{k}_{n}']
        ax.plot(x, v, color=c, lw=2.2, label=n)
        ax.plot(len(d) - 1, v.iloc[-1], 'o', color=c, ms=7, mec='white', mew=1.5)
        ax.text(len(d) - .2, v.iloc[-1], f'{n} {v.iloc[-1]:.2f}', va='center', fontsize=12, color=INK)
    ax.axhline(0, color=SUB, lw=.8)
    ax.grid(axis='y', color='#e1e0d9', lw=.6); ax.set_axisbelow(True)
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_title(t, loc='left', fontsize=13, color=INK, pad=8)
    ax.set_ylabel('前年比への寄与（％ポイント）', fontsize=11, color=SUB)
axes[0].legend(frameon=False, ncol=2, loc='upper right', fontsize=12)
i = [j for j, m in enumerate(d.index) if m.endswith('-01')]
axes[1].set_xticks(i, [d.index[j][:4] + '年' for j in i], fontsize=12); axes[1].set_xlim(-1, len(d) + 4.5)
fig.suptitle('需要と供給のどちらが大きいかは、方法によって変わる', x=.075, ha='left', fontsize=17, color=INK)
fig.text(.075, .015, '注：2022年1月～2026年10月。品目別は長期平均、政策・制度、対象外（帰属家賃）と調整を除いた需要・供給ショックの寄与。\n'
         '　　2変数モデルは2019年12月時点の予測からのずれの内訳（事後平均）。基準も対象も異なるため、水準の単純比較はできない。\n'
         '出所：総務省「消費者物価指数」「家計調査」、経済産業省「鉱工業指数」から推計。', fontsize=9.5, color=SUB, linespacing=1.5)
fig.subplots_adjust(left=.075, right=.98, top=.89, bottom=.12, hspace=.2)
fig.savefig(H / '04_chart_compare.png')
