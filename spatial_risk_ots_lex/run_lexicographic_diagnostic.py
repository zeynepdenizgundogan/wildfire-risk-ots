"""Experiment 4: genuine lexicographic / cost-tolerant hierarchical Stage 2.

Question: can the epsilon-weighted Stage 2 (J1 + eps*R, eps = 10 $ / 24
share-h) be replaced by

    Stage 1:  J1* = min J1                      (operational cost, $)
    Stage 2:  min R  s.t.  J1 <= J_ref + delta  (no monetary weight on risk)

and be solved reliably? delta = 0 is strict lexicographic optimisation,
delta > 0 is cost-tolerant hierarchical optimisation.

Approaches compared (same model, same K / tau / gap / seed / polish):
    econ          Stage 2 OFF (economic optimum only)
    eps           existing epsilon-weighted Stage 2 (production default)
    lex:<variant> optional diagnostic mode stage2_mode="lex"

Lex variants (formulation of the cost budget, see lexicographic_stage2.py):
    qcraw_old    qc_raw,  reference = Stage-1 incumbent, no scaling
                 -> reproduces the earlier MIQCP formulation
    qcraw_scaled qc_raw,  reference = polished, constraint divided by 1e4
    qcshift      single convex QC written around the Stage-1 dispatch
    epi          per generator-hour epigraph + linear budget
    oa           outer approximation (MILP + fixed-topology QP check)

Nothing in the production results is read for writing. Output:
results_diag_switching/exp4_lex/ (runs.csv, hourly_topology.csv,
oa_history.csv, agreement.csv, summary_<metric>_d<day>.csv, figures/,
logs/<scenario>.log = full Gurobi log of every solve).

Usage
    python run_lexicographic_diagnostic.py                # pilot: CUME day 1
    python run_lexicographic_diagnostic.py expand         # CUME 2, MEAN 4, MAX 1
    python run_lexicographic_diagnostic.py pilot --costs 0 1 --deltas 0 1 \
        --variants qcshift oa                             # quick subset
Runs are resumable: a scenario already in runs.csv is skipped.
"""

from __future__ import annotations

import argparse
import math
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
import os  # noqa: E402
os.environ.setdefault("RISK_OTS_STAGE2_MODE", "epsilon")  # econ/eps baselines stay eps; lex is passed explicitly

import run_risk_constraint_experiments_claude as R  # noqa: E402

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
K = 3
TARGET = 0.10
COSTS = [0.0, 0.01, 0.1, 0.5, 1.0, 25.0]
DELTAS = [0.0, 0.01, 0.1, 1.0, 10.0]

STAGES = {
    "pilot": {"cum": [1]},
    "expand": {"cum": [2], "mean": [4], "max": [1]},
}
STAGES["all"] = {"cum": [1, 2], "mean": [4], "max": [1]}

LEX_VARIANTS: dict[str, dict[str, Any]] = {
    "qcshift": dict(lex_formulation="qc_shifted", lex_reference="polished"),
    "oa": dict(lex_formulation="oa", lex_reference="polished"),
    "epi": dict(lex_formulation="epi_shifted", lex_reference="polished"),
    "qcraw_old": dict(lex_formulation="qc_raw", lex_reference="incumbent",
                      lex_cost_scale=1.0),
    "qcraw_scaled": dict(lex_formulation="qc_raw", lex_reference="polished",
                         lex_cost_scale=1e4),
}
# Variants run in the expand stage (choose after the pilot).
EXPAND_VARIANTS = ["qcshift", "oa"]

LEX_TIME_LIMIT = 1800.0       # s, per Stage-2 solve (reported, never hidden)
LEX_NUMERIC_FOCUS = None      # e.g. 2 or 3 for a numerics sensitivity run
LEX_OA_MAX_ITER = 50
LEX_CHECK_TOL = 1e-4          # $ tolerance of the unscaled budget check
AGREE_TOL_R = 1e-6            # share-h, lex variants must agree within this

OUT = THIS_DIR / "results_diag_switching" / "exp4_lex"
NAME = {"cum": "CUME", "mean": "MEAN", "max": "MAX"}


# ---------------------------------------------------------------------------
def _key(metric, day, sw, approach, delta) -> str:
    d = "-" if delta is None else f"{delta:g}"
    return f"{metric}|{day}|{sw:g}|{approach}|{d}"


def _events(z, lines, hours, initial):
    init = sum(1 for l in lines if z[l, hours[0]] != initial)
    internal = sum(1 for l in lines for a, b in zip(hours[:-1], hours[1:])
                   if z[l, a] != z[l, b])
    per = {}
    for l in lines:
        n = int(z[l, hours[0]] != initial) + sum(
            int(z[l, a] != z[l, b]) for a, b in zip(hours[:-1], hours[1:]))
        if n:
            per[l] = n
    return init, internal, per


