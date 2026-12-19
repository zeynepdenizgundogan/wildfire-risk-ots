"""Exp6: joint sensitivity of the epsilon Stage 2 to tolerance delta and switching cost.

Grid (target 10 %, K = 3, Stage 2 ON, epsilon method: eps = delta/24 $/risk-score-hour):
    cases  : cum d1, cum d2, max d1, mean d4   (same cases as Exp5)
    delta  : 0.01, 0.1, 1, 10   ($)
    sw     : 0, 0.001, 0.01, 0.1, 0.5, 1, 25   ($/event)
    -> 112 solves.

Uses the solve() of diag_common_eps.py (the Exp5 helper, epsilon only).
Each solve is appended as one line to solve_log.txt; runs.csv / hourly_topology.csv
are rewritten after every solve, and a rerun skips finished keys.
Epsilon rows of Exp5 with the same (case, sw, delta) are copied in at start
(column Source = exp5) instead of being solved again.

Outputs: results_diag_switching/exp6_eps_sw/
Production defaults are not touched.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))
import diag_common_eps as X5  # noqa: E402

R = X5.R
OUT = THIS_DIR / "results_diag_switching" / "exp6_eps_sw"
EXP5_RUNS = THIS_DIR / "results_diag_switching" / "exp5_tolerance" / "runs.csv"
CASES = [("cum", 1), ("cum", 2), ("max", 1), ("mean", 4)]  # mean (slow) last
DELTAS = [0.01, 0.1, 1.0, 10.0]
COSTS = [0.0, 0.001, 0.01, 0.1, 0.5, 1.0, 25.0]
METHOD = "epsilon"

INK, MUTED, GRID, AXIS = "#1f1f1f", "#6b6b6b", "#e7e7e7", "#c2c2c2"
DELTA_COLOR = dict(zip(DELTAS, ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]))
DELTA_MARK = dict(zip(DELTAS, ["o", "s", "^", "D"]))


def _style(ax):
    ax.set_facecolor("white")
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8)


def _sw_axis(ax):
    ax.set_xscale("symlog", linthresh=0.001)
    ax.set_xticks(COSTS)
    ax.set_xticklabels([f"{c:g}" for c in COSTS], fontsize=7.5)
    ax.set_xlim(-0.0003, 40)


def figures(ok: pd.DataFrame) -> None:
    fig_dir = OUT / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # line plots: metric vs sw, one line per delta
    for ycol, fname, ylab, title in [
        ("Total Switch Events", "events_vs_sw", "Günlük anahtarlama sayısı",
         "Anahtarlama sayısı – c_sw, her δ için ayrı çizgi (ε yöntemi)"),
        ("Risk Above Best", "risk_above_best_vs_sw", "En iyi riskin üstü (skor·saat)",
         "Kalan riskin aynı c_sw'deki en iyi riskten farkı (0 = en iyi risk)"),
        ("Final Remaining Risk", "risk_vs_sw", "Kalan risk R (skor·saat)",
         "Kalan risk – c_sw (ε yöntemi)"),
    ]:
        fig, axes = plt.subplots(1, len(CASES), figsize=(17, 4.6))
        for ax, (m, d) in zip(axes, CASES):
            _style(ax)
            for dl in DELTAS:
                g = ok[(ok["Risk Metric"] == m) & (ok.RepDay == d) & (ok["Delta $"] == dl)
                       ].sort_values("Switching Cost $/event")
                ax.plot(g["Switching Cost $/event"], g[ycol], color=DELTA_COLOR[dl],
                        marker=DELTA_MARK[dl], markersize=6, linewidth=2,
                        markeredgecolor="white", markeredgewidth=1.2, label=f"δ = {dl:g} $")
            _sw_axis(ax)
            ax.set_title(f"{m.upper()} gün {d}", fontsize=10, color=INK, loc="left")
            ax.set_xlabel("Anahtarlama maliyeti c_sw ($/event, symlog)", fontsize=9, color=INK)
        axes[0].set_ylabel(ylab, fontsize=9, color=INK)
        h, lab = axes[0].get_legend_handles_labels()
        fig.legend(h, lab, loc="upper right", ncol=4, frameon=False, fontsize=9)
        fig.suptitle(title, x=0.01, ha="left", fontsize=11.5, color=INK)
        fig.tight_layout(rect=(0, 0, 1, 0.9))
        fig.savefig(fig_dir / f"{fname}.png", dpi=200, facecolor="white")
        plt.close(fig)

    # heatmaps: delta x sw, value printed in each cell
    for ycol, fname, title, fmt in [
        ("Total Switch Events", "heatmap_events", "Anahtarlama sayısı (δ × c_sw)", "{:.0f}"),
        ("Risk Above Best", "heatmap_risk_above_best",
         "En iyi riskin üstü, skor·saat (δ × c_sw); 0 = en iyi risk", "{:.3f}"),
    ]:
        fig, axes = plt.subplots(1, len(CASES), figsize=(18, 3.6))
        for ax, (m, d) in zip(axes, CASES):
            g = ok[(ok["Risk Metric"] == m) & (ok.RepDay == d)]
            piv = g.pivot_table(index="Delta $", columns="Switching Cost $/event",
                                values=ycol).reindex(index=DELTAS, columns=COSTS)
            vals = piv.to_numpy(dtype=float)
            vmax = np.nanmax(vals) if np.isfinite(vals).any() and np.nanmax(vals) > 0 else 1
            ax.imshow(vals, cmap="Blues", vmin=0, vmax=vmax, aspect="auto")
            for i in range(vals.shape[0]):
                for j in range(vals.shape[1]):
                    v = vals[i, j]
                    if np.isnan(v):
                        continue
                    dark = v > 0.55 * vmax
                    ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=8,
                            color="white" if dark else INK)
            ax.set_xticks(range(len(COSTS)), [f"{c:g}" for c in COSTS], fontsize=8)
            ax.set_yticks(range(len(DELTAS)), [f"{x:g}" for x in DELTAS], fontsize=8)
            ax.set_xlabel("c_sw ($/event)", fontsize=9, color=INK)
            ax.set_title(f"{m.upper()} gün {d}", fontsize=10, color=INK, loc="left")
            for s in ax.spines.values():
                s.set_visible(False)
        axes[0].set_ylabel("δ ($)", fontsize=9, color=INK)
        fig.suptitle(title, x=0.01, ha="left", fontsize=11.5, color=INK)
        fig.tight_layout(rect=(0, 0, 1, 0.9))
        fig.savefig(fig_dir / f"{fname}.png", dpi=200, facecolor="white")
        plt.close(fig)


def seed_from_exp5(runs: pd.DataFrame) -> pd.DataFrame:
    if not EXP5_RUNS.exists():
        return runs
    e5 = pd.read_csv(EXP5_RUNS)
    e5 = e5[(e5.Method == METHOD) & e5["Delta $"].isin(DELTAS)
            & e5["Switching Cost $/event"].isin(COSTS)
            & e5.apply(lambda r: (r["Risk Metric"], r["RepDay"]) in CASES, axis=1)].copy()
    have = set(runs["Key"]) if not runs.empty else set()
    e5 = e5[~e5.Key.isin(have)]
    if e5.empty:
        return runs
    e5["Source"] = "exp5"
    print(f"seeded {len(e5)} epsilon solves from Exp5", flush=True)
    return pd.concat([runs, e5], ignore_index=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    runs_csv, hourly_csv, log_txt = OUT / "runs.csv", OUT / "hourly_topology.csv", OUT / "solve_log.txt"
    runs = pd.read_csv(runs_csv) if runs_csv.exists() else pd.DataFrame()
    hourly = pd.read_csv(hourly_csv) if hourly_csv.exists() else pd.DataFrame()

    if not args.report_only:
        runs = seed_from_exp5(runs)
        e5h = EXP5_RUNS.parent / "hourly_topology.csv"
        if e5h.exists():
            h5 = pd.read_csv(e5h)
            h5 = h5[h5.Key.isin(runs.Key) & ~h5.Key.isin(hourly.Key if not hourly.empty else [])]
            hourly = pd.concat([hourly, h5], ignore_index=True)
        runs.to_csv(runs_csv, index=False)
        hourly.to_csv(hourly_csv, index=False)
        done = set(runs["Key"]) if not runs.empty else set()

        case_data = X5.load_case24_data(case_file=X5.CASE_FILE, time_step_minutes=60)
        rep_df = X5.load_representative_profiles(file_path=X5.REPRESENTATIVE_DAYS_FILE,
                                                 sheet_name=X5.REPRESENTATIVE_DAYS_SHEET)
        scores = {m: R.load_qgis_risk_scores(
            risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
            consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)[1]
            for m in {c[0] for c in CASES}}
        plan = [(m, d, sw, dl) for (m, d) in CASES for sw in COSTS for dl in DELTAS]
        for n, (m, d, sw, dl) in enumerate(plan, 1):
            key = X5._key(METHOD, m, d, sw, dl)
            if key in done:
                continue
            row, hr = X5.solve(case_data, rep_df, scores, METHOD, m, d, sw, dl)
            row["Source"] = "exp6"
            line = f"[{n}/{len(plan)}] " + X5.log_line(row)
            print(line, flush=True)
            with open(log_txt, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            runs = pd.concat([runs, pd.DataFrame([row])], ignore_index=True)
            hourly = pd.concat([hourly, pd.DataFrame(hr)], ignore_index=True)
            runs.to_csv(runs_csv, index=False)
            hourly.to_csv(hourly_csv, index=False)

    ok = X5.summarize(runs)
    ok.to_csv(OUT / "runs_with_reference.csv", index=False)
    cols = ["Risk Metric", "RepDay", "Switching Cost $/event", "Delta $",
            "Selected Lines", "Total Switch Events", "Distinct Hourly Topologies",
            "Final Remaining Risk", "Risk Above Best", "Reaches Best Risk?",
            "Cost Above Stage-1 $", "Source"]
    ok[cols].sort_values(cols[:4]).to_csv(OUT / "summary.csv", index=False)
    for ycol, name in [("Total Switch Events", "pivot_events.csv"),
                       ("Risk Above Best", "pivot_risk_above_best.csv")]:
        ok.pivot_table(index=["Risk Metric", "RepDay", "Delta $"],
                       columns="Switching Cost $/event", values=ycol).to_csv(OUT / name)
    figures(ok)
    print("done ->", OUT)


if __name__ == "__main__":
    main()
