"""令和9年度（2027年度）予算政府案の影響を2040年度まで延ばして試算する（7月試算の3ケースの再現経路が土台）.

土台（case）: s1 = 成長戦略実現ケース①、s2 = 成長戦略実現ケース②、gen = 現状投影ケース。

2027年度の解き方は 08_budget2027.py と同じ（国・地方PBはつなぎ国債分を除いて＋1.1兆円、含めると▲0.8兆円）。
PB対象経費は財務省の定義（117.36兆円）。うち国債費の残り 0.37兆円は、交付国債分の償還 0.31兆円を SNA の支出に入れず、
国債事務取扱費等 0.06兆円は7月試算（0.02兆円）との差を政府最終消費（Z_EXPGBOP）に入れる（08_budget2027.py と同じ）。
2028年度以降に置いた前提（標準 = budget_*）:
  - 支出: 2027年度にSNAへ入れた国の追加支出 9.3兆円（公需と企業向け補助金に半々、交付税等の増額2.3兆円を含む）と
    就業者負担軽減支援金 0.6兆円は2028年度以降も続き、基準の名目GDPの伸び（物価・賃金並み）で増える。予算上のPB対象経費の増も同じ。
    予備費の増額分は使わない（その分は国債も発行しない）。地方の歳出は7月試算のまま。
  - 新特会のつなぎ国債（危機管理投資・成長投資促進債）で賄う 1.9兆円は需要（GDP）には入れ、骨太の方針2026 の脚注117に従い
    PB・財政収支・残高からは除く。財務省の国債発行計画では発行は2031年度まで。標準は2032年度以降も同じ扱いを続ける（仮定）。
  - 食料品の消費税 8%→1% は2027・2028年度の2年間（budget_*）。恒久化（perm_*）は2040年度まで1%。
  - 税収: 2026年度は7月試算のまま（上振れ+10.4兆円は8年度2次補正14.1兆円でほぼ使ったとみなす）。2027年度は予算の水準
    （減税前101.46兆円、モデルより+9.4兆円）を確定とみなす。2028年度以降は、予算案ありで解いたモデルの国の税収（食料品減税なし）
    の伸び率で伸ばす（上振れ額 = 9.4 × 伸び）。弾性値ケース（*15_*・*12_*）は、国の税収（食料品減税なし）が名目GDP成長率の1.5倍・1.2倍で伸びる。
    地方税は弾性値を変えない。上振れは収支に足し、税負担の増加として家計や企業の所得を減らすことはしない（#57 の限界）。
    国債発行は上振れ分だけ減り、残高・利払費・金利はモデルが計算する。
感応度ケース（いずれも土台は s1、減税2年・控えめな税収）:
  - t_normal: つなぎ国債の事業を2032年度以降も続け、通常の国債で賄う（PB・財政収支・残高に入れる）
  - t_end:    つなぎ国債の事業は2031年度で終わる（2032年度以降は需要からも外す）
  - shien:    就業者負担軽減支援金を2029年度から本格導入。所要額は仮に2.7兆円（内閣官房「2兆円台後半」）とし、以後は名目GDP並みに伸ばす。
              増えた分（約2.1兆円）は国債で賄い、追加の財源は置かない
  - strict:   t_normal ＋ shien
使い方: python 08_budget2040.py <経済財政モデルの repo> <出力csv>
  事前に repo で python src/fetch_paper.py → python src/parse_equations.py を実行し、7月試算の再現の
  output/parts/proj_state_2607_{s1,s2,gen}.pkl を置く。4コアで約6分。
"""
import copy
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import pandas as pd

os.environ.setdefault("CAO_LAST_VINTAGE", "2040")
repo, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repo / "src"))
import projection as P  # noqa: E402
import projection2607 as Q  # noqa: E402
from solver import Solver  # noqa: E402
from spec import build, compile_eq  # noqa: E402

