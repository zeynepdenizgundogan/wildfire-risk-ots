from __future__ import annotations

RUNNER_VERSION = "RISK_CONSTRAINT_V5_1_CLAUDE_2026-11-13"

from pathlib import Path
from typing import Any
import os
import sys
import time

import numpy as np
import pandas as pd


# ============================================================
# PATHS / IMPORTS
# ============================================================

THIS_DIR = Path(__file__).resolve().parent
# Project root = nearest folder above this file that holds config.py, so the
# runners also work from a sub-folder (e.g. spatial_risk_ots/files/).
PROJECT_ROOT = next(
    (p for p in THIS_DIR.parents if (p / "config.py").exists()),
    THIS_DIR.parent,
)

# Same project layout as the existing spatial-risk runners.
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

# Prefer the model file beside this runner so replacing these files is
# sufficient and a stale copy under src/ cannot silently take precedence.
try:
    from model_24h_spatial_risk_constraint_claude import (  # type: ignore  # noqa: E402
        run_24h_hourly_all_line_binary_risk_constraint,
    )
except ModuleNotFoundError:
    from src.model_24h_spatial_risk_constraint_claude import (  # type: ignore  # noqa: E402
        run_24h_hourly_all_line_binary_risk_constraint,
    )


# ============================================================
# EXPERIMENT CONFIGURATION
# ============================================================

# inputs/ next to this file; otherwise the nearest parent folder's inputs/.
RISK_CSV = next(
    (
        p / "inputs" / "region1_branches_risk_finall.csv"
        for p in (THIS_DIR, *THIS_DIR.parents)
        if (p / "inputs" / "region1_branches_risk_finall.csv").exists()
    ),
    THIS_DIR / "inputs" / "region1_branches_risk_finall.csv",
)
# NOTE: RESULTS_ROOT / MASTER_DIR / TARGET_DIR / ALL_ON_DIR are defined right
# after RUN_MODE below, so every mode writes to its OWN folder.

BASE_K = 3
BASE_SWITCHING_COST = 2000.0
LOAD_SHEDDING_PENALTY = 100000.0
TIME_STEP_HOURS = 1.0
INITIAL_LINE_STATUS = 1
LINE_LIMIT_OVERRIDES: dict[str, float] = {}

# Base load multiplier. The "stress" mode overrides it per scenario.
LOAD_STRESS_MULTIPLIER = 1.0

_ALL_DAYS = [1, 2, 3, 4, 5]
_ALL_METRICS = ["mean", "max", "cum"]

# RUN_MODE selects one of the grids below. Every grid is a dict with:
#   rep_days, metrics, targets, k_values, sw_values, stress_values,
#   topology_modes ("dynamic" / "static"), robust_flags (False / True).
#
#   sanity          quick regression (cum, rd1, tau 0/5/10 %)
#   full            V4.1 grid: 3 metrics x 5 days x tau {0..10 %}
#   frontier        tau up to 20 % and K in {3, 6}: maps the feasibility /
#                   achievable-reduction ceiling (infeasible runs are data)
#   static_compare  tau=10 %: dynamic vs static (fixed-all-day) topology
#   stress          tau=10 %: load multiplier 1.00 ... 1.20 (congestion onset)
#   robust          primary=cum alone vs cum+mean+max satisfied simultaneously
#   metric_variants tau=10 %: data-treatment variants of the risk metric
#                   (cap, nodata, p90) - tests conclusions' sensitivity to GIS
RUN_MODE = os.environ.get("RISK_OTS_RUN_MODE", "sanity")

# OPTIONAL (Exp4 follow-up): Stage-2 mode. Default "epsilon" = production
# behaviour. "lex" = budget-constrained risk minimisation
# (lexicographic_stage2.py): min R s.t. J1 <= J_ref + LEX_TOLERANCE_DOLLARS.
# Set via the environment, e.g. RISK_OTS_STAGE2_MODE=lex; results then go to
# a separate "<mode>_lex" folder so epsilon results are never overwritten.
STAGE2_MODE = os.environ.get("RISK_OTS_STAGE2_MODE", "lex").strip().lower()  # lex folder: default lex
LEX_FORMULATION = os.environ.get("RISK_OTS_LEX_FORMULATION", "oa")
LEX_TOLERANCE_DOLLARS = float(os.environ.get("RISK_OTS_LEX_TOLERANCE", "0.01"))
LEX_TIME_LIMIT = float(os.environ.get("RISK_OTS_LEX_TIME_LIMIT", "3600"))

# One results folder PER MODE (risk_constraint_results_v5_claude_full,
# ..._stress, ...): running a second mode never overwrites the first, and the
# V4.1 folders are never touched. RESUME / re-running the SAME mode does
# overwrite that mode's own folder.
# Optional folder suffix (e.g. "_d1" for a delta = 1 $ rerun): keeps a rerun with other
# settings from resuming into / overwriting the default folder. Empty = default folder.
RESULTS_SUFFIX = os.environ.get("RISK_OTS_RESULTS_SUFFIX", "").strip()
RESULTS_ROOT = (
    THIS_DIR / (
        f"risk_constraint_results_v5_claude_{RUN_MODE.strip().lower()}"
        + ("_lex" if STAGE2_MODE == "lex" else "")
        + RESULTS_SUFFIX
    )
)
MASTER_DIR = RESULTS_ROOT / "00_master"
TARGET_DIR = RESULTS_ROOT / "01_risk_target_sweep"
ALL_ON_DIR = RESULTS_ROOT / "02_all_on_baseline"

MODE_CONFIGS: dict[str, dict[str, list[Any]]] = {
    "sanity": {
        "rep_days": [1],
        "metrics": ["cum"],
        "targets": [0.00, 0.05, 0.10],
        "k_values": [BASE_K],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.0],
        "topology_modes": ["dynamic"],
        "robust_flags": [False],
    },
    "full": {
        "rep_days": _ALL_DAYS,
        "metrics": _ALL_METRICS,
        "targets": [0.00, 0.025, 0.05, 0.075, 0.10],
        "k_values": [BASE_K],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.0],
        "topology_modes": ["dynamic"],
        "robust_flags": [False],
    },
    "frontier": {
        "rep_days": _ALL_DAYS,
        "metrics": _ALL_METRICS,
        "targets": [
            0.00, 0.025, 0.05, 0.075, 0.10, 0.125, 0.15, 0.175, 0.20
        ],
        "k_values": [BASE_K, 6],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.0],
        "topology_modes": ["dynamic"],
        "robust_flags": [False],
    },
    "static_compare": {
        "rep_days": _ALL_DAYS,
        "metrics": _ALL_METRICS,
        "targets": [0.10],
        "k_values": [BASE_K],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.0],
        "topology_modes": ["dynamic", "static"],
        "robust_flags": [False],
    },
    "stress": {
        "rep_days": _ALL_DAYS,
        "metrics": _ALL_METRICS,
        "targets": [0.00, 0.10],
        "k_values": [BASE_K],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.00, 1.05, 1.10, 1.15, 1.20],
        "topology_modes": ["dynamic"],
        "robust_flags": [False],
    },
    "robust": {
        "rep_days": _ALL_DAYS,
        "metrics": ["cum"],
        "targets": [0.00, 0.05, 0.10],
        "k_values": [BASE_K],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.0],
        "topology_modes": ["dynamic"],
        "robust_flags": [False, True],
    },
    "metric_variants": {
        "rep_days": _ALL_DAYS,
        "metrics": [
            "cum", "cum_filled", "mean", "mean0", "max", "max_raw", "p90"
        ],
        "targets": [0.10],
        "k_values": [BASE_K],
        "sw_values": [BASE_SWITCHING_COST],
        "stress_values": [1.0],
        "topology_modes": ["dynamic"],
        "robust_flags": [False],
    },
}

