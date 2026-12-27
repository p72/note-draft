"""毎月勤労統計2025年確報、PDFの第1〜3表の先頭列を抽出。poppler の pdftotext 使用。"""

import subprocess, re, urllib.request
from pathlib import Path
import pandas as pd

url = "https://www.mhlw.go.jp/toukei/itiran/roudou/monthly/r07/25cr/dl/pdf25cr.pdf"
if not Path("cash.pdf").is_file():
    urllib.request.urlretrieve(url, "cash.pdf")
lines = (
    subprocess.check_output(["pdftotext", "-layout", "cash.pdf", "-"])
    .decode()
    .split("\n")
)


def read(start):
    s = [
        re.split(r"\s+(?=\d)", x.strip(), maxsplit=1) for x in lines[start : start + 17]
    ]
    return ["".join(i.split()).replace("，", "、") for i, j in s], [
        float(j.split()[0].replace(",", "")) for i, j in s
    ]


# 表の「調査産業計」行を探し、一般・パート別も同じ列から読む。
starts = [
    i
    for i, x in enumerate(lines)
    if re.match(r"^調査産業計[0-9]", re.sub(r"\s+", "", x))
    and i + 3 < len(lines)
    and "製造業" in "".join(lines[i + 3].split())
]
assert len(starts) >= 9


def calc(idx):
    n, x = read(starts[idx])
    n1, h = read(starts[idx + 3])
    n2, e = read(starts[idx + 6])
    assert n == n1 == n2
    a = pd.DataFrame(
        dict(月間現金給与総額_円=x, 総実労働時間_時間=h, 常用労働者_千人=e), index=n
    )
    for title, ids in [
        ("サービス12業種", range(5, 17)),
        (
            "サービス11業種（不動産・物品賃貸業除く）",
            [i for i in range(5, 17) if i != 9],
        ),
    ]:
        b = a.iloc[list(ids)]
        w = b.iloc[:, 2]
        a.loc[title] = [(b.iloc[:, j] @ w) / w.sum() for j in (0, 1)] + [w.sum()]
    a["時間当たり現金給与_円"] = a.iloc[:, 0] / a.iloc[:, 1]
    return a


cash = pd.concat(
    [calc(t) for t in range(3)], keys=["就業形態計", "一般労働者", "パートタイム労働者"]
)
assert cash.loc[("就業形態計", "製造業")].iloc[:3].tolist() == [430282, 155.5, 7671]
if __name__ == "__main__":
    print(cash.iloc[:19].round(2))
    print(cash.iloc[:, 3].unstack(0).round(1))


def gap(a="製造業", b="サービス11業種（不動産・物品賃貸業除く）"):
    def parts(k):
        d = cash.xs(k, level=1).iloc[1:]
        hours = d.iloc[:, 1] * d.iloc[:, 2]
        return hours / hours.sum(), d.iloc[:, 3]

    u, x = parts(a)
    v, y = parts(b)
    between = (u - v) @ ((x + y) / 2)
    within = (u + v) @ ((x - y) / 2)
    obs = cash.loc[("就業形態計", a)].iloc[-1] - cash.loc[("就業形態計", b)].iloc[-1]
    return pd.Series(
        dict(
            製造業パート時間シェア=u.iloc[1],
            サービス業パート時間シェア=v.iloc[1],
            就業形態計の差=obs,
            構成差=between,
            形態内差=within,
            集計残差=obs - between - within,
        )
    )


if __name__ == "__main__":
    print(gap(), gap(b="サービス12業種"))
