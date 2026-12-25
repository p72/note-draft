"""令和9年度（2027年度）予算政府案の影響を2035年度まで延ばして試算する（7月試算 成長戦略実現ケース①の再現経路が土台）.

2027年度の解き方は 08_budget2027.py と同じ（国・地方PBはつなぎ国債分を除いて＋1.1兆円、含めると▲0.8兆円）。2028年度以降に置いた前提:
  - 支出: 2027年度にSNAへ入れた国の追加支出 9.3兆円（公需と企業向け補助金に半々）と就業者負担軽減支援金 0.6兆円は
    2028年度以降も続き、基準の名目GDPの伸び（物価・賃金並み）で増える。予算上のPB対象経費の増も同じ。
    予備費の増額分は使わない（その分は国債も発行しない）。新特会のつなぎ国債で賄う 1.9兆円は需要（GDP）には入れるが、骨太の方針2026 の脚注117に従い PB・財政収支・残高からは除く。地方の歳出は7月試算のまま。
  - 食料品の消費税 8%→1% は2027・2028年度の2年間。2029年度に8%へ戻す（budget）。
    恒久化ケース（perm）は1%を2035年度まで続ける。税収の上振れ額と支出は budget と同じ。
  - 税収: 2026年度は8年度補正後の94.1兆円、2027年度は予算の100兆円（減税前101.46、モデルより+9.4兆円）を確定とみなす。
    2028年度以降は、予算案ありで解いたモデルの国の税収（食料品減税なしの経路）の伸び率で伸ばす（上振れ額 = 9.4 × 伸び）。
    弾性値1.5のケース（budget15・perm15）は、2028年度以降の国の税収（食料品減税なし）が名目GDP成長率（同じ経路）の1.5倍で伸びると置く。
    1.5 は、財務省が国会で答えた税収弾性値（2026-04-10 衆院財務金融委員会）の、バブル崩壊前 1.3 と直近10年 1.7 の中間。政府の想定ではない（後年度影響試算は 1.2）。
    地方税は、国の税収と違って弾性値を変えない（7月試算の再現のモデルのまま）。
    上振れは収支に足し、税負担の増加として家計や企業の所得を減らすことはしない。国債発行は上振れ分だけ減り、残高・利払費・金利はモデルが計算する。
  - 2026年度は税収の上振れ（+10.4兆円）を補正予算（14.1兆円）でほぼ使ったとみなし、7月試算のまま。
  - PB・財政収支は GX・AI半導体・復旧復興・つなぎ国債の経費を除くベース（7月試算と同じ考え方）。
使い方: python budget2035.py <repo> <出力csv>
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

T0, YEARS = 2027, list(range(2027, 2036))
TARGET = 1516587 / 10 - 346657 / 10      # 2027年度 国のPB対象経費（10億円）
RESERVE_UNUSED, GIFT, TOKKAI_OUTSIDE = 3500.0, 600.0, 1900.0
TAX_PRECUT = 997610 / 10 + 1700.0
ELAST = 1.5
FOOD_YEARS = {2027, 2028}

m = build("calibrated", "port")
m.eqs.append(compile_eq("Z_EXPX35E", "Z_EXPX35E=Z_EXPX35+Z_ADJEXPX35E"))
m.meta["Z_EXPX35E"] = {"label": "（追加）", "block": "fiscal", "estimated": False}
st = pickle.loads(Q.state_path("s1").read_bytes())
base = st["data"]
D_EXP = TARGET - base["Z_EXPOLICY"][T0]                       # 予算上の増 11.5兆円
REAL0 = D_EXP - RESERVE_UNUSED - GIFT + TOKKAI_OUTSIDE        # SNA の実支出 9.3兆円


def run(years, foodcut=True, policy=True, ups=None, food_years=FOOD_YEARS):
    af = copy.deepcopy(st["af"])
    af.setdefault("Z_EXPX35E", {})
    data = copy.deepcopy(base)
    s = Solver(m, data, af)
    for t in years:
        sc = base["M_GDPV"][t] / base["M_GDPV"][T0] if policy else 0.0
        half, gift, target = REAL0 * sc / 2, GIFT * sc, base["Z_EXPOLICY"][t] + D_EXP * sc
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
            print(f"  {t}: 収束せず c={gap_c:.1f} i={gap_i:.1f} e={gap_e:.1f} s={gap_s:.1f}", flush=True)
    return data


with ProcessPoolExecutor(2, mp_context=get_context("fork")) as ex:
    f_chk = ex.submit(run, YEARS, False, False)
    d0 = ex.submit(run, YEARS, False).result()
    chk = f_chk.result()
err = max(abs(chk["M_PBGAGDPV"][t] - base["M_PBGAGDPV"][t]) + abs(chk["Z_DEBTAGDP"][t] - base["Z_DEBTAGDP"][t]) for t in YEARS)
print(f"確認（政策なしで解き直し、基準との差の最大）: {err:.4f}")
U0 = TAX_PRECUT - d0["Z_REV1"][T0]
UPS = {t: U0 * d0["Z_REV1"][t] / d0["Z_REV1"][T0] for t in YEARS}
R15 = {T0: TAX_PRECUT}             # 弾性値1.5: 国の税収（食料品減税なし）
for t in YEARS[1:]:
    R15[t] = R15[t - 1] * (1 + ELAST * (d0["M_GDPV"][t] / d0["M_GDPV"][t - 1] - 1))
UPS15 = {t: R15[t] - d0["Z_REV1"][t] for t in YEARS}
with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex:
    # perm は食料品の消費税1%を2035年度まで続ける
    fs = {k: ex.submit(run, YEARS, ups=u, food_years=f) for k, u, f in [
        ("budget", UPS, FOOD_YEARS), ("perm", UPS, set(YEARS)), ("budget15", UPS15, FOOD_YEARS), ("perm15", UPS15, set(YEARS))]}
    sol = {k: f.result() for k, f in fs.items()}
print(f"税収の上振れ 2027年度 {U0/1000:+.2f}兆円")

rows = []


def rec(scen, d, ups):
    for t in [2026] + YEARS:
        g = lambda v: (d[v][t] / d[v][t - 1] - 1) * 100  # noqa: E731
        U = ups(t) if t >= T0 else 0.0
        gdpv = d["M_GDPV"][t]
        # つなぎ国債で賄う経費は、需要には効くが、PB・財政収支からは除く（骨太の方針2026 脚注117）
        X = TOKKAI_OUTSIDE * base["M_GDPV"][t] / base["M_GDPV"][T0] if scen != "base" and t >= T0 else 0.0
        pb = (d["M_PBC"][t] + d["M_PBL"][t] + U + X) / 1000
        fb = (d["M_BGGV"][t] + U + X) / 1000
        rows.append({"scen": scen, "year": t, "rgdp": d["M_GDP"][t] / 1000, "rgdp_g": g("M_GDP"), "ngdp": gdpv / 1000,
                     "ngdp_g": g("M_GDPV"), "cpi_g": g("M_CPIG"), "rgb": d["M_RGB"][t], "rw": d["M_W"][t] / d["M_CPIG"][t],
                     "pb_v": pb, "pb": pb / gdpv * 1e5, "fb_v": fb, "fb": fb / gdpv * 1e5,
                     "debt": d["Z_DEBTAGDP"][t], "tax_nat": (d["Z_REV1"][t] + U) / 1000,
                     "upside": U / 1000, "intr": d["Z_PINTBON"][t] / 1000,
                     "exp_policy": d["Z_EXPOLICY"][t] / 1000, "food": scen != "base" and t >= T0 and (scen.startswith("perm") or t in FOOD_YEARS)})


rec("base", base, lambda t: 0.0)
for k, d in sol.items():
    rec(k, d, (UPS15 if k.endswith("15") else UPS).__getitem__)
df = pd.DataFrame(rows)
df.to_csv(out, index=False)
b = df[df.scen == "base"].set_index("year")
for s in sol:
    x = df[df.scen == s].set_index("year")
    for t in YEARS:
        print(f"{s:8s}{t}: PB {x.pb_v[t]:+6.1f}兆（{x.pb[t]:+.2f}%｜基準 {b.pb[t]:+.2f}%） 財政収支 {x.fb[t]:+.2f}%（{b.fb[t]:+.2f}） "
              f"残高 {x.debt[t]:.1f}%（{b.debt[t]:.1f}） 実質GDP {(x.rgdp[t]/b.rgdp[t]-1)*100:+.2f}% CPI {x.cpi_g[t]:.2f}（{b.cpi_g[t]:.2f}）"
              f" 金利 {x.rgb[t]:.2f}（{b.rgb[t]:.2f}） 税収 {x.tax_nat[t]:.1f}（{b.tax_nat[t]:.1f}）", flush=True)
print(out)
