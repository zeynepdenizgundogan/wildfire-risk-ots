from __future__ import annotations

"""Optimality-gap sensitivity for the wildfire risk-constrained RTS-24 model (V5.1).

Question
--------
How loose can the relative MIP gap be before the Stage-1 (pure cost) solve
returns a different cost / different lines, and how much time does a tight
gap cost?

Changes vs run_optimality_gap_analysis.py
-----------------------------------------
- Uses the V5.1 model through run_model_for_case (the old script imported the
  V4.1 model: no fixed seed, IntFeasTol 1e-5, none of the V5.1 fixes).
- Deviation is also reported relative to the INCREMENTAL cost of the risk
  constraint (cost minus all-on cost). A 1e-2 gap is ~12,000 $ on a 1.2 M$
  objective, i.e. as large as the whole effect being studied (4,000-14,000 $),
  so "% of total objective" hides what matters.
- "Same lines?" alone is misleading: l12/l13 are interchangeable under MAX
  (equal risk, equal cost), so the line list can differ with identical cost
  and risk. "Equivalent To Reference?" compares cost and achieved risk.
- Solver effort = Gurobi Stage-1 runtime and node count (not wall time, which
  also contains model building, polish and report tables).
- Several seeds per gap: MIP runtime varies a lot with the seed, so a single
  run per gap is an anecdote. Medians are reported.

Method notes
------------
- LEXICOGRAPHIC_TIE_BREAK is False: only the Stage-1 MIQP is studied.
  This study therefore CANNOT justify loosening the gap of the production
  pipeline: the Stage-2 tie-break needs gap * objective << epsilon * (risk
  difference), which is why the main runner uses 1e-9.
- MIPGapAbs = 0 so only the relative gap changes.

Outputs
-------
sensitivity_results_claude/optimality_gap_analysis/
    all_runs.csv        one row per (case, gap, seed)
    comparison.csv      one row per (case, gap): medians / worst case
    figures/<case>_gap_vs_deviation.png, <case>_gap_vs_runtime.png
"""

from pathlib import Path
from typing import Any
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(1, str(PROJECT_ROOT))

from config import CASE_FILE, REPRESENTATIVE_DAYS_FILE, REPRESENTATIVE_DAYS_SHEET  # noqa: E402
from src.case_loader import load_case24_data  # noqa: E402
from src.profiles import build_repday_profile, load_representative_profiles  # noqa: E402

try:
    from run_risk_constraint_experiments_claude import (  # type: ignore  # noqa: E402
        build_load_profile,
        failure_columns,
        failure_tag,
        run_model_for_case,
    )
except ModuleNotFoundError:
    from src.run_risk_constraint_experiments_claude import (  # type: ignore  # noqa: E402
        build_load_profile,
        failure_columns,
        failure_tag,
        run_model_for_case,
    )

RESULTS_DIR = THIS_DIR / "sensitivity_results_claude" / "optimality_gap_analysis"
FIGURES_DIR = RESULTS_DIR / "figures"

# (metric, representative day, target). MEAN rd1 is the slowest case of the
# main sweep and has a unique optimum; MAX rd1 has the l12/l13 tie; CUM rd1
# is the easy case.
TEST_CASES = [
    ("max", 1, 0.10),
    ("mean", 1, 0.10),
    ("cum", 1, 0.10),
]

K = 3
SWITCHING_COST = 2000.0
MIP_GAP_VALUES = [1e-2, 1e-3, 1e-4, 1e-6, 1e-9]
REFERENCE_GAP = 1e-9
MIP_GAP_ABS = 0.0            # isolate the relative gap
SEEDS = [0, 1, 2]            # use [0] for a quick first pass
LOAD_STRESS_MULTIPLIER = 1.0
LEXICOGRAPHIC_TIE_BREAK = False