T0, YEARS = 2027, list(range(2027, 2041))
TARGET = 1173640 / 10                    # 2027年度 国のPB対象経費（財務省の定義、10億円）
KOFU_BOND = (187073 - 183934) / 10       # 交付国債分の償還（SNA の支出に入れない）
GB_ADMIN = (159584 - 159014) / 10         # 国債事務取扱費等（政府最終消費、Z_EXPGBOP）
RESERVE_UNUSED, GIFT, TOKKAI_OUTSIDE = 3500.0, 600.0, 1900.0
TAX_PRECUT = 997610 / 10 + 1700.0
ELAST = 1.5
FOOD_YEARS = {2027, 2028}

m = build("calibrated", "port")
m.eqs.append(compile_eq("Z_EXPX35E", "Z_EXPX35E=Z_EXPX35+Z_ADJEXPX35E"))
m.meta["Z_EXPX35E"] = {"label": "（追加）", "block": "fiscal", "estimated": False}
STATES = {c: pickle.loads(Q.state_path(c).read_bytes()) for c in ("s1", "s2", "gen")}
TSUNAGI_LAST = 2031
SHIEN_FULL, SHIEN_T = 2700.0, 2029


def gift_at(t, base, shien):
    """就業者負担軽減支援金（10億円）。2027年度0.6兆円を名目GDP並みに伸ばし、shien なら2029年度から2.7兆円（以後名目GDP並み）."""
    if shien and t >= SHIEN_T:
        return SHIEN_FULL * base["M_GDPV"][t] / base["M_GDPV"][SHIEN_T]
    return GIFT * base["M_GDPV"][t] / base["M_GDPV"][T0]


def tsunagi_excluded(t, tsunagi):
    """その年のつなぎ国債の経費を PB・財政収支・残高から除くか."""
    return tsunagi == "keep" or t <= TSUNAGI_LAST


def run(years, foodcut=True, policy=True, ups=None, food_years=FOOD_YEARS, case="s1", tsunagi="keep", shien=False):
    st = STATES[case]
    base = st["data"]
    d_exp = TARGET - base["Z_EXPOLICY"][T0]                          # 予算上の増 11.9兆円
    d_admin = GB_ADMIN - base["Z_EXPGBOP"][T0]
    real0 = d_exp - KOFU_BOND - d_admin - RESERVE_UNUSED - GIFT + TOKKAI_OUTSIDE  # SNA の実支出（公需・補助金）9.3兆円
    af = copy.deepcopy(st["af"])
    af.setdefault("Z_EXPX35E", {})
    data = copy.deepcopy(base)
    s = Solver(m, data, af)
    for t in years:
        sc = base["M_GDPV"][t] / base["M_GDPV"][T0] if policy else 0.0
        tk = TOKKAI_OUTSIDE * sc
        real = real0 * sc - (tk if tsunagi == "end" and t > TSUNAGI_LAST else 0.0)
        gift = gift_at(t, base, shien) if policy else 0.0
        half = real / 2
        # 予算上のPB対象経費: 支援金の増額と、通常の国債に切り替えたつなぎ国債の経費は一般会計に乗る
        target = base["Z_EXPOLICY"][t] + d_exp * sc + (gift - GIFT * sc)
        if tsunagi == "normal" and t > TSUNAGI_LAST:
            target += tk
        data["M_ADJCTRPC"][t] = base["M_ADJCTRPC"][t] - half
        af["M_UCC"][t] = st["af"]["M_UCC"][t] - base["M_UCC"][t] * half / base["M_IFPV"][t]
        pcg, pig = base["M_PCG"][t], base["M_PIG"][t]
        cc = -(base["M_CGVCC"][t] + base["M_CGVIC"][t]) / pcg
        ic = base["Z_IG1"][t] / pig
        tgt_cg = base["M_CG"][t] + half * cc / (cc + ic) / pcg
        tgt_ig = base["M_IG"][t] + half * ic / (cc + ic) / pig
        data["Z_ADJEXPX31"][t] = base["Z_ADJEXPX31"][t] + half * cc / (cc + ic)
        data["Z_ADJEXPA1"][t] = base["Z_ADJEXPA1"][t] + half * ic / (cc + ic) / base["Z_IG1$"][t]
        data["M_BSSVCER"][t] = base["M_BSSVCER"][t] - gift
        data["Z_EXPGBOP"][t] = base["Z_EXPGBOP"][t] + d_admin * sc
        if foodcut and t in food_years:
            data["Z_RTCIV2"][t] = 0.01
        # 国債発行: 使われない予備費と税収の上振れの分だけ減らす（前年度剰余金等 Z_41JYOYO は公債金の式だけに入り、SNA の収支には入らない）。
        # 新特会のつなぎ国債は、骨太の方針2026（脚注117）に従い残高から除くので、ここでは発行に足さない
        data["Z_41JYOYO"][t] = base["Z_41JYOYO"][t] - RESERVE_UNUSED * sc - (ups[t] if ups else 0.0)
        c = ce = 0.0     # ce: SNA 側のその他一般歳出 Z_EXPX35E を基準に固定する（Z_EXPX35 は前年の水準を引き継ぐので、c の逆だけでは2028年度以降に消えない）
        for it in range(40):
            data["Z_ADJEXPX35"][t] = base["Z_ADJEXPX35"][t] + c
            data["Z_ADJEXPX35E"][t] = base["Z_ADJEXPX35E"][t] + ce
            P.solve(s, t)
            gap_c = (tgt_cg - data["M_CG"][t]) * data["M_PCG"][t]
            gap_i = (tgt_ig - data["M_IG"][t]) * data["M_PIG"][t]
            gap_e = target - data["Z_EXPOLICY"][t]
            gap_s = base["Z_EXPX35E"][t] - data["Z_EXPX35E"][t]
            if abs(gap_c) + abs(gap_i) < 1.0 and abs(gap_e) < 5.0 and abs(gap_s) < 1.0:
                break
            data["Z_ADJEXPX31"][t] += gap_c
            data["Z_ADJEXPA1"][t] += gap_i / data["Z_IG1$"][t]
            c += gap_e
            ce += gap_s - gap_e
        else:
            print(f"  {case} {t}: 収束せず c={gap_c:.1f} i={gap_i:.1f} e={gap_e:.1f} s={gap_s:.1f}", flush=True)
    return data


