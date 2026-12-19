"""Diagnostic runner: why do switching events collapse between $0 and $25?

Separate from the production runners. It only CALLS the production model
through run_model_for_case (same defaults: K, tau, MIP gap, seed, polish,
symmetry breaking, tap convention). The only things varied are the
switching cost and the Stage-2 tie-break flag. Nothing in the production
results folders is read for writing; outputs go to results_diag_switching/.

Experiments
-----------
EXPERIMENT = "exp1"  Stage-2 ablation
    metrics {cum, mean, max} x days 1-5 x switching cost {0, 25}
    x Stage 2 {OFF, ON}  (60 solves). K = 3, tau = 10 %.
    Stage-2-ON rows are checked against results_switching/all_runs.csv.

EXPERIMENT = "exp2"  Fine switching-cost grid
    EXP2_COSTS x Stage 2 {OFF, ON} on EXP2_DAYS[metric] (choose these after
    exp1; by default the days that switch at $0).

What is recorded for every solve (runs.csv)
    - switching events recomputed from the hourly line statuses z[l,t]
      (initial = hour-1 changes from the initial status, internal = hours
      2..24), and compared with the model's own switch variables
    - production / switching / load-shedding cost, separately
    - minimum and average hourly risk reduction, recomputed from z[l,t]
    - Stage-1 optimum, bound and gap; Stage-2 blended objective, its risk
      term eps*R, bound and gap; eps itself
    - selected lines, Stage-1 selected lines, distinct hourly topologies
    - solver status, the solver's absolute resolution
      (MIPGap*|obj| + MIPGapAbs) and whether the switching cost of one event
      is below it
hourly_topology.csv : out-of-service lines and risk reduction per hour
weighted_summary.csv: year-weighted averages (representative-day weights)
figures/            : one comparison figure per metric

Usage
    python run_switching_stage2_diagnostic.py            # runs EXPERIMENT
    python run_switching_stage2_diagnostic.py exp2       # override
Runs are resumable: a scenario already in runs.csv is skipped.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))
sys.path.insert(0, str(THIS_DIR.parent))

import run_risk_constraint_experiments_claude as R  # noqa: E402

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
EXPERIMENT = "exp1"

METRICS = ["cum", "mean", "max"]
REP_DAYS = [1, 2, 3, 4, 5]
K = 3                      # same as the switching sensitivity study
TARGET = 0.10
STAGE2_OPTIONS = [False, True]

EXP1_COSTS = [0.0, 25.0]

EXP2_COSTS = [0.0, 0.001, 0.01, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 25.0]
# Fill after exp1. Default: the days that showed hourly switching at $0 in
# the saved switching-sensitivity results (days 2-3 added for cum because
# Stage 2 adds a whole-day line there).
# Chosen from exp1 (see results_diag_switching/exp1/FINDINGS.md):
#   cum 1  two-step transition predicted (~0.03 $ and ~0.45 $)
#   cum 2  one whole-day extra line, transition predicted at ~0.54 $
#   mean 1 hour-7 swap that is a solver-resolution artifact
#   max 1  l12/l13 exact tie (equal risk and equal cost every hour)
EXP2_DAYS: dict[str, list[int]] = {
    "cum": [1, 2],
    "mean": [1],
    "max": [1],
}

RESULTS_ROOT = THIS_DIR / "results_diag_switching"
# First existing file is used (repo copy, then the runner's own output dir).
PRODUCTION_SWITCHING_RESULTS = [
    THIS_DIR / "results_switching" / "all_runs.csv",
    THIS_DIR / "sensitivity_results_claude" / "switching_cost_sensitivity" / "all_runs.csv",
]

# Smoke test only (this container's Gurobi licence is size-limited):
# DIAG_SMOKE_HOURS=3 truncates the day to the first N hours and writes to
# results_diag_switching/_smoke_<exp>/. Never use for real results.
SMOKE_HOURS = int(os.environ.get("DIAG_SMOKE_HOURS", "0") or 0)

EVENT_COUNT_TOL = 0     # independent and model event counts must match


# ---------------------------------------------------------------------------
def _scenario_key(metric: str, day: int, sw: float, stage2: bool) -> str:
    return f"{metric}|{day}|{sw:g}|{'ON' if stage2 else 'OFF'}"


def _independent_switching(
    z: dict[tuple[str, int], int], lines: list[str], hours: list[int],
    initial_status: int,
) -> dict[str, Any]:
    initial = sum(1 for l in lines if z[l, hours[0]] != initial_status)
    internal = sum(
        1 for l in lines for a, b in zip(hours[:-1], hours[1:])
        if z[l, a] != z[l, b]
    )
    per_line = {
        l: (int(z[l, hours[0]] != initial_status)
            + sum(int(z[l, a] != z[l, b]) for a, b in zip(hours[:-1], hours[1:])))
        for l in lines
    }
    return {"initial": initial, "internal": internal,
            "total": initial + internal,
            "per_line": {l: n for l, n in per_line.items() if n}}


def _solve_one(case_data, rep_df, scores, metric, day, sw, stage2, n_limit=None,
               primary_cost_tolerance=None):
    profile = R.build_repday_profile(rep_df=rep_df, rep_day=day)
    load_profile = R.build_load_profile(profile, 1.0)
    if SMOKE_HOURS:
        keep = sorted(load_profile)[:SMOKE_HOURS]
        load_profile = {h: load_profile[h] for h in keep}
    name = (f"diag_sw__{metric}__rd{day}__sw{sw:g}__"
            f"stage2_{'on' if stage2 else 'off'}"
            + (f"__nmax{n_limit}" if n_limit is not None else "")
            + (f"__tol{primary_cost_tolerance:g}"
               if primary_cost_tolerance is not None else ""))
    extra = {} if n_limit is None else {"max_total_switch_events": int(n_limit)}
    t0 = time.perf_counter()
    res, _, wall = R.run_model_for_case(**extra,
        case_data=case_data, load_profile=load_profile, metric=metric,
        k=K, target=TARGET, switching_cost=sw, scenario_name=name,
        lexicographic_tie_break=stage2,
        primary_cost_tolerance_dollars=primary_cost_tolerance,
        note=f"Diagnostic: sw={sw}, stage2={stage2}.",
    )
    wall = time.perf_counter() - t0
    row: dict[str, Any] = {
        "Scenario Key": _scenario_key(metric, day, sw, stage2),
        "Risk Metric": metric, "RepDay": day,
        "Weight": R.effective_weight(profile),
        "Switching Cost $/event": sw, "Stage 2": "ON" if stage2 else "OFF",
        "N Limit": "none" if n_limit is None else int(n_limit),
        "K": K, "Risk Reduction Target %": 100 * TARGET,
        "Hours": len(load_profile), "Wall Time s": wall,
        "Feasible?": bool(res.get("feasible", False)),
        "Solver Status": str(res.get("status_name", res.get("status", ""))),
    }
    if not row["Feasible?"]:
        row.update(R.failure_columns(res))
        return row, []

    hours = sorted(load_profile)
    lines = list(case_data["lines"])
    z = res["z_values"]
    ev = _independent_switching(z, lines, hours, R.INITIAL_LINE_STATUS)
    model_events = int(sum(res["switch_values"].values()))

    total_risk = sum(scores.values())
    hourly = []
    for h in hours:
        out = sorted((l for l in lines if z[l, h] == 0),
                     key=lambda s: int(s[1:]) if s[1:].isdigit() else s)
        red = 1.0 - sum(scores[l] * z[l, h] for l in lines) / total_risk
        hourly.append({
            "Scenario Key": row["Scenario Key"], "Risk Metric": metric,
            "RepDay": day, "Switching Cost $/event": sw,
            "Stage 2": row["Stage 2"], "Hour": h,
            "Load Factor": load_profile[h],
            "Out-of-Service Lines": ",".join(out),
            "Risk Reduction %": 100 * red,
        })
    reds = [r["Risk Reduction %"] for r in hourly]
    topologies = {r["Out-of-Service Lines"] for r in hourly}

    eps = float(res.get("stage2_risk_weight_dollars", 0.0))
    r_final = float(res["final_remaining_risk_objective"])
    s1_obj = float(res["stage1_primary_optimum"])
    resolution = R.MIP_GAP * abs(s1_obj) + R.MIP_GAP_ABS
    sel = res["final_selected_lines"]
    row.update({
        "Selected Lines": ",".join(sel),
        "Selected Line Count": len(sel),
        "Selected Line Hours": ";".join(
            f"{l}:{n}" for l, n in res["final_selected_line_hours"].items()),
        "Stage-1 Selected Lines": ",".join(res["stage1_selected_lines"]),
        "Stage-1 Selected Line Hours": ";".join(
            f"{l}:{n}" for l, n in res["stage1_selected_line_hours"].items()),
        "Tie-Break Changed Topology?": bool(res["tie_break_changed_topology"]),
        "Distinct Hourly Topologies": len(topologies),
        "Switch Events Total (from z)": ev["total"],
        "Switch Events Initial (from z)": ev["initial"],
        "Switch Events Internal (from z)": ev["internal"],
        "Switch Events per Line": ";".join(
            f"{l}:{n}" for l, n in ev["per_line"].items()),
        "Switch Events (model variables)": model_events,
        "Event Count Check OK?": abs(model_events - ev["total"]) <= EVENT_COUNT_TOL,
        "Production Cost $/day": float(res["production_cost"]),
        "Switching Cost $/day": float(res["switching_cost"]),
        "Load Shedding Cost $/day": float(res["load_shedding_cost"]),
        "Load Shedding MWh/day": float(res["total_load_shedding_mwh"]),
        "Total Objective $/day": float(res["objective_cost"]),
        "Min Hourly Risk Reduction %": min(reds),
        "Avg Hourly Risk Reduction %": float(np.mean(reds)),
        "Model Min Risk Reduction %": 100 * float(res["minimum_risk_reduction_fraction"]),
        "Stage-1 Objective $": s1_obj,
        "Stage-1 Best Bound $": float(res["stage1_primary_bound"]),
        "Stage-1 MIP Gap": float(res["stage1_mip_gap"]),
        "Stage-1 Remaining Risk (share-h)": float(res["stage1_remaining_risk_objective"]),
        "Stage-1 Runtime s": float(res.get("stage1_runtime_s", float("nan"))),
        "Stage-2 eps $/(share-h)": eps,
        "Final Remaining Risk (share-h)": r_final,
        "Stage-2 Risk Term eps*R $": eps * r_final,
        "Stage-2 Blended Objective $": float(res["final_operational_cost_raw"]) + eps * r_final,
        "Stage-2 Best Bound $": float(res["stage2_blended_bound"]),
        "Stage-2 MIP Gap": float(res["stage2_mip_gap"]),
        "Stage-2 Proven Optimal?": bool(res["stage2_tie_break_optimal"]),
        "Stage-2 Max Possible Reward $": eps * total_risk * len(hours),
        "Final Operational Cost Raw $": float(res["final_operational_cost_raw"]),
        "Primary Cost Deviation $": float(res["primary_cost_deviation"]),
        "Polish Cost Change $": float(res["polish_cost_change"]),
        "Solver Abs Resolution $": resolution,
        "One Event Below Resolution?": (0 < sw < resolution),
    })
    return row, hourly


# ---------------------------------------------------------------------------
def _weighted(runs: pd.DataFrame) -> pd.DataFrame:
    ok = runs[runs["Feasible?"] == True]  # noqa: E712
    cols = [
        "Switch Events Total (from z)", "Switch Events Initial (from z)",
        "Switch Events Internal (from z)", "Distinct Hourly Topologies",
        "Selected Line Count", "Production Cost $/day",
        "Switching Cost $/day", "Load Shedding Cost $/day",
        "Total Objective $/day", "Min Hourly Risk Reduction %",
        "Avg Hourly Risk Reduction %", "Stage-2 Risk Term eps*R $",
    ]
    out = []
    for key, g in ok.groupby(["Risk Metric", "Switching Cost $/event", "Stage 2"]):
        w = g["Weight"].astype(float)
        rec = dict(zip(["Risk Metric", "Switching Cost $/event", "Stage 2"], key))
        rec["Days"] = len(g)
        rec["Days"] = ",".join(str(d) for d in sorted(g["RepDay"]))
        for c in cols:
            rec["W.Avg " + c] = float((w * g[c]).sum() / w.sum())
        out.append(rec)
    return pd.DataFrame(out)


def _reproduction_check(runs: pd.DataFrame) -> pd.DataFrame:
    found = [p for p in PRODUCTION_SWITCHING_RESULTS if p.exists()]
    if not found:
        return pd.DataFrame([{"Note": "production switching results not found in: "
                              + "; ".join(str(p) for p in PRODUCTION_SWITCHING_RESULTS)}])
    ref = pd.read_csv(found[0])
    on = runs[(runs["Stage 2"] == "ON") & (runs["Feasible?"] == True)]  # noqa: E712
    rows = []
    for _, r in on.iterrows():
        m = ref[(ref["Risk Metric"] == r["Risk Metric"])
                & (ref["RepDay"] == r["RepDay"])
                & (np.isclose(ref["Switching Cost $/event"], r["Switching Cost $/event"]))]
        if m.empty:
            continue
        p = m.iloc[0]
        same_lines = set(str(p["Selected Lines"]).split(",")) == set(str(r["Selected Lines"]).split(","))
        rows.append({
            "Risk Metric": r["Risk Metric"], "RepDay": r["RepDay"],
            "Switching Cost $/event": r["Switching Cost $/event"],
            "Lines (prod)": p["Selected Lines"], "Lines (diag)": r["Selected Lines"],
            "Same Lines?": same_lines,
            "Events (prod)": p["Total Switch Events"],
            "Events (diag)": r["Switch Events Total (from z)"],
            "Same Events?": int(p["Total Switch Events"]) == int(r["Switch Events Total (from z)"]),
            "Production Cost Diff $": r["Production Cost $/day"] - p["Production Cost $/day"],
            # production "Achieved Risk Reduction %" is the minimum hourly value
            "Min Risk Reduction Diff pp": r["Min Hourly Risk Reduction %"] - p["Achieved Risk Reduction %"],
            "Reproduced?": same_lines
            and int(p["Total Switch Events"]) == int(r["Switch Events Total (from z)"])
            and abs(r["Production Cost $/day"] - p["Production Cost $/day"]) <= R.NESTING_NOISE_DOLLARS,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
NAME = {"cum": "CUME", "mean": "MEAN", "max": "MAX"}


def _figures_exp1(runs: pd.DataFrame, out: Path) -> None:
    ok = runs[runs["Feasible?"] == True]  # noqa: E712
    configs = [(0.0, "OFF"), (0.0, "ON"), (25.0, "OFF"), (25.0, "ON")]
    labels = ["$0 / S2 off", "$0 / S2 on", "$25 / S2 off", "$25 / S2 on"]
    colors = ["#9db4d6", "#2e5c99", "#f0b98d", "#c0601b"]
    for metric in METRICS:
        g = ok[ok["Risk Metric"] == metric]
        if g.empty:
            continue
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
        panels = [
            ("Switch Events Total (from z)", "Switching events per day"),
            ("Avg Hourly Risk Reduction %", "Average hourly risk reduction (%)"),
            ("Min Hourly Risk Reduction %", "Minimum hourly risk reduction (%)"),
        ]
        x = np.array(REP_DAYS, dtype=float)
        width = 0.2
        for ax, (col, ylabel) in zip(axes, panels):
            for i, ((sw, s2), lab, colr) in enumerate(zip(configs, labels, colors)):
                sub = g[(np.isclose(g["Switching Cost $/event"], sw)) & (g["Stage 2"] == s2)]
                vals = []
                for d in REP_DAYS:
                    v = sub.loc[sub["RepDay"] == d, col]
                    if v.empty:
                        vals.append(np.nan)
                        continue
                    vals.append(float(v.iloc[0]))
                ax.bar(x + (i - 1.5) * width, vals, width, label=lab, color=colr)
            ax.set_xticks(x)
            ax.set_xticklabels([f"Day {d}" for d in REP_DAYS])
            ax.set_ylabel(ylabel)
            ax.grid(axis="y", alpha=0.3)
        axes[0].legend(fontsize=8, frameon=False)
        fig.suptitle(f"{NAME[metric]}: Stage-2 ablation (K={K}, target {TARGET:.0%})")
        fig.tight_layout()
        fig.savefig(out / f"exp1_{metric}.png", dpi=200)
        plt.close(fig)


def _figures_exp2(runs: pd.DataFrame, out: Path) -> None:
    ok = runs[runs["Feasible?"] == True]  # noqa: E712
    for metric in METRICS:
        g = ok[ok["Risk Metric"] == metric]
        if g.empty:
            continue
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
        panels = [
            ("Switch Events Total (from z)", "Switching events per day"),
            ("Avg Hourly Risk Reduction %", "Average hourly risk reduction (%)"),
            ("Stage-2 Risk Term eps*R $", "Stage-2 risk term eps*R ($)"),
        ]
        for ax, (col, ylabel) in zip(axes, panels):
            for (day, s2), sub in g.groupby(["RepDay", "Stage 2"]):
                sub = sub.sort_values("Switching Cost $/event")
                ax.plot(sub["Switching Cost $/event"], sub[col], marker="o",
                        ls="-" if s2 == "ON" else "--",
                        label=f"Day {day}, S2 {s2.lower()}")
            ax.set_xscale("symlog", linthresh=1e-3)
            ax.set_xlabel("Switching cost ($/event, symlog)")
            ax.set_ylabel(ylabel)
            ax.grid(alpha=0.3)
        axes[0].legend(fontsize=8, frameon=False)
        fig.suptitle(f"{NAME[metric]}: fine switching-cost grid")
        fig.tight_layout()
        fig.savefig(out / f"exp2_{metric}.png", dpi=200)
        plt.close(fig)


# ---------------------------------------------------------------------------
def main(experiment: str) -> None:
    experiment = experiment.lower()
    if experiment == "exp1":
        plan = [(m, d, sw, s2) for m in METRICS for d in REP_DAYS
                for sw in EXP1_COSTS for s2 in STAGE2_OPTIONS]
    elif experiment == "exp2":
        plan = [(m, d, sw, s2) for m in METRICS for d in EXP2_DAYS.get(m, [])
                for sw in EXP2_COSTS for s2 in STAGE2_OPTIONS]
    else:
        raise ValueError("experiment must be exp1 or exp2")

    out = RESULTS_ROOT / (f"_smoke_{experiment}" if SMOKE_HOURS else experiment)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    runs_csv, hourly_csv = out / "runs.csv", out / "hourly_topology.csv"
    runs = pd.read_csv(runs_csv) if runs_csv.exists() else pd.DataFrame()
    hourly = pd.read_csv(hourly_csv) if hourly_csv.exists() else pd.DataFrame()
    done = set(runs["Scenario Key"]) if not runs.empty else set()

    case_data = R.load_case24_data(case_file=R.CASE_FILE, time_step_minutes=60)
    rep_df = R.load_representative_profiles(
        file_path=R.REPRESENTATIVE_DAYS_FILE, sheet_name=R.REPRESENTATIVE_DAYS_SHEET)
    scores = {}
    for m in METRICS:
        _, scores[m] = R.load_qgis_risk_scores(
            risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
            consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)

    print(f"{experiment}: {len(plan)} solves, {len(done)} already done -> {out}")
    for i, (m, d, sw, s2) in enumerate(plan, 1):
        key = _scenario_key(m, d, sw, s2)
        if key in done:
            continue
        row, hrs = _solve_one(case_data, rep_df, scores[m], m, d, sw, s2)
        runs = pd.concat([runs, pd.DataFrame([row])], ignore_index=True)
        hourly = pd.concat([hourly, pd.DataFrame(hrs)], ignore_index=True)
        runs.to_csv(runs_csv, index=False)
        hourly.to_csv(hourly_csv, index=False)
        print(f"[{i}/{len(plan)}] {key}: {row['Solver Status']} "
              f"events={row.get('Switch Events Total (from z)')} "
              f"lines={row.get('Selected Lines')} "
              f"avg_red={row.get('Avg Hourly Risk Reduction %', float('nan')):.3f}% "
              f"({row['Wall Time s']:.1f}s)")

    _weighted(runs).to_csv(out / "weighted_summary.csv", index=False)
    if experiment == "exp1" and not SMOKE_HOURS:
        _reproduction_check(runs).to_csv(out / "reproduction_check.csv", index=False)
    bad = runs[(runs["Feasible?"] == True) & (runs["Event Count Check OK?"] != True)]  # noqa: E712
    print("Event-count check:", "OK" if bad.empty else f"{len(bad)} MISMATCH")
    (_figures_exp1 if experiment == "exp1" else _figures_exp2)(runs, out / "figures")
    print("Done.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else EXPERIMENT)
