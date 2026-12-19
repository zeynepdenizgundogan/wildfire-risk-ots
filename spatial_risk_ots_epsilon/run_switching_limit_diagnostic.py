"""Experiment 3: are the extra switching events at $0 economically necessary?

Setting (same as the Experiment 1 baseline): switching cost $0, Stage 2 OFF,
K = 3, 10 % target, representative days 1-5. The objective is unchanged
(production + load shedding; switching costs 0). The only addition is the
optional diagnostic constraint

    sum_{l,t} switch[l,t] <= N_limit      (max_total_switch_events)

which defaults to None in the production model, so production behaviour is
unchanged.

Limits: CUME 2, 3, 5; MEAN 3, 5; MAX 3, 5.
Unlimited baselines are reused from results_diag_switching/exp1/runs.csv
after checking that their settings match (sw 0, Stage 2 OFF, K, target,
24 hours, eps = 0, OPTIMAL). Set RESOLVE_BASELINE = True to solve them again.

Cost equivalence: a limited run is "cost-equivalent" when
    |C_limited - C_unlimited| <= max(resolution_limited, resolution_unlimited)
where resolution = MIPGap*|obj| + MIPGapAbs (the absolute optimality tolerance
of each solve). A looser practical flag uses R.NESTING_NOISE_DOLLARS (0.05 $).
"Proven" means additionally that the limited run's best bound is within that
tolerance of the unlimited optimum, i.e. the solver certified that no cheaper
solution exists under the limit.

Outputs (results_diag_switching/exp3/):
    runs.csv, hourly_topology.csv, comparison.csv, summary.csv,
    <metric>_comparison.csv, figures/exp3_<metric>.png
Resumable: scenarios already in runs.csv are skipped.

Usage: python run_switching_limit_diagnostic.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))

import run_switching_stage2_diagnostic as D  # noqa: E402

R = D.R

METRICS = ["cum", "mean", "max"]
REP_DAYS = [1, 2, 3, 4, 5]
LIMITS = {"cum": [2, 3, 5], "mean": [3, 5], "max": [3, 5]}
SWITCHING_COST = 0.0
STAGE2 = False
RESOLVE_BASELINE = False

OUT = D.RESULTS_ROOT / "exp3"
# exp1 next to this file; otherwise the parent folder's results_diag_switching/exp1.
EXP1_DIR = next(
    (d for d in (D.RESULTS_ROOT / "exp1",
                 THIS_DIR.parent / "results_diag_switching" / "exp1")
     if (d / "runs.csv").exists()),
    D.RESULTS_ROOT / "exp1",
)
EXP1_RUNS = EXP1_DIR / "runs.csv"
NAME = D.NAME


def _key(metric: str, day: int, n_limit) -> str:
    return f"{metric}|{day}|{SWITCHING_COST:g}|OFF|N{n_limit}"


def _baseline_rows() -> pd.DataFrame:
    """Unlimited runs from exp1, after checking the settings match."""
    ex = pd.read_csv(EXP1_RUNS)
    b = ex[(np.isclose(ex["Switching Cost $/event"], SWITCHING_COST))
           & (ex["Stage 2"] == "OFF")].copy()
    problems = []
    for _, r in b.iterrows():
        checks = {
            "K": int(r["K"]) == D.K,
            "target": np.isclose(r["Risk Reduction Target %"], 100 * D.TARGET),
            "hours": int(r["Hours"]) == 24,
            "eps=0": float(r["Stage-2 eps $/(share-h)"]) == 0.0,
            "optimal": r["Solver Status"] == "OPTIMAL",
        }
        bad = [k for k, ok in checks.items() if not ok]
        if bad:
            problems.append(f"{r['Risk Metric']} day {r['RepDay']}: {bad}")
    if problems:
        raise RuntimeError("Exp1 baseline settings differ: " + "; ".join(problems))
    if len(b) != len(METRICS) * len(REP_DAYS):
        raise RuntimeError(f"Expected 15 baseline rows in exp1, found {len(b)}")
    b["N Limit"] = "none"
    b["Baseline Source"] = "exp1 (settings verified)"
    b["Scenario Key"] = [_key(m, d, "none") for m, d in zip(b["Risk Metric"], b["RepDay"])]
    return b


def _compare(runs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (m, d), g in runs.groupby(["Risk Metric", "RepDay"]):
        base = g[g["N Limit"].astype(str) == "none"]
        if base.empty:
            continue
        b = base.iloc[0]
        for _, r in g.iterrows():
            rec = {
                "Risk Metric": m, "RepDay": d, "Weight": r["Weight"],
                "N Limit": r["N Limit"], "Feasible?": r["Feasible?"],
                "Solver Status": r["Solver Status"],
            }
            if r["Feasible?"] != True:  # noqa: E712
                rows.append(rec)
                continue
            dC = float(r["Total Objective $/day"]) - float(b["Total Objective $/day"])
            tol = max(float(r["Solver Abs Resolution $"]), float(b["Solver Abs Resolution $"]))
            bound_gap = float(b["Total Objective $/day"]) - float(r["Stage-1 Best Bound $"])
            rec.update({
                "Switch Events": int(r["Switch Events Total (from z)"]),
                "Initial Events": int(r["Switch Events Initial (from z)"]),
                "Internal Events": int(r["Switch Events Internal (from z)"]),
                "Unlimited Events": int(b["Switch Events Total (from z)"]),
                "Selected Lines": r["Selected Lines"],
                "Distinct Hourly Topologies": int(r["Distinct Hourly Topologies"]),
                "Production Cost $/day": float(r["Production Cost $/day"]),
                "Load Shedding Cost $/day": float(r["Load Shedding Cost $/day"]),
                "Load Shedding MWh/day": float(r["Load Shedding MWh/day"]),
                "Total Objective $/day": float(r["Total Objective $/day"]),
                "Delta vs Unlimited $": dC,
                "Tolerance $": tol,
                "Cost-Equivalent (solver tol)?": abs(dC) <= tol,
                "Cost-Equivalent (0.05 $)?": abs(dC) <= R.NESTING_NOISE_DOLLARS,
                "Stage-1 Best Bound $": float(r["Stage-1 Best Bound $"]),
                "Stage-1 MIP Gap": float(r["Stage-1 MIP Gap"]),
                "Unlimited Optimum - Limited Bound $": bound_gap,
                "Equivalence Proven by Bound?": abs(dC) <= tol and bound_gap <= tol,
                "Min Hourly Risk Reduction %": float(r["Min Hourly Risk Reduction %"]),
                "Avg Hourly Risk Reduction %": float(r["Avg Hourly Risk Reduction %"]),
                "Stage-1 Runtime s": float(r.get("Stage-1 Runtime s", np.nan)),
            })
            rows.append(rec)
    return pd.DataFrame(rows)


def _order(v) -> float:
    return np.inf if str(v) == "none" else float(v)


def _figures(comp: pd.DataFrame) -> None:
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    for m in METRICS:
        g = comp[(comp["Risk Metric"] == m)].copy()
        if g.empty:
            continue
        levels = sorted(g["N Limit"].astype(str).unique(), key=_order)
        xpos = {lv: i for i, lv in enumerate(levels)}
        labels = ["unlimited" if lv == "none" else f"N ≤ {lv}" for lv in levels]
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
        panels = [
            ("Delta vs Unlimited $", "Total cost minus unlimited ($/day)"),
            ("Switch Events", "Switching events per day"),
            ("Avg Hourly Risk Reduction %", "Average hourly risk reduction (%)"),
        ]
        for ax, (col, ylab) in zip(axes, panels):
            for d, gd in g.groupby("RepDay"):
                gd = gd.sort_values("N Limit", key=lambda s: s.map(_order))
                ok = gd[gd["Feasible?"] == True]  # noqa: E712
                ax.plot([xpos[str(v)] for v in ok["N Limit"]], ok[col],
                        marker="o", label=f"Day {d}")
                bad = gd[gd["Feasible?"] != True]  # noqa: E712
                for v in bad["N Limit"]:
                    ax.plot(xpos[str(v)], 0, marker="x", color="red", ms=9)
            ax.set_xticks(range(len(levels)))
            ax.set_xticklabels(labels)
            ax.set_ylabel(ylab)
            ax.grid(alpha=0.3)
        tol = g["Tolerance $"].max()
        axes[0].axhspan(-tol, tol, color="#cccccc", alpha=0.5, lw=0,
                        label=f"solver tolerance ±{tol:.4f} $")
        axes[0].legend(fontsize=8, frameon=False)
        fig.suptitle(f"{NAME[m]}: cost vs daily switching limit "
                     f"($0 switching, Stage 2 off, K={D.K}, target {D.TARGET:.0%})")
        fig.tight_layout()
        fig.savefig(OUT / "figures" / f"exp3_{m}.png", dpi=200)
        plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    runs_csv, hourly_csv = OUT / "runs.csv", OUT / "hourly_topology.csv"
    runs = pd.read_csv(runs_csv) if runs_csv.exists() else pd.DataFrame()
    hourly = pd.read_csv(hourly_csv) if hourly_csv.exists() else pd.DataFrame()
    done = set(runs["Scenario Key"]) if not runs.empty else set()

    if not RESOLVE_BASELINE and _key("cum", 1, "none") not in done:
        base = _baseline_rows()
        runs = pd.concat([runs, base], ignore_index=True)
        h1 = pd.read_csv(EXP1_DIR / "hourly_topology.csv")
        h1 = h1[(np.isclose(h1["Switching Cost $/event"], SWITCHING_COST)) & (h1["Stage 2"] == "OFF")].copy()
        h1["N Limit"] = "none"
        h1["Scenario Key"] = [_key(m, d, "none") for m, d in zip(h1["Risk Metric"], h1["RepDay"])]
        hourly = pd.concat([hourly, h1], ignore_index=True)
        runs.to_csv(runs_csv, index=False)
        hourly.to_csv(hourly_csv, index=False)
        done = set(runs["Scenario Key"])

    plan = [(m, d, n) for m in METRICS for d in REP_DAYS for n in LIMITS[m]]
    if RESOLVE_BASELINE:
        plan = [(m, d, None) for m in METRICS for d in REP_DAYS] + plan

    case_data = R.load_case24_data(case_file=R.CASE_FILE, time_step_minutes=60)
    rep_df = R.load_representative_profiles(
        file_path=R.REPRESENTATIVE_DAYS_FILE, sheet_name=R.REPRESENTATIVE_DAYS_SHEET)
    scores = {}
    for m in METRICS:
        _, scores[m] = R.load_qgis_risk_scores(
            risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
            consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)

    print(f"config  : {R.PROJECT_ROOT / 'config.py'}")
    print(f"risk csv: {R.RISK_CSV}")
    print(f"exp1    : {EXP1_DIR}")
    print(f"exp3: {len(plan)} solves -> {OUT}")
    for i, (m, d, n) in enumerate(plan, 1):
        key = _key(m, d, "none" if n is None else n)
        if key in done:
            continue
        row, hrs = D._solve_one(case_data, rep_df, scores[m], m, d,
                                SWITCHING_COST, STAGE2, n_limit=n)
        row["Scenario Key"] = key
        for h in hrs:
            h["Scenario Key"] = key
            h["N Limit"] = row["N Limit"]
        runs = pd.concat([runs, pd.DataFrame([row])], ignore_index=True)
        hourly = pd.concat([hourly, pd.DataFrame(hrs)], ignore_index=True)
        runs.to_csv(runs_csv, index=False)
        hourly.to_csv(hourly_csv, index=False)
        print(f"[{i}/{len(plan)}] {key}: {row['Solver Status']} "
              f"events={row.get('Switch Events Total (from z)')} "
              f"cost={row.get('Total Objective $/day', float('nan')):.4f} "
              f"({row['Wall Time s']:.1f}s)")

    comp = _compare(runs)
    comp.to_csv(OUT / "comparison.csv", index=False)
    for m in METRICS:
        comp[comp["Risk Metric"] == m].to_csv(OUT / f"{m}_comparison.csv", index=False)

    lim = comp[comp["N Limit"].astype(str) != "none"]
    summary = []
    for (m, n), g in lim.groupby(["Risk Metric", "N Limit"]):
        ok = g[g["Feasible?"] == True]  # noqa: E712
        w = ok["Weight"].astype(float)
        summary.append({
            "Risk Metric": m, "N Limit": n, "Days": len(g),
            "Feasible Days": len(ok),
            "Cost-Equivalent Days (solver tol)": int(ok["Cost-Equivalent (solver tol)?"].sum()),
            "Equivalence Proven Days": int(ok["Equivalence Proven by Bound?"].sum()),
            "Max |Delta| $": float(ok["Delta vs Unlimited $"].abs().max()) if len(ok) else np.nan,
            "W.Avg Switch Events": float((w * ok["Switch Events"]).sum() / w.sum()) if len(ok) else np.nan,
            "W.Avg Unlimited Events": float((w * ok["Unlimited Events"]).sum() / w.sum()) if len(ok) else np.nan,
            "W.Avg Avg Risk Reduction %": float((w * ok["Avg Hourly Risk Reduction %"]).sum() / w.sum()) if len(ok) else np.nan,
            "W.Avg Min Risk Reduction %": float((w * ok["Min Hourly Risk Reduction %"]).sum() / w.sum()) if len(ok) else np.nan,
        })
    pd.DataFrame(summary).to_csv(OUT / "summary.csv", index=False)
    _figures(comp)
    bad = runs[(runs["Feasible?"] == True) & (runs["Event Count Check OK?"] != True)]  # noqa: E712
    print("Event-count check:", "OK" if bad.empty else f"{len(bad)} MISMATCH")
    print(pd.DataFrame(summary).to_string(index=False))


if __name__ == "__main__":
    main()