def upsides(d0, elast=None):
    """2027年度の上振れ（予算の減税前税収 − モデル）を、モデルの伸び率か、名目GDP成長率×弾性値で伸ばす."""
    u0 = TAX_PRECUT - d0["Z_REV1"][T0]
    if elast is None:
        return {t: u0 * d0["Z_REV1"][t] / d0["Z_REV1"][T0] for t in YEARS}
    r = {T0: TAX_PRECUT}
    for t in YEARS[1:]:
        r[t] = r[t - 1] * (1 + elast * (d0["M_GDPV"][t] / d0["M_GDPV"][t - 1] - 1))
    return {t: r[t] - d0["Z_REV1"][t] for t in YEARS}


ALL = set(YEARS)
# 名前: (土台, 弾性値, 食料品1%の年, つなぎ国債, 支援金の本格導入)
K = {"budget": (None, FOOD_YEARS, "keep", False), "perm": (None, ALL, "keep", False), "budget15": (1.5, FOOD_YEARS, "keep", False),
     "perm15": (1.5, ALL, "keep", False), "budget12": (1.2, FOOD_YEARS, "keep", False), "t_normal": (None, FOOD_YEARS, "normal", False),
     "t_end": (None, FOOD_YEARS, "end", False), "shien": (None, FOOD_YEARS, "keep", True), "strict": (None, FOOD_YEARS, "normal", True)}
USE = {"s2": ("budget", "perm", "budget15", "perm15"), "gen": ("budget", "perm")}   # s1 は全部
SCEN = {f"{k}_{c}": (c, *v) for c in ("s1", "s2", "gen") for k, v in K.items() if c == "s1" or k in USE[c]}

with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex:
    chk = {c: ex.submit(run, YEARS, False, False, case=c) for c in STATES}
    d0f = {c: ex.submit(run, YEARS, False, case=c) for c in STATES}
    chk = {c: f.result() for c, f in chk.items()}
    D0 = {c: f.result() for c, f in d0f.items()}
