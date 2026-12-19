"""Independent per-hour DC-OPF cost of topology B minus topology A (cvxpy/Clarabel).

Usage: python diag_hourly_swap_cost.py DAY A_LINES B_LINES
  e.g. python diag_hourly_swap_cost.py 1 l2,l21,l31 l12,l21,l31
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, cvxpy as cp
import verify_independent_dcopf as V
from src.profiles import build_repday_profile
C, REP, BUSES, GENS, S, bidx = V.C, V.REP, V.BUSES, V.GENS, V.S, V.bidx
gd = C["gen_data"]

def hour_cost(lf, out):
    nb, ng = len(BUSES), len(GENS)
    pg = cp.Variable(ng); th = cp.Variable(nb)
    cons = [th[bidx[C["slack_bus"]]] == 0, th >= -np.pi, th <= np.pi,
            pg >= np.array([gd[g]["Pmin"] for g in GENS]), pg <= np.array([gd[g]["Pmax"] for g in GENS])]
    gen_bus = [0]*nb; outflow = [0]*nb
    for k, g in enumerate(GENS):
        gen_bus[bidx[gd[g]["bus"]]] = gen_bus[bidx[gd[g]["bus"]]] + pg[k]
    for l, v in C["lines"].items():
        if l in out: continue
        f, t = bidx[v["from"]], bidx[v["to"]]
        fl = S*(th[f]/v["tap"] - th[t])/v["x"]
        cons += [fl <= v["limit"], fl >= -v["limit"]]
        outflow[f] = outflow[f] + fl; outflow[t] = outflow[t] - fl
    for b in BUSES:
        i = bidx[b]; cons += [gen_bus[i] - C["load_mw"][b]*lf == outflow[i]]
    c2 = np.array([gd[g]["c2"] for g in GENS]); c1 = np.array([gd[g]["c1"] for g in GENS]); c0 = np.array([gd[g]["c0"] for g in GENS])
    p = cp.Problem(cp.Minimize(cp.sum(cp.multiply(c2, cp.square(pg))) + c1@pg + c0.sum()), cons)
    p.solve(solver=cp.CLARABEL, tol_gap_abs=1e-10, tol_gap_rel=1e-12, tol_feas=1e-12)
    return p.value if p.status == "optimal" else float("inf")

day = int(sys.argv[1]); A = set(sys.argv[2].split(",")); B = set(sys.argv[3].split(","))
lf = build_repday_profile(REP, day)["load_profile"]
tot = 0
for h in sorted(lf):
    a, b = hour_cost(lf[h], A), hour_cost(lf[h], B); tot += b - a
    print(f"h{h:2d} LF {lf[h]:.3f}  cost({sys.argv[3]}) - cost({sys.argv[2]}) = {b-a:+.6f} $")
print("day total", round(tot, 6))
