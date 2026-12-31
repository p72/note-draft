"""Recalculate all results and figures from the five CSV inputs, without network."""

import os
import sys
from datetime import date
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import numpy as np
import pandas as pd
from acm import MATS12, acm
from bonds import real_ytm

BASE = Path(__file__).resolve().parent
OUT = BASE.parent.parent
END = "2026-11-30"
KEYS = [
    "2020-06-30",
    "2022-06-30",
    "2024-02-29",
    "2024-03-29",
    "2025-12-30",
    "2026-06-30",
    "2026-09-30",
    "2026-10-30",
]
SPEC = {
    "base": ("1986-07", {}),
    "1987": ("1987", {}),
    "1990": ("1990", {}),
    "1995": ("1995", {}),
    "2000": ("2000", {}),
    "2005": ("2005", {}),
    "2010": ("2010", {}),
    "3PC": ("1986-07", dict(k=3)),
    "4PC": ("1986-07", dict(k=4)),
    "12_maturities": ("1986-07", dict(mats=MATS12)),
    "call_mean": ("1986-07", dict(proxy="call_mean")),
    "PCHIP": ("1986-07", dict(interp="pchip")),
    "direct": ("1986-07", dict(curve="direct")),
}


def read(file):
    return pd.read_csv(BASE / file, parse_dates=["date"], index_col="date")


def save(out, name):
    out.to_csv(OUT / f"01_{name}.csv", float_format="%.8f")


def decompose(df):
    sensitivity = []
    for label, (start, kwargs) in SPEC.items():
        x, info, ex_curve = acm(df.loc[start:], **kwargs)
        if label == "base":
            full, curve = x, ex_curve
        for dt in KEYS:
            diff = (x.loc[END] - x.loc[dt]) * 100
            sensitivity.append(
                dict(
                    spec=label,
                    first=x.index[0].date(),
                    obs=len(x),
                    **info,
                    start=dt,
                    end=END,
                    observed_bp=diff.mof,
                    expected_bp=diff.expected,
                    tp_bp=diff.tp,
                    fit_error_bp=diff.fit_error,
                    quote_gap_bp=diff.quote_gap,
                    other_bp=diff.mof - diff.fit,
                    end_expected=x.expected.iloc[-1],
                    end_tp=x.tp.iloc[-1],
                )
            )
    specs = pd.DataFrame(sensitivity).set_index(["spec", "start"])
    assert (specs.rho_P < 1).all()
    np.testing.assert_allclose(
        specs.observed_bp, specs.expected_bp + specs.tp_bp + specs.other_bp, atol=1e-8
    )
    save(specs, "sensitivity")
    nd = read("benchmark.csv")
    np.testing.assert_allclose(nd.sum(axis=1), df.y10.reindex(nd.index), atol=1e-7)
    print("Duplicate dates in the benchmark (keeping last row)")
    print(nd[nd.index.duplicated(keep=False)])
    nd = nd[~nd.index.duplicated(keep="last")]
    assert nd.index.equals(full.loc["2018":].index)
    full = full.join(nd)
    full["other"] = full.mof - full.fit
    save(full, "acm")
    return full, curve


