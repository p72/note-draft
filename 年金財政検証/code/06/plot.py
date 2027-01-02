"""06「年金の開始が68歳になったら」の図を作る。使い方: python3 -I plot.py data.csv <画像の出力先>"""
import csv, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
SRC, OUT = sys.argv[1:3]
R = {r['制度']: r for r in csv.DictReader(open(SRC, encoding='utf-8-sig'))}
INK, SUB, BLUE, ORANGE, GRAY = '#191919', '#666666', '#257de0', '#f47230', '#b9c0c8'
CREDIT = '厚生労働省「令和6(2024)年財政検証」のプログラムとデータを使った筆者の試算。非公式の図。過去30年投影ケース。'
man = lambda k: float(R[k]['2024年度の手取り37.0万円に当てはめた月額(万円)'])
tot = lambda k, c: round(float(R[k][f'{c}年度生まれ 受取総額(今の制度=1000)'])) - 1000
def save(fig, n): fig.savefig(f'{OUT}/{n}', dpi=200, facecolor='white'); plt.close(fig)
def bare(ax):
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, labelcolor=INK); ax.set_xticks([])
def head(fig, t, s=''):
    fig.text(.04, .925, t, fontsize=18, weight='bold', color=INK); fig.text(.04, .865, s, fontsize=11.5, color=SUB)
def signed(v): return f'{"＋" if v > 0 else "−"}{abs(v)}万円'

# 図1 同じ量を短い年数で分ける（概念図）
fig, ax = plt.subplots(figsize=(9, 5.2)); fig.subplots_adjust(left=.04, right=.96, top=.82, bottom=.1)
for y, x0, w, c, t, u in ((1.75, 0, 26, GRAY, '65歳から約26年で分ける', '毎月分はふつう'), (0, 3, 23, BLUE, '68歳から約23年で分ける', '毎月分は多くなる')):
    h = 26 / w
    ax.add_patch(plt.Rectangle((x0, y), w, h, color=c)); k = INK if c == GRAY else 'white'
    ax.text(x0 + w / 2, y + h * .62, t, ha='center', va='center', fontsize=16, weight='bold', color=k)
    ax.text(x0 + w / 2, y + h * .28, u, ha='center', va='center', fontsize=13, color=k)
ax.text(1.5, .56, 'もらえない\n3年', ha='center', va='center', fontsize=12, color=ORANGE, weight='bold')
ax.set_xlim(-.2, 26.2); ax.set_ylim(-.1, 2.85); bare(ax); ax.set_yticks([])
head(fig, '分けるお金が同じなら、年数が短いほど毎月分は増える', '四角の広さ＝もらう合計、横＝もらう年数、高さ＝毎月の額（しくみを示すイメージ図）')
fig.text(.04, .03, '年数は1976年度生まれの平均。財政検証の将来の死亡率から筆者が計算した男女の平均。', fontsize=8.5, color=SUB)
save(fig, '06_chart_shikumi.png')

# 図2 毎月の額
L = [('いまもらい始める夫婦', 22.6, '#dfe3e8'), ('将来：開始65歳のまま', man('今の制度（65歳）'), GRAY), ('将来：開始68歳', man('68歳に上げるだけ'), BLUE), ('将来：開始70歳', man('70歳に上げるだけ'), BLUE)]
fig, ax = plt.subplots(figsize=(9, 5)); fig.subplots_adjust(left=.26, right=.93, top=.82, bottom=.1)
for i, (n, v, c) in enumerate(L):
    ax.barh(i, v, color=c, height=.6); ax.text(v + .3, i, f'月{v:.1f}万円', va='center', fontsize=15, weight='bold', color=INK)
ax.set_yticks(range(4), [l[0] for l in L], fontsize=13); ax.set_ylim(3.5, -.5); ax.set_xlim(0, 27); bare(ax)
head(fig, '開始を遅らせると、将来の毎月の年金は増える', '会社員と専業主婦（主夫）の夫婦2人分。いまの賃金の感覚に直した額')
fig.text(.04, .03, CREDIT, fontsize=8.5, color=SUB)
save(fig, '06_chart_maitsuki.png')

# 図3 世代別の損得
G = [(1965, '1965年度生まれ\n（開始は65歳のまま）'), (1976, '1976年度生まれ\n（2026年度に50歳）'), (2000, '2000年度生まれ\n（2026年度に26歳）')]
def pm(ax, rows, lim, size=15):
    for i, (n, v) in enumerate(rows):
        ax.barh(i, v, color=BLUE if v > 0 else ORANGE, height=.55)
        ax.text(v + (lim * .025 if v > 0 else -lim * .025), i, signed(v), ha='left' if v > 0 else 'right', va='center', fontsize=size, weight='bold', color=INK)
    ax.axvline(0, color=INK, lw=1.3); ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=12.5); ax.set_ylim(len(rows) - .5, -.6); ax.set_xlim(-lim, lim); bare(ax)
fig, ax = plt.subplots(figsize=(9, 4.8)); fig.subplots_adjust(left=.25, right=.97, top=.78, bottom=.14)
pm(ax, [(n, tot('68歳に上げるだけ', c)) for c, n in G], 125)
head(fig, '68歳に上げると、いまの50歳前後がいちばん損をする', '今の制度で一生に1,000万円もらう人なら、いくら増えるか・減るか')
fig.text(.04, .03, CREDIT + '\n物価の変化は除いた平均の額。', fontsize=8.5, color=SUB, linespacing=1.4)
save(fig, '06_chart_sedai.png')

# 図4 余りの回し方
K = [('68歳に上げるだけ', '68歳に上げるだけ'), ('案1　全員に配る', '68歳＋案1'), ('案2　遅れた世代に配る', '68歳＋案2'), ('案3　基礎年金にも回す\n（税金も増える）', '68歳＋案3')]
fig, ax = plt.subplots(1, 2, figsize=(10, 5.2), sharey=True); fig.subplots_adjust(left=.235, right=.98, top=.73, bottom=.14, wspace=.06)
for a, (c, n) in zip(ax, ((1976, '1976年度生まれ'), (2000, '2000年度生まれ'))):
    pm(a, [(k, tot(v, c)) for k, v in K], 170, 13); a.set_title(n, fontsize=14, weight='bold', color=INK, pad=8)
head(fig, '余ったお金を年金に回せば、損は小さくなる', '今の制度で一生に1,000万円もらう人なら、いくら増えるか・減るか')
fig.text(.04, .03, CREDIT + '\n物価の変化は除いた平均の額。', fontsize=8.5, color=SUB, linespacing=1.4)
save(fig, '06_chart_rule.png')

# 見出し画像（1280×670）
fig = plt.figure(figsize=(6.4, 3.35))
fig.text(.06, .8, '年金の開始が68歳になったら', fontsize=21, weight='bold', color=INK)
for x, a, b, c in ((.06, '毎月の年金は', '増える', BLUE), (.53, 'もらう合計は', '多くの世代で減る', ORANGE)):
    fig.text(x, .56, a, fontsize=13, color=INK); fig.text(x, .385, b, fontsize=25 if x < .1 else 19, weight='bold', color=c)
fig.text(.06, .14, '年金のしくみを基礎から説明し、2024年財政検証のプログラムで試算', fontsize=10, color=SUB)
save(fig, '06_cover.png')
