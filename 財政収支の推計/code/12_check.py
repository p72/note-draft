"""米国の社会保険基金の集計を照合する。Python 3.9以上、外部ライブラリ不要。金額は10億ドル。"""
import csv
from decimal import Decimal as D
from pathlib import Path

DIR = Path(__file__).resolve().parents[1]


def read(name):
    with (DIR / f"12_{name}.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            yield {k: v if k in ("基金", "出典") else D(v) for k, v in row.items()}


nipa = {r["暦年"]: r for r in read("nipa")}
assert sorted(nipa) == list(range(1994, 2026))
for year, row in nipa.items():
    assert row["連邦保険料"] + row["州地方保険料"] == row["社会保険料計"]
    assert row["連邦対個人給付"] + row["州地方対個人給付"] == row["対個人給付計"]
    assert row["社会保険料計"] - row["対個人給付計"] == row["保険料差額"]
    assert row["連邦基金純貯蓄"] + row["州地方基金純貯蓄"] == row["基金純貯蓄計"]
    assert row["保険料差額"] + row["その他純額_逆算"] == row["基金純貯蓄計"]
    assert round(row["社会保険料計"] / row["対個人給付計"] * 100, 4) == row["保険料対給付比_pct"]
    assert (row["基金純貯蓄計"] < 0) == (year >= 2007)

assert sorted(nipa, key=lambda year: nipa[year]["基金純貯蓄計"])[:2] == [2020, 2025]
funds = list(read("funds"))
assert len(funds) == 28
for row in funds:
    # 0.1単位に丸めた公表内訳と合計の差を許容する。
    revenues = sum(row[k] for k in "給与税 給付課税分 利子 連邦拠出 加入者保険料 州支払 その他収入".split())
    costs = row["給付"] + row["管理費"] + row["鉄道精算"]
    assert abs(revenues - row["収入計"]) <= D("0.2")
    assert abs(costs - row["支出計"]) <= D("0.1")
    assert abs(row["収入計"] - row["支出計"] - row["積立金増減"]) <= D("0.1")
    assert row["積立金増減"] - row["利子"] == row["利子除き収支"]

for year in range(2019, 2026):
    rows = [r for r in funds if r["暦年"] == year]
    assert {r["基金"] for r in rows} == {"OASI", "DI", "HI", "SMI"}
    print(year, "基金純貯蓄", nipa[year]["基金純貯蓄計"], "4基金積立金増減", sum(r["積立金増減"] for r in rows))

test = {}
for d in read("detail"):
    year = d["暦年"]
    a = nipa[year]
    assert sum(d[k] for k in "連邦本人 州地方本人 連邦雇主 州地方雇主 海外からの負担".split()) == a["社会保険料計"]
    x = a["基金純貯蓄計"]
    y = d["政府全体純貯蓄"] - x
    z = a["政府全体純貸出"] - d["政府全体純貯蓄"]
    test[year] = (x, y, z)

effects = [b - a for a, b in zip(test[2024], test[2025])]
assert effects == [D("-140.751"), D("197.176"), D("46.343")]
assert sum(effects) == D("102.768")
rows = [r for r in funds if r["暦年"] == 2025]
change = sum(r["積立金増減"] for r in rows)
adjusted = change - sum(r["連邦拠出"] + r["州支払"] + r["給付課税分"] for r in rows)
assert change == D("-144.0") and adjusted == D("-834.9")
assert nipa[2025]["基金純貯蓄計"] - adjusted == D("-8.388")
# 第7節の差額を収入、給付、残りの純額に分解する。
contributions = sum(r["給与税"] + r["加入者保険料"] for r in rows)
benefits = sum(r["給付"] for r in rows)
other = adjusted - contributions + benefits
components = (
    nipa[2025]["社会保険料計"] - contributions,
    benefits - nipa[2025]["対個人給付計"],
    nipa[2025]["その他純額_逆算"] - other,
)
assert components == (D("89.507"), D("-63.728"), D("-34.167"))
assert sum(components) == nipa[2025]["基金純貯蓄計"] - adjusted
assert round(100 * contributions / benefits, 2) == D("67.90")
growth = {k: nipa[2025][k] - nipa[2024][k] for k in ("社会保険料計", "対個人給付計")}
assert round(100 * growth["社会保険料計"] / growth["対個人給付計"], 2) == D("35.11")
print("政府全体の純貸出の前年差", sum(effects), "照合完了")