# Two solutions count as equivalent if cost and achieved risk agree this well.
EQUIVALENT_COST_TOLERANCE_DOLLARS = 0.05   # solver noise on the hardest case is ~0.01 $
EQUIVALENT_RISK_TOLERANCE_PCT = 1e-6


def _solve(
    *,
    case_data: dict[str, Any],
    rep_df: pd.DataFrame,
    metric: str,
    rep_day: int,
    target: float,
    k: int,
    mip_gap: float,
    seed: int,
) -> dict[str, Any]:
    profile = build_repday_profile(rep_df=rep_df, rep_day=rep_day)
    result, _, wall_time = run_model_for_case(
        case_data=case_data,
        load_profile=build_load_profile(profile, LOAD_STRESS_MULTIPLIER),
        metric=metric,
        k=k,
        target=target,
        switching_cost=SWITCHING_COST,
        scenario_name=(
            f"gap_sensitivity__metric_{metric}__rd_{rep_day}__K_{k}"
            f"__tau_{100 * target:g}pct__gap_{mip_gap:.0e}__seed_{seed}"
        ),
        mip_gap=mip_gap,
        mip_gap_abs=MIP_GAP_ABS,
        lexicographic_tie_break=LEXICOGRAPHIC_TIE_BREAK,
        random_seed=seed,
        note=f"Optimality-gap sensitivity; MIPGap={mip_gap}; seed={seed}.",
    )
    result["wall_time_s"] = wall_time
    return result


def _make_figures(comparison: pd.DataFrame) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for case_id, g in comparison.groupby("Case ID"):
        g = g.sort_values("MIP Gap", ascending=False)
        labels = [f"{v:.0e}" for v in g["MIP Gap"]]

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(labels, g["Max Objective Deviation $/day"], marker="o",
                label="worst deviation found (over seeds)")
        ax.plot(labels, g["Guaranteed Max Deviation $/day"], marker="s",
                linestyle="--", label="guarantee: gap x objective")
        ax.axhline(float(g["Incremental Cost Of Reference $/day"].iloc[0]),
                   color="grey", linewidth=1, linestyle=":",
                   label="cost of the risk constraint (reference)")
        ax.set_yscale("symlog", linthresh=1.0)
        ax.set_xlabel("Relative MIP gap")
        ax.set_ylabel("Objective deviation vs reference ($/day, symlog)")
        ax.set_title(f"Optimality-gap sensitivity: {case_id}")
        ax.legend()
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / f"{case_id}_gap_vs_deviation.png", dpi=200)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(labels, g["Median Stage-1 Runtime s"], marker="o", label="median")
        ax.fill_between(labels, g["Min Stage-1 Runtime s"], g["Max Stage-1 Runtime s"],
                        alpha=0.2, label="min-max over seeds")
        ax.set_xlabel("Relative MIP gap")
        ax.set_ylabel("Gurobi Stage-1 runtime (s)")
        ax.set_title(f"Runtime vs optimality gap: {case_id}")
        ax.legend()
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / f"{case_id}_gap_vs_runtime.png", dpi=200)
        plt.close(fig)


def _check_model_version() -> None:
    """Fail early (before any solve) if an older model file is imported."""
    func = run_model_for_case.__globals__["run_24h_hourly_all_line_binary_risk_constraint"]
    model_file = Path(sys.modules[func.__module__].__file__).resolve()
    print(f"Model file in use: {model_file}")
    if "stage1_runtime_s" not in model_file.read_text(encoding="utf-8"):
        raise RuntimeError(
            "The model file above is an older version: it does not report "
            "'stage1_runtime_s'. Replace it with the latest "
            "model_24h_spatial_risk_constraint_claude.py (the runner loads the "
            "copy next to run_risk_constraint_experiments_claude.py first, "
            "then src/)."
        )


from solve_cache import cached_solve  # noqa: E402

_solve = cached_solve(_solve, RESULTS_DIR / "_cache")