for c in STATES:
    b = STATES[c]["data"]
    err = max(abs(chk[c]["M_PBGAGDPV"][t] - b["M_PBGAGDPV"][t]) + abs(chk[c]["Z_DEBTAGDP"][t] - b["Z_DEBTAGDP"][t]) for t in YEARS)
    print(f"確認（{c}、政策なしで解き直し、基準との差の最大）: {err:.4f}")
UPS = {k: upsides(D0[v[0]], v[1]) for k, v in SCEN.items()}
with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex:
    fs = {k: ex.submit(run, YEARS, ups=UPS[k], food_years=f, case=c, tsunagi=ts, shien=sh)
          for k, (c, _, f, ts, sh) in SCEN.items()}
    sol = {k: f.result() for k, f in fs.items()}
print({k: round(UPS[k][T0]/1000, 2) for k in UPS})

rows = []


def rec(scen, d, case, ups, food, tsunagi="keep", shien=False, policy=True):
    base = STATES[case]["data"]
    for t in [2026] + YEARS:
        g = lambda v: (d[v][t] / d[v][t - 1] - 1) * 100  # noqa: E731
        U = ups[t] if policy and t >= T0 else 0.0
        gdpv = d["M_GDPV"][t]
        # つなぎ国債で賄う経費は、需要には効くが、PB・財政収支からは除く（骨太の方針2026 脚注117）
        X = TOKKAI_OUTSIDE * base["M_GDPV"][t] / base["M_GDPV"][T0] if policy and t >= T0 and tsunagi_excluded(t, tsunagi) else 0.0
        pb = (d["M_PBC"][t] + d["M_PBL"][t] + U + X) / 1000
        fb = (d["M_BGGV"][t] + U + X) / 1000
        rows.append({"scen": scen, "case": case, "year": t, "rgdp": d["M_GDP"][t] / 1000, "rgdp_g": g("M_GDP"), "ngdp": gdpv / 1000,
                     "ngdp_g": g("M_GDPV"), "cpi_g": g("M_CPIG"), "rgb": d["M_RGB"][t], "rw": d["M_W"][t] / d["M_CPIG"][t],
                     "pb_v": pb, "pb": pb / gdpv * 1e5, "fb_v": fb, "fb": fb / gdpv * 1e5,
                     "debt": d["Z_DEBTAGDP"][t], "tax_nat": (d["Z_REV1"][t] + U) / 1000,
                     "tax_model": d["Z_REV1"][t] / 1000, "upside": U / 1000, "tsunagi_excl": X / 1000,
                     "gift": (gift_at(t, base, shien) if policy and t >= T0 else 0.0) / 1000,
                     "intr": d["Z_PINTBON"][t] / 1000, "exp_policy": d["Z_EXPOLICY"][t] / 1000,
                     "food": policy and t >= T0 and t in food})


for c in STATES:
    rec(f"base_{c}", STATES[c]["data"], c, None, set(), policy=False)
for k, d in sol.items():
    c, _, f, ts, sh = SCEN[k]
    rec(k, d, c, UPS[k], f, ts, sh)
df = pd.DataFrame(rows)
df.to_csv(out, index=False)
for k in sol:
    b = df[df.scen == "base_" + SCEN[k][0]].set_index("year")
    x = df[df.scen == k].set_index("year")
    for t in [2027, 2029, 2032, 2035, 2038, 2040]:
        print(f"{k:13s}{t}: PB {x.pb_v[t]:+6.1f}兆（{x.pb[t]:+.2f}%｜基準 {b.pb[t]:+.2f}%） 財政収支 {x.fb[t]:+.2f}%（{b.fb[t]:+.2f}） "
              f"残高 {x.debt[t]:.1f}%（{b.debt[t]:.1f}） 実質GDP {(x.rgdp[t]/b.rgdp[t]-1)*100:+.2f}%"
              f" 金利 {x.rgb[t]:.2f}（{b.rgb[t]:.2f}） 税収 {x.tax_nat[t]:.1f}（{b.tax_nat[t]:.1f}）＝モデル {x.tax_model[t]:.1f}＋上乗せ {x.upside[t]:.1f}", flush=True)
print(out)
