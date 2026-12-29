"""ε δ taraması, sw = 2000 $/event (ana deneylerin çalışma noktası).

Amaç: ε Stage 2'de (ε = δ/24 $/risk-saat) maliyeti Stage-1 optimumundan
ayırmadan riski en aza indiren δ aralığını bulmak, ana deneylerdeki
δ = 10 $'ın bu aralıkta olduğunu göstermek ve ε'un maliyetten ödün vermeye
başladığı üst sınırı ölçmek. Lex karşılığı: spatial_risk_ots_lex /
run_lex_delta_sweep_claude.py (l_delta_sweep).

Izgara (K = 3, τ = 10 %, sw = 2000):
    durumlar : CUME g1, CUME g2, MAX g1, MEAN g4   (MEAN yavaş, en sonda)
    δ        : 0 (Stage 2 kapalı), 0.01, 0.1, 1, 10, 100, 1 000, 10^4, 10^5 $
    -> 36 çözüm.

Çözüm fonksiyonu diag_common_eps.py ile aynıdır; tek fark δ = 0'da Stage 2'nin
kapatılmasıdır (lexicographic_tie_break=False). Model koduna dokunulmaz.
Her çözüm bitince solve_log.txt'ye bir satır eklenir, runs.csv /
hourly_topology.csv yeniden yazılır; yeniden koşu biten anahtarları atlar.

Çıktılar: results_diag_switching/exp7_delta_sw2000/
"""
from __future__ import annotations

import argparse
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

import diag_common_eps as X5  # noqa: E402

R = X5.R
OUT = THIS_DIR / "results_diag_switching" / "exp7_delta_sw2000"
CASES = [("cum", 1), ("cum", 2), ("max", 1), ("mean", 4)]  # mean (yavaş) en sonda
DELTAS = [0.0, 0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 1e4, 1e5]
SW = 2000.0
METHOD = "epsilon"
NAME = {"cum": "CUME", "mean": "MEAN", "max": "MAX"}

INK, MUTED, GRID, AXIS = "#1f1f1f", "#6b6b6b", "#e7e7e7", "#c2c2c2"
CASE_COLOR = {("cum", 1): "#1b64be", ("cum", 2): "#84b9f3",
              ("max", 1): "#f47230", ("mean", 4): "#2e9e5b"}
CASE_MARK = {("cum", 1): "o", ("cum", 2): "s", ("max", 1): "^", ("mean", 4): "D"}


def solve(case_data, rep_df, scores_by_metric, metric, day, delta):
    profile = X5.build_repday_profile(rep_df=rep_df, rep_day=day)
    load_profile = R.build_load_profile(profile, 1.0)
    stage2 = delta > 0
    name = f"exp7__{metric}__rd{day}__sw{SW:g}__delta{delta:g}"
    t0 = time.perf_counter()
    res, _, _ = R.run_model_for_case(
        case_data=case_data, load_profile=load_profile, metric=metric,
        k=X5.K, target=X5.TARGET, switching_cost=SW, scenario_name=name,
        lexicographic_tie_break=stage2,
        primary_cost_tolerance_dollars=(delta if stage2 else None),
        extra_model_kwargs={}, note=f"Exp7 eps delta sweep sw={SW:g}, delta={delta}",
    )
    wall = time.perf_counter() - t0
    row: dict[str, Any] = {
        "Key": X5._key(METHOD, metric, day, SW, delta), "Method": METHOD,
        "Risk Metric": metric, "RepDay": day, "Switching Cost $/event": SW,
        "Delta $": delta, "Stage 2": "açık" if stage2 else "kapalı",
        "Wall Time s": round(wall, 2),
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
        out = sorted((l for l in lines if z[l, h] == 0), key=X5._lnum)
        red = 100 * (1 - sum(scores[l] * z[l, h] for l in lines) / total)
        reds.append(red)
        hourly.append({"Key": row["Key"], "Risk Metric": metric, "RepDay": day,
                       "Delta $": delta, "Hour": h,
                       "Out-of-Service Lines": ",".join(out), "Risk Reduction %": red})
    s1 = float(res["stage1_primary_optimum"])
    final_cost = float(res["objective_cost"])
    diag = R.v5_diagnostic_columns(res)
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
    if "Stage-2 Tie-Break Proven Optimal?" in diag:
        row["Stage-2 Tie-Break Proven Optimal?"] = diag["Stage-2 Tie-Break Proven Optimal?"]
    return row, hourly


def log_line(row: dict[str, Any]) -> str:
    if not row["Feasible?"]:
        return f"{row['Key']} | FAILED status={row['Solver Status']} | wall={row['Wall Time s']}s"
    return (f"{row['Key']} | lines={row['Selected Lines'] or '-'} "
            f"| events={row['Total Switch Events']} | R={row['Final Remaining Risk']:.4f} "
            f"| minRed={row['Min Risk Reduction %']:.2f}% "
            f"| cost-S1={row['Cost Above Stage-1 $']:.4f}$ | status={row['Solver Status']} "
            f"| wall={row['Wall Time s']}s")


def _style(ax):
    ax.set_facecolor("white")
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8)