# Metrics that must hold simultaneously in robust scenarios (the scenario's
# own primary metric is dropped from this list automatically).
ROBUST_METRICS = ["cum", "mean", "max"]

# Optional: multiplier m_h on tau per hour (e.g. from a fire-weather index
# normalised to mean 1), tau_h = min(1, tau * m_h). None = constant tau.
# Keys must cover every hour of the load profile (1..24 in the project).
HOURLY_TARGET_MULTIPLIER: dict[int, float] | None = None

# Optional: re-weight representative days (e.g. fire-season-only weights).
# {rep_day: days}. None = weights from the representative-days workbook.
WEIGHT_OVERRIDE: dict[int, float] | None = None

# Optional: end-of-day restoration. None = the day ends with whatever the
# topology is (V4.1 behaviour). 1 = every line must be re-energised, and the
# restoration is charged as extra switching events.
TERMINAL_LINE_STATUS: int | None = None

# Optional future extension (line-specific consequence modifier column).
CONSEQUENCE_MODIFIER_COLUMN: str | None = None

# Solver settings.
MIP_GAP = 1e-9
MIP_GAP_ABS = 1e-6
OUTPUT_FLAG = 0
RANDOM_SEED = 0
THREADS: int | None = None          # None = Gurobi default; set e.g. 8 to freeze
POLISH_FIXED_TOPOLOGY = True
BREAK_PARALLEL_SYMMETRY = True

# Transformer tap handling in the DC flow equation.
#   "legacy"   Pij = (delta_from / tap - delta_to) / x   (V4.1/V5 behaviour)
#   "matpower" Pij = (delta_from - delta_to) / (x * tap) (standard DC model)
# They only differ on the 5 transformer branches (tap != 1) and only when the
# network is congested. Keep "legacy" to stay comparable with earlier results.
DC_TAP_CONVENTION = "legacy"

# Two-stage practical lexicographic solve:
#   Stage 1 -> minimize actual operating cost
#   Stage 2 -> minimize operating cost + eps * remaining risk where
#              eps = PRIMARY_COST_TOLERANCE / (total risk * hours).
# V4.1 used 0.01 $, which put the tie-break signal (~1e-4 $) BELOW the MIP
# resolution (~1e-3 $): the tie-break was effectively random. 10 $ is
# ~1e-5 of the 1.1e6 $ daily cost and gives a signal of 0.05-0.4 $.
LEXICOGRAPHIC_TIE_BREAK = True
PRIMARY_COST_TOLERANCE_DOLLARS = 10.0

# Post-check thresholds.
TIE_BREAK_RESOLUTION_MAX = 0.05     # risk-score-hours
NESTING_NOISE_DOLLARS = 0.05
LOW_COVERAGE_THRESHOLD = 0.95

RESUME = os.environ.get("RISK_OTS_RESUME", "0") == "1"  # pipeline sets 1 so an interrupted run continues
SAVE_DETAIL_EXCEL = True


# ============================================================
# HELPERS
# ============================================================

def _format_tag(value: float | int) -> str:
    x = float(value)
    if x.is_integer():
        return str(int(x))
    return str(x).replace(".", "p")


def _safe_first(
    table: pd.DataFrame | None,
    column: str,
    default: Any = None,
) -> Any:
    if table is None or table.empty or column not in table.columns:
        return default
    return table.iloc[0][column]


def _mode_config() -> dict[str, list[Any]]:
    mode = RUN_MODE.strip().lower()
    if mode not in MODE_CONFIGS:
        raise ValueError(
            "RUN_MODE şunlardan biri olmalı: "
            + ", ".join(sorted(MODE_CONFIGS))
        )
    return MODE_CONFIGS[mode]


# Risk metric catalogue. "column" is read from the QGIS CSV; "divide_by"
# optionally divides it by another column.
#
# Data notes (from the supplied region1_branches_risk_finall.csv):
#   * bres_max is capped at 1.0 (l12 and l13 tie); risk_max keeps 1.08/1.04.
#   * risk_cum_km ~= bres_mean * length * bres_vfrac / 1000, i.e. it
#     only integrates the VALID part of a line. Lines with nodata cells
#     (l22 vfrac 0.73, l29 0.67, ...) are therefore under-counted by "cum",
#     while "mean"/"max" ignore nodata cells. "cum_filled" extrapolates
#     the cumulative metric over the full length; "mean0" treats nodata as 0.
METRIC_SPECS: dict[str, dict[str, str | None]] = {
    "mean": {"column": "bres_mean", "divide_by": None},
    "max": {"column": "bres_max", "divide_by": None},
    "cum": {"column": "risk_cum_km", "divide_by": None},
    "mean0": {"column": "bres_mean0", "divide_by": None},
    "max_raw": {"column": "risk_max", "divide_by": None},
    "p90": {"column": "risk_p90", "divide_by": None},
    "cum_filled": {"column": "risk_cum_km", "divide_by": "bres_vfrac"},
}