def _solve(case_data, rep_df, scores, metric, day, sw, approach, delta,
           log_dir: Path):
    profile = R.build_repday_profile(rep_df=rep_df, rep_day=day)
    load_profile = R.build_load_profile(profile, 1.0)
    key = _key(metric, day, sw, approach, delta)
    safe = key.replace("|", "__").replace(":", "-")
    log_file = log_dir / f"{safe}.log"
    if log_file.exists():
        log_file.unlink()
    extra: dict[str, Any] = {"gurobi_log_file": str(log_file)}
    stage2 = approach != "econ"
    if approach.startswith("lex:"):
        variant = approach.split(":", 1)[1]
        extra.update(LEX_VARIANTS[variant])
        extra.update(
            stage2_mode="lex",
            lex_cost_tolerance_dollars=float(delta),
            lex_time_limit=LEX_TIME_LIMIT,
            lex_numeric_focus=LEX_NUMERIC_FOCUS,
            lex_oa_max_iter=LEX_OA_MAX_ITER,
            lex_check_tol_dollars=LEX_CHECK_TOL,
        )
    t0 = time.perf_counter()
    res, _, _ = R.run_model_for_case(
        case_data=case_data, load_profile=load_profile, metric=metric,
        k=K, target=TARGET, switching_cost=sw, scenario_name=f"exp4__{safe}",
        lexicographic_tie_break=stage2, extra_model_kwargs=extra,
        note=f"Exp4 lexicographic diagnostic: {key}.",
    )
    wall = time.perf_counter() - t0
    row: dict[str, Any] = {
        "Scenario Key": key, "Risk Metric": metric, "RepDay": day,
        "Switching Cost $/event": sw, "Approach": approach,
        "Delta $": np.nan if delta is None else float(delta),
        "K": K, "Risk Reduction Target %": 100 * TARGET,
        "Wall Time s": wall, "Log File": log_file.name,
        "Feasible?": bool(res.get("feasible", False)),
        "Solver Status": str(res.get("status_name", res.get("status", ""))),
    }
    lex_cols = {k: v for k, v in res.items()
                if k.startswith("lex_") and k != "lex_oa_history"}
    if not row["Feasible?"]:
        row.update(R.failure_columns(res))
        row.update(lex_cols)
        return row, [], []

    hours = sorted(load_profile)
    lines = list(case_data["lines"])
    z = res["z_values"]
    init, internal, per = _events(z, lines, hours, R.INITIAL_LINE_STATUS)
    total_risk = sum(scores.values())
    hourly, reds = [], []
    for h in hours:
        out = sorted((l for l in lines if z[l, h] == 0),
                     key=lambda s: int(s[1:]) if s[1:].isdigit() else s)
        red = 100 * (1 - sum(scores[l] * z[l, h] for l in lines) / total_risk)
        reds.append(red)
        hourly.append({"Scenario Key": key, "Hour": h,
                       "Out-of-Service Lines": ",".join(out),
                       "Risk Reduction %": red})
    s1 = float(res["stage1_primary_optimum"])
    s1b = float(res["stage1_primary_bound"])
    final = float(res["final_operational_cost_raw"])
    row.update({
        "Selected Lines": ",".join(res["final_selected_lines"]),
        "Selected Line Hours": ";".join(
            f"{l}:{n}" for l, n in res["final_selected_line_hours"].items()),
        "Distinct Hourly Topologies": len({r["Out-of-Service Lines"] for r in hourly}),
        "Switch Events": init + internal,
        "Switch Events Initial": init,
        "Switch Events Internal": internal,
        "Switch Events (model vars)": int(sum(res["switch_values"].values())),
        "Switch Events per Line": ";".join(f"{l}:{n}" for l, n in per.items()),
        "Production Cost $": float(res["production_cost"]),
        "Switching Cost $": float(res["switching_cost"]),
        "Load Shedding Cost $": float(res["load_shedding_cost"]),
        "Total Operational Cost $": final,
        "Min Hourly Risk Reduction %": min(reds),
        "Avg Hourly Risk Reduction %": float(np.mean(reds)),
        "Remaining Risk (share-h)": float(res["final_remaining_risk_objective"]),
        "Stage-1 Objective $": s1,
        "Stage-1 Best Bound $": s1b,
        "Stage-1 Gap $": s1 - s1b,
        "Stage-1 Runtime s": float(res.get("stage1_runtime_s", np.nan)),
        "Stage-1 Remaining Risk (share-h)": float(res["stage1_remaining_risk_objective"]),
        "Cost Above Stage-1 Bound $": final - s1b,
        "Cost Above Stage-1 Incumbent $": final - s1,
        "Stage-2 Proven Optimal?": bool(res.get("stage2_tie_break_optimal", False)),
        "Stage-2 Bound": float(res.get("stage2_blended_bound", np.nan)),
        "Stage-2 Gap": float(res.get("stage2_mip_gap", np.nan)),
        "eps $/(share-h)": float(res.get("stage2_risk_weight_dollars", 0.0)),
        "Polish Cost Change $": float(res.get("polish_cost_change", np.nan)),
        "Solver Abs Resolution $": R.MIP_GAP * abs(s1) + R.MIP_GAP_ABS,
    })
    row.update(lex_cols)
    oa = [{"Scenario Key": key, **h} for h in res.get("lex_oa_history", [])]
    return row, hourly, oa


