from __future__ import annotations

"""K sensitivity analysis for the wildfire risk-constrained RTS-24 model (V5).

Purpose
-------
Keep the wildfire risk-reduction target fixed at 10% and vary the maximum
number of de-energized lines per hour (K). The test answers:

    How much topology flexibility is required to satisfy the same risk target,
    and where does relaxing K stop changing cost/topology (saturation)?

Changes vs the V4.1 runner
--------------------------
- K grid extended to 1..6 and 8 so the saturation point is visible.
- Infeasible (metric, day, K) points are KEPT in the figures (marked "x")
  instead of being dropped with the whole metric/K group.
- Per-day plots: the weighted average hides that rd2/rd3 cost nothing and rd1
  carries almost all redispatch.
- K-nesting check: the K_b feasible set contains the K_a < K_b set, so
      cost_b + eps*R_b <= cost_a + eps*R_a + noise
  must hold. V4.1 data violated it 4 times (tie-break noise).
- Redispatch (production cost minus all-on production cost) is reported
  separately from switching cost.

Outputs
-------
sensitivity_results_claude/k_sensitivity/
    all_runs.csv
    weighted_summary.csv
    k_nesting_checks.csv
    scenario_plan.csv
    figures/
        k_vs_objective.png            (weighted, feasible groups only)
        k_vs_achieved_risk.png
        k_vs_closed_lines.png
        k_vs_feasible_weight.png      (shows where infeasibility starts)
        k_vs_delta_by_day.png         (per rep. day, x = infeasible)
        k_vs_redispatch_by_day.png
"""

from pathlib import Path
from typing import Any
import os
import sys

import matplotlib

matplotlib.use("Agg")  # figures are only saved; never needs a display
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import pandas as pd


# -----------------------------------------------------------------------------
# Project imports / paths
# -----------------------------------------------------------------------------
THIS_DIR = Path(__file__).resolve().parent
# Project root = nearest folder above this file that holds config.py, so the
# script also works from a sub-folder (e.g. spatial_risk_ots/lex_test/).
PROJECT_ROOT = next(
    (p for p in THIS_DIR.parents if (p / "config.py").exists()),
    THIS_DIR.parent,
)

# "--lex" runs the genuine lexicographic Stage 2. Must be set before the
# experiment module is imported (it reads RISK_OTS_STAGE2_MODE at import).
os.environ.setdefault("RISK_OTS_STAGE2_MODE", "lex")  # lex folder: lex by default (--lex optional)
if "--lex" in sys.argv:
    os.environ["RISK_OTS_STAGE2_MODE"] = "lex"

if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(1, str(PROJECT_ROOT))

from config import (  # noqa: E402
    CASE_FILE,
    REPRESENTATIVE_DAYS_FILE,
    REPRESENTATIVE_DAYS_SHEET,
)
from src.case_loader import load_case24_data  # noqa: E402
from src.profiles import (  # noqa: E402
    build_repday_profile,
    load_representative_profiles,
)

try:
    from run_risk_constraint_experiments_claude import (  # type: ignore  # noqa: E402
        NESTING_NOISE_DOLLARS,
        build_load_profile,
        effective_weight,
        failure_columns,
        failure_tag,
        run_model_for_case,
        v5_diagnostic_columns,
    )
except ModuleNotFoundError:
    from src.run_risk_constraint_experiments_claude import (  # type: ignore  # noqa: E402
        NESTING_NOISE_DOLLARS,
        build_load_profile,
        effective_weight,
        failure_columns,
        failure_tag,
        run_model_for_case,
        v5_diagnostic_columns,
    )


# -----------------------------------------------------------------------------
# Test configuration
# -----------------------------------------------------------------------------
STAGE2_MODE = os.environ.get("RISK_OTS_STAGE2_MODE", "lex").strip().lower()  # lex folder: default lex
RESULTS_DIR = THIS_DIR / "sensitivity_results_claude" / (
    "k_sensitivity" + ("_lex" if STAGE2_MODE == "lex" else "")
    + os.environ.get("RISK_OTS_RESULTS_SUFFIX", "").strip()  # optional, e.g. "_d1"
)
FIGURES_DIR = RESULTS_DIR / "figures"