def load_qgis_risk_scores(
    *,
    risk_csv: Path,
    case_lines: dict[str, dict[str, Any]],
    metric: str,
    consequence_modifier_column: str | None = None,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Map QGIS line risk to MATPOWER and build system-normalized risk shares.

    Standard metrics (unchanged from V4.1):
        mean -> bres_mean,  max -> bres_max,  cum -> risk_cum_km
    V5 data-treatment variants (see METRIC_SPECS comments):
        mean0, max_raw, p90, cum_filled

    Current main formulation:
        M_l = 1
        Q_l = R_l
    Optional future consequence extension:
        Q_l = R_l * M_l

    Cross-metric normalization:
        q_l = Q_l / sum_j Q_j

    Therefore q_l >= 0 and sum_l q_l = 1. These are NOT dollars and are NOT
    ignition probabilities. They are relative shares of the selected modeled
    network risk metric.
    """
    metric = metric.strip().lower()
    if metric not in METRIC_SPECS:
        raise ValueError(
            f"Unknown risk metric: {metric}. "
            f"Available: {', '.join(sorted(METRIC_SPECS))}"
        )

    risk_csv = Path(risk_csv)
    if not risk_csv.exists():
        raise FileNotFoundError(f"QGIS risk CSV not found: {risk_csv}")

    spec = METRIC_SPECS[metric]
    risk_column = str(spec["column"])
    divide_by = spec["divide_by"]
    df = pd.read_csv(risk_csv).copy()

    required = {"UID", "From_Bus", "To_Bus", risk_column}
    if divide_by is not None:
        required.add(str(divide_by))
    if consequence_modifier_column is not None:
        required.add(consequence_modifier_column)

    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            "Missing QGIS columns: " + ", ".join(sorted(missing))
        )

    if len(df) != len(case_lines):
        raise ValueError(
            f"Branch count mismatch: QGIS={len(df)}, MATPOWER={len(case_lines)}"
        )

    df[risk_column] = pd.to_numeric(df[risk_column], errors="raise")
    if df[risk_column].isna().any():
        raise ValueError(f"{risk_column} contains NaN.")
    if (df[risk_column] < 0).any():
        raise ValueError(f"{risk_column} contains negative values.")

    if divide_by is not None:
        denominator = pd.to_numeric(df[str(divide_by)], errors="raise")
        if denominator.isna().any() or (
            (denominator <= 0) & (df[risk_column] > 0)
        ).any():
            raise ValueError(
                f"{divide_by} must be positive wherever {risk_column} > 0."
            )
        df["_metric_value"] = np.where(
            denominator > 0, df[risk_column] / denominator, 0.0
        )
    else:
        df["_metric_value"] = df[risk_column]

    if "bres_vfrac" in df.columns:
        coverage = pd.to_numeric(df["bres_vfrac"], errors="coerce")
    else:
        coverage = pd.Series(np.nan, index=df.index)

    if consequence_modifier_column is None:
        consequence_modifiers = pd.Series(1.0, index=df.index)
        consequence_source = "M_l = 1 (no consequence modifier)"
    else:
        consequence_modifiers = pd.to_numeric(
            df[consequence_modifier_column], errors="raise"
        )
        if consequence_modifiers.isna().any():
            raise ValueError(
                f"{consequence_modifier_column} contains NaN."
            )
        if (consequence_modifiers < 0).any():
            raise ValueError(
                f"{consequence_modifier_column} contains negative values."
            )
        consequence_source = consequence_modifier_column

    rows: list[dict[str, Any]] = []

    for position, ((line_id, line_data), (_, risk_row)) in enumerate(
        zip(case_lines.items(), df.iterrows()),
        start=1,
    ):
        qgis_from = int(risk_row["From_Bus"]) - 100
        qgis_to = int(risk_row["To_Bus"]) - 100
        case_from = int(line_data["from"])
        case_to = int(line_data["to"])

        endpoints_match = (
            (qgis_from == case_from and qgis_to == case_to)
            or (qgis_from == case_to and qgis_to == case_from)
        )
        if not endpoints_match:
            raise ValueError(
                "QGIS/MATPOWER branch mismatch: "
                f"position={position}, line={line_id}, UID={risk_row['UID']}, "
                f"QGIS={qgis_from}-{qgis_to}, "
                f"MATPOWER={case_from}-{case_to}"
            )

        modifier = float(consequence_modifiers.loc[risk_row.name])
        raw_risk = float(risk_row["_metric_value"])
        consequence_weighted_risk = raw_risk * modifier
        valid_fraction = coverage.loc[risk_row.name]

        rows.append({
            "Position": position,
            "Line": line_id,
            "QGIS UID": str(risk_row["UID"]),
            "From": case_from,
            "To": case_to,
            "Risk Metric": metric,
            "Risk Source Column": (
                risk_column
                if divide_by is None
                else f"{risk_column}/{divide_by}"
            ),
            "Raw Risk": raw_risk,
            "Consequence Modifier": modifier,
            "Consequence Modifier Source": consequence_source,
            "Weighted Risk": consequence_weighted_risk,
            "Valid Fraction": (
                float(valid_fraction) if pd.notna(valid_fraction) else np.nan
            ),
            "Low Data Coverage?": bool(
                pd.notna(valid_fraction)
                and float(valid_fraction) < LOW_COVERAGE_THRESHOLD
            ),
        })

    mapping = pd.DataFrame(rows)
    total_weighted_risk = float(mapping["Weighted Risk"].sum())
    if total_weighted_risk <= 0.0:
        raise ValueError("Total weighted risk must be positive.")

    mapping["System Risk Total"] = total_weighted_risk
    mapping["Risk Share"] = (
        mapping["Weighted Risk"] / total_weighted_risk
    )

    risk_share_sum = float(mapping["Risk Share"].sum())
    if abs(risk_share_sum - 1.0) > 1e-10:
        raise RuntimeError(
            f"Risk shares do not sum to 1.0: {risk_share_sum}"
        )

    scores = {
        str(row["Line"]): float(row["Risk Share"])
        for _, row in mapping.iterrows()
    }
    if set(scores) != set(case_lines):
        raise RuntimeError("Not every MATPOWER line received a risk score.")

    return mapping, scores


def build_load_profile(
    profile: dict[str, Any],
    stress_multiplier: float | None = None,
) -> dict[int, float]:
    stress = (
        LOAD_STRESS_MULTIPLIER
        if stress_multiplier is None
        else float(stress_multiplier)
    )
    return {
        hour: float(load_factor) * stress
        for hour, load_factor in profile["load_profile"].items()
    }


def effective_weight(profile: dict[str, Any]) -> int | float:
    """Representative-day weight, honouring WEIGHT_OVERRIDE if set."""
    if WEIGHT_OVERRIDE is not None:
        rep_day = int(profile.get("rep_day", -1))
        if rep_day in WEIGHT_OVERRIDE:
            return float(WEIGHT_OVERRIDE[rep_day])
    return int(profile["weight"])


def hourly_target_profile(
    target: float,
    load_profile: dict[int, float],
) -> dict[int, float] | None:
    if HOURLY_TARGET_MULTIPLIER is None or target <= 0.0:
        return None
    missing = set(load_profile) - set(HOURLY_TARGET_MULTIPLIER)
    if missing:
        raise ValueError(
            "HOURLY_TARGET_MULTIPLIER şu saatleri içermiyor: "
            + ", ".join(str(h) for h in sorted(missing))
        )
    return {
        hour: min(1.0, float(target) * float(HOURLY_TARGET_MULTIPLIER[hour]))
        for hour in load_profile
    }


def _stage2_kwargs(extra: dict[str, Any] | None) -> dict[str, Any]:
    """Lex settings when STAGE2_MODE == "lex"; explicit extras win."""
    kwargs: dict[str, Any] = {}
    if STAGE2_MODE == "lex":
        kwargs = dict(
            stage2_mode="lex",
            lex_formulation=LEX_FORMULATION,
            lex_cost_tolerance_dollars=LEX_TOLERANCE_DOLLARS,
            lex_time_limit=LEX_TIME_LIMIT,
        )
    kwargs.update(extra or {})
    return kwargs


def run_model_for_case(
    *,
    case_data: dict[str, Any],
    load_profile: dict[int, float],
    metric: str,
    k: int,
    target: float,
    switching_cost: float,
    scenario_name: str,
    additional_metrics: list[str] | None = None,
    topology_mode: str = "dynamic",
    mip_gap: float | None = None,
    mip_gap_abs: float | None = None,
    lexicographic_tie_break: bool | None = None,
    primary_cost_tolerance_dollars: float | None = None,
    random_seed: int | None = None,
    output_flag: int | None = None,
    note: str = "",
    risk_csv: Path | None = None,
    max_total_switch_events: int | None = None,
    extra_model_kwargs: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], pd.DataFrame, float]:
    """Single entry point used by ALL runners (K / sw / gap / master).

    Returns (model_result, primary_risk_mapping, wall_time_seconds).
    """
    topology_mode = topology_mode.strip().lower()
    if topology_mode not in {"dynamic", "static"}:
        raise ValueError("topology_mode 'dynamic' veya 'static' olmalı.")

    csv_path = RISK_CSV if risk_csv is None else Path(risk_csv)

    risk_mapping, risk_scores = load_qgis_risk_scores(
        risk_csv=csv_path,
        case_lines=case_data["lines"],
        metric=metric,
        consequence_modifier_column=CONSEQUENCE_MODIFIER_COLUMN,
    )

    additional_scores: dict[str, dict[str, float]] = {}
    for extra_metric in additional_metrics or []:
        _, extra_scores = load_qgis_risk_scores(
            risk_csv=csv_path,
            case_lines=case_data["lines"],
            metric=extra_metric,
            consequence_modifier_column=CONSEQUENCE_MODIFIER_COLUMN,
        )
        additional_scores[extra_metric] = extra_scores

    t0 = time.perf_counter()
    result = run_24h_hourly_all_line_binary_risk_constraint(
        buses=case_data["buses"],
        gens=case_data["gens"],
        lines=case_data["lines"],
        gen_data=case_data["gen_data"],
        load_mw=case_data["load_mw"],
        Sbase=case_data["Sbase"],
        slack_bus=case_data["slack_bus"],
        incidence=case_data["incidence"],
        load_profile=load_profile,
        risk_score_by_line=risk_scores,
        risk_reduction_target=target,
        switching_cost_per_event=switching_cost,
        load_shedding_penalty_per_mwh=LOAD_SHEDDING_PENALTY,
        time_step_hours=TIME_STEP_HOURS,
        initial_line_status=INITIAL_LINE_STATUS,
        max_closed_lines_per_hour=k,
        ramp_up_mw=case_data["ramp_up_mw"],
        ramp_down_mw=case_data["ramp_down_mw"],
        line_limit_overrides=LINE_LIMIT_OVERRIDES,
        force_zero_risk_lines_open=True,
        enforce_connectivity=True,
        scenario_name=scenario_name,
        risk_score_source_note=(
            "Continuous QGIS line-specific fire-risk metric; "
            f"metric={metric}; system-sum normalized; "
            f"additional={','.join(additional_scores) or 'none'}; "
            f"consequence_modifier={CONSEQUENCE_MODIFIER_COLUMN or 'none'}; "
            "risk used as an hourly reduction constraint, not monetized. "
            + note
        ),
        output_flag=OUTPUT_FLAG if output_flag is None else output_flag,
        mip_gap=MIP_GAP if mip_gap is None else mip_gap,
        mip_gap_abs=MIP_GAP_ABS if mip_gap_abs is None else mip_gap_abs,
        lexicographic_tie_break=(
            LEXICOGRAPHIC_TIE_BREAK
            if lexicographic_tie_break is None
            else lexicographic_tie_break
        ),
        primary_cost_tolerance_dollars=(
            PRIMARY_COST_TOLERANCE_DOLLARS
            if primary_cost_tolerance_dollars is None
            else primary_cost_tolerance_dollars
        ),
        random_seed=RANDOM_SEED if random_seed is None else random_seed,
        threads=THREADS,
        polish_fixed_topology=POLISH_FIXED_TOPOLOGY,
        static_topology=(topology_mode == "static"),
        terminal_line_status=TERMINAL_LINE_STATUS,
        risk_reduction_target_by_hour=hourly_target_profile(
            target, load_profile
        ),
        additional_risk_scores=additional_scores or None,
        break_parallel_symmetry=BREAK_PARALLEL_SYMMETRY,
        dc_tap_convention=DC_TAP_CONVENTION,
        max_total_switch_events=max_total_switch_events,
        **_stage2_kwargs(extra_model_kwargs),
    )
    wall_time = time.perf_counter() - t0
    return result, risk_mapping, wall_time


def failure_columns(result: dict[str, Any]) -> dict[str, Any]:
    """Columns for a run without a solution (shared by every runner).

    Only "Proven Infeasible?" == True means the target is unreachable. Any
    other status (TIME_LIMIT, NUMERIC, ...) is a solver failure and must not
    be read as infeasibility of the risk target.
    """
    proven = bool(result.get("proven_infeasible", False))
    return {
        "Feasible?": False,
        "Proven Infeasible?": proven,
        "Solver Status": str(result.get("status_name", result.get("status", ""))),
        "Error": result.get("message", "Unknown solver failure"),
    }


def failure_tag(result: dict[str, Any]) -> str:
    return (
        "INFEASIBLE"
        if bool(result.get("proven_infeasible", False))
        else f"NOT SOLVED ({result.get('status_name', result.get('status'))})"
    )


def v5_diagnostic_columns(result: dict[str, Any]) -> dict[str, Any]:
    """Columns shared by every runner: tie-break health + polish + topology."""
    epsilon = float(result.get("stage2_risk_weight_dollars", 0.0))
    final_cost = float(result["final_operational_cost_raw"])
    final_risk = float(result["final_remaining_risk_objective"])
    run_summary = result["run_summary"]
    return {
        "Final Operational Cost Raw $/day": final_cost,
        "Final Remaining Risk Score-Hours": final_risk,
        "Stage-2 Risk Weight $/risk-score-hour": epsilon,
        "Blended Objective $": final_cost + epsilon * final_risk,
        "Tie-Break Resolution (risk-score-hours)": float(
            result.get("tie_break_resolution_risk_hours", float("inf"))
        ),
        "Stage-2 Tie-Break Proven Optimal?": bool(
            result.get("stage2_tie_break_optimal", False)
        ),
        "Polish Applied?": bool(result.get("polish_applied", False)),
        "Polish Cost Change $": float(result.get("polish_cost_change", 0.0)),
        "Pre-Polish Operational Cost $": float(
            result.get("pre_polish_operational_cost", float("nan"))
        ),
        "Distinct Hourly Topologies": int(
            result["hourly_topology"]["Closed Lines"].nunique()
        ),
        "Total Switch Events": int(
            _safe_first(
                run_summary, "Total Switch Events Including Initial", 0
            )
        ),
        "Minimum Risk Margin %": 100.0 * float(
            result.get("minimum_risk_margin_fraction", float("nan"))
        ),
        "Random Seed": int(result.get("random_seed", 0)),
        "Stage-2 Mode": str(result.get("stage2_mode", "epsilon")),
        **({
            "Lex Formulation": result.get("lex_formulation"),
            "Lex Tolerance $": result.get("lex_tolerance_dollars"),
            "Lex Budget $": result.get("lex_budget"),
            "Lex Stage-2 Status": result.get("lex_status"),
            "Lex Risk Bound": result.get("lex_risk_bound"),
            "Lex Risk Gap": result.get("lex_risk_gap"),
            "Lex OA Iterations": result.get("lex_oa_iterations"),
            "Lex Budget Violation $": result.get("lex_budget_violation_dollars"),
            "Lex Budget Satisfied?": result.get("lex_budget_satisfied"),
            "Lex Max Violation": result.get("lex_max_vio"),
            "Lex Stage-2 Runtime s": result.get("lex_stage2_runtime"),
        } if result.get("stage2_mode") == "lex" else {}),
    }


def build_scenario_table() -> pd.DataFrame:
    cfg = _mode_config()
    rows: list[dict[str, Any]] = []

    # K=0 all-on reference (electrical only, one per metric/day/stress so the
    # per-metric groupings in the summaries keep working).
    for stress in cfg["stress_values"]:
        for metric in cfg["metrics"]:
            for rep_day in cfg["rep_days"]:
                rows.append({
                    "Experiment": "all_on_baseline",
                    "Risk Metric": metric,
                    "RepDay": rep_day,
                    "K": 0,
                    "Risk Reduction Target": 0.0,
                    "Switching Cost $/event": BASE_SWITCHING_COST,
                    "Load Stress": float(stress),
                    "Topology Mode": "dynamic",
                    "Robust?": False,
                })

    # Main sweep. tau=0 with K>0 is the economic OTS reference.
    for stress in cfg["stress_values"]:
        for metric in cfg["metrics"]:
            for rep_day in cfg["rep_days"]:
                for topology in cfg["topology_modes"]:
                    for robust in cfg["robust_flags"]:
                        for k in cfg["k_values"]:
                            for sw in cfg["sw_values"]:
                                for target in cfg["targets"]:
                                    # Robust constraints are vacuous at tau=0.
                                    if robust and float(target) <= 0.0:
                                        continue
                                    rows.append({
                                        "Experiment": "risk_target_sweep",
                                        "Risk Metric": metric,
                                        "RepDay": rep_day,
                                        "K": int(k),
                                        "Risk Reduction Target": float(target),
                                        "Switching Cost $/event": float(sw),
                                        "Load Stress": float(stress),
                                        "Topology Mode": topology,
                                        "Robust?": bool(robust),
                                    })

    out = pd.DataFrame(rows).drop_duplicates().sort_values(
        [
            "Load Stress",
            "Risk Metric",
            "RepDay",
            "Topology Mode",
            "Robust?",
            "K",
            "Switching Cost $/event",
            "Risk Reduction Target",
        ]
    )
    return out.reset_index(drop=True)


def _scenario_id(row: pd.Series) -> str:
    scenario_id = (
        f"exp_{row['Experiment']}"
        f"__metric_{row['Risk Metric']}"
        f"__rd_{int(row['RepDay'])}"
        f"__K_{int(row['K'])}"
        f"__tau_{_format_tag(100.0 * float(row['Risk Reduction Target']))}pct"
        f"__sw_{_format_tag(row['Switching Cost $/event'])}"
    )
    if abs(float(row["Load Stress"]) - 1.0) > 1e-12:
        scenario_id += f"__stress_{_format_tag(row['Load Stress'])}"
    if str(row["Topology Mode"]) != "dynamic":
        scenario_id += f"__{row['Topology Mode']}"
    if bool(row["Robust?"]):
        scenario_id += "__robust"
    return scenario_id


def _scenario_dir(scenario_id: str) -> Path:
    return MASTER_DIR / "scenarios" / scenario_id


def _write_detail_excel(
    *,
    output_file: Path,
    result: dict[str, Any],
    risk_mapping: pd.DataFrame,
) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_file, engine="xlsxwriter") as writer:
        risk_mapping.to_excel(
            writer, sheet_name="Spatial Risk Mapping", index=False
        )
        for sheet, key in [
            ("Run Summary", "run_summary"),
            ("Hourly Summary", "hourly_summary"),
            ("Load Shedding", "load_shedding"),
            ("Hourly Topology", "hourly_topology"),
            ("Line Status Summary", "line_status_summary"),
            ("Line Decisions", "decisions"),
            ("Gen Dispatch", "gen"),
            ("Branch Flows", "branch"),
            ("Bus Results", "bus"),
            ("Connectivity Flow", "connectivity_flow"),
            ("Ramp Validation", "ramp_validation"),
            ("Validation", "validation"),
        ]:
            result[key].to_excel(writer, sheet_name=sheet, index=False)


def solve_one_scenario(
    *,
    row: pd.Series,
    case_data: dict[str, Any],
    rep_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    experiment = str(row["Experiment"])
    metric = str(row["Risk Metric"])
    rep_day = int(row["RepDay"])
    k = int(row["K"])
    target = float(row["Risk Reduction Target"])
    switching_cost = float(row["Switching Cost $/event"])
    stress = float(row["Load Stress"])
    topology_mode = str(row["Topology Mode"])
    robust = bool(row["Robust?"])
    additional_metrics = (
        [m for m in ROBUST_METRICS if m != metric] if robust else []
    )

    scenario_id = _scenario_id(row)
    out_dir = _scenario_dir(scenario_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    summary_file = out_dir / "scenario_summary.csv"
    line_file = out_dir / "line_status.csv"

    if RESUME and summary_file.exists() and line_file.exists():
        print(f"[SKIP] {scenario_id}")
        try:
            saved_lines = pd.read_csv(line_file)
        except pd.errors.EmptyDataError:
            # Infeasible scenarios store an empty line-status file.
            saved_lines = pd.DataFrame()
        return pd.read_csv(summary_file), saved_lines

    profile = build_repday_profile(rep_df=rep_df, rep_day=rep_day)
    representative_date = profile["representative_date"]
    weight = effective_weight({**profile, "rep_day": rep_day})
    load_profile = build_load_profile(profile, stress)

    result, risk_mapping, wall_time = run_model_for_case(
        case_data=case_data,
        load_profile=load_profile,
        metric=metric,
        k=k,
        target=target,
        switching_cost=switching_cost,
        scenario_name=scenario_id,
        additional_metrics=additional_metrics,
        topology_mode=topology_mode,
    )

    identity = {
        "Scenario ID": scenario_id,
        "Experiment": experiment,
        "Risk Metric": metric,
        "RepDay": rep_day,
        "Representative Date": representative_date,
        "Weight": weight,
        "K": k,
        "Risk Reduction Target": target,
        "Risk Reduction Target %": 100.0 * target,
        "Switching Cost $/event": switching_cost,
        "Load Stress": stress,
        "Topology Mode": topology_mode,
        "Robust?": robust,
        "Additional Risk Metrics": ",".join(additional_metrics),
    }

    if not result.get("feasible", False):
        failure = pd.DataFrame([{
            **identity,
            **failure_columns(result),
            "Wall Time s": wall_time,
        }])
        failure.to_csv(summary_file, index=False)
        pd.DataFrame().to_csv(line_file, index=False)
        print(f"[{failure_tag(result)}] {scenario_id}")
        return failure, pd.DataFrame()

    line_status = result["line_status_summary"].copy()
    selected = line_status[
        line_status["Hours Out of Service"] > 0
    ].copy()
    selected_lines = selected["Line"].astype(str).tolist()
    selected_hours = ";".join(
        f"{r['Line']}:{int(r['Hours Out of Service'])}"
        for _, r in selected.iterrows()
    )

    run_summary = result["run_summary"]
    validation = result["validation"]
    additional_reduction = result.get("additional_risk_min_reduction", {})

    summary = pd.DataFrame([{
        **identity,
        "Consequence Modifier Column": CONSEQUENCE_MODIFIER_COLUMN or "None",
        "Feasible?": True,
        "Proven Infeasible?": False,
        "Solver Status": str(result.get("status_name", "OPTIMAL")),
        "DC Tap Convention": str(result.get("dc_tap_convention", DC_TAP_CONVENTION)),
        "Operationally Acceptable?": bool(
            _safe_first(validation, "Operationally Acceptable?", False)
        ),
        "All Hours Connected?": bool(
            _safe_first(run_summary, "All Hours Connected?", False)
        ),
        "Risk Target Satisfied All Hours?": bool(
            result["risk_target_satisfied"]
        ),
        "Additional Risk Metrics Satisfied?": bool(
            result.get("additional_risk_satisfied", True)
        ),
        "Minimum Achieved Risk Reduction %": (
            100.0 * float(result["minimum_risk_reduction_fraction"])
        ),
        "Average Achieved Risk Reduction %": (
            100.0 * float(result["average_risk_reduction_fraction"])
        ),
        "Maximum Remaining Risk Fraction": float(
            result["maximum_remaining_risk_fraction"]
        ),
        "Average Remaining Risk Fraction": float(
            result["average_remaining_risk_fraction"]
        ),
        "Additional Metrics Min Reduction %": ";".join(
            f"{name}:{100.0 * value:.4f}"
            for name, value in additional_reduction.items()
        ),
        "Selected Line Count": int(len(selected_lines)),
        "Selected Lines": ",".join(selected_lines),
        "Selected Line Hours": selected_hours,
        "Total Closed Line-Hours": int(
            _safe_first(run_summary, "Total Closed Line-Hours", 0)
        ),
        "Production Cost $/day": float(result["production_cost"]),
        "Switching Cost $/day": float(result["switching_cost"]),
        "Load Shedding MWh/day": float(
            result["total_load_shedding_mwh"]
        ),
        "Load Shedding Cost $/day": float(result["load_shedding_cost"]),
        "Total Objective $/day": float(result["objective_cost"]),
        "Framework Version": str(result.get("framework_version", RUNNER_VERSION)),
        "Runner Version": RUNNER_VERSION,
        "Stage-1 Selected Lines": ",".join(result.get("stage1_selected_lines", [])),
        "Stage-1 Selected Line Hours": ";".join(
            f"{line}:{hours}"
            for line, hours in result.get("stage1_selected_line_hours", {}).items()
        ),
        "Stage-1 Minimum Risk Reduction %": (
            100.0 * float(result.get("stage1_minimum_risk_reduction_fraction", float("nan")))
        ),
        "Final Selected Lines (Diagnostic)": ",".join(result.get("final_selected_lines", [])),
        "Final Selected Line Hours (Diagnostic)": ";".join(
            f"{line}:{hours}"
            for line, hours in result.get("final_selected_line_hours", {}).items()
        ),
        "Tie-Break Changed Topology?": bool(result.get("tie_break_changed_topology", False)),
        "Lexicographic Tie-Break Enabled?": LEXICOGRAPHIC_TIE_BREAK,
        "Primary Cost Tolerance $": PRIMARY_COST_TOLERANCE_DOLLARS,
        "Stage-1 Optimal Operational Cost $/day": float(
            result["stage1_primary_optimum"]
        ),
        "Primary Cost Deviation $": float(
            result["primary_cost_deviation"]
        ),
        "Primary Cost Cap Satisfied?": bool(
            result["primary_cost_cap_satisfied"]
        ),
        "Stage-1 Remaining Risk Score-Hours": float(
            result["stage1_remaining_risk_objective"]
        ),
        "Tie-Break Risk Improvement %": float(
            result["tie_break_risk_improvement_pct"]
        ),
        "MIP Gap Target": MIP_GAP,
        "Stage-1 Achieved MIP Gap": float(
            result["stage1_mip_gap"]
        ),
        "Stage-1 Best Bound $": float(
            result["stage1_primary_bound"]
        ),
        "Stage-2 Achieved MIP Gap": float(
            result["stage2_mip_gap"]
        ),
        "Stage-2 Best Bound (Blended Objective)": float(
            result.get("stage2_blended_bound", result["stage2_risk_bound"])
        ),
        **v5_diagnostic_columns(result),
        "Wall Time s": wall_time,
    }])

    line_status.insert(0, "Scenario ID", scenario_id)
    line_status.insert(1, "Experiment", experiment)
    line_status.insert(2, "Risk Metric", metric)
    line_status.insert(3, "RepDay", rep_day)
    line_status.insert(4, "Weight", weight)
    line_status.insert(5, "K", k)
    line_status.insert(6, "Risk Reduction Target %", 100.0 * target)
    line_status.insert(7, "Topology Mode", topology_mode)
    line_status.insert(8, "Robust?", robust)
    line_status.insert(9, "Load Stress", stress)

    summary.to_csv(summary_file, index=False)
    line_status.to_csv(line_file, index=False)

    if SAVE_DETAIL_EXCEL:
        _write_detail_excel(
            output_file=out_dir / "detail_24h.xlsx",
            result=result,
            risk_mapping=risk_mapping,
        )

    print(
        f"[DONE] {scenario_id} | "
        f"selected={summary.iloc[0]['Selected Lines'] or 'None'} | "
        f"target={100.0 * target:.1f}% | "
        f"min_achieved={summary.iloc[0]['Minimum Achieved Risk Reduction %']:.2f}% | "
        f"obj={result['objective_cost']:.2f}"
    )

    return summary, line_status


def _add_incremental_cost_columns(all_runs: pd.DataFrame) -> pd.DataFrame:
    if all_runs.empty:
        return all_runs

    out = all_runs.copy()
    for column in [
        "Delta Objective vs Economic OTS $/day",
        "Delta Objective vs Economic OTS %",
        "Delta Objective vs All-On $/day",
        "Delta Objective vs All-On %",
        "Redispatch Cost vs All-On $/day",
        "Switching Share of Increment %",
    ]:
        out[column] = float("nan")

    feasible = out["Feasible?"] == True  # noqa: E712

    all_on_rows = out[
        feasible & (out["Experiment"] == "all_on_baseline")
    ]
    all_on_total = {
        (r["Risk Metric"], int(r["RepDay"]), float(r["Load Stress"])):
            float(r["Total Objective $/day"])
        for _, r in all_on_rows.iterrows()
    }
    all_on_production = {
        (r["Risk Metric"], int(r["RepDay"]), float(r["Load Stress"])):
            float(r["Production Cost $/day"])
        for _, r in all_on_rows.iterrows()
    }

    economic_rows = out[
        feasible
        & (out["Experiment"] == "risk_target_sweep")
        & (out["Risk Reduction Target"].abs() <= 1e-12)
        & (~out["Robust?"].astype(bool))
    ]
    economic_total = {
        (
            r["Risk Metric"], int(r["RepDay"]), float(r["Load Stress"]),
            int(r["K"]), float(r["Switching Cost $/event"]),
            str(r["Topology Mode"]),
        ): float(r["Total Objective $/day"])
        for _, r in economic_rows.iterrows()
    }

    for idx, row in out.iterrows():
        if not bool(row.get("Feasible?", False)):
            continue

        value = float(row["Total Objective $/day"])
        base_key = (
            row["Risk Metric"], int(row["RepDay"]), float(row["Load Stress"])
        )

        econ_key = base_key + (
            int(row["K"]), float(row["Switching Cost $/event"]),
            str(row["Topology Mode"]),
        )
        if econ_key in economic_total:
            base = economic_total[econ_key]
            delta = value - base
            out.at[idx, "Delta Objective vs Economic OTS $/day"] = delta
            out.at[idx, "Delta Objective vs Economic OTS %"] = (
                100.0 * delta / base if abs(base) > 1e-12 else float("nan")
            )

        if base_key in all_on_total:
            base = all_on_total[base_key]
            delta = value - base
            out.at[idx, "Delta Objective vs All-On $/day"] = delta
            out.at[idx, "Delta Objective vs All-On %"] = (
                100.0 * delta / base if abs(base) > 1e-12 else float("nan")
            )
            out.at[idx, "Redispatch Cost vs All-On $/day"] = (
                float(row["Production Cost $/day"])
                - all_on_production[base_key]
            )
            if abs(delta) > 1e-9:
                out.at[idx, "Switching Share of Increment %"] = (
                    100.0 * float(row["Switching Cost $/day"]) / delta
                )

    return out


def _weighted_average(df: pd.DataFrame, column: str) -> float:
    valid = df[df[column].notna() & df["Weight"].notna()].copy()
    if valid.empty:
        return float("nan")
    w = valid["Weight"].astype(float)
    x = valid[column].astype(float)
    if w.sum() <= 0:
        return float("nan")
    return float((w * x).sum() / w.sum())


def write_experiment_views(
    *,
    all_runs: pd.DataFrame,
    all_lines: pd.DataFrame,
) -> None:
    for directory in [TARGET_DIR, ALL_ON_DIR]:
        directory.mkdir(parents=True, exist_ok=True)

    for experiment, directory in [
        ("risk_target_sweep", TARGET_DIR),
        ("all_on_baseline", ALL_ON_DIR),
    ]:
        subset = all_runs[all_runs["Experiment"] == experiment].copy()
        subset.to_csv(directory / "repday_results.csv", index=False)

        if not all_lines.empty:
            line_subset = all_lines[
                all_lines["Experiment"] == experiment
            ].copy()
            line_subset.to_csv(
                directory / "line_status_results.csv", index=False
            )

        if subset.empty:
            continue

        if experiment == "risk_target_sweep":
            group_cols = [
                "Risk Metric",
                "Topology Mode",
                "Robust?",
                "Load Stress",
                "K",
                "Switching Cost $/event",
                "Risk Reduction Target %",
            ]
        else:
            group_cols = ["Risk Metric", "Load Stress", "K"]

        summary_rows: list[dict[str, Any]] = []
        for values, group in subset.groupby(group_cols, dropna=False):
            if not isinstance(values, tuple):
                values = (values,)
            row_out = dict(zip(group_cols, values))
            row_out["RepDay Count"] = int(len(group))
            row_out["Weight Sum"] = float(group["Weight"].sum())
            feasible_weight = float(
                group.loc[group["Feasible?"] == True, "Weight"].sum()  # noqa: E712
            )
            row_out["Feasible Weight Fraction"] = (
                feasible_weight / row_out["Weight Sum"]
                if row_out["Weight Sum"] > 0 else float("nan")
            )

            for column in [
                "Minimum Achieved Risk Reduction %",
                "Average Achieved Risk Reduction %",
                "Selected Line Count",
                "Total Closed Line-Hours",
                "Total Switch Events",
                "Distinct Hourly Topologies",
                "Production Cost $/day",
                "Switching Cost $/day",
                "Load Shedding MWh/day",
                "Load Shedding Cost $/day",
                "Total Objective $/day",
                "Primary Cost Deviation $",
                "Tie-Break Risk Improvement %",
                "Delta Objective vs Economic OTS $/day",
                "Delta Objective vs Economic OTS %",
                "Delta Objective vs All-On $/day",
                "Delta Objective vs All-On %",
                "Redispatch Cost vs All-On $/day",
                "Wall Time s",
            ]:
                if column in group.columns:
                    row_out[f"Weighted Avg {column}"] = _weighted_average(
                        group, column
                    )

            row_out["All Feasible?"] = bool(group["Feasible?"].all())
            if "Operationally Acceptable?" in group.columns:
                row_out["All Operationally Acceptable?"] = bool(
                    group["Operationally Acceptable?"].eq(True).all()
                )
            if "Risk Target Satisfied All Hours?" in group.columns:
                row_out["All Risk Targets Satisfied?"] = bool(
                    group["Risk Target Satisfied All Hours?"]
                    .eq(True)
                    .all()
                )
            summary_rows.append(row_out)

        pd.DataFrame(summary_rows).to_csv(
            directory / "weighted_summary.csv", index=False
        )


def _run_post_checks(all_runs: pd.DataFrame) -> pd.DataFrame:
    """Per-run regression/sanity checks."""
    rows: list[dict[str, Any]] = []

    for _, r in all_runs.iterrows():
        scenario = str(r.get("Scenario ID", ""))
        feasible = bool(r.get("Feasible?", False))
        is_all_on = str(r.get("Experiment")) == "all_on_baseline"
        tie_break_expected = (
            feasible
            and not is_all_on
            and bool(r.get("Lexicographic Tie-Break Enabled?", False))
            and float(r.get("Risk Reduction Target", 0.0)) > 0.0
        )

        resolution = float(
            r.get("Tie-Break Resolution (risk-score-hours)", float("inf"))
        )
        resolution_finite = resolution if np.isfinite(resolution) else 1e-9

        checks = {
            "Feasible": feasible,
            # A run without a solution is acceptable DATA only when the
            # solver proved infeasibility (not time limit / numerical issue).
            "No Solver Failure": (
                True if feasible
                else bool(r.get("Proven Infeasible?", False))
            ),
            "Operationally Acceptable": (
                True if not feasible
                else bool(r.get("Operationally Acceptable?", False))
            ),
            "Risk Target Satisfied": (
                True if not feasible
                else bool(r.get("Risk Target Satisfied All Hours?", False))
            ),
            "Additional Risk Metrics Satisfied": (
                True if not feasible
                else bool(r.get("Additional Risk Metrics Satisfied?", True))
            ),
            "No Material Load Shedding": (
                True if not feasible
                else abs(float(r.get("Load Shedding MWh/day", 0.0))) <= 1e-6
            ),
            "Primary Cost Cap Satisfied": (
                True if not feasible
                else bool(r.get("Primary Cost Cap Satisfied?", False))
            ),
            "Achieved Reduction Meets Target": (
                True if not feasible
                else float(r.get("Minimum Risk Margin %", -1e9)) >= -1e-7
            ),
            "Tie-Break Does Not Worsen Risk": (
                True if not feasible
                else float(r.get("Final Remaining Risk Score-Hours", float("inf")))
                <= float(r.get("Stage-1 Remaining Risk Score-Hours", float("inf")))
                + max(1e-9, resolution_finite)
            ),
            "Stage-2 Proven Optimal": (
                True if not tie_break_expected
                else bool(r.get("Stage-2 Tie-Break Proven Optimal?", False))
            ),
            "Tie-Break Resolvable": (
                True if not tie_break_expected
                # lex has no eps weight: resolvability is the budget check
                else (bool(r.get("Lex Budget Satisfied?", False))
                      if str(r.get("Stage-2 Mode", "epsilon")) == "lex"
                      else resolution <= TIE_BREAK_RESOLUTION_MAX)
            ),
            "Polish Applied": (
                True if not feasible
                else bool(r.get("Polish Applied?", False))
            ),
            "V5 Output Signature Present": (
                str(r.get("Framework Version", "")).startswith("RISK_CONSTRAINT_V5")
            ) if feasible else True,
        }

        if feasible and is_all_on:
            checks["K0 Has No Closed Lines"] = (
                int(r.get("Selected Line Count", -1)) == 0
                and int(r.get("Total Closed Line-Hours", -1)) == 0
            )

        for check_name, passed in checks.items():
            rows.append({
                "Scenario ID": scenario,
                "Check": check_name,
                "Passed?": bool(passed),
            })

    return pd.DataFrame(rows)


def _cross_run_checks(all_runs: pd.DataFrame) -> pd.DataFrame:
    """Nesting checks between runs of the same case at different tau.

    The tau_b solution is feasible for the tau_a < tau_b problem, hence:
        cost_a <= cost_b + tolerance                  (cost monotone in tau)
        cost_a + eps*R_a <= cost_b + eps*R_b + noise  (blended nesting)
    The V4.1 data violated the second form 13 times (tie-break noise).
    """
    sweep = all_runs[
        (all_runs["Experiment"] == "risk_target_sweep")
        & (all_runs["Feasible?"] == True)  # noqa: E712
    ].copy()
    if sweep.empty:
        return pd.DataFrame()

    group_cols = [
        "Risk Metric", "RepDay", "K", "Switching Cost $/event",
        "Load Stress", "Topology Mode", "Robust?",
    ]
    rows: list[dict[str, Any]] = []

    for keys, group in sweep.groupby(group_cols, dropna=False):
        records = group.sort_values("Risk Reduction Target").to_dict("records")
        for i in range(len(records)):
            for j in range(i + 1, len(records)):
                a, b = records[i], records[j]
                if (
                    b["Risk Reduction Target"]
                    - a["Risk Reduction Target"] <= 1e-12
                ):
                    continue
                epsilon = float(b["Stage-2 Risk Weight $/risk-score-hour"])
                cost_a = float(a["Final Operational Cost Raw $/day"])
                cost_b = float(b["Final Operational Cost Raw $/day"])
                risk_a = float(a["Final Remaining Risk Score-Hours"])
                risk_b = float(b["Final Remaining Risk Score-Hours"])

                cost_excess = cost_a - cost_b
                blended_excess = (
                    (cost_a + epsilon * risk_a) - (cost_b + epsilon * risk_b)
                )
                cost_limit = (
                    float(b["Primary Cost Tolerance $"])
                    + NESTING_NOISE_DOLLARS
                )

                rows.append({
                    **dict(zip(group_cols, keys)),
                    "Tau A %": 100.0 * float(a["Risk Reduction Target"]),
                    "Tau B %": 100.0 * float(b["Risk Reduction Target"]),
                    "Cost A $/day": cost_a,
                    "Cost B $/day": cost_b,
                    "Remaining Risk A": risk_a,
                    "Remaining Risk B": risk_b,
                    "Cost Excess (A-B) $": cost_excess,
                    "Blended Excess (A-B) $": blended_excess,
                    "Cost Monotone Passed?": bool(cost_excess <= cost_limit),
                    "Blended Nesting Passed?": bool(
                        blended_excess <= NESTING_NOISE_DOLLARS
                    ),
                })

    return pd.DataFrame(rows)


def main() -> None:
    for directory in [RESULTS_ROOT, MASTER_DIR, TARGET_DIR, ALL_ON_DIR]:
        directory.mkdir(parents=True, exist_ok=True)

    scenario_table = build_scenario_table()
    scenario_table.to_csv(MASTER_DIR / "scenario_plan.csv", index=False)

    print("=" * 78)
    print("LINE-SPECIFIC SPATIAL RISK - RISK-CONSTRAINT FORMULATION (V5 CLAUDE)")
    print("=" * 78)
    print(f"Framework version    : {RUNNER_VERSION}")
    print(f"Run mode             : {RUN_MODE}")
    print(f"Results root         : {RESULTS_ROOT}")
    print(f"Unique scenarios     : {len(scenario_table)}")
    print("Risk monetization    : NONE")
    print("Risk normalization   : line score / system score sum")
    print("Risk constraint      : enforced every hour")
    print(f"Base K               : {BASE_K}")
    print(f"Switching cost       : {BASE_SWITCHING_COST} $/event")
    print(f"Lexicographic stage 2: {LEXICOGRAPHIC_TIE_BREAK}")
    print(f"Stage-2 mode         : {STAGE2_MODE}"
          + (f" ({LEX_FORMULATION}, delta={LEX_TOLERANCE_DOLLARS} $, "
             f"time limit {LEX_TIME_LIMIT:g} s)" if STAGE2_MODE == "lex" else ""))
    print(
        "Primary cost tolerance: "
        f"{PRIMARY_COST_TOLERANCE_DOLLARS} $/day"
    )
    print(f"Seed / threads       : {RANDOM_SEED} / {THREADS or 'default'}")
    print(f"Polish fixed topology: {POLISH_FIXED_TOPOLOGY}")
    print(f"Parallel symmetry    : {BREAK_PARALLEL_SYMMETRY}")
    print(f"DC tap convention    : {DC_TAP_CONVENTION}")
    print(f"Terminal line status : {TERMINAL_LINE_STATUS}")
    print(f"Hourly tau profile   : {HOURLY_TARGET_MULTIPLIER is not None}")
    print(f"Weight override     : {WEIGHT_OVERRIDE is not None}")
    print("=" * 78)

    case_data = load_case24_data(
        case_file=CASE_FILE,
        time_step_minutes=60,
    )
    rep_df = load_representative_profiles(
        file_path=REPRESENTATIVE_DAYS_FILE,
        sheet_name=REPRESENTATIVE_DAYS_SHEET,
    )

    summaries: list[pd.DataFrame] = []
    line_tables: list[pd.DataFrame] = []

    for _, row in scenario_table.iterrows():
        summary, line_status = solve_one_scenario(
            row=row,
            case_data=case_data,
            rep_df=rep_df,
        )
        summaries.append(summary)
        if not line_status.empty:
            line_tables.append(line_status)

    all_runs = pd.concat(summaries, ignore_index=True)
    all_runs = _add_incremental_cost_columns(all_runs)
    all_lines = (
        pd.concat(line_tables, ignore_index=True)
        if line_tables
        else pd.DataFrame()
    )

    all_runs.to_csv(MASTER_DIR / "all_runs.csv", index=False)
    all_lines.to_csv(MASTER_DIR / "all_line_status.csv", index=False)

    post_checks = _run_post_checks(all_runs)
    post_checks.to_csv(MASTER_DIR / "post_run_checks.csv", index=False)

    cross_checks = _cross_run_checks(all_runs)
    if cross_checks.empty:
        # Single-tau modes (static_compare, metric_variants) have no pairs.
        # Write a header instead of a 0-byte file that pd.read_csv rejects.
        pd.DataFrame(
            columns=["Note"],
            data=[["No tau pairs to compare in this run mode."]],
        ).to_csv(MASTER_DIR / "cross_run_checks.csv", index=False)
    else:
        cross_checks.to_csv(MASTER_DIR / "cross_run_checks.csv", index=False)

    write_experiment_views(all_runs=all_runs, all_lines=all_lines)

    failed_single = post_checks[~post_checks["Passed?"]]
    print("\nCompleted. Main summary:")
    print(MASTER_DIR / "all_runs.csv")
    print(
        f"\nPer-run checks failed : {len(failed_single)} / {len(post_checks)}"
    )
    if not failed_single.empty:
        print(failed_single.groupby("Check").size().to_string())
    if not cross_checks.empty:
        n_cost = int((~cross_checks["Cost Monotone Passed?"]).sum())
        n_blend = int((~cross_checks["Blended Nesting Passed?"]).sum())
        print(
            f"Cross-tau checks      : {len(cross_checks)} pairs | "
            f"cost-monotone violations={n_cost} | "
            f"blended-nesting violations={n_blend}"
        )
    print("\nIMPORTANT checks:")
    print("  1) K=0 all-on rows must have zero closed lines.")
    print("  2) Target must be met EVERY hour (Minimum Risk Margin % >= 0).")
    print("  3) Load shedding should remain zero.")
    print("  4) Stage-2 Tie-Break Proven Optimal and Tie-Break Resolvable should be True.")
    print("  5) cross_run_checks.csv: blended-nesting violations should be 0")
    print("     (V4.1 had 13 - that was the tie-break noise).")
    print("  6) Polish Cost Change $ shows how much of the old cost noise was")
    print("     solver tolerance exploitation.")


if __name__ == "__main__":
    main()