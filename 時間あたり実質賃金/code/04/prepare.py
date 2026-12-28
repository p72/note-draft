"""原表から第4・5回で使う列を抽出する。作成済みの input/ があれば実行不要。"""

from pathlib import Path
import re
import unicodedata
from urllib.request import urlretrieve
import pandas as pd
import openpyxl

HERE = Path(__file__).resolve().parent
OUT = HERE / "input"
RAW = HERE / "raw"
OUT.mkdir(exist_ok=True)
RAW.mkdir(exist_ok=True)


def load(k):
    filename = f"2025{k}_jp.xlsx"
    if not (RAW / filename).exists():
        urlretrieve(
            "https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2025/tables/"
            + filename,
            RAW / filename,
        )
    return [
        list(t.values)
        for t in openpyxl.load_workbook(RAW / filename, read_only=True, data_only=True)
    ]


def name(label):
    return re.sub(
        r"^(?:3\.|\(\d+\))",
        "",
        re.sub(r"\s+", "", unicodedata.normalize("NFKC", label)),
    )


def write(data, f):
    data.to_csv(OUT / f, index=False, encoding="utf-8-sig")


n, q = load("fcm3n")[0], load("fcm3rn")[0]
jobs, employees, hours = load("s3")[3:]
inc = load("s2n")
assert len(inc) == 32
rows = []
factors = []
for i, year in enumerate(range(1994, 2026)):
    assert all(t[6][i + 1] == year for t in [n, q, jobs, employees, hours])
    assert str(year) in str(inc[i][3])
    for j in range(16):
        label = name(n[12 + j][0])
        assert label == name(q[12 + j][0])
        rows.append([year, j, label, n[12 + j][1 + i], q[12 + j][1 + i]])
    for j in range(15):
        label = name(inc[i][9 + j][0])
        assert label == name(jobs[9 + j][0])
        if j < 14:
            assert label == name(n[12 + j][0])
        factors.append(
            [
                year,
                j,
                label,
                *inc[i][9 + j][3:10],
                jobs[9 + j][i + 1],
                employees[9 + j][i + 1],
                hours[9 + j][i + 1],
            ]
        )
write(
    pd.DataFrame(rows, columns=["年", "番号", "部門", "名目", "実質"]),
    "value_added.csv",
)
write(
    pd.DataFrame(
        factors,
        columns=[
            "年",
            "番号",
            "部門",
            "粗付加価値",
            "固定資本減耗",
            "純付加価値",
            "税等",
            "国内要素所得",
            "雇用者報酬",
            "営業余剰等",
            "就業者",
            "雇用者",
            "時間",
        ],
    ),
    "factors.csv",
)
# 日本銀行の原表は同梱の入力CSVを使用できる。差し替えるときだけ raw/ に置く。
for file in ["cgpi.csv", "iopi.csv"]:
    if (RAW / file).exists():
        d = pd.read_csv(RAW / file, encoding="cp932", skiprows=11)
        write(d[["SERIES_CODE", "SURVEY_DATES", "VALUES"]], file)
        write(
            d[["SERIES_CODE", "NAME_OF_TIME_SERIES_J"]].drop_duplicates(),
            file.replace(".csv", "_labels.csv"),
        )
if (RAW / "iopi160617.xls").exists():
    x = pd.read_excel(RAW / "iopi160617.xls", "data", header=None)
    w = x[
        (x[2] == "「単位付加価値指数」")
        & (
            x[1].isin(
                [
                    "製造業総合部門",
                    "飲食料品",
                    "化学製品",
                    "石油・石炭製品",
                    "輸送機械",
                    "電子部品",
                    "情報・通信機器",
                ]
            )
        )
    ][[1, 4]]
    w.columns = ["部門", "中間投入比率"]
    write(w, "weights.csv")