REP_DAYS = [1, 2, 3, 4, 5]
RISK_METRICS = ["cum", "max", "mean"]
RISK_REDUCTION_TARGET = 0.10
# K=1,2 are expected to be infeasible for some days/metrics at 10 %; K>=5 shows
# saturation. Trim the list if wall time is a concern (mean rd1 is the slowest).
K_VALUES = [1, 2, 3, 4, 5, 6, 8]

SWITCHING_COST = 2000.0
LOAD_STRESS_MULTIPLIER = 1.0


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _weighted_average(group: pd.DataFrame, column: str) -> float:
    valid = group[group[column].notna() & group["Weight"].notna()].copy()
    if valid.empty:
        return float("nan")
    w = valid["Weight"].astype(float)
    x = valid[column].astype(float)
    if w.sum() <= 0:
        return float("nan")
    return float((w * x).sum() / w.sum())


def _selected_lines(result: dict[str, Any]) -> tuple[int, str]:
    line_status = result["line_status_summary"]
    selected = line_status[line_status["Hours Out of Service"] > 0]
    lines = selected["Line"].astype(str).tolist()
    return len(lines), ",".join(lines)


def _solve(
    *,
    case_data: dict[str, Any],
    rep_df: pd.DataFrame,
    rep_day: int,
    metric: str,
    k: int,
    target: float,
    switching_cost: float,
) -> dict[str, Any]:
    profile = build_repday_profile(rep_df=rep_df, rep_day=rep_day)
    load_profile = build_load_profile(profile, LOAD_STRESS_MULTIPLIER)

    scenario_name = (
        f"k_sensitivity__metric_{metric}__rd_{rep_day}"
        f"__K_{k}__tau_{100*target:g}pct__sw_{switching_cost:g}"
    )

    result, _, wall_time = run_model_for_case(
        case_data=case_data,
        load_profile=load_profile,
        metric=metric,
        k=k,
        target=target,
        switching_cost=switching_cost,
        scenario_name=scenario_name,
        note=f"K sensitivity; tau={target}; K={k}.",
    )
    result["wall_time_s"] = wall_time
    result["rep_profile"] = profile
    return result


def _nesting_checks(all_runs: pd.DataFrame) -> pd.DataFrame:
    """K_b > K_a feasible set contains K_a: blended objective cannot rise."""
    feasible = all_runs[all_runs["Feasible?"] == True].copy()  # noqa: E712
    rows: list[dict[str, Any]] = []
    for (metric, rep_day), g in feasible.groupby(["Risk Metric", "RepDay"]):
        records = g.sort_values("K").to_dict("records")
        for i in range(len(records)):
            for j in range(i + 1, len(records)):
                a, b = records[i], records[j]
                blended_excess = float(b["Blended Objective $"]) - float(
                    a["Blended Objective $"]
                )
                rows.append({
                    "Risk Metric": metric,
                    "RepDay": rep_day,
                    "K A": int(a["K"]),
                    "K B": int(b["K"]),
                    "Cost A $/day": float(a["Final Operational Cost Raw $/day"]),
                    "Cost B $/day": float(b["Final Operational Cost Raw $/day"]),
                    "Remaining Risk A": float(a["Final Remaining Risk Score-Hours"]),
                    "Remaining Risk B": float(b["Final Remaining Risk Score-Hours"]),
                    "Blended Excess (B-A) $": blended_excess,
                    "Nesting Passed?": bool(
                        blended_excess <= NESTING_NOISE_DOLLARS
                    ),
                })
    return pd.DataFrame(rows)


