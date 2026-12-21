from __future__ import annotations

"""Switching-cost sensitivity for the wildfire risk-constrained RTS-24 model (V5).

Purpose
-------
Hold the risk requirement fixed and vary only the assumed switching cost. The
10% risk-reduction constraint must still be satisfied at every level.

Why V5 changes the design
-------------------------
In the V4.1 data every sw >= 1000 $/event solution was a STATIC topology
(all 24 hourly topologies identical); the hourly formulation only became
dynamic at sw = 0. The interesting region (where the topology starts to move)
lies between 0 and 1000 $/event, so the grid is refined there, and for every
(metric, day, sw) the same problem is also solved with the topology forced
static (z[l,t] = z[l,1]). The difference

    Dynamic Benefit = static objective - dynamic objective  (>= 0)

is the direct value of hourly flexibility: it tells the reader whether the
24-hour binary formulation buys anything over a 38-binary static model.

Default grid
------------
- Metrics: cum, max, mean
- Representative days: 1..5
- Risk target: 10%, K = 3
- Switching cost ($/event): 0, 25, 50, 100, 250, 500, 1000, 2000, 5000, 10000
  (dynamic and static solve at each point)

Outputs
-------
sensitivity_results_claude/switching_cost_sensitivity/
    all_runs.csv
    weighted_summary.csv
    scenario_plan.csv
    figures/
        switching_cost_vs_objective.png
        switching_cost_vs_selected_lines.png
        switching_cost_vs_production_cost.png
        switching_cost_vs_dynamic_share.png
        switching_cost_vs_dynamic_benefit.png
"""

from pathlib import Path
from typing import Any
import os
import sys

# Stage-2 mode: "python run_switching_cost_sensitivity_claude.py --lex" runs the
# genuine lexicographic Stage 2 (min risk s.t. cost <= J* + 0.01 $). It must be
# set before the experiment module is imported, because that module reads the
# RISK_OTS_STAGE2_MODE environment variable at import time. Without --lex the
# behaviour (epsilon Stage 2, original results folder) is unchanged.
os.environ.setdefault("RISK_OTS_STAGE2_MODE", "lex")  # lex folder: lex by default (--lex optional)
if "--lex" in sys.argv:
    os.environ["RISK_OTS_STAGE2_MODE"] = "lex"

import matplotlib

matplotlib.use("Agg")  # figures are only saved; never needs a display
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import pandas as pd

THIS_DIR = Path(__file__).resolve().parent
# Project root = nearest folder above this file that holds config.py, so the
# script also works from a sub-folder (e.g. spatial_risk_ots/files/).
PROJECT_ROOT = next(
    (p for p in THIS_DIR.parents if (p / "config.py").exists()),
    THIS_DIR.parent,
)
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
        effective_weight,
        failure_columns,
        failure_tag,
        run_model_for_case,
        v5_diagnostic_columns,
    )
except ModuleNotFoundError:
    from src.run_risk_constraint_experiments_claude import (  # type: ignore  # noqa: E402
        build_load_profile,
        effective_weight,
        failure_columns,
        failure_tag,
        run_model_for_case,
        v5_diagnostic_columns,
    )

STAGE2_MODE = os.environ.get("RISK_OTS_STAGE2_MODE", "lex").strip().lower()  # lex folder: default lex
RESULTS_DIR = THIS_DIR / "sensitivity_results_claude" / (
    "switching_cost_sensitivity" + ("_lex" if STAGE2_MODE == "lex" else "")
    + os.environ.get("RISK_OTS_RESULTS_SUFFIX", "").strip()  # optional, e.g. "_d1"
)
FIGURES_DIR = RESULTS_DIR / "figures"

REP_DAYS = [1, 2, 3, 4, 5]
RISK_METRICS = ["cum", "max", "mean"]
RISK_REDUCTION_TARGET = 0.10
K = 3
# Fine grid between 0 and 1000 where the static -> dynamic transition lives.
# (sw = 0 and low-sw dynamic solves are the slowest; drop 25/50 if needed.)
SWITCHING_COST_VALUES = [
    0.0, 25.0, 50.0, 100.0, 250.0, 500.0, 1000.0, 2000.0, 5000.0, 10000.0
]
# Also solve the topology-static variant for every point.
ALSO_SOLVE_STATIC = True

