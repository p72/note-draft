"""令和9年度（2027年度）予算政府案（2026-12-25 閣議決定、財務省資料）を、7月試算の再現経路に入れて2027年度のPB・財政収支を計算する.

財務省の予算フレーム（億円）: 歳出 1,516,587 = 一般歳出 912,034（うち投資枠 79,080）+ 地方交付税交付金等 257,896 + 国債費 346,657
  歳入: 税収 997,610 + その他収入 123,857（基金返納 3.1兆円、外為特会 1.0兆円、ETF追加売却益等）+ 公債金 395,120
  → 国のPB対象経費（財務省の定義: 歳出 − 債務償還費 183,934 − 利払費 159,014）= 1,173,640 = 117.36兆円
    （7月試算の2027年度 105.5兆円より +11.9兆円）。国債費のうち債務償還費・利払費以外の 3,709億円は PB対象経費に入る。内訳は
    財務省「我が国の財政事情」の歳出の構成（債務償還費 187,073、利払費等 159,584）から、
      - 交付国債分の償還 3,139億円（187,073 − 183,934）: 金融取引なので SNA の支出に入れない（7月試算のモデルでは Z_EXPGBK = 0）
      - 国債事務取扱費等 570億円（159,584 − 159,014）: 政府最終消費。モデルでは Z_EXPGBOP（M_CGVCC に入る）で、7月試算の
        2027年度は 199億円なので、差の 371億円だけ Z_EXPGBOP を増やす
SNA に入れる歳出（国）:
  - 予備費（一般 1.5 + 国際情勢等対応 3.0 = 4.5兆円）のうち、前年度当初（1.0兆円）を超える3.5兆円は使われないと置く
  - 就業者負担軽減支援金（公費0.6兆円）は家計への移転（M_BSSVCER）
  - 残り 11.9−0.31（交付国債）−0.04（事務取扱費）−3.5−0.6 = 7.4兆円 に、新特会（危機管理投資・成長投資特別会計 2.9兆円）のうち一般会計の繰入れ（0.96兆円）以外の
    1.9兆円（つなぎ国債＝危機管理投資・成長投資促進債（仮称）で賄う）を足した 9.3兆円を、7月試算の追加財政支出と同じく公需と企業向け補助金に半々
  - 地方交付税交付金等は 25.79兆円で7月試算（モデルの Z_DST 23.52兆円）より +2.27兆円。この増額は上の 9.3兆円に含め、
    国の公需・補助金としてモデルに入れる。国・地方の合計では「地方が受け取って使う」のと同じだが、国と地方の内訳は
    国の側に寄る（国のPBが2.3兆円悪く、地方のPBが同じだけ良く見える）。地方が使わない場合の合計PBも参考に出す。
税: 飲食料品の消費税率を 8%→1%（2027年4月から2年間）。モデルでは2027年度の1年分すべてに効く（SNA は発生ベース）。
  予算の税収 99.76兆円は減税の国税分▲1.7兆円込みなので、減税前の税収 101.46兆円とモデル（減税前）の差を静的に上乗せする。
使い方: python 08_budget2027.py <経済財政モデルの repo> [case]
  事前に repo で python src/fetch_paper.py → python src/parse_equations.py を実行し、7月試算の再現の
  output/parts/proj_state_2607_{case}.pkl（case = s1 / s2 / gen）を置く。
"""
import copy
import os
import pickle
import sys
from pathlib import Path

os.environ.setdefault("CAO_LAST_VINTAGE", "2040")
repo = Path(sys.argv[1])
case = sys.argv[2] if len(sys.argv) > 2 else "s1"
sys.path.insert(0, str(repo / "src"))
import projection as P  # noqa: E402
import projection2607 as Q  # noqa: E402
from solver import Solver  # noqa: E402
from spec import build, compile_eq  # noqa: E402

T = 2027
TARGET = 1173640 / 10                         # 国のPB対象経費（財務省の定義、10億円）
KOFU_BOND = (187073 - 183934) / 10             # 交付国債分の償還（SNA の支出に入れない）
GB_ADMIN = (159584 - 159014) / 10              # 国債事務取扱費等（政府最終消費、Z_EXPGBOP）
KOFU_UP = 257896 / 10                          # 地方交付税交付金等（予算案）
RESERVE_UNUSED = 3500.0
GIFT = 600.0
TOKKAI_OUTSIDE = 1900.0
TAX_PRECUT = 997610 / 10 + 1700.0

m = build("calibrated", "port")
m.eqs.append(compile_eq("Z_EXPX35E", "Z_EXPX35E=Z_EXPX35+Z_ADJEXPX35E"))
m.meta["Z_EXPX35E"] = {"label": "（追加）", "block": "fiscal", "estimated": False}
with Q.state_path(case).open("rb") as f:
    st = pickle.load(f)
base = st["data"]