def _make_figures(all_runs: pd.DataFrame, weighted: pd.DataFrame) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    metrics = sorted(all_runs["Risk Metric"].unique())

    # --- weighted figures: only metric/K groups where every day is feasible ---
    feasible = weighted[weighted["All Feasible?"] == True].copy()  # noqa: E712
    if not feasible.empty:
        for column, ylabel, title, filename, hline in [
            (
                "Weighted Avg Delta vs All-On $/day",
                "Additional operational cost vs all-on ($/day)",
                "K sensitivity at 10% risk-reduction target",
                "k_vs_objective.png",
                None,
            ),
            (
                "Weighted Avg Achieved Risk Reduction %",
                "Achieved risk reduction (%)",
                "Achieved risk reduction vs K",
                "k_vs_achieved_risk.png",
                100 * RISK_REDUCTION_TARGET,
            ),
            (
                "Weighted Avg Selected Line Count",
                "Weighted average selected-line count",
                "Topology response to K",
                "k_vs_closed_lines.png",
                None,
            ),
        ]:
            fig, ax = plt.subplots(figsize=(8, 5))
            for metric, g in feasible.groupby("Risk Metric"):
                g = g.sort_values("K")
                ax.plot(g["K"], g[column], marker="o", label=metric.upper())
            if hline is not None:
                ax.axhline(hline, linestyle="--", linewidth=1)
            ax.set_xlabel("K (maximum closed lines per hour)")
            ax.set_ylabel(ylabel)
            ax.set_title(title + "\n(only K where all rep. days are feasible)")
            ax.legend()
            ax.grid(True, alpha=0.25)
            fig.tight_layout()
            fig.savefig(FIGURES_DIR / filename, dpi=200)
            plt.close(fig)

    # --- feasible weight fraction: where does infeasibility start? ---
    fig, ax = plt.subplots(figsize=(8, 5))
    for metric, g in weighted.groupby("Risk Metric"):
        g = g.sort_values("K")
        ax.plot(
            g["K"], g["Feasible Weight Fraction"],
            marker="o", label=metric.upper(),
        )
    ax.set_ylim(-0.02, 1.02)
    ax.set_xlabel("K (maximum closed lines per hour)")
    ax.set_ylabel("Fraction of year (rep.-day weight) feasible")
    ax.set_title("Feasibility vs K at 10% risk-reduction target")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "k_vs_feasible_weight.png", dpi=200)
    plt.close(fig)

    # --- per-day figures (infeasible points marked with x on the baseline) ---
    for column, ylabel, filename in [
        ("Delta vs All-On $/day", "Total cost increase vs all-on ($/day)",
         "k_vs_delta_by_day.png"),
        ("Redispatch Cost vs All-On $/day",
         "Redispatch (production) cost increase ($/day)",
         "k_vs_redispatch_by_day.png"),
    ]:
        if column not in all_runs.columns:
            continue  # no feasible run at all
        fig, axes = plt.subplots(
            1, len(metrics), figsize=(5.2 * len(metrics), 4.6),
            sharey=True, squeeze=False,
        )
        for ax, metric in zip(axes[0], metrics):
            sub = all_runs[all_runs["Risk Metric"] == metric]
            for rep_day, g in sub.groupby("RepDay"):
                g = g.sort_values("K")
                line = ax.plot(
                    g["K"], g[column], marker="o", label=f"rd{rep_day}"
                )[0]
                bad = g[g["Feasible?"] != True]  # noqa: E712
                if not bad.empty:
                    ax.scatter(
                        bad["K"], np.zeros(len(bad)), marker="x", s=60,
                        color=line.get_color(), zorder=5,
                    )
            ax.set_title(f"{metric.upper()}  (x = infeasible)")
            ax.set_xlabel("K")
            ax.grid(True, alpha=0.25)
        axes[0][0].set_ylabel(ylabel)
        axes[0][-1].legend(title="Rep. day")
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / filename, dpi=200)
        plt.close(fig)


from solve_cache import cached_solve  # noqa: E402

_solve = cached_solve(_solve, RESULTS_DIR / "_cache")