LOAD_STRESS_MULTIPLIER = 1.0


def _weighted_average(group: pd.DataFrame, column: str) -> float:
    valid = group[group[column].notna() & group["Weight"].notna()].copy()
    if valid.empty:
        return float("nan")
    w = valid["Weight"].astype(float)
    x = valid[column].astype(float)
    return float((w * x).sum() / w.sum()) if w.sum() > 0 else float("nan")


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
    switching_cost: float,
    k: int,
    target: float,
    topology_mode: str = "dynamic",
) -> dict[str, Any]:
    profile = build_repday_profile(rep_df=rep_df, rep_day=rep_day)
    load_profile = build_load_profile(profile, LOAD_STRESS_MULTIPLIER)

    scenario_name = (
        f"switch_cost_sensitivity__metric_{metric}__rd_{rep_day}"
        f"__K_{k}__tau_{100*target:g}pct__sw_{switching_cost:g}"
        f"__{topology_mode}"
    )
    result, _, wall_time = run_model_for_case(
        case_data=case_data,
        load_profile=load_profile,
        metric=metric,
        k=k,
        target=target,
        switching_cost=switching_cost,
        scenario_name=scenario_name,
        topology_mode=topology_mode,
        note=f"Switching-cost sensitivity; sw={switching_cost}; K={k}.",
    )
    result["wall_time_s"] = wall_time
    return result