def run(foodcut: bool):
    af = copy.deepcopy(st["af"])
    af.setdefault("Z_EXPX35E", {})
    data = copy.deepcopy(base)
    s = Solver(m, data, af)
    d_admin = GB_ADMIN - base["Z_EXPGBOP"][T]
    real = TARGET - base["Z_EXPOLICY"][T] - KOFU_BOND - d_admin - RESERVE_UNUSED - GIFT + TOKKAI_OUTSIDE
    data["Z_EXPGBOP"][T] = base["Z_EXPGBOP"][T] + d_admin
    half = real / 2
    data["M_ADJCTRPC"][T] = base["M_ADJCTRPC"][T] - half
    rate = half / base["M_IFPV"][T]
    af["M_UCC"][T] = st["af"]["M_UCC"][T] - base["M_UCC"][T] * rate
    pcg, pig = base["M_PCG"][T], base["M_PIG"][T]
    cc = -(base["M_CGVCC"][T] + base["M_CGVIC"][T]) / pcg
    ic = base["Z_IG1"][T] / pig
    tgt_cg = base["M_CG"][T] + half * cc / (cc + ic) / pcg
    tgt_ig = base["M_IG"][T] + half * ic / (cc + ic) / pig
    data["Z_ADJEXPX31"][T] = base["Z_ADJEXPX31"][T] + half * cc / (cc + ic)
    data["Z_ADJEXPA1"][T] = base["Z_ADJEXPA1"][T] + half * ic / (cc + ic) / base["Z_IG1$"][T]
    data["M_BSSVCER"][T] = base["M_BSSVCER"][T] - GIFT
    if foodcut:
        data["Z_RTCIV2"][T] = 0.01
    c = 0.0
    for _ in range(20):
        data["Z_ADJEXPX35"][T] = base["Z_ADJEXPX35"][T] + c
        data["Z_ADJEXPX35E"][T] = base["Z_ADJEXPX35E"][T] - c
        P.solve(s, T)
        gap_c = (tgt_cg - data["M_CG"][T]) * data["M_PCG"][T]
        gap_i = (tgt_ig - data["M_IG"][T]) * data["M_PIG"][T]
        gap_e = TARGET - data["Z_EXPOLICY"][T]
        if abs(gap_c) + abs(gap_i) < 1.0 and abs(gap_e) < 5.0:
            break
        data["Z_ADJEXPX31"][T] += gap_c
        data["Z_ADJEXPA1"][T] += gap_i / data["Z_IG1$"][T]
        c += gap_e
    return data, real


g = lambda d, v: d[v][T] / 1000
d0, real = run(False)
up = TAX_PRECUT / 1000 - g(d0, "Z_REV1")
d1, _ = run(True)
pb = lambda d: g(d, "M_PBC") + g(d, "M_PBL")
gdp = g(d1, "M_GDPV")
print(f"SNA に入れた国の追加支出 {real/1000:.1f}兆円＋給付0.6  税収の上振れ（減税前 101.46 − モデル {g(d0,'Z_REV1'):.1f}）{up:+.1f}")
print(f"{'':14s}{'7月試算':>8s}{'支出のみ':>8s}{'＋食料品減税':>10s}{'＋税収上振れ':>10s}")
for n, f in [("国・地方のPB", pb), ("国のPB", lambda d: g(d, "M_PBC")), ("地方のPB", lambda d: g(d, "M_PBL")),
             ("国・地方の財政収支", lambda d: g(d, "M_BGGV")), ("一般政府の財政収支", lambda d: g(d, "M_BGV"))]:
    add = up if n not in ("地方のPB",) else 0.0
    print(f"{n:12s}{f(base):8.1f}{f(d0):8.1f}{f(d1):10.1f}{f(d1)+add:10.1f}")
print(f"名目GDP {g(base,'M_GDPV'):.1f} → {g(d0,'M_GDPV'):.1f} → {gdp:.1f}  実質GDP {(d0['M_GDP'][T]/base['M_GDP'][T]-1)*100:+.2f}% → {(d1['M_GDP'][T]/base['M_GDP'][T]-1)*100:+.2f}%")
print(f"消費者物価 {(d1['M_CPIG'][T]/base['M_CPIG'][T]-1)*100:+.2f}%  国の税収（モデル、減税後）{g(d1,'Z_REV1'):.1f}  消費税（国・地方、モデル）{g(base,'Z_TCIVR'):.1f}→{g(d1,'Z_TCIVR'):.1f}")
print(f"最終: 国・地方PB {pb(d1)+up:+.1f}（{(pb(d1)+up)/gdp*100:+.2f}%）  財政収支 {g(d1,'M_BGGV')+up:+.1f}（{(g(d1,'M_BGGV')+up)/gdp*100:+.2f}%）")
X = TOKKAI_OUTSIDE / 1000     # つなぎ国債で賄う経費。骨太の方針2026（脚注117）はPB等の指標から除くとしている
print(f"つなぎ国債の経費を除く: 国・地方PB {pb(d1)+up+X:+.1f}（{(pb(d1)+up+X)/gdp*100:+.2f}%）  財政収支 {g(d1,'M_BGGV')+up+X:+.1f}（{(g(d1,'M_BGGV')+up+X)/gdp*100:+.2f}%）")
K = (KOFU_UP - base["Z_DST"][T]) / 1000   # 交付税等の7月試算からの増額
print(f"参考（#51）: 交付税等の増額 {K:.1f}兆円を地方が使わない（基金に積む）と、国・地方PBはおよそ {pb(d1)+up+X+K:+.1f}（静的、景気効果の差は除く）")
# 政府間移転の二重計上の確認（#51）: 交付税等の増額は国の公需・補助金として入れたので、モデルの交付税（入口 Z_DST・出口 Z_GTL）は
# 予算案に合わせて増やしていない。ここが7月試算から大きく増えていれば、地方の収入にも重ねて入っていることになる
print(f"確認（#51）: 交付税等 入口 Z_DST {g(base,'Z_DST'):.2f}→{g(d1,'Z_DST'):.2f}  出口 Z_GTL {g(base,'Z_GTL'):.2f}→{g(d1,'Z_GTL'):.2f}"
      f"  （予算案 {KOFU_UP/1000:.2f}）")