def main() -> None:
    print(f"Stage-2 mode: {STAGE2_MODE}  ->  results: {RESULTS_DIR}")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    case_data = load_case24_data(case_file=CASE_FILE, time_step_minutes=60)
    rep_df = load_representative_profiles(
        file_path=REPRESENTATIVE_DAYS_FILE,
        sheet_name=REPRESENTATIVE_DAYS_SHEET,
    )

    plan_rows = [
        {
            "Risk Metric": metric,
            "RepDay": rep_day,
            "K": k,
            "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
            "Switching Cost $/event": SWITCHING_COST,
        }
        for metric in RISK_METRICS
        for rep_day in REP_DAYS
        for k in K_VALUES
    ]
    pd.DataFrame(plan_rows).to_csv(RESULTS_DIR / "scenario_plan.csv", index=False)

    # All-on baseline is electrical, so one baseline per representative day is enough.
    baseline_total: dict[int, float] = {}
    baseline_production: dict[int, float] = {}
    for rep_day in REP_DAYS:
        baseline_result = _solve(
            case_data=case_data,
            rep_df=rep_df,
            rep_day=rep_day,
            metric="cum",
            k=0,
            target=0.0,
            switching_cost=SWITCHING_COST,
        )
        if not baseline_result.get("feasible", False):
            raise RuntimeError(f"All-on baseline infeasible for RepDay {rep_day}")
        baseline_total[rep_day] = float(baseline_result["objective_cost"])
        baseline_production[rep_day] = float(baseline_result["production_cost"])

    rows: list[dict[str, Any]] = []

    for metric in RISK_METRICS:
        for rep_day in REP_DAYS:
            profile = build_repday_profile(rep_df=rep_df, rep_day=rep_day)
            weight = effective_weight({**profile, "rep_day": rep_day})
            for k in K_VALUES:
                result = _solve(
                    case_data=case_data,
                    rep_df=rep_df,
                    rep_day=rep_day,
                    metric=metric,
                    k=k,
                    target=RISK_REDUCTION_TARGET,
                    switching_cost=SWITCHING_COST,
                )

                base = baseline_total[rep_day]
                if not result.get("feasible", False):
                    rows.append({
                        "Risk Metric": metric,
                        "RepDay": rep_day,
                        "Weight": weight,
                        "K": k,
                        "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
                        **failure_columns(result),
                        "Wall Time s": result.get("wall_time_s", float("nan")),
                        "All-On Objective $/day": base,
                    })
                    print(f"[{failure_tag(result)}] metric={metric} rd={rep_day} K={k}")
                    continue

                selected_count, selected_lines = _selected_lines(result)
                validation = result["validation"].iloc[0]
                total_obj = float(result["objective_cost"])
                production = float(result["production_cost"])

                rows.append({
                    "Risk Metric": metric,
                    "RepDay": rep_day,
                    "Representative Date": profile["representative_date"],
                    "Weight": weight,
                    "K": k,
                    "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
                    "Switching Cost $/event": SWITCHING_COST,
                    "Feasible?": True,
                    "Proven Infeasible?": False,
                    "Solver Status": str(result.get("status_name", "OPTIMAL")),
                    "Operationally Acceptable?": bool(validation["Operationally Acceptable?"]),
                    "Risk Target Satisfied?": bool(result["risk_target_satisfied"]),
                    "Achieved Risk Reduction %": 100 * float(result["minimum_risk_reduction_fraction"]),
                    "Selected Line Count": selected_count,
                    "Selected Lines": selected_lines,
                    "Production Cost $/day": production,
                    "Switching Cost $/day": float(result["switching_cost"]),
                    "Load Shedding MWh/day": float(result["total_load_shedding_mwh"]),
                    "Total Objective $/day": total_obj,
                    "All-On Objective $/day": base,
                    "Delta vs All-On $/day": total_obj - base,
                    "Delta vs All-On %": 100 * (total_obj - base) / base,
                    "Redispatch Cost vs All-On $/day": (
                        production - baseline_production[rep_day]
                    ),
                    "Stage-1 Objective $/day": float(result["stage1_primary_optimum"]),
                    "Stage-1 Achieved MIP Gap": float(result["stage1_mip_gap"]),
                    "Stage-2 Achieved MIP Gap": float(result["stage2_mip_gap"]),
                    "Primary Cost Deviation $": float(result["primary_cost_deviation"]),
                    "Tie-Break Risk Improvement %": float(result["tie_break_risk_improvement_pct"]),
                    **v5_diagnostic_columns(result),
                    "Wall Time s": float(result["wall_time_s"]),
                })
                print(
                    f"[DONE] metric={metric} rd={rep_day} K={k} | "
                    f"risk={100*float(result['minimum_risk_reduction_fraction']):.3f}% | "
                    f"lines={selected_lines or 'None'} | obj={total_obj:.2f}"
                )

    all_runs = pd.DataFrame(rows)
    all_runs.to_csv(RESULTS_DIR / "all_runs.csv", index=False)

    nesting = _nesting_checks(all_runs)
    nesting.to_csv(RESULTS_DIR / "k_nesting_checks.csv", index=False)

    summary_rows: list[dict[str, Any]] = []
    for (metric, k), g in all_runs.groupby(["Risk Metric", "K"], dropna=False):
        all_feasible = bool(g["Feasible?"].eq(True).all())
        total_weight = float(g["Weight"].sum())
        feasible_weight = float(g.loc[g["Feasible?"] == True, "Weight"].sum())  # noqa: E712
        row = {
            "Risk Metric": metric,
            "K": int(k),
            "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
            "RepDay Count": int(len(g)),
            "Feasible RepDays": int(g["Feasible?"].eq(True).sum()),
            "Feasible Weight Fraction": (
                feasible_weight / total_weight if total_weight > 0 else float("nan")
            ),
            "All Feasible?": all_feasible,
        }
        if all_feasible:
            row.update({
                "Weighted Avg Achieved Risk Reduction %": _weighted_average(g, "Achieved Risk Reduction %"),
                "Weighted Avg Selected Line Count": _weighted_average(g, "Selected Line Count"),
                "Weighted Avg Production Cost $/day": _weighted_average(g, "Production Cost $/day"),
                "Weighted Avg Redispatch Cost vs All-On $/day": _weighted_average(g, "Redispatch Cost vs All-On $/day"),
                "Weighted Avg Switching Cost $/day": _weighted_average(g, "Switching Cost $/day"),
                "Weighted Avg Total Objective $/day": _weighted_average(g, "Total Objective $/day"),
                # Load shedding is priced at the emergency penalty, so any
                # non-zero value dominates the cost columns/figures of this row.
                "Weighted Avg Load Shedding MWh/day": _weighted_average(g, "Load Shedding MWh/day"),
                "Any Load Shedding?": bool((g["Load Shedding MWh/day"].abs() > 1e-6).any()),
                "Weighted Avg Delta vs All-On $/day": _weighted_average(g, "Delta vs All-On $/day"),
                "Weighted Avg Delta vs All-On %": _weighted_average(g, "Delta vs All-On %"),
                "Weighted Avg Wall Time s": _weighted_average(g, "Wall Time s"),
                "All Risk Targets Satisfied?": bool(g["Risk Target Satisfied?"].eq(True).all()),
                "All Operationally Acceptable?": bool(g["Operationally Acceptable?"].eq(True).all()),
            })
        summary_rows.append(row)

    weighted = pd.DataFrame(summary_rows).sort_values(["Risk Metric", "K"])
    weighted.to_csv(RESULTS_DIR / "weighted_summary.csv", index=False)
    _make_figures(all_runs, weighted)

    print(f"\nK sensitivity completed (Stage-2 mode: {STAGE2_MODE}).")
    print(f"Results: {RESULTS_DIR}")
    if not nesting.empty:
        bad = int((~nesting["Nesting Passed?"]).sum())
        print(
            f"K-nesting violations: {bad} / {len(nesting)} pairs "
            "(V4.1 had 4; expected 0 now)"
        )


if __name__ == "__main__":
    main()