# ---------------------------------------------------------------------------
def _agreement(runs: pd.DataFrame) -> pd.DataFrame:
    """Do the lex variants that claim optimality agree on R and cost?"""
    lex = runs[runs["Approach"].astype(str).str.startswith("lex:")
               & (runs["Feasible?"] == True)]  # noqa: E712
    out = []
    for key, g in lex.groupby(["Risk Metric", "RepDay",
                               "Switching Cost $/event", "Delta $"]):
        proven = g[g["Stage-2 Proven Optimal?"] == True]  # noqa: E712
        rec = dict(zip(["Risk Metric", "RepDay", "Switching Cost $/event",
                        "Delta $"], key))
        rec["Variants"] = ",".join(g["Approach"])
        rec["Proven Variants"] = ",".join(proven["Approach"])
        rec["Budget Violations"] = ",".join(
            g.loc[g.get("lex_budget_satisfied", True) == False, "Approach"])  # noqa: E712
        if len(proven):
            rec["R min (proven)"] = proven["Remaining Risk (share-h)"].min()
            rec["R max (proven)"] = proven["Remaining Risk (share-h)"].max()
            rec["Proven Agree?"] = bool(
                rec["R max (proven)"] - rec["R min (proven)"] <= AGREE_TOL_R)
            rec["Events (proven)"] = ",".join(
                str(int(e)) for e in sorted(set(proven["Switch Events"])))
        out.append(rec)
    return pd.DataFrame(out)


