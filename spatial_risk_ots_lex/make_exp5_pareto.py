"""Pareto curves for the Exp5 tolerance diagnostic (epsilon vs lex).

Reads results_diag_switching/exp5_tolerance/runs_with_reference.csv and writes
  figures/pareto_tolerance_vs_risk.png   allowed cost tolerance delta vs remaining risk
  figures/pareto_realized_cost_vs_risk.png realized cost above Stage-1 vs risk above best
  pareto_points.csv                       the frontier points behind the first figure
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "results_diag_switching" / "exp5_tolerance"
FIG = OUT / "figures"

INK, MUTED, GRID, AXIS = "#1f1f1f", "#6b6b6b", "#e7e7e7", "#c2c2c2"
COLOR = {"epsilon": "#257de0", "lex": "#f47230"}
MARKER = {"epsilon": "o", "lex": "s"}
LABEL = {"epsilon": "ε (J1 + ε·R)", "lex": "lex (min R s.t. J1 ≤ J_ref + δ)"}
CASES = [("cum", 1), ("cum", 2), ("mean", 4), ("max", 1)]
COSTS = [0.0, 25.0]


def style(ax):
    ax.set_facecolor("white")
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8)


def main():
    d = pd.read_csv(OUT / "runs_with_reference.csv")
    d = d.sort_values("Delta $")
    rows = []

    fig, axes = plt.subplots(2, 4, figsize=(17, 8.2), sharex=True)
    for r, sw in enumerate(COSTS):
        for c, (metric, day) in enumerate(CASES):
            ax = axes[r, c]
            style(ax)
            sub = d[(d["Risk Metric"] == metric) & (d["RepDay"] == day)
                    & (d["Switching Cost $/event"] == sw)]
            best = sub["Final Remaining Risk"].min()
            ax.axhline(best, color=MUTED, linestyle=(0, (4, 3)), linewidth=1)
            ax.annotate("en iyi risk", (sub["Delta $"].max(), best), xytext=(0, -11),
                        textcoords="offset points", ha="right", fontsize=7.5, color=MUTED)
            for m in ("epsilon", "lex"):
                s = sub[sub["Method"] == m]
                x, y = s["Delta $"].to_numpy(), s["Final Remaining Risk"].to_numpy()
                # Pareto frontier: best risk achievable with tolerance <= delta
                front = pd.Series(y).cummin().to_numpy()
                off = 1.06 if m == "lex" else 1 / 1.06  # small x-offset so markers don't overlap
                ax.step(x, front, where="post", color=COLOR[m], linewidth=2, alpha=0.9)
                ax.scatter(x * off, y, s=64, marker=MARKER[m], color=COLOR[m],
                           edgecolor="white", linewidth=1.5, zorder=3, label=LABEL[m])
                for xi, yi, ev, fy in zip(x, y, s["Total Switch Events"], front):
                    rows.append(dict(Metric=metric, RepDay=day, SwitchingCost=sw, Method=m,
                                     Delta=xi, Risk=yi, FrontierRisk=fy, Events=ev,
                                     RiskAboveBest=yi - best, OnFrontier=yi <= fy + 1e-9))
            ax.set_xscale("log")
            ax.set_xticks([0.001, 0.01, 0.1, 1, 10])
            ax.set_xticklabels(["0.001", "0.01", "0.1", "1", "10"])
            span = sub["Final Remaining Risk"].max() - best
            pad = max(span * 0.15, 0.02)
            ax.set_ylim(best - pad, best + span + pad)
            ax.set_title(f"{metric.upper()} gün {day}  ·  sw = {sw:g} $/event",
                         fontsize=10, color=INK, loc="left")
            if c == 0:
                ax.set_ylabel("Kalan risk R (skor·saat)", fontsize=9, color=INK)
            if r == 1:
                ax.set_xlabel("İzin verilen maliyet toleransı δ ($, log)", fontsize=9, color=INK)

    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", ncol=2, frameon=False, fontsize=9)
    fig.suptitle("Exp5 – Tolerans–risk Pareto eğrisi (K=3, hedef %10). "
                 "Çizgi: δ'ya kadar ulaşılan en düşük risk (Pareto sınırı)",
                 x=0.01, ha="left", fontsize=11.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIG / "pareto_tolerance_vs_risk.png", dpi=200, facecolor="white")
    plt.close(fig)
    pd.DataFrame(rows).to_csv(OUT / "pareto_points.csv", index=False)

    # Realized cost vs risk: every point, to show the cost axis is degenerate
    fig, axes = plt.subplots(1, 4, figsize=(17, 4.4))
    for c, (metric, day) in enumerate(CASES):
        ax = axes[c]
        style(ax)
        sub = d[(d["Risk Metric"] == metric) & (d["RepDay"] == day)]
        best = sub.groupby("Switching Cost $/event")["Final Remaining Risk"].transform("min")
        for m in ("epsilon", "lex"):
            k = sub["Method"] == m
            ax.scatter(sub.loc[k, "Cost Above Stage-1 $"],
                       (sub.loc[k, "Final Remaining Risk"] - best[k]),
                       s=64, marker=MARKER[m], color=COLOR[m], edgecolor="white",
                       linewidth=1.5, alpha=0.85, label=LABEL[m], zorder=3)
        ax.axhline(0, color=MUTED, linestyle=(0, (4, 3)), linewidth=1)
        ax.set_title(f"{metric.upper()} gün {day} (sw 0 ve 25)", fontsize=10, color=INK, loc="left")
        ax.set_xlabel("Gerçekleşen maliyet − Stage-1 ($)", fontsize=9, color=INK)
        ax.ticklabel_format(axis="x", style="sci", scilimits=(-3, 3))
        if c == 0:
            ax.set_ylabel("En iyi riskin üstü (skor·saat)", fontsize=9, color=INK)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", ncol=2, frameon=False, fontsize=9)
    fig.suptitle("Gerçekleşen maliyet–risk: maliyet farkı ≤ 0.004 $ → Pareto sınırı tek noktaya (en iyi risk) çöküyor",
                 x=0.01, ha="left", fontsize=11.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(FIG / "pareto_realized_cost_vs_risk.png", dpi=200, facecolor="white")
    plt.close(fig)
    print("written:", FIG / "pareto_tolerance_vs_risk.png", FIG / "pareto_realized_cost_vs_risk.png")


if __name__ == "__main__":
    main()