def monthly_pairs(df, curve):
    pairs = read("pairs.csv")
    survey = pd.read_csv(BASE / "tankan.csv", index_col=0)
    # Mar/Jun/Sep surveys become usable the next month, Dec in December.
    survey["from"] = [
        q if q.endswith("-12") else str(pd.Period(q, freq="M") + 1) for q in survey.index
    ]
    assert pairs.index.equals(df.loc["2018":].index)
    data = []
    for t, r in pairs.iterrows():
        pub = date.fromisoformat(r.publication)

        def calc(mat, cp, cl):
            m = date.fromisoformat(mat)
            return (m - pub).days / 365.25, real_ytm(pub, m, cp, cl)

        tenor, real = calc(r.maturity, r.coupon, r.clean)
        lo, yl = calc(r.lo_mat, r.lo_coupon, r.lo_clean)
        hi, yh = calc(r.hi_mat, r.hi_coupon, r.hi_clean)
        assert lo <= 8.5 < hi and 8 < tenor <= 10
        r85 = np.interp(8.5, [lo, hi], [yl, yh])
        n85 = (df.at[t, "y8"] + df.at[t, "y9"]) / 2
        bei = r.nominal - real
        n = round(tenor * 12)
        s = curve.loc[t, n]
        tk = survey[survey["from"] <= t.strftime("%Y-%m")].iloc[-1]
        # Annual rates in years 1, 3, 5. Linear interpolation for years 2/4.
        # Repeat year 5 after year 5, include the last partial year pro rata.
        profile = np.interp(np.arange(1, 11), [1, 3, 5], [tk.pi1, tk.pi3, tk.pi5])
        pi = np.repeat(profile, 12)[:n].mean()
        er = s - pi
        data.append(
            dict(
                date=t,
                linker=r.linker,
                nominal_issue=r.nominal_issue,
                years=tenor,
                nominal=r.nominal,
                real=real,
                bei=bei,
                bridge=df.at[t, "y10"] - r.nominal,
                nominal85=n85,
                real85=r85,
                bei85=n85 - r85,
                months=n,
                expected_n=s,
                survey=tk.name,
                pi_ref=pi,
                real_expectation_ref=er,
                real_gap=real - er,
                inflation_gap=bei - pi,
            )
        )
    b = pd.DataFrame(data).set_index("date")
    np.testing.assert_allclose(b.real + b.bei + b.bridge, df.loc[b.index, "y10"], atol=1e-9)
    np.testing.assert_allclose(
        b.real_expectation_ref + b.pi_ref + b.real_gap + b.inflation_gap, b.nominal, atol=1e-9
    )
    m = b.loc["2026-03-31"]
    assert abs(m.bei - 1.740) < 0.003  # MOF 2026 Debt Management Report, p.137
    save(b, "bei")
    return b


def main():
    df = read("nominal.csv")
    assert df.index.to_period("M").equals(pd.period_range("1986-07", "2026-11", freq="M"))
    assert df.notna().all().all() and df.index.is_unique
    full, curve = decompose(df)
    b = monthly_pairs(df, curve)
    bonds = pd.read_csv(BASE / "issuance.csv", index_col=0)
    bonds["share_pct"] = 100 * bonds.bills_trillion / bonds.total_trillion
    save(bonds, "issuance")
    compare = full[["mof", "expected", "tp", "other", "ex_nak", "tp_nak"]].join(
        b[
            [
                "nominal",
                "real",
                "bei",
                "bridge",
                "real85",
                "bei85",
                "pi_ref",
                "real_expectation_ref",
                "real_gap",
                "inflation_gap",
            ]
        ]
    )
    diff = (compare.loc[END] - compare.loc[KEYS]) * 100
    diff.index.name = "from_date"
    extra = [
        ("2020-06-30", "2022-06-30"),
        ("2020-06-30", "2026-09-30"),
        ("2022-06-30", "2026-09-30"),
    ]
    periods = [(start, END) for start in KEYS] + extra
    pieces = pd.DataFrame(
        [(compare.loc[end] - compare.loc[start]) * 100 for start, end in periods],
        index=pd.MultiIndex.from_tuples(periods, names=["from_date", "to_date"]),
    )
    for terms in [
        ["expected", "tp", "other"],
        ["ex_nak", "tp_nak"],
        ["real", "bei", "bridge"],
        ["real_expectation_ref", "pi_ref", "real_gap", "inflation_gap", "bridge"],
    ]:
        np.testing.assert_allclose(pieces[terms].sum(axis=1), pieces.mof, atol=1e-8)
    save(pieces, "change_bp")
    print(diff.iloc[:, :10].round(2).to_string())
    print(
        b.loc[
            KEYS + [END],
            [
                "months",
                "survey",
                "expected_n",
                "pi_ref",
                "real_expectation_ref",
                "real_gap",
                "inflation_gap",
            ],
        ].round(4)
    )
    if "--no-plots" not in sys.argv:
        from plot import figures

        figures(full, b, bonds, diff, OUT)


if __name__ == "__main__":
    main()