def _summary_and_figure(runs: pd.DataFrame, metric: str, day: int) -> None:
    g = runs[(runs["Risk Metric"] == metric) & (runs["RepDay"] == day)
             & (runs["Feasible?"] == True)].copy()  # noqa: E712
    if g.empty:
        return
    g["Label"] = np.where(g["Delta $"].isna(), g["Approach"],
                          g["Approach"] + " d=" + g["Delta $"].map(
                              lambda v: "" if pd.isna(v) else f"{v:g}"))
    cols = ["Switch Events", "Avg Hourly Risk Reduction %",
            "Total Operational Cost $", "Stage-2 Proven Optimal?"]
    pv = g.pivot_table(index="Label", columns="Switching Cost $/event",
                       values=cols, aggfunc="first")
    pv.to_csv(OUT / f"summary_{metric}_d{day}.csv")

    # one line per (approach, delta); lex variants that agree overlap
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    costs = sorted(g["Switching Cost $/event"].unique())
    xpos = {c: i for i, c in enumerate(costs)}
    base = g.loc[g["Approach"] == "econ"].set_index(
        "Switching Cost $/event")["Total Operational Cost $"]
    # colour = delta (sequential), marker = lex variant; econ/eps distinct
    all_d = sorted(d for d in g["Delta $"].dropna().unique())
    cmap = plt.get_cmap("viridis")
    dcol = {d: cmap(0.1 + 0.8 * i / max(len(all_d) - 1, 1))
            for i, d in enumerate(all_d)}
    markers = dict(zip(LEX_VARIANTS, ["o", "^", "v", "x", "+"]))
    for label, h in g.groupby("Label"):
        h = h.sort_values("Switching Cost $/event")
        x = [xpos[c] for c in h["Switching Cost $/event"]]
        appr = h["Approach"].iloc[0]
        if appr == "econ":
            style = dict(color="black", lw=2.8, marker="s", ms=8, label=label)
        elif appr == "eps":
            style = dict(color="tab:red", lw=2.4, ls="--", marker="D", ms=7,
                         label=label)
        else:
            style = dict(color=dcol[h["Delta $"].iloc[0]], lw=1.2, ms=5,
                         marker=markers.get(appr.split(":", 1)[1], "o"),
                         alpha=0.85, label=label)
        axes[0].plot(x, h["Switch Events"], **style)
        axes[1].plot(x, h["Avg Hourly Risk Reduction %"], **style)
        extra = h["Total Operational Cost $"].values - base.reindex(
            h["Switching Cost $/event"]).values
        axes[2].plot(x, extra, **style)
    for ax, t in zip(axes, ["Switching events", "Avg hourly risk reduction %",
                            "Operational cost above econ $"]):
        ax.set_xticks(range(len(costs)))
        ax.set_xticklabels([f"{c:g}" for c in costs])
        ax.set_xlabel("Switching cost $/event")
        ax.set_title(t)
        ax.grid(alpha=0.3)
    axes[2].set_yscale("symlog", linthresh=1e-3)
    axes[0].legend(fontsize=6, ncol=2)
    fig.suptitle(f"Exp4 {NAME.get(metric, metric)} day {day}: econ vs eps vs lex")
    fig.tight_layout()
    fig.savefig(OUT / "figures" / f"exp4_{metric}_d{day}.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", nargs="?", default="pilot", choices=list(STAGES))
    ap.add_argument("--costs", nargs="*", type=float, default=None)
    ap.add_argument("--deltas", nargs="*", type=float, default=None)
    ap.add_argument("--variants", nargs="*", default=None,
                    help=f"lex variants, from {list(LEX_VARIANTS)}")
    ap.add_argument("--no-baselines", action="store_true",
                    help="skip econ / eps rows")
    a = ap.parse_args(argv)

    costs = a.costs if a.costs else COSTS
    deltas = a.deltas if a.deltas is not None and len(a.deltas) else DELTAS
    variants = a.variants or (
        list(LEX_VARIANTS) if a.stage == "pilot" else EXPAND_VARIANTS)
    for v in variants:
        if v not in LEX_VARIANTS:
            raise SystemExit(f"unknown variant {v}; choose from {list(LEX_VARIANTS)}")

    plan = []
    for metric, days in STAGES[a.stage].items():
        for day in days:
            for sw in costs:
                if not a.no_baselines:
                    plan.append((metric, day, sw, "econ", None))
                    plan.append((metric, day, sw, "eps", None))
            for v in variants:
                for sw in costs:
                    for d in deltas:
                        plan.append((metric, day, sw, f"lex:{v}", d))

    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    paths = {n: OUT / f"{n}.csv" for n in ("runs", "hourly_topology", "oa_history")}
    frames = {n: (pd.read_csv(p) if p.exists() else pd.DataFrame())
              for n, p in paths.items()}
    done = set(frames["runs"]["Scenario Key"]) if not frames["runs"].empty else set()

    print(f"config.py dir : {R.PROJECT_ROOT}")
    print(f"risk csv      : {R.RISK_CSV}")
    print(f"output        : {OUT}")
    print(f"{a.stage}: {len(plan)} solves planned, "
          f"{sum(_key(*p) in done for p in plan)} already done")

    case_data = R.load_case24_data(case_file=R.CASE_FILE, time_step_minutes=60)
    rep_df = R.load_representative_profiles(
        file_path=R.REPRESENTATIVE_DAYS_FILE, sheet_name=R.REPRESENTATIVE_DAYS_SHEET)
    scores = {}
    for m in STAGES[a.stage]:
        _, scores[m] = R.load_qgis_risk_scores(
            risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
            consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)

    for i, p in enumerate(plan, 1):
        key = _key(*p)
        if key in done:
            continue
        metric, day, sw, approach, delta = p
        row, hrs, oa = _solve(case_data, rep_df, scores[metric], metric, day,
                              sw, approach, delta, OUT / "logs")
        for n, new in (("runs", [row]), ("hourly_topology", hrs), ("oa_history", oa)):
            if new:
                frames[n] = pd.concat([frames[n], pd.DataFrame(new)], ignore_index=True)
                frames[n].to_csv(paths[n], index=False)
        done.add(key)
        extra = ""
        if approach.startswith("lex:") and row["Feasible?"]:
            extra = (f" lex={row.get('lex_status')} proven={row.get('lex_proven_optimal')}"
                     f" budget_viol={row.get('lex_budget_violation_dollars', math.nan):+.2e}$"
                     f" maxvio={row.get('lex_max_vio', math.nan):.1e}")
        print(f"[{i}/{len(plan)}] {key}: {row['Solver Status']} "
              f"events={row.get('Switch Events')} R={row.get('Remaining Risk (share-h)', math.nan):.5f} "
              f"cost+={row.get('Cost Above Stage-1 Incumbent $', math.nan):+.4f}{extra} "
              f"({row['Wall Time s']:.1f}s)", flush=True)

    runs = frames["runs"]
    if runs.empty:
        return
    _agreement(runs).to_csv(OUT / "agreement.csv", index=False)
    for metric, days in STAGES["all"].items():
        for day in days:
            _summary_and_figure(runs, metric, day)
    print(f"done -> {OUT}")


if __name__ == "__main__":
    main()
