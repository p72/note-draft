"""05「国民年金の調整はいつ終わるか」の図を作る。使い方: python3 -I 05_plot.py <05_data.csv> <画像の出力先>"""
import csv, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
SRC, OUT = sys.argv[1:3]
R = {r['05_run.pyの引数']: r for r in csv.DictReader(open(SRC, encoding='utf-8-sig'))}
INK, SUB, GRID = '#191919', '#666666', '#e6e6e6'
CREDIT = ('厚生労働省「令和6(2024)年財政検証」のプログラムとデータを使った筆者の試算。非公式の図。\n')
O, FE = ' OPT=kakudai_2', ' OPT=kakudai_2 FUND=1 ECON=1'
def end(k): return int(R[k]['調整終了年度'])
def save(fig, n): fig.savefig(f'{OUT}/{n}', dpi=200, facecolor='white'); plt.close(fig)
CASES = [('成長型経済移行・継続', '#f47230', [2037, end('3002 1 0 1' + O), end('3002 1 0 1' + FE)]),
         ('高成長実現', '#257de0', [2039, end('3001 1 0 1' + O), end('3001 1 0 1' + FE)]),
         ('過去30年投影', '#00b894', [end('3003 1 0 2'), end('3003 1 0 2' + O), end('3003 1 0 2' + FE)])]

# 図1 4ケースの終了年度
fig, ax = plt.subplots(figsize=(9, 5.4)); fig.subplots_adjust(left=.215, right=.96, top=.74, bottom=.19)
for i, (n, c, v) in enumerate(CASES):
    ax.plot([v[2], v[0]], [i, i], color=c, lw=3, alpha=.35, zorder=1)
    ax.plot(v[0], i, 'o', ms=11, mfc='white', mec=c, mew=2, zorder=3)
    ax.plot(v[1], i, 'o', ms=11, color=c, alpha=.5, mec='white', mew=0, zorder=3)
    ax.plot(v[2], i, 'o', ms=15, color=c, zorder=3)
    for x, w, s in ((v[0], 'normal', 11.5), (v[1], 'normal', 11.5), (v[2], 'bold', 14)):
        ax.text(x, i - .27, str(x), ha='center', va='bottom', fontsize=s, weight=w, color=INK)
ax.text(2025, 3, '終わらない（国民年金の積立金が先になくなる）', va='center', fontsize=12.5, color=INK)
ax.set_yticks(range(4), [c[0] for c in CASES] + ['1人当たりゼロ成長'], fontsize=12, color=INK)
ax.set_ylim(3.5, -.65); ax.set_xlim(2024, 2060); ax.set_xticks([2024, 2030, 2040, 2050, 2060])
ax.grid(axis='x', color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0, labelcolor=INK)
for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
ax.set_xlabel('調整が終わる年度', color=SUB)
fig.text(.03, .925, '基礎年金の調整が終わる年度', fontsize=18, weight='bold', color=INK)
g = '#777777'
for x, k, t in ((.045, dict(ms=10, mfc='white', mec=g, mew=2), '2024年財政検証（公表値）'),
                (.345, dict(ms=10, color=g, alpha=.5, mew=0), '＋2025年の法改正'),
                (.575, dict(ms=13, color=g), '＋最新の実績')):
    fig.add_artist(plt.Line2D([x], [.845], marker='o', ls='', **k)); fig.text(x + .02, .845, t, va='center', fontsize=11.5, color=INK)
fig.text(.03, .03, CREDIT + '人口は中位。「法改正」の高成長実現は筆者の試算、ほかの2ケースは厚生労働省の試算と一致する。', fontsize=8.5, color=SUB, linespacing=1.5)
save(fig, '05_chart_owari.png')

# 図2 条件を1つずつ変える（過去30年投影）
base = end('3003 1 0 2' + FE)
S = [('働く人が増える（労働参加が進展）', '3003 1 0 1' + FE), ('外国人の入国超過が年25万人', '3003 1 2 2' + FE),
     ('出生率が低位', '3003 3 0 2' + FE), ('2025年度末の積立金が1割少ない', '3003 1 0 2' + FE + ' F25=140500'),
     ('2025年度末の積立金が2割少ない', '3003 1 0 2' + FE + ' F25=125000')]
fig, ax = plt.subplots(figsize=(9, 5)); fig.subplots_adjust(left=.36, right=.93, top=.76, bottom=.16)
for i, (n, k) in enumerate(S):
    v = end(k); d = v - base
    ax.barh(i, d, left=base, height=.52, color='#257de0' if d < 0 else '#e4572e')
    ax.text(v + (.5 if d > 0 else -.5), i, f'{v}（{"＋" if d > 0 else "−"}{abs(d)}年）', ha='left' if d > 0 else 'right', va='center', fontsize=12, weight='bold', color=INK)
ax.axvline(base, color=INK, lw=1.3); ax.text(base, -.62, f'基準 {base}年度', ha='center', va='bottom', fontsize=11.5, color=INK)
ax.set_yticks(range(5), [s[0] for s in S], fontsize=12, color=INK); ax.set_ylim(4.5, -.6); ax.set_xlim(2030, 2068)
ax.set_xticks([2030, 2040, 2050, 2060]); ax.grid(axis='x', color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0, labelcolor=INK)
for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
fig.text(.03, .92, '前提を1つ変えると、終了年度は大きく動く', fontsize=17, weight='bold', color=INK)
fig.text(.03, .86, '過去30年投影ケース。2025年の法改正と最新の実績を入れた計算', fontsize=11, color=SUB)
fig.text(.03, .03, CREDIT, fontsize=8.5, color=SUB)
save(fig, '05_chart_sensitivity.png')

# 見出し画像（1280×670）
fig = plt.figure(figsize=(6.4, 3.35))
fig.text(.06, .80, '国民年金の「調整」はいつ終わる？', fontsize=20, weight='bold', color=INK)
fig.text(.06, .68, '4つの経済ケースを最新の実績で計算し直す', fontsize=11.5, color=SUB)
for j, (n, c, v) in enumerate([(a, b, str(d[2])) for a, b, d in CASES] + [('1人当たりゼロ成長', '#b07800', '終わらない')]):
    x = .06 + .225 * j
    fig.add_artist(plt.Line2D([x, x + .19], [.50, .50], color=c, lw=4))
    fig.text(x, .39, {'成長型経済移行・継続': '成長型'}.get(n, n), fontsize=10 if j < 3 else 9, color=INK)
    fig.text(x, .20, v, fontsize=25 if j < 3 else 15, weight='bold', color=c)
fig.text(.06, .06, '調整が終わる年度。2024年財政検証をもとにした筆者の試算（非公式）', fontsize=8.5, color=SUB)
save(fig, '05_cover.png')
