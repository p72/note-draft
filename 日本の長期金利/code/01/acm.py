"""Monthly Japanese ACM-style term structure model. Inputs and outputs in annual %.
See Adrian, Crump & Moench, FRBNY Staff Report 340, eqs. (6), (13)-(17), (25)-(27).
"""

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline, PchipInterpolator

MATS12 = np.r_[6:61:6, 84, 120]
MATS = np.arange(6, 121, 6)
LADDER = np.arange(1, 121)


def zero(df, proxy="call_end", curve="bootstrap", interp="cubic"):
    """Approximate monthly, continuously compounded spot yields (annual decimals)."""
    y = df[[f"y{i}" for i in range(1, 11)]].to_numpy() / 100
    r = 12 * np.log1p(df[proxy].to_numpy() / 1200)
    if curve == "bootstrap":
        # Treat constant-maturity coupon yields as par yields. Linearly interpolate
        # par coupons at half years, using the short proxy at the 1-month knot.
        c0 = 2 * np.expm1(r / 2)
        half = np.empty((len(df), 20))
        half[:, 1::2] = y
        half[:, 2::2] = (y[:, :-1] + y[:, 1:]) / 2
        half[:, 0] = (6 * c0 + 5 * y[:, 0]) / 11
        discounts = np.zeros_like(half)
        for j, cp in enumerate(half.T / 2):
            discounts[:, j] = (1 - cp * discounts[:, :j].sum(axis=1)) / (1 + cp)
        assert (discounts > 0).all()
        assert np.max(np.abs(discounts + half / 2 * np.cumsum(discounts, axis=1) - 1)) < 1e-12
        knots = np.arange(6, 121, 6)
        anchors = -np.log(discounts) * 12 / knots
    elif curve == "direct":
        knots = np.arange(12, 121, 12)
        anchors = 2 * np.log1p(y / 2)
    else:
        raise ValueError(curve)
    knots, anchors = np.r_[1, knots], np.c_[r, anchors]
    if interp == "cubic":
        fun = CubicSpline(knots, anchors, axis=1, bc_type="natural")
    elif interp == "pchip":
        fun = PchipInterpolator(knots, anchors, axis=1)
    else:
        raise ValueError(interp)
    return fun(LADDER)


def ls(x, y):
    coef, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    if rank != x.shape[1]:
        raise ValueError("rank-deficient regression")
    return coef


def acm(df, k=5, mats=MATS, **options):
    z = zero(df, **options)
    p = -z * LADDER / 12
    rf = -p[:, 0]
    # Sample PCA, excluding the 1-2 month knots. Standardize scores only.
    cent = z[:, 2:] - z[:, 2:].mean(axis=0)
    u, s, _ = np.linalg.svd(cent, full_matrices=False)
    X = u[:, :k] * np.sqrt(len(df))
    # 1. VAR with a constant
    lag = np.c_[np.ones(len(X) - 1), X[:-1]]
    ph = ls(lag, X[1:])
    V = X[1:] - lag @ ph
    S = V.T @ V / len(V)
    # 2. Buy an n-month bond, sell it as an (n-1)-month bond a month later.
    rx = p[1:, mats - 2] - p[:-1, mats - 1] - rf[:-1, None]
    design = np.c_[lag, V]
    b = ls(design, rx)
    sig2 = np.mean((rx - design @ b) ** 2)
    beta = b[1 + k :].T
    # 3. Cross-sectional prices of risk with the variance correction
    adjusted = b[: k + 1].T.copy()
    adjusted[:, 0] += 0.5 * ((beta @ S * beta).sum(axis=1) + sig2)
    lam = ls(beta, adjusted).T
    d = ls(np.c_[np.ones(len(X)), X], rf)

    def yields(trans, adj=True):
        a, B = -d[0], -d[1:]
        curve = [-(a + X @ B) * 1200]
        for n in range(2, 121):
            a += B @ trans[0] - d[0] + (0.5 * (B @ S @ B + sig2) if adj else 0.0)
            B = trans[1:] @ B - d[1:]
            curve.append(-(a + X @ B) * (1200 / n))
        return np.column_stack(curve)

    fit = yields(ph - lam)[:, -1]
    expected_curve = yields(ph)
    ex = expected_curve[:, -1]
    avg = yields(ph, False)[:, -1]
    # Independent forward iteration under P, one conditional mean per month.
    forecasts = X.copy()
    total = np.zeros(len(df))
    for _ in range(120):
        total += d[0] + forecasts @ d[1:]
        forecasts = ph[0] + forecasts @ ph[1:]
    np.testing.assert_allclose(avg, total * 10, atol=1e-10)
    assert np.ptp(avg - ex) < 1e-10
    spot = z[:, -1] * 100
    out = pd.DataFrame(
        dict(
            mof=df.y10,
            spot=spot,
            fit=fit,
            expected=ex,
            tp=fit - ex,
            fit_error=spot - fit,
            quote_gap=df.y10 - spot,
            avg=avg,
        ),
        index=df.index,
    )
    assert np.allclose(out.expected + out.tp + out.fit_error + out.quote_gap, df.y10)
    info = dict(
        pca_share=(s[:k] ** 2).sum() / (s**2).sum(),
        rho_P=max(abs(np.linalg.eigvals(ph[1:]))),
        rho_Q=max(abs(np.linalg.eigvals((ph - lam)[1:]))),
        rmse_bp=100 * np.sqrt(np.mean((spot - fit) ** 2)),
        convex_bp=100 * (avg - ex).mean(),
    )
    return out, info, pd.DataFrame(expected_curve, index=df.index, columns=LADDER)