def figures(ok: pd.DataFrame) -> None:
    fig_dir = OUT / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    # δ = 0 (Stage 2 kapalı) log eksende 10^-3 konumunda gösterilir.
    x0 = 1e-3
    panels = [("Final Remaining Risk", "Kalan risk R (skor·saat)", False),
              ("Cost Above Stage-1 $", "Stage-1 üstü maliyet ($/gün)", True),
              ("Total Switch Events", "Anahtarlama olayı", False)]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    for ax, (col, lab, logy) in zip(axes, panels):
        for c in CASES:
            d = ok[(ok["Risk Metric"] == c[0]) & (ok.RepDay == c[1])].sort_values("Delta $")
            if d.empty:
                continue
            x = d["Delta $"].where(d["Delta $"] > 0, x0)
            y = d[col].clip(lower=1e-4) if logy else d[col]
            ax.plot(x, y, marker=CASE_MARK[c], color=CASE_COLOR[c], lw=1.4, ms=5,
                    label=f"{NAME[c[0]]} g{c[1]}")
        ax.set_xscale("log")
        if logy:
            ax.set_yscale("log")
            xs = [d for d in DELTAS if d > 0]
            ax.plot(xs, xs, ls=":", color=MUTED, lw=1, label="ek maliyet = δ")
        ax.axvline(10, color=AXIS, ls="--", lw=1)
        ax.set_xticks([x0] + [d for d in DELTAS if d > 0])
        ax.set_xticklabels(["0\n(S2 kapalı)"] + [f"{d:g}" for d in DELTAS if d > 0],
                           fontsize=7)
        ax.set_xlabel("δ ($)  —  kesikli çizgi: ana deneylerdeki δ = 10", color=INK, fontsize=8)
        ax.set_ylabel(lab, color=INK, fontsize=9)
        _style(ax)
    axes[0].legend(fontsize=8, frameon=False)
    axes[1].legend(fontsize=7, frameon=False, loc="upper left")
    fig.suptitle(f"ε δ taraması, sw = {SW:g} $/event (K = 3, τ = 10 %)", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(fig_dir / "delta_sweep_sw2000.png", dpi=200, facecolor="white")
    plt.close(fig)

    # Pareto: Stage-1 üstü maliyet vs kalan risk
    fig, axes = plt.subplots(1, len(CASES), figsize=(16, 3.8))
    for ax, c in zip(axes, CASES):
        d = ok[(ok["Risk Metric"] == c[0]) & (ok.RepDay == c[1])].sort_values("Delta $")
        if not d.empty:
            # Aynı (maliyet, risk) noktasına düşen δ'lar tek etikette: "δ = a–b"
            d = d.assign(_c=d["Cost Above Stage-1 $"].clip(lower=0).round(1),
                         _r=d["Final Remaining Risk"].round(4))
            g = (d.groupby(["_c", "_r"], sort=False)["Delta $"]
                 .agg(["min", "max"]).reset_index())
            ax.plot(g["_c"], g["_r"], marker=CASE_MARK[c], color=CASE_COLOR[c], lw=1.2, ms=6)
            for _, r in g.iterrows():
                lab = (f"δ = {r['min']:g}" if r["min"] == r["max"]
                       else f"δ = {r['min']:g}–{r['max']:g}")
                ax.annotate(lab, (r["_c"], r["_r"]), fontsize=7.5, color=MUTED,
                            xytext=(6, 4), textcoords="offset points")
        ax.set_xlim(-100, 2600)
        ax.set_title(f"{NAME[c[0]]} g{c[1]}", color=INK, fontsize=10)
        ax.set_xlabel("Stage-1 üstü maliyet ($/gün)", color=INK, fontsize=8)
        ax.set_ylabel("Kalan risk R", color=INK, fontsize=8)
        _style(ax)
    fig.suptitle("Pareto: maliyet–risk (nokta etiketleri δ, $)", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(fig_dir / "pareto_cost_risk_sw2000.png", dpi=200, facecolor="white")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    runs_csv, hourly_csv, log_txt = OUT / "runs.csv", OUT / "hourly_topology.csv", OUT / "solve_log.txt"
    runs = pd.read_csv(runs_csv) if runs_csv.exists() else pd.DataFrame()
    hourly = pd.read_csv(hourly_csv) if hourly_csv.exists() else pd.DataFrame()

    if not args.report_only:
        done = set(runs["Key"]) if not runs.empty else set()
        case_data = X5.load_case24_data(case_file=X5.CASE_FILE, time_step_minutes=60)
        rep_df = X5.load_representative_profiles(file_path=X5.REPRESENTATIVE_DAYS_FILE,
                                                 sheet_name=X5.REPRESENTATIVE_DAYS_SHEET)
        scores = {m: R.load_qgis_risk_scores(
            risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
            consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)[1]
            for m in {c[0] for c in CASES}}
        plan = [(m, d, dl) for (m, d) in CASES for dl in DELTAS]
        for n, (m, d, dl) in enumerate(plan, 1):
            key = X5._key(METHOD, m, d, SW, dl)
            if key in done:
                continue
            row, hr = solve(case_data, rep_df, scores, m, d, dl)
            line = f"[{n}/{len(plan)}] " + log_line(row)
            print(line, flush=True)
            with open(log_txt, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            runs = pd.concat([runs, pd.DataFrame([row])], ignore_index=True)
            hourly = pd.concat([hourly, pd.DataFrame(hr)], ignore_index=True)
            runs.to_csv(runs_csv, index=False)
            hourly.to_csv(hourly_csv, index=False)

    if runs.empty:
        print("çözüm yok")
        return
    ok = runs[runs["Feasible?"] == True].copy()  # noqa: E712
    best = ok.groupby(["Risk Metric", "RepDay"])["Final Remaining Risk"].transform("min")
    ok["Risk Above Best"] = ok["Final Remaining Risk"] - best
    ok.to_csv(OUT / "runs_with_reference.csv", index=False)
    cols = ["Risk Metric", "RepDay", "Delta $", "Stage 2", "Selected Lines",
            "Total Switch Events", "Final Remaining Risk", "Risk Above Best",
            "Min Risk Reduction %", "Cost Above Stage-1 $", "Solver Status", "Wall Time s"]
    ok[cols].sort_values(cols[:3]).to_csv(OUT / "summary.csv", index=False)
    figures(ok)
    print("done ->", OUT)


if __name__ == "__main__":
    main()
