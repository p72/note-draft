"""Quoted real yields on Japanese inflation-linked bonds, percent per annum.
Uses the JSDA quote (per 100 inflation-indexed principal), no option adjustment.
"""

from datetime import date

import numpy as np
from scipy.optimize import brentq


def real_ytm(settle, maturity, coupon, clean):
    # Semiannual JGBi coupons. Actual fraction of the coupon interval, no
    # adjustment for holidays. First coupon approximated by a regular coupon.
    dates = [maturity]
    while dates[-1] > settle:
        d = dates[-1]
        assert d.month in (3, 9) and d.day == 10
        dates.append(date(d.year - (d.month == 3), 12 - d.month, d.day))
    last, nxt = dates[-1], dates[-2]
    u = (nxt - settle).days / (nxt - last).days
    cash = np.full(len(dates) - 1, coupon / 2)
    cash[-1] += 100.0
    powers = np.arange(len(cash)) + u
    dirty = clean + (1 - u) * coupon / 2

    def residual(y):
        return np.sum(cash / (1 + y / 200) ** powers) - dirty

    y = brentq(residual, -20, 40)
    assert abs(residual(y)) < 1e-8
    return y