def main() -> None:
    _check_model_version()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    case_data = load_case24_data(case_file=CASE_FILE, time_step_minutes=60)
    rep_df = load_representative_profiles(
        file_path=REPRESENTATIVE_DAYS_FILE,
        sheet_name=REPRESENTATIVE_DAYS_SHEET,
    )

    # All-on cost per representative day -> incremental cost of the constraint.
    all_on: dict[int, float] = {}
    for rep_day in sorted({c[1] for c in TEST_CASES}):
        base = _solve(case_data=case_data, rep_df=rep_df, metric="cum",
                      rep_day=rep_day, target=0.0, k=0,
                      mip_gap=REFERENCE_GAP, seed=0)
        if not base.get("feasible", False):
            raise RuntimeError(f"All-on baseline failed for RepDay {rep_day}")
        all_on[rep_day] = float(base["stage1_primary_optimum"])

    rows: list[dict[str, Any]] = []
    for metric, rep_day, target in TEST_CASES:
        case_id = f"{metric}_rd{rep_day}_tau{100 * target:g}pct"
        for gap in MIP_GAP_VALUES:
            for seed in SEEDS:
                result = _solve(case_data=case_data, rep_df=rep_df, metric=metric,
                                rep_day=rep_day, target=target, k=K,
                                mip_gap=gap, seed=seed)
                identity = {
                    "Case ID": case_id,
                    "Risk Metric": metric,
                    "RepDay": rep_day,
                    "Risk Reduction Target %": 100 * target,
                    "K": K,
                    "Switching Cost $/event": SWITCHING_COST,
                    "MIP Gap": gap,
                    "MIP Gap Abs": MIP_GAP_ABS,
                    "Seed": seed,
                    "All-On Objective $/day": all_on[rep_day],
                }
                if not result.get("feasible", False):
                    rows.append({**identity, **failure_columns(result),
                                 "Wall Time s": result.get("wall_time_s", float("nan"))})
                    print(f"[{failure_tag(result)}] {case_id} gap={gap:.0e} seed={seed}")
                    continue

                objective = float(result["stage1_primary_optimum"])
                lines = ",".join(result.get("stage1_selected_lines", []))
                rows.append({
                    **identity,
                    "Feasible?": True,
                    "Operationally Acceptable?": bool(
                        result["validation"].iloc[0]["Operationally Acceptable?"]
                    ),
                    "Stage-1 Objective $/day": objective,
                    "Stage-1 Best Bound $": float(result["stage1_primary_bound"]),
                    "Stage-1 Achieved MIP Gap": float(result["stage1_mip_gap"]),
                    "Incremental Cost $/day": objective - all_on[rep_day],
                    "Selected Lines": lines,
                    "Selected Line Count": len(result.get("stage1_selected_lines", [])),
                    "Achieved Risk Reduction %": 100 * float(
                        result["stage1_minimum_risk_reduction_fraction"]
                    ),
                    "Distinct Hourly Topologies": int(
                        result["hourly_topology"]["Closed Lines"].nunique()
                    ),
                    "Load Shedding MWh/day": float(result["total_load_shedding_mwh"]),
                    "Stage-1 Runtime s": float(result["stage1_runtime_s"]),
                    "Stage-1 Node Count": float(result["stage1_node_count"]),
                    "Wall Time s": float(result["wall_time_s"]),
                })
                print(
                    f"[DONE] {case_id} gap={gap:.0e} seed={seed} | obj={objective:.4f} | "
                    f"lines={lines or 'None'} | solver={result['stage1_runtime_s']:.1f}s"
                )

    all_runs = pd.DataFrame(rows)
    feasible = all_runs[all_runs["Feasible?"] == True].copy()  # noqa: E712
    for column in [
        "Reference Objective $/day",
        "Objective Deviation vs Reference $/day",
        "Objective Deviation vs Reference % of Total",
        "Objective Deviation vs Reference % of Incremental Cost",
    ]:
        all_runs[column] = float("nan")
    all_runs["Same Lines As Reference?"] = False
    all_runs["Equivalent To Reference?"] = False

    summary_rows: list[dict[str, Any]] = []
    for case_id, g in feasible.groupby("Case ID"):
        # Reference = best (lowest) objective among the tightest-gap runs.
        tight = g[g["MIP Gap"] == g["MIP Gap"].min()]
        ref = tight.loc[tight["Stage-1 Objective $/day"].idxmin()]
        ref_obj = float(ref["Stage-1 Objective $/day"])
        ref_increment = float(ref["Incremental Cost $/day"])
        idx = g.index
        dev = all_runs.loc[idx, "Stage-1 Objective $/day"] - ref_obj
        all_runs.loc[idx, "Reference Objective $/day"] = ref_obj
        all_runs.loc[idx, "Objective Deviation vs Reference $/day"] = dev
        all_runs.loc[idx, "Objective Deviation vs Reference % of Total"] = 100 * dev / ref_obj
        if abs(ref_increment) > 1e-9:
            all_runs.loc[idx, "Objective Deviation vs Reference % of Incremental Cost"] = (
                100 * dev / ref_increment
            )
        all_runs.loc[idx, "Same Lines As Reference?"] = (
            all_runs.loc[idx, "Selected Lines"].astype(str) == str(ref["Selected Lines"])
        )
        all_runs.loc[idx, "Equivalent To Reference?"] = (
            (dev.abs() <= EQUIVALENT_COST_TOLERANCE_DOLLARS)
            & (
                (all_runs.loc[idx, "Achieved Risk Reduction %"]
                 - float(ref["Achieved Risk Reduction %"])).abs()
                <= EQUIVALENT_RISK_TOLERANCE_PCT
            )
        )

        for gap, t in all_runs.loc[idx].groupby("MIP Gap"):
            summary_rows.append({
                "Case ID": case_id,
                "MIP Gap": gap,
                "Runs": int(len(t)),
                "Reference Objective $/day": ref_obj,
                "Incremental Cost Of Reference $/day": ref_increment,
                "Guaranteed Max Deviation $/day": gap * ref_obj,
                "Max Objective Deviation $/day": float(
                    t["Objective Deviation vs Reference $/day"].max()
                ),
                "Max Deviation % of Incremental Cost": float(
                    t["Objective Deviation vs Reference % of Incremental Cost"].max()
                ),
                "Runs Equivalent To Reference": int(t["Equivalent To Reference?"].sum()),
                "Runs With Same Lines": int(t["Same Lines As Reference?"].sum()),
                "Distinct Line Sets": int(t["Selected Lines"].nunique()),
                "Line Sets": " | ".join(sorted(t["Selected Lines"].astype(str).unique())),
                "Median Stage-1 Runtime s": float(t["Stage-1 Runtime s"].median()),
                "Min Stage-1 Runtime s": float(t["Stage-1 Runtime s"].min()),
                "Max Stage-1 Runtime s": float(t["Stage-1 Runtime s"].max()),
                "Median Stage-1 Node Count": float(t["Stage-1 Node Count"].median()),
            })

    all_runs.to_csv(RESULTS_DIR / "all_runs.csv", index=False)
    comparison = pd.DataFrame(summary_rows)
    if not comparison.empty:
        comparison = comparison.sort_values(["Case ID", "MIP Gap"], ascending=[True, False])
        _make_figures(comparison)
    comparison.to_csv(RESULTS_DIR / "comparison.csv", index=False)

    print("\nOptimality-gap sensitivity completed.")
    print(f"Results: {RESULTS_DIR}")
    if not comparison.empty:
        print(comparison[[
            "Case ID", "MIP Gap", "Max Objective Deviation $/day",
            "Max Deviation % of Incremental Cost", "Runs Equivalent To Reference",
            "Runs", "Median Stage-1 Runtime s",
        ]].to_string(index=False))


if __name__ == "__main__":
    main()