def _make_figures(weighted: pd.DataFrame) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    feasible = weighted[weighted["All Feasible?"] == True].copy()  # noqa: E712
    if feasible.empty:
        return

    def _setup_axis(ax: Any) -> None:
        # sw = 0 must be visible: symlog with a linear region up to 25 $.
        ax.set_xscale("symlog", linthresh=25)
        ax.set_xlabel("Switching cost ($/event, symlog axis)")
        ax.grid(True, alpha=0.25)

    for column, ylabel, title, filename in [
        (
            "Weighted Avg Delta vs All-On $/day",
            "Additional operational cost vs all-on ($/day)",
            "Switching-cost sensitivity at 10% risk target",
            "switching_cost_vs_objective.png",
        ),
        (
            "Weighted Avg Selected Line Count",
            "Weighted average selected-line count",
            "Topology response to switching cost",
            "switching_cost_vs_selected_lines.png",
        ),
        (
            "Weighted Avg Production Cost $/day",
            "Production cost ($/day)",
            "Redispatch response to switching cost",
            "switching_cost_vs_production_cost.png",
        ),
        (
            "Dynamic Weight Fraction",
            "Fraction of year with an hour-varying topology",
            "Where does the topology become dynamic?",
            "switching_cost_vs_dynamic_share.png",
        ),
        (
            "Weighted Avg Dynamic Benefit vs Static (Stage-1) $/day",
            "Static - dynamic Stage-1 optimum ($/day)",
            "Value of hourly switching flexibility",
            "switching_cost_vs_dynamic_benefit.png",
        ),
    ]:
        if column not in feasible.columns or feasible[column].isna().all():
            continue
        fig, ax = plt.subplots(figsize=(8, 5))
        for metric, g in feasible.groupby("Risk Metric"):
            g = g.sort_values("Switching Cost $/event")
            ax.plot(
                g["Switching Cost $/event"], g[column],
                marker="o", label=metric.upper(),
            )
        _setup_axis(ax)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.legend()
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

    plan = pd.DataFrame([
        {
            "Risk Metric": metric,
            "RepDay": rep_day,
            "K": K,
            "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
            "Switching Cost $/event": sw,
        }
        for metric in RISK_METRICS
        for rep_day in REP_DAYS
        for sw in SWITCHING_COST_VALUES
    ])
    plan.to_csv(RESULTS_DIR / "scenario_plan.csv", index=False)

    # Baseline all-on objective: one run per representative day is sufficient.
    baseline_total: dict[int, float] = {}
    baseline_production: dict[int, float] = {}
    for rep_day in REP_DAYS:
        result = _solve(
            case_data=case_data,
            rep_df=rep_df,
            rep_day=rep_day,
            metric="cum",
            switching_cost=0.0,
            k=0,
            target=0.0,
        )
        if not result.get("feasible", False):
            raise RuntimeError(f"All-on baseline infeasible for RepDay {rep_day}")
        baseline_total[rep_day] = float(result["objective_cost"])
        baseline_production[rep_day] = float(result["production_cost"])

    rows: list[dict[str, Any]] = []
    for metric in RISK_METRICS:
        for rep_day in REP_DAYS:
            profile = build_repday_profile(rep_df=rep_df, rep_day=rep_day)
            weight = effective_weight({**profile, "rep_day": rep_day})
            base = baseline_total[rep_day]
            for sw in SWITCHING_COST_VALUES:
                result = _solve(
                    case_data=case_data,
                    rep_df=rep_df,
                    rep_day=rep_day,
                    metric=metric,
                    switching_cost=sw,
                    k=K,
                    target=RISK_REDUCTION_TARGET,
                )
                if not result.get("feasible", False):
                    rows.append({
                        "Risk Metric": metric,
                        "RepDay": rep_day,
                        "Weight": weight,
                        "K": K,
                        "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
                        "Switching Cost $/event": sw,
                        **failure_columns(result),
                        "Wall Time s": result.get("wall_time_s", float("nan")),
                        "All-On Objective $/day": base,
                    })
                    print(f"[{failure_tag(result)}] metric={metric} rd={rep_day} sw={sw:g}")
                    continue

                selected_count, selected_lines = _selected_lines(result)
                validation = result["validation"].iloc[0]
                total_obj = float(result["objective_cost"])
                diagnostics = v5_diagnostic_columns(result)

                row: dict[str, Any] = {
                    "Risk Metric": metric,
                    "RepDay": rep_day,
                    "Representative Date": profile["representative_date"],
                    "Weight": weight,
                    "K": K,
                    "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
                    "Switching Cost $/event": sw,
                    "Feasible?": True,
                    "Proven Infeasible?": False,
                    "Solver Status": str(result.get("status_name", "OPTIMAL")),
                    "Operationally Acceptable?": bool(validation["Operationally Acceptable?"]),
                    "Risk Target Satisfied?": bool(result["risk_target_satisfied"]),
                    "Achieved Risk Reduction %": 100 * float(result["minimum_risk_reduction_fraction"]),
                    "Selected Line Count": selected_count,
                    "Selected Lines": selected_lines,
                    "Is Dynamic?": bool(diagnostics["Distinct Hourly Topologies"] > 1),
                    "Production Cost $/day": float(result["production_cost"]),
                    "Redispatch Cost vs All-On $/day": (
                        float(result["production_cost"])
                        - baseline_production[rep_day]
                    ),
                    "Switching Cost $/day": float(result["switching_cost"]),
                    "Load Shedding MWh/day": float(result["total_load_shedding_mwh"]),
                    "Total Objective $/day": total_obj,
                    "All-On Objective $/day": base,
                    "Delta vs All-On $/day": total_obj - base,
                    "Delta vs All-On %": 100 * (total_obj - base) / base,
                    "Stage-1 Objective $/day": float(result["stage1_primary_optimum"]),
                    "Primary Cost Deviation $": float(result["primary_cost_deviation"]),
                    "Tie-Break Risk Improvement %": float(result["tie_break_risk_improvement_pct"]),
                    **diagnostics,
                    "Wall Time s": float(result["wall_time_s"]),
                }

                if ALSO_SOLVE_STATIC:
                    static_result = _solve(
                        case_data=case_data,
                        rep_df=rep_df,
                        rep_day=rep_day,
                        metric=metric,
                        switching_cost=sw,
                        k=K,
                        target=RISK_REDUCTION_TARGET,
                        topology_mode="static",
                    )
                    if static_result.get("feasible", False):
                        static_count, static_lines = _selected_lines(static_result)
                        static_total = float(static_result["objective_cost"])
                        row.update({
                            "Static Selected Lines": static_lines,
                            "Static Selected Line Count": static_count,
                            "Static Total Objective $/day": static_total,
                            "Dynamic Benefit vs Static $/day": (
                                static_total - total_obj
                            ),
                            # The reported objectives are AFTER the Stage-2
                            # tie-break, which may spend up to the primary
                            # cost tolerance on either solve, so the column
                            # above can be slightly negative. The Stage-1
                            # optima are pure cost minima and nest exactly:
                            # this difference is >= 0 up to the MIP gap.
                            "Static Stage-1 Objective $/day": float(
                                static_result["stage1_primary_optimum"]
                            ),
                            "Dynamic Benefit vs Static (Stage-1) $/day": (
                                float(static_result["stage1_primary_optimum"])
                                - float(result["stage1_primary_optimum"])
                            ),
                            "Static Wall Time s": float(static_result["wall_time_s"]),
                        })
                    else:
                        row.update({
                            "Static Selected Lines": "INFEASIBLE",
                            "Static Total Objective $/day": float("nan"),
                            "Dynamic Benefit vs Static $/day": float("nan"),
                            "Static Stage-1 Objective $/day": float("nan"),
                            "Dynamic Benefit vs Static (Stage-1) $/day": float("nan"),
                        })

                rows.append(row)
                print(
                    f"[DONE] metric={metric} rd={rep_day} sw={sw:g} | "
                    f"dynamic={row['Is Dynamic?']} | "
                    f"lines={selected_lines or 'None'} | obj={total_obj:.2f}"
                    + (
                        f" | dyn_benefit={row.get('Dynamic Benefit vs Static $/day', float('nan')):.2f}"
                        if ALSO_SOLVE_STATIC else ""
                    )
                )

    all_runs = pd.DataFrame(rows)
    all_runs.to_csv(RESULTS_DIR / "all_runs.csv", index=False)

    summary_rows: list[dict[str, Any]] = []
    for (metric, sw), g in all_runs.groupby(["Risk Metric", "Switching Cost $/event"], dropna=False):
        all_feasible = bool(g["Feasible?"].eq(True).all())
        total_weight = float(g["Weight"].sum())
        row = {
            "Risk Metric": metric,
            "Switching Cost $/event": float(sw),
            "K": K,
            "Risk Reduction Target %": 100 * RISK_REDUCTION_TARGET,
            "RepDay Count": int(len(g)),
            "Feasible RepDays": int(g["Feasible?"].eq(True).sum()),
            "All Feasible?": all_feasible,
        }
        if all_feasible:
            dynamic_weight = float(
                g.loc[g["Is Dynamic?"] == True, "Weight"].sum()  # noqa: E712
            )
            row.update({
                "Dynamic Weight Fraction": (
                    dynamic_weight / total_weight if total_weight > 0 else float("nan")
                ),
                "Weighted Avg Achieved Risk Reduction %": _weighted_average(g, "Achieved Risk Reduction %"),
                "Weighted Avg Selected Line Count": _weighted_average(g, "Selected Line Count"),
                "Weighted Avg Distinct Hourly Topologies": _weighted_average(g, "Distinct Hourly Topologies"),
                "Weighted Avg Total Switch Events": _weighted_average(g, "Total Switch Events"),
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
            if "Dynamic Benefit vs Static $/day" in g.columns:
                row["Weighted Avg Dynamic Benefit vs Static $/day"] = _weighted_average(
                    g, "Dynamic Benefit vs Static $/day"
                )
                row["Weighted Avg Dynamic Benefit vs Static (Stage-1) $/day"] = _weighted_average(
                    g, "Dynamic Benefit vs Static (Stage-1) $/day"
                )
                row["Min Dynamic Benefit vs Static (Stage-1) $/day"] = float(
                    g["Dynamic Benefit vs Static (Stage-1) $/day"].min()
                )
        summary_rows.append(row)

    weighted = pd.DataFrame(summary_rows).sort_values(["Risk Metric", "Switching Cost $/event"])
    weighted.to_csv(RESULTS_DIR / "weighted_summary.csv", index=False)
    _make_figures(weighted)

    print(f"\nSwitching-cost sensitivity completed (Stage-2 mode: {STAGE2_MODE}).")
    print(f"Results: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
