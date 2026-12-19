"""Independent re-computation of the model results with the real data.

No Gurobi: a plain 24-hour DC-OPF written from scratch in cvxpy (Clarabel),
with the given lines switched off for the whole day.
"""
import itertools
import sys

import cvxpy as cp
import numpy as np
import pandas as pd

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # project root (config.py, src/)
from config import CASE_FILE, REPRESENTATIVE_DAYS_FILE, REPRESENTATIVE_DAYS_SHEET  # noqa: E402
from src.case_loader import load_case24_data  # noqa: E402
from src.profiles import build_repday_profile, load_representative_profiles  # noqa: E402

import contextlib, io  # noqa: E402,E401
with contextlib.redirect_stdout(io.StringIO()):
    C = load_case24_data(CASE_FILE, 60)
    REP = load_representative_profiles(REPRESENTATIVE_DAYS_FILE, REPRESENTATIVE_DAYS_SHEET)

BUSES = C["buses"]
GENS = C["gens"]
LINES = list(C["lines"])
S = C["Sbase"]
bidx = {b: i for i, b in enumerate(BUSES)}


def daily_cost(rep_day: int, out: set[str], tap_legacy: bool = True) -> float:
    lf = build_repday_profile(REP, rep_day)["load_profile"]
    hours = sorted(lf)
    H, nb, ng = len(hours), len(BUSES), len(GENS)
    pg = cp.Variable((H, ng))
    th = cp.Variable((H, nb))
    cons = [th[:, bidx[C["slack_bus"]]] == 0, th >= -np.pi, th <= np.pi]
    gd = C["gen_data"]
    cons += [pg >= np.array([gd[g]["Pmin"] for g in GENS]), pg <= np.array([gd[g]["Pmax"] for g in GENS])]
    for k, g in enumerate(GENS):
        r = gd[g]["ramp_up_mw"]
        if r is not None and H > 1:
            cons += [cp.abs(pg[1:, k] - pg[:-1, k]) <= r]
    # nodal balance: generation - demand = net outflow
    inj = []
    for t, h in enumerate(hours):
        gen_bus = [0] * nb
        for k, g in enumerate(GENS):
            gen_bus[bidx[gd[g]["bus"]]] = gen_bus[bidx[gd[g]["bus"]]] + pg[t, k]
        outflow = [0] * nb
        for l in LINES:
            if l in out:
                continue
            v = C["lines"][l]
            f, to = bidx[v["from"]], bidx[v["to"]]
            if tap_legacy:
                flow = S * (th[t, f] / v["tap"] - th[t, to]) / v["x"]
            else:
                flow = S * (th[t, f] - th[t, to]) / (v["x"] * v["tap"])
            cons += [flow <= v["limit"], flow >= -v["limit"]]
            outflow[f] = outflow[f] + flow
            outflow[to] = outflow[to] - flow
        for b in BUSES:
            i = bidx[b]
            cons += [gen_bus[i] - C["load_mw"][b] * lf[h] == outflow[i]]
    c2 = np.array([gd[g]["c2"] for g in GENS])
    c1 = np.array([gd[g]["c1"] for g in GENS])
    c0 = np.array([gd[g]["c0"] for g in GENS])
    obj = cp.sum(pg ** 2 @ c2) + cp.sum(pg @ c1) + H * c0.sum()
    prob = cp.Problem(cp.Minimize(obj), cons)
    prob.solve(solver=cp.CLARABEL)
    if prob.status not in ("optimal", "optimal_inaccurate"):
        return float("inf")
    return float(prob.value)


def connected(out: set[str]) -> bool:
    adj = {b: [] for b in BUSES}
    for l, v in C["lines"].items():
        if l not in out:
            adj[v["from"]].append(v["to"])
            adj[v["to"]].append(v["from"])
    seen, stack = {BUSES[0]}, [BUSES[0]]
    while stack:
        for n in adj[stack.pop()]:
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return len(seen) == len(BUSES)


if __name__ == "__main__":
    for day in range(1, 6):
        print(f"all lines in service, day {day}: {daily_cost(day, set()):,.3f} $/day")
