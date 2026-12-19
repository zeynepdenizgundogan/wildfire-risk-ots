"""Shared solve/log helpers for the epsilon diagnostics (copy of the Exp5 runner, epsilon only).

Original Exp5 docstring follows.
Exp5: Stage-2 tolerance test, epsilon-weighted vs lexicographic.

Grid (target 10 %, K = 3, Stage 2 ON):
    cases  : cum d2, cum d1, mean d4, max d1
    delta  : 0.001, 0.01, 0.1, 1, 10  ($)
    sw     : 0, 25  ($/event)
    method : epsilon (eps = delta/24 $/risk-score-hour),
             lex     (min R  s.t.  J1 <= J_ref + delta, oa formulation)
    -> 80 solves.

Each solve is appended as one line to solve_log.txt the moment it finishes,
and runs.csv / hourly_topology.csv are rewritten after every solve, so an
interrupted run keeps everything solved so far (rerun skips finished keys).

Outputs: results_diag_switching/exp5_tolerance/
Production defaults are not touched.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))
os.environ.setdefault("RISK_OTS_STAGE2_MODE", "epsilon")  # lex is passed explicitly

import run_risk_constraint_experiments_claude as R  # noqa: E402
from config import (  # noqa: E402
    CASE_FILE, REPRESENTATIVE_DAYS_FILE, REPRESENTATIVE_DAYS_SHEET,
)
from src.case_loader import load_case24_data  # noqa: E402
from src.profiles import build_repday_profile, load_representative_profiles  # noqa: E402

OUT = THIS_DIR / "results_diag_switching" / "exp5_tolerance"
K = 3
TARGET = 0.10
CASES = [("cum", 2), ("cum", 1), ("mean", 4), ("max", 1)]
DELTAS = [0.001, 0.01, 0.1, 1.0, 10.0]
COSTS = [0.0, 25.0]
METHODS = ["epsilon"]


def _key(method, metric, day, sw, delta):
    return f"{method}|{metric}|d{day}|sw{sw:g}|delta{delta:g}"


def _lnum(s: str):
    return int(s[1:]) if s[1:].isdigit() else s


def solve(case_data, rep_df, scores_by_metric, method, metric, day, sw, delta):
    profile = build_repday_profile(rep_df=rep_df, rep_day=day)
    load_profile = R.build_load_profile(profile, 1.0)
    extra: dict[str, Any] = {}
    tol = None
    if method != "epsilon":
        raise ValueError("epsilon folder: only method='epsilon' is available")
    tol = delta
    name = f"exp5__{method}__{metric}__rd{day}__sw{sw:g}__delta{delta:g}"
    t0 = time.perf_counter()
    res, _, _ = R.run_model_for_case(
        case_data=case_data, load_profile=load_profile, metric=metric,
        k=K, target=TARGET, switching_cost=sw, scenario_name=name,
        lexicographic_tie_break=True, primary_cost_tolerance_dollars=tol,
        extra_model_kwargs=extra, note=f"Exp5 tolerance: {method}, delta={delta}",
    )
    wall = time.perf_counter() - t0
    row: dict[str, Any] = {
        "Key": _key(method, metric, day, sw, delta), "Method": method,
        "Risk Metric": metric, "RepDay": day, "Switching Cost $/event": sw,
        "Delta $": delta, "Wall Time s": round(wall, 2),
        "Feasible?": bool(res.get("feasible", False)),
        "Solver Status": str(res.get("status_name", res.get("status", ""))),
    }
    if not row["Feasible?"]:
        row.update(R.failure_columns(res))
        return row, []
    scores = scores_by_metric[metric]
    total = sum(scores.values())
    lines = list(case_data["lines"])
    hours = sorted(load_profile)
    z = res["z_values"]
    hourly, reds = [], []
    for h in hours:
        out = sorted((l for l in lines if z[l, h] == 0), key=_lnum)
        red = 100 * (1 - sum(scores[l] * z[l, h] for l in lines) / total)
        reds.append(red)
        hourly.append({"Key": row["Key"], "Method": method, "Risk Metric": metric,
                       "RepDay": day, "Switching Cost $/event": sw, "Delta $": delta,
                       "Hour": h, "Out-of-Service Lines": ",".join(out),
                       "Risk Reduction %": red})
    diag = R.v5_diagnostic_columns(res)
    s1 = float(res["stage1_primary_optimum"])
    final_cost = float(res["objective_cost"])
    row.update({
        "Selected Lines": ",".join(res["final_selected_lines"]),
        "Selected Line Hours": ";".join(
            f"{l}:{n}" for l, n in res["final_selected_line_hours"].items()),
        "Stage-1 Selected Lines": ",".join(res["stage1_selected_lines"]),
        "Total Switch Events": int(sum(res["switch_values"].values())),
        "Distinct Hourly Topologies": len({r["Out-of-Service Lines"] for r in hourly}),
        "Final Remaining Risk": float(res["final_remaining_risk_objective"]),
        "Min Risk Reduction %": min(reds),
        "Avg Risk Reduction %": sum(reds) / len(reds),
        "Production Cost $": float(res["production_cost"]),
        "Total Objective $": final_cost,
        "Stage-1 Objective $": s1,
        "Cost Above Stage-1 $": final_cost - s1,
        "Tie-Break Changed Topology?": bool(res["tie_break_changed_topology"]),
        "Stage-2 Risk Weight": float(res.get("stage2_risk_weight_dollars", float("nan"))),
    })
    for c in ["Stage-2 Tie-Break Proven Optimal?", "Lex Stage-2 Status", "Lex Budget $",
              "Lex Budget Violation $", "Lex Budget Satisfied?", "Lex Risk Gap",
              "Lex OA Iterations", "Lex Stage-2 Runtime s"]:
        if c in diag:
            row[c] = diag[c]
    return row, hourly


def log_line(row: dict[str, Any]) -> str:
    if not row["Feasible?"]:
        return f"{row['Key']} | FAILED status={row['Solver Status']} | wall={row['Wall Time s']}s"
    extra = ""
    if row["Method"] == "lex":
        extra = (f" | lex={row.get('Lex Stage-2 Status')} "
                 f"budget_ok={row.get('Lex Budget Satisfied?')}")
    return (f"{row['Key']} | lines={row['Selected Lines'] or '-'} "
            f"| events={row['Total Switch Events']} "
            f"| topologies={row['Distinct Hourly Topologies']} "
            f"| R={row['Final Remaining Risk']:.4f} "
            f"| minRed={row['Min Risk Reduction %']:.2f}% "
            f"| cost-S1={row['Cost Above Stage-1 $']:.4f}$ "
            f"| stage1={row['Stage-1 Selected Lines'] or '-'}{extra} "
            f"| wall={row['Wall Time s']}s")


def summarize(runs: pd.DataFrame) -> pd.DataFrame:
    ok = runs[runs["Feasible?"] == True].copy()  # noqa: E712
    best = ok.groupby(["Risk Metric", "RepDay", "Switching Cost $/event"])[
        "Final Remaining Risk"].transform("min")
    ok["Risk Above Best"] = ok["Final Remaining Risk"] - best
    ok["Reaches Best Risk?"] = ok["Risk Above Best"] <= 1e-6
    return ok


def figures(ok: pd.DataFrame) -> None:
    fig_dir = OUT / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    for ycol, fname, ylab in [
        ("Total Switch Events", "events_vs_delta", "Switch events per day"),
        ("Final Remaining Risk", "risk_vs_delta", "Remaining risk (score-hours)"),
        ("Cost Above Stage-1 $", "cost_vs_delta", "Final cost - Stage-1 cost ($)"),
    ]:
        fig, axes = plt.subplots(len(CASES), len(COSTS), figsize=(10, 3 * len(CASES)),
                                 squeeze=False, sharex=True)
        for i, (m, d) in enumerate(CASES):
            for j, sw in enumerate(COSTS):
                ax = axes[i][j]
                for meth, col, mk in [("epsilon", "#2a78d6", "o"), ("lex", "#eb6834", "s")]:
                    g = ok[(ok["Risk Metric"] == m) & (ok.RepDay == d)
                           & (ok["Switching Cost $/event"] == sw) & (ok.Method == meth)
                           ].sort_values("Delta $")
                    ax.plot(g["Delta $"], g[ycol], marker=mk, color=col, label=meth)
                ax.set_xscale("log")
                ax.set_title(f"{m.upper()} day {d}, sw={sw:g} $", fontsize=10)
                ax.grid(alpha=0.3)
                if j == 0:
                    ax.set_ylabel(ylab, fontsize=9)
                if i == len(CASES) - 1:
                    ax.set_xlabel("Tolerance delta ($)")
        axes[0][0].legend()
        fig.tight_layout()
        fig.savefig(fig_dir / f"{fname}.png", dpi=150)
        plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    runs_csv, hourly_csv, log_txt = OUT / "runs.csv", OUT / "hourly_topology.csv", OUT / "solve_log.txt"
    runs = pd.read_csv(runs_csv) if runs_csv.exists() else pd.DataFrame()
    hourly = pd.read_csv(hourly_csv) if hourly_csv.exists() else pd.DataFrame()
    done = set(runs["Key"]) if not runs.empty else set()

    if not args.report_only:
        case_data = load_case24_data(case_file=CASE_FILE, time_step_minutes=60)
        rep_df = load_representative_profiles(file_path=REPRESENTATIVE_DAYS_FILE,
                                              sheet_name=REPRESENTATIVE_DAYS_SHEET)
        scores = {m: R.load_qgis_risk_scores(
            risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
            consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)[1]
            for m in {c[0] for c in CASES}}
        plan = [(meth, m, d, sw, dl) for (m, d) in CASES for sw in COSTS
                for dl in DELTAS for meth in METHODS]
        for n, (meth, m, d, sw, dl) in enumerate(plan, 1):
            key = _key(meth, m, d, sw, dl)
            if key in done:
                continue
            row, hr = solve(case_data, rep_df, scores, meth, m, d, sw, dl)
            line = f"[{n}/{len(plan)}] " + log_line(row)
            print(line, flush=True)
            with open(log_txt, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            runs = pd.concat([runs, pd.DataFrame([row])], ignore_index=True)
            hourly = pd.concat([hourly, pd.DataFrame(hr)], ignore_index=True)
            runs.to_csv(runs_csv, index=False)
            hourly.to_csv(hourly_csv, index=False)

    ok = summarize(runs)
    ok.to_csv(OUT / "runs_with_reference.csv", index=False)
    cols = ["Risk Metric", "RepDay", "Switching Cost $/event", "Delta $", "Method",
            "Selected Lines", "Total Switch Events", "Final Remaining Risk",
            "Risk Above Best", "Reaches Best Risk?", "Cost Above Stage-1 $"]
    ok[cols].sort_values(cols[:5]).to_csv(OUT / "summary.csv", index=False)
    figures(ok)
    print("done ->", OUT)


if __name__ == "__main__":
    raise SystemExit("Helper module; run run_eps_sw_sensitivity.py instead.")
