"""2025年度 国民経済計算、暦年1994〜2025。Python 3, pandas, numpy, openpyxl"""

from pathlib import Path
import urllib.request
import pandas as pd, numpy as np, openpyxl as xl, re, unicodedata

url = "https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2025/tables/"


def tables(k):
    f = "2025" + k + "_jp.xlsx"
    if not Path(f).exists():
        urllib.request.urlretrieve(url + f, f)
    return [list(s.values) for s in xl.load_workbook(f, read_only=True, data_only=True)]


N = tables("s2n")
R = tables("fcm3rn")[0]
L = tables("s3")[3:]
D = tables("fcm1dn")[0]
yrs = list(range(1994, 2026))
nr = [8, 9, 10, 25, 26, *range(27, 38)]
rr = [8, 12, 13, 29, 32, 33, 36, 37, 38, 41, 42, 45, 46, 47, 48, 49]


def clean(x):
    return re.sub(
        r"^[0-9]+\.", "", re.sub(r"\s+", "", unicodedata.normalize("NFKC", x))
    )


names = [clean(N[0][i - 1][0]) for i in nr]
assert names == [clean(R[i - 1][0]) for i in rr]
assert all([clean(sheet[i - 1][0]) for i in nr] == names for sheet in L + N)
assert all(list(t[6][1:]) == yrs for t in L + [R, D])
assert all(str(y) in str(N[i][3]) for i, y in enumerate(yrs))
A = np.array([[[n[i - 1][k] for i in nr] for n in N] for k in (3, 8)], float)
assert (
    np.max(abs(A.sum(axis=2) - np.array([[n[38][k] for n in N] for k in (3, 8)]))) < 1
)


def get(sheet, rows):
    return np.array([sheet[i - 1][1:] for i in rows], float).T


V, W = A
Y = get(R, rr)
J, E, H = [get(t, nr) for t in L]
assert np.max(abs(Y[26] - V[26])) < 0.2
HE = E * H
HJ = J * H
P = get(D, [14]).ravel() / 100
all16 = list(range(16))
svc = list(range(5, 16))
ex = [i for i in svc if i != 10]
market = [5, 6, 7, 8, 9, 11, 15]
groups = {
    "製造業": [2],
    "サービス業（不動産除く）": ex,
    "サービス業（不動産含む）": svc,
    "サービス業（不動産・公務・教育・保健衛生等除く）": market,
    "全産業": all16,
    "製造業以外": [i for i in all16 if i != 2],
    **{n: [i] for i, n in enumerate(names)},
}


# 前年名目シェアで実質伸び率を連鎖し2020年の名目額に合わせる
def calc(g):
    def S(x):
        return x[:, g].sum(1)

    growth = (V[:-1, g] * (Y[1:, g] / Y[:-1, g])).sum(1) / S(V)[:-1]
    q = np.cumprod(np.r_[1, growth])
    q = q / q[26] * S(V)[26]
    if len(g) == 1:
        q = S(Y)
    if len(g) == 16:
        q = get(R, [51]).ravel()
    n = S(V)
    h = S(HJ)
    e = S(HE)
    b = S(W)
    a = q / h * 1e5
    w = b / e * 1e5
    return pd.DataFrame(
        dict(
            va=n,
            q=q,
            p=n / q * 100,
            J=S(J),
            E=S(E),
            hj=h,
            he=e,
            share=e / HE.sum(1) * 100,
            co=b,
            w=w,
            rw=w / P,
            cp=P * 100,
            prod=a,
            nprod=n / h * 1e5,
            ulc=w / a,
            ulc_emp=b / q,
            adjshare=w / (n / h * 1e5) * 100,
            perjob=q / S(J) * 100,
            prod_125=q / (h + 0.25 * (h - e)) * 1e5,
        ),
        index=yrs,
    )


T = {k: calc(g) for k, g in groups.items()}
m, s, sb, sm, total = list(T.values())[:5]


def change(x, a=1994, b=2025):
    return (x.loc[b] / x.loc[a] - 1) * 100


def split(groups, a, b):
    i = a - 1994
    j = b - 1994

    def pair(t):
        wt = np.array([HE[t, g].sum() / HE[t].sum() for g in groups])
        w = np.array([W[t, g].sum() / HE[t, g].sum() * 1e5 / P[t] for g in groups])
        return wt, w

    u, x = pair(i)
    v, y = pair(j)
    base = u @ x
    within = 100 * (v + u) / 2 * (y - x) / base
    mix = 100 * (v - u) * ((x + y) / 2 - (base + v @ y) / 2) / base
    assert abs(within.sum() + mix.sum() - change(total.rw, a, b)) < 1e-7
    return within, mix


two = [[2], groups["製造業以外"]]
three = [[2], svc, [0, 1, 3, 4]]
sixteen = [[i] for i in all16]
if __name__ == "__main__":
    for k, t in list(T.items())[:5]:
        print(k)
        print(
            t.loc[
                [1994, 1998, 2000, 2007, 2012, 2019, 2025],
                ["w", "rw", "prod", "nprod", "share", "p", "adjshare"],
            ].round(2)
        )
    print(
        pd.DataFrame({k: change(t) for k, t in T.items()})
        .T[["prod", "rw", "w", "nprod", "p", "ulc", "ulc_emp", "perjob", "prod_125"]]
        .round(2)
        .to_string()
    )
    for a, b in [
        (1994, 2025),
        (1998, 2025),
        (2000, 2025),
        (1994, 2007),
        (2007, 2019),
        (2019, 2025),
        (2012, 2025),
        (1994, 2019),
    ]:
        print(
            a,
            b,
            "prod rw",
            *[
                change(z, a, b).round(2)
                for t in [m, s, total]
                for z in [t["prod"], t.rw]
            ],
            "within,mix",
            [[round(x.sum(), 3) for x in split(g, a, b)] for g in [two, three, sixteen]]
        )
    print(
        pd.DataFrame(
            dict(
                start=W[0] / HE[0] * 1e5,
                end=W[-1] / HE[-1] * 1e5,
                share0=HE[0] / HE[0].sum() * 100,
                share1=HE[-1] / HE[-1].sum() * 100,
                within=split(sixteen, 1994, 2025)[0],
                mix=split(sixteen, 1994, 2025)[1],
            ),
            index=names,
        )
        .round(2)
        .to_string()
    )
