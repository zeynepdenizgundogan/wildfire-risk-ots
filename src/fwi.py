"""Kanada FWI sistemi (Van Wagner & Pickett 1985) - gunluk hesap.

Girdi: yerel ogle sicakligi (C), bagil nem (%), 10 m ruzgar (km/h),
son 24 saatin yagisi (mm) ve ay. Gun uzunlugu katsayilari 30N uzeri icindir.
"""
from math import exp, log, sqrt

DMC_DAY_LENGTH = [6.5, 7.5, 9.0, 12.8, 13.9, 13.9, 12.4, 10.9, 9.4, 8.0, 7.0, 6.0]
DC_DAY_FACTOR = [-1.6, -1.6, -1.6, 0.9, 3.8, 5.8, 6.4, 5.0, 2.4, 0.4, -1.6, -1.6]


def ffmc(t, h, w, r, prev):
    m = 147.2 * (101.0 - prev) / (59.5 + prev)
    if r > 0.5:
        rf = r - 0.5
        add = 42.5 * rf * exp(-100.0 / (251.0 - m)) * (1.0 - exp(-6.93 / rf))
        if m > 150.0:
            add += 0.0015 * (m - 150.0) ** 2 * sqrt(rf)
        m = min(m + add, 250.0)
    ed = 0.942 * h**0.679 + 11.0 * exp((h - 100.0) / 10.0) + 0.18 * (21.1 - t) * (1.0 - exp(-0.115 * h))
    if m > ed:
        k = 0.424 * (1.0 - (h / 100.0) ** 1.7) + 0.0694 * sqrt(w) * (1.0 - (h / 100.0) ** 8)
        m = ed + (m - ed) * 10.0 ** (-k * 0.581 * exp(0.0365 * t))
    else:
        ew = 0.618 * h**0.753 + 10.0 * exp((h - 100.0) / 10.0) + 0.18 * (21.1 - t) * (1.0 - exp(-0.115 * h))
        if m < ew:
            q = (100.0 - h) / 100.0
            k = 0.424 * (1.0 - q**1.7) + 0.0694 * sqrt(w) * (1.0 - q**8)
            m = ew - (ew - m) * 10.0 ** (-k * 0.581 * exp(0.0365 * t))
    return min(max(59.5 * (250.0 - m) / (147.2 + m), 0.0), 101.0)


def dmc(t, h, r, prev, month):
    p = prev
    if r > 1.5:
        re = 0.92 * r - 1.27
        mo = 20.0 + exp(5.6348 - p / 43.43)
        if p <= 33.0:
            b = 100.0 / (0.5 + 0.3 * p)
        elif p <= 65.0:
            b = 14.0 - 1.3 * log(p)
        else:
            b = 6.2 * log(p) - 17.2
        mr = mo + 1000.0 * re / (48.77 + b * re)
        p = max(244.72 - 43.43 * log(mr - 20.0), 0.0)
    k = 1.894 * (max(t, -1.1) + 1.1) * (100.0 - h) * DMC_DAY_LENGTH[month - 1] * 1e-4
    return p + k


def dc(t, r, prev, month):
    d = prev
    if r > 2.8:
        rd = 0.83 * r - 1.27
        q = 800.0 * exp(-d / 400.0) + 3.937 * rd
        d = max(400.0 * log(800.0 / q), 0.0)
    v = 0.36 * (max(t, -2.8) + 2.8) + DC_DAY_FACTOR[month - 1]
    return d + 0.5 * max(v, 0.0)


def isi(w, f):
    m = 147.2 * (101.0 - f) / (59.5 + f)
    return 0.208 * exp(0.05039 * w) * 91.9 * exp(-0.1386 * m) * (1.0 + m**5.31 / 4.93e7)


def bui(p, d):
    if p <= 0.0:
        return 0.0
    if p <= 0.4 * d:
        u = 0.8 * p * d / (p + 0.4 * d)
    else:
        u = p - (1.0 - 0.8 * d / (p + 0.4 * d)) * (0.92 + (0.0114 * p) ** 1.7)
    return max(u, 0.0)


def fwi(i, u):
    fd = 0.626 * u**0.809 + 2.0 if u <= 80.0 else 1000.0 / (25.0 + 108.64 * exp(-0.023 * u))
    b = 0.1 * i * fd
    return exp(2.72 * (0.434 * log(b)) ** 0.647) if b > 1.0 else b


def run(rows, f0=85.0, p0=6.0, d0=15.0):
    """rows: (ay, T, RH, ruzgar km/h, yagis mm) dizisi."""
    out = []
    for month, t, h, w, r in rows:
        h = min(max(h, 0.0), 100.0)
        f0, p0, d0 = ffmc(t, h, w, r, f0), dmc(t, h, r, p0, month), dc(t, r, d0, month)
        i, u = isi(w, f0), bui(p0, d0)
        out.append((f0, p0, d0, i, u, fwi(i, u)))
    return out


if __name__ == "__main__":
    for row in run([(4, 17, 42, 25, 0), (4, 20, 21, 25, 2.4), (4, 8.5, 40, 17, 0)]):
        print([round(x, 1) for x in row])
