from __future__ import annotations

"""Figures A-E for the wildfire risk-constrained RTS-24 study.

Inputs (edit the paths below if your folders differ):
    RESULTS_DIR/all_runs.csv, all_line_status.csv   <- 00_master of the "full" run
    RISK_CSV                                        <- QGIS line risk table
    BUS_XY, COAST                                   <- map geometry (figure D)

Outputs: FIG_DIR/fig_A..fig_E as .png (300 dpi) and .pdf

Figure E needs gurobipy (a 38-binary MILP per point; no dispatch involved).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.patches import Polygon as MplPolygon  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
RESULTS_DIR = THIS_DIR / "results_full"
RISK_CSV = THIS_DIR / "inputs" / "region1_branches_risk_finall.csv"
BUS_XY = THIS_DIR / "inputs" / "bus_xy_istanbul_reconstructed.csv"
COAST = THIS_DIR / "inputs" / "coast_istanbul_utm35.json"
K_RESULTS_DIR = THIS_DIR / "results_k"     # k_sensitivity folder (figure F, optional)
GAP_RESULTS_DIR = THIS_DIR / "results_gap"  # optimality_gap_analysis folder (figure G)
SW_RESULTS_DIR = THIS_DIR / "results_switching"  # switching_cost_sensitivity folder (figure H)
STRESS_RESULTS_DIR = THIS_DIR / "results_stress"  # 00_master of the "stress" run (figure I)
ROBUST_RESULTS_DIR = THIS_DIR / "results_robust"  # 00_master of the "robust" run (4th row of figure C)
FIG_DIR = THIS_DIR / "figures"

TARGET = 10.0          # % target used in figures C, D, E
K_BASE = 3
K_VALUES = [1, 2, 3, 4, 5, 6, 8]

METRICS = ["cum", "mean", "max"]
METRIC_COLUMN = {"cum": "risk_cum_km", "mean": "bres_mean", "max": "bres_max"}
# Display name of each metric in every figure (data keys stay cum/mean/max).
NAME = {"cum": "CUME", "mean": "MEAN", "max": "MAX"}
METRIC_LABEL = {
    "cum": "CUME  (cumulative: risk integrated along the line)",
    "mean": "MEAN  (average risk along the line)",
    "max": "MAX  (worst cell on the line)",
}
# Fixed colour per metric in every figure (validated colour-blind safe trio).
COLOR = {"cum": "#2a78d6", "mean": "#eb6834", "max": "#1baf7a"}
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, SURFACE = "#e1e0d9", "#c3c2b7", "#fcfcfb"
HIGHLIGHT = "#d03b3b"
SEQ = LinearSegmentedColormap.from_list(
    "seq_blue", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
)
DIV = LinearSegmentedColormap.from_list(
    "div", ["#d03b3b", "#f3b7b1", "#f0efec", "#9ec5f4", "#256abf"]
)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "legend.frameon": False,
})


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def load() -> dict:
    runs = pd.read_csv(RESULTS_DIR / "all_runs.csv")
    lines = pd.read_csv(RESULTS_DIR / "all_line_status.csv")
    risk = pd.read_csv(RISK_CSV)

    topo = (
        lines.drop_duplicates("Line")[["Line", "From", "To"]]
        .reset_index(drop=True)
    )
    if len(topo) != len(risk):
        raise ValueError("Line count differs between results and risk CSV.")
    # Same positional mapping + endpoint check as the runner.
    for (_, t), (_, r) in zip(topo.iterrows(), risk.iterrows()):
        a = {int(t["From"]), int(t["To"])}
        b = {int(r["From_Bus"]) - 100, int(r["To_Bus"]) - 100}
        if a != b:
            raise ValueError(f"Endpoint mismatch at {t['Line']} / {r['UID']}")

    share = pd.DataFrame({"Line": topo["Line"]})
    for m in METRICS:
        v = risk[METRIC_COLUMN[m]].astype(float).to_numpy()
        share[m] = v / v.sum()
    share = share.set_index("Line")

    sweep = runs[
        (runs["Experiment"] == "risk_target_sweep") & (runs["Feasible?"] == True)  # noqa: E712
    ].copy()
    return {"runs": runs, "sweep": sweep, "lines": lines, "topo": topo,
            "share": share, "risk": risk}


def _wavg(x: pd.Series, w: pd.Series) -> float:
    return float((x * w).sum() / w.sum())


def _save(fig, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print("saved", FIG_DIR / f"{name}.png")


# ----------------------------------------------------------------------------
# A - risk share per line, three metrics
# ----------------------------------------------------------------------------
def fig_a(d: dict) -> None:
    share = d["share"]
    order = share["cum"].sort_values(ascending=False).index.tolist()
    n = len(order)
    fig, axes = plt.subplots(3, 1, figsize=(9.2, 6.4), sharex=True, sharey=True)
    for ax, m in zip(axes, METRICS):
        v = 100 * share.loc[order, m].to_numpy()
        ax.bar(range(n), v, width=0.72, color=COLOR[m], linewidth=0)
        ax.axhline(100 / n, color=INK2, linewidth=0.9, linestyle=(0, (4, 3)))
        top3 = np.sort(100 * share[m].to_numpy())[::-1][:3].sum()
        ax.set_title(METRIC_LABEL[m])
        ax.text(
            0.995, 0.86,
            f"top 3 lines hold {top3:.1f}% · largest {v.max():.1f}% · "
            f"smallest {v.min():.2f}%",
            transform=ax.transAxes, ha="right", va="top", color=INK2, fontsize=8.5,
        )
        ax.set_ylabel("Share of system risk (%)")
        ax.grid(axis="x", visible=False)
        ax.set_xlim(-0.7, n - 0.3)
    axes[0].text(
        n - 0.4, 100 / n + 0.25, f"equal share = {100 / n:.2f}%",
        ha="right", va="bottom", color=INK2, fontsize=8,
    )
    axes[-1].set_xticks(range(n))
    axes[-1].set_xticklabels(order, rotation=90, fontsize=7.5)
    axes[-1].set_xlabel("Line (same order in all panels: sorted by CUME share)")
    fig.suptitle(
        "CUME concentrates risk on a few long lines; MEAN and MAX spread it almost evenly",
        x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    _save(fig, "fig_A_risk_share_by_line")


# ----------------------------------------------------------------------------
# B - cost vs achieved risk reduction
# ----------------------------------------------------------------------------
def fig_b(d: dict) -> None:
    s = d["sweep"]
    s = s[s["Risk Reduction Target %"] > 0].copy()
    sw = float(s["Switching Cost $/event"].iloc[0])
    ymax = 1.08 * s["Delta Objective vs All-On $/day"].max()
    xmax = 1.12 * s["Minimum Achieved Risk Reduction %"].max()

    fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.5), sharey=True, sharex=True)
    for ax, m in zip(axes, METRICS):
        g = s[s["Risk Metric"] == m]
        for k in (1, 2, 3):
            ax.axhline(k * sw, color=AXIS, linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
            ax.text(
                xmax * 0.012, k * sw + ymax * 0.008,
                f"{k} line{'s' if k > 1 else ''}",
                ha="left", va="bottom", fontsize=7.5, color=MUTED,
            )
        # one dot per distinct (day, solution)
        pts = g.drop_duplicates(["RepDay", "Selected Lines"])
        ax.scatter(
            pts["Minimum Achieved Risk Reduction %"],
            pts["Delta Objective vs All-On $/day"],
            s=46, color=COLOR[m], edgecolor=SURFACE, linewidth=1.2, zorder=3,
            label="one representative day",
        )
        # weighted average per target
        avg = g.groupby("Risk Reduction Target %").apply(
            lambda t: pd.Series({
                "x": _wavg(t["Minimum Achieved Risk Reduction %"], t["Weight"]),
                "y": _wavg(t["Delta Objective vs All-On $/day"], t["Weight"]),
            }),
            include_groups=False,
        ).reset_index()
        ax.plot(avg["x"], avg["y"], color=INK, linewidth=1.4, zorder=4)
        ax.scatter(
            avg["x"], avg["y"], marker="D", s=30, color=INK,
            edgecolor=SURFACE, linewidth=1.0, zorder=5,
            label="year-weighted average (label = target)",
        )
        for i, (_, r) in enumerate(avg.iterrows()):
            above = i % 2 == 0          # alternate sides so labels do not collide
            ax.annotate(
                f"{r['Risk Reduction Target %']:g}%", (r["x"], r["y"]),
                xytext=(-5, 6) if above else (6, -6), textcoords="offset points",
                ha="right" if above else "left",
                va="bottom" if above else "top", fontsize=7.5, color=INK,
            )
        # call out the costly day
        worst = pts.loc[pts["Redispatch Cost vs All-On $/day"].idxmax()]
        if worst["Redispatch Cost vs All-On $/day"] > 500:
            ax.annotate(
                f"day {int(worst['RepDay'])}: +{worst['Redispatch Cost vs All-On $/day']:,.0f} $"
                f"\nredispatch ({worst['Selected Lines']} out)",
                (worst["Minimum Achieved Risk Reduction %"],
                 worst["Delta Objective vs All-On $/day"]),
                xytext=(-10, -4), textcoords="offset points",
                ha="right", va="top", fontsize=8, color=INK2,
            )
        ax.set_title(NAME[m])
        ax.set_xlim(0, xmax)
        ax.set_ylim(0, ymax)
        ax.set_xlabel("Achieved risk reduction, every hour (%)")
    axes[0].set_ylabel("Cost increase vs. all lines in service ($/day)")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    axes[0].plot([], [], color=AXIS, linewidth=0.9, linestyle=(0, (4, 3)),
                 label="switching cost only (no redispatch)")
    axes[0].legend(loc="upper left", fontsize=8, handletextpad=0.4)
    fig.suptitle(
        f"Cost of risk reduction is mostly switching ({sw:,.0f} $/event); "
        "redispatch appears only when l12/l13 is out on loaded days",
        x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    _save(fig, "fig_B_cost_vs_risk_reduction")


# ----------------------------------------------------------------------------
# C - cross-metric evaluation
# ----------------------------------------------------------------------------
def _reduction(selected: str, share: pd.Series) -> float:
    if not isinstance(selected, str) or not selected:
        return 0.0
    return 100 * float(share.loc[selected.split(",")].sum())


def fig_c(d: dict) -> None:
    s = d["sweep"]
    s = s[(s["Risk Reduction Target %"] == TARGET) & (s["K"] == K_BASE)]
    matrix = np.zeros((3, 3))
    row_text = []
    for i, m_opt in enumerate(METRICS):
        g = s[s["Risk Metric"] == m_opt]
        # Topologies are static over the day in these runs; guard that.
        if (g["Distinct Hourly Topologies"] != 1).any():
            raise ValueError("Figure C assumes one topology per day.")
        for j, m_eval in enumerate(METRICS):
            vals = g["Selected Lines"].map(
                lambda sel: _reduction(sel, d["share"][m_eval])
            )
            matrix[i, j] = _wavg(vals, g["Weight"])
        row_text.append(
            f"{NAME[m_opt]}\n{_wavg(g['Selected Line Count'], g['Weight']):.0f} lines · "
            f"+{_wavg(g['Delta Objective vs All-On $/day'], g['Weight']):,.0f} $/day"
        )

    # Optional 4th row: all three metrics enforced together ("robust" mode).
    robust_file = ROBUST_RESULTS_DIR / "all_runs.csv"
    if robust_file.exists():
        rb = pd.read_csv(robust_file)
        rb = rb[
            (rb["Experiment"] == "risk_target_sweep") & (rb["Feasible?"] == True)  # noqa: E712
            & (rb["Robust?"] == True) & (rb["Risk Reduction Target %"] == TARGET)  # noqa: E712
            & (rb["K"] == K_BASE)
        ]
        if not rb.empty:
            row = [
                _wavg(rb["Selected Lines"].map(lambda sel: _reduction(sel, d["share"][m])), rb["Weight"])
                for m in METRICS
            ]
            matrix = np.vstack([matrix, row])
            row_text.append(
                f"ALL THREE together\n{_wavg(rb['Selected Line Count'], rb['Weight']):.0f} lines · "
                f"+{_wavg(rb['Delta Objective vs All-On $/day'], rb['Weight']):,.0f} $/day"
            )
    n_rows = matrix.shape[0]

    fig, ax = plt.subplots(figsize=(6.9, 4.3 + 1.05 * (n_rows - 3)))
    span = max(TARGET - matrix.min(), matrix.max() - TARGET)
    norm = TwoSlopeNorm(vmin=TARGET - span, vcenter=TARGET, vmax=TARGET + span)
    ax.imshow(matrix, cmap=DIV, norm=norm, aspect="auto")
    for i in range(n_rows):
        for j in range(3):
            v = matrix[i, j]
            dark = abs(v - TARGET) > 0.62 * span
            ax.text(
                j, i - 0.08, f"{v:.1f}%", ha="center", va="center",
                fontsize=14, fontweight="bold", color="#ffffff" if dark else INK,
            )
            ax.text(
                j, i + 0.26,
                "meets target" if v >= TARGET else "misses target",
                ha="center", va="center", fontsize=8,
                color="#ffffff" if dark else INK2,
            )
    ax.set_xticks(range(3))
    ax.set_xticklabels([NAME[m] for m in METRICS])
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels(row_text)
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xlabel("Risk reduction measured with …", labelpad=8)
    ax.set_ylabel("Lines chosen by optimising …")
    ax.grid(False)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    # white gaps between cells
    ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n_rows, 1), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=3)
    ax.tick_params(which="minor", length=0)
    fig.suptitle(
        f"Lines chosen with CUME miss the {TARGET:g}% target under MEAN and MAX;\n"
        "lines chosen with MEAN or MAX meet it under all three"
        + ("" if n_rows == 3 else ", at the same cost as enforcing all three"),
        x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, 0.01,
        f"Target {TARGET:g}%, K = {K_BASE}. Year-weighted over the five representative days. "
        "Blue = above target, red = below.",
        fontsize=7.5, color=MUTED, ha="left",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    _save(fig, "fig_C_cross_metric_matrix")


# ----------------------------------------------------------------------------
# D - map of de-energised lines
# ----------------------------------------------------------------------------
def _draw_land(ax) -> None:
    geo = json.loads(COAST.read_text())
    polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
    for poly in polys:
        ax.add_patch(MplPolygon(
            np.asarray(poly[0]) / 1000.0, closed=True,
            facecolor="#f0efec", edgecolor=AXIS, linewidth=0.6, zorder=0,
        ))


# Label position per de-energised line: (fraction along the line from its
# "From" bus, offset in points, horizontal alignment). Lines not listed use
# the default (middle, above). Tune here if another run selects other lines.
LABEL_PLACEMENT = {
    "l12": (0.5, (-16, 16), "center"),
    "l13": (0.5, (-16, 16), "center"),
    "l18": (0.72, (12, 0), "left"),
    "l20": (0.72, (12, 0), "left"),
    "l21": (0.55, (12, 4), "left"),
    "l22": (0.55, (8, 12), "left"),
    "l31": (0.5, (-6, 14), "right"),
}


def _bus_labels(bus: pd.DataFrame) -> list[tuple[str, tuple[float, float]]]:
    """Bus numbers, merging buses closer than 1.5 km into one label."""
    xy = bus[["x_utm35", "y_utm35"]].to_numpy() / 1000.0
    ids = bus.index.to_list()
    used: set[int] = set()
    out = []
    for i, b in enumerate(ids):
        if b in used:
            continue
        close = [ids[j] for j in range(len(ids))
                 if np.hypot(*(xy[j] - xy[i])) < 1.5 and ids[j] not in used]
        used.update(close)
        close = sorted(close)
        name = (
            f"{close[0]}–{close[-1]}"
            if len(close) > 2 and close[-1] - close[0] == len(close) - 1
            else ", ".join(str(c) for c in close)
        )
        out.append((name, tuple(xy[i])))
    return out


def fig_d(d: dict) -> None:
    bus = pd.read_csv(BUS_XY).set_index("Bus")
    topo, share = d["topo"], d["share"]
    s = d["sweep"]
    s = s[(s["Risk Reduction Target %"] == TARGET) & (s["K"] == K_BASE)]
    seg = {
        r["Line"]: np.array([
            [bus.loc[r["From"], "x_utm35"], bus.loc[r["From"], "y_utm35"]],
            [bus.loc[r["To"], "x_utm35"], bus.loc[r["To"], "y_utm35"]],
        ]) / 1000.0
        for _, r in topo.iterrows()
    }
    vmax = 100 * share[METRICS].to_numpy().max()
    # buses closer than 1.5 km (same substation) count as one corridor end
    cluster_of: dict[int, int] = {}
    for b in bus.index:
        for c in bus.index:
            if np.hypot(bus.loc[b, "x_utm35"] - bus.loc[c, "x_utm35"],
                        bus.loc[b, "y_utm35"] - bus.loc[c, "y_utm35"]) < 1500:
                cluster_of[int(b)] = cluster_of.get(int(c), int(c))
                break

    fig, axes = plt.subplots(3, 1, figsize=(8.6, 12.4), sharex=True, sharey=True)
    for ax, m in zip(axes, METRICS):
        _draw_land(ax)
        order = share[m].sort_values().index
        lc = LineCollection(
            [seg[l] for l in order],
            array=100 * share.loc[order, m].to_numpy(),
            cmap=SEQ, clim=(0, vmax), linewidths=2.4, capstyle="round", zorder=2,
        )
        ax.add_collection(lc)
        ax.scatter(
            bus["x_utm35"] / 1000, bus["y_utm35"] / 1000, s=14,
            color=SURFACE, edgecolor=INK2, linewidth=0.8, zorder=4,
        )

        g = s[s["Risk Metric"] == m]
        wsum = g["Weight"].sum()
        freq: dict[str, float] = {}
        for _, r in g.iterrows():
            for l in str(r["Selected Lines"]).split(","):
                freq[l] = freq.get(l, 0.0) + r["Weight"] / wsum
        # Lines that share (almost) the same corridor get ONE label, e.g.
        # l12/l13 both leave bus 8 for the 9-12 substation.
        groups: dict[tuple, list[str]] = {}
        for l in freq:
            row = topo.set_index("Line").loc[l]
            ends = sorted((cluster_of[int(row["From"])], cluster_of[int(row["To"])]))
            groups.setdefault(tuple(ends), []).append(l)
        for members in groups.values():
            p = seg[members[0]]
            ax.plot(p[:, 0], p[:, 1], color=SURFACE, linewidth=7.5,
                    solid_capstyle="round", zorder=5)
            ax.plot(p[:, 0], p[:, 1], color=HIGHLIGHT, linewidth=4.2,
                    solid_capstyle="round", zorder=6)
            members = sorted(members, key=lambda l: int(l[1:]))
            frac, offset, ha = LABEL_PLACEMENT.get(members[0], (0.5, (0, 13), "center"))
            anchor = p[0] + frac * (p[1] - p[0])
            ax.annotate(
                "\n".join(f"{l}  {100 * freq[l]:.0f}% of days" for l in members),
                anchor, xytext=offset, textcoords="offset points",
                ha=ha, va="center", fontsize=8.5, fontweight="bold", color=INK,
                bbox=dict(boxstyle="round,pad=0.25", fc=SURFACE, ec="none", alpha=0.92),
                zorder=7,
            )
        for names, xy in _bus_labels(bus):
            ax.annotate(names, xy, xytext=(4, 4), textcoords="offset points",
                        fontsize=6.5, color=MUTED, zorder=4)
        ax.text(650, 4533.2, "Sea of Marmara", fontsize=7.5, color=MUTED, style="italic")
        ax.text(671.3, 4558.6, "Bosphorus", fontsize=7.5, color=MUTED, style="italic",
                rotation=62, ha="center", va="center")
        ax.set_title(f"{NAME[m]} – lines taken out to cut risk by {TARGET:g}%")
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xlim(644, 724)
        ax.set_ylim(4530.5, 4573.5)
        ax.set_ylabel("Northing (km, UTM 35N)")
        cb = fig.colorbar(lc, ax=ax, fraction=0.025, pad=0.015)
        cb.set_label(f"Line share of system risk, {NAME[m]} (%)", color=INK2)
        cb.outline.set_visible(False)
    axes[-1].set_xlabel("Easting (km, UTM 35N)")
    axes[0].plot([], [], color=HIGHLIGHT, linewidth=4.2, label="de-energised (label: share of the year)")
    axes[0].legend(loc="lower right", fontsize=8.5)
    fig.suptitle(
        "Each metric de-energises a different part of the network",
        x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, 0.005,
        f"Target {TARGET:g}%, K = {K_BASE}. Bus positions reconstructed from RTS-GMLC coordinates "
        "(scale 0.23, rotated 157°); coastline is Natural Earth 1:10m. Grey numbers are buses.",
        fontsize=7.5, color=MUTED, ha="left",
    )
    fig.tight_layout(rect=(0, 0.015, 1, 0.975))
    _save(fig, "fig_D_map_selected_lines")


# ----------------------------------------------------------------------------
# E - reachable risk reduction vs K
# ----------------------------------------------------------------------------
def _max_reduction(topo: pd.DataFrame, share: pd.Series, k: int) -> float:
    """Largest risk share removable with <= k lines out, network connected."""
    import gurobipy as gp
    from gurobipy import GRB

    buses = sorted(set(topo["From"]) | set(topo["To"]))
    n = len(buses)
    model = gp.Model()
    model.Params.OutputFlag = 0
    ids = topo["Line"].tolist()
    z = model.addVars(ids, vtype=GRB.BINARY)
    f = model.addVars(ids, lb=-(n - 1), ub=n - 1)
    for l in ids:
        model.addConstr(f[l] <= (n - 1) * z[l])
        model.addConstr(f[l] >= -(n - 1) * z[l])
    for b in buses:
        out = gp.quicksum(f[r["Line"]] for _, r in topo.iterrows() if r["From"] == b)
        inc = gp.quicksum(f[r["Line"]] for _, r in topo.iterrows() if r["To"] == b)
        model.addConstr(out - inc == (n - 1 if b == buses[0] else -1))
    model.addConstr(gp.quicksum(1 - z[l] for l in ids) <= k)
    model.setObjective(
        gp.quicksum(float(share[l]) * (1 - z[l]) for l in ids), GRB.MAXIMIZE
    )
    model.optimize()
    return 100 * float(model.ObjVal)


def fig_e(d: dict) -> None:
    rows = [
        {"metric": m, "K": k, "max": _max_reduction(d["topo"], d["share"][m], k)}
        for m in METRICS for k in K_VALUES
    ]
    t = pd.DataFrame(rows)
    t.to_csv(FIG_DIR / "fig_E_data.csv", index=False)

    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.axhline(TARGET, color=INK2, linewidth=0.9, linestyle=(0, (4, 3)))
    ax.text(K_VALUES[-1] + 0.05, TARGET + 0.5, f"{TARGET:g}% target", ha="right",
            va="bottom", fontsize=8, color=INK2)
    ends = {}
    for m in METRICS:
        g = t[t["metric"] == m]
        ax.plot(g["K"], g["max"], color=COLOR[m], linewidth=2, marker="o",
                markersize=6.5, markeredgecolor=SURFACE, markeredgewidth=1.2, label=NAME[m])
        ends[m] = float(g["max"].iloc[-1])
        ends[f"kmin_{m}"] = int(g.loc[g["max"] >= TARGET, "K"].min())
    # direct labels at the right end (nudged apart if they collide)
    kmin = {m: ends.pop(f"kmin_{m}") for m in METRICS}
    ax.text(
        0.985, 0.05,
        f"Smallest K that can reach {TARGET:g}%:  "
        + "  ·  ".join(f"{NAME[m]} {kmin[m]}" for m in METRICS),
        transform=ax.transAxes, ha="right", va="bottom", fontsize=9, color=INK,
    )
    ys = dict(sorted(ends.items(), key=lambda kv: kv[1]))
    last = -1e9
    for m, y in ys.items():
        y_lab = max(y, last + 1.8)
        ax.text(K_VALUES[-1] + 0.15, y_lab, NAME[m], color=INK, fontsize=9,
                va="center", fontweight="bold")
        last = y_lab
    ax.set_xticks(K_VALUES)
    ax.set_xlim(0.7, K_VALUES[-1] + 0.9)
    ax.set_ylim(0, 1.06 * t["max"].max())
    ax.set_xlabel("K – maximum number of lines out of service at once")
    ax.set_ylabel("Largest reachable risk reduction (%)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8.5, title="Risk metric", title_fontsize=8.5)
    fig.suptitle(
        f"With K = {K_BASE}, MEAN and MAX can barely reach {TARGET:g}%; CUME has room to spare",
        x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, 0.01,
        "Upper bound from risk shares and network connectivity only "
        "(no dispatch, independent of load).",
        fontsize=7.5, color=MUTED, ha="left",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "fig_E_reachable_reduction_vs_K")


# ----------------------------------------------------------------------------
# F - K sensitivity (needs the k_sensitivity results)
# ----------------------------------------------------------------------------
def fig_f() -> None:
    runs = pd.read_csv(K_RESULTS_DIR / "all_runs.csv")
    ks = sorted(runs["K"].unique())
    pos = {k: i for i, k in enumerate(ks)}
    target = float(runs["Risk Reduction Target %"].iloc[0])
    REDISPATCH = "#52514e"

    fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.3), sharey=True)
    for ax, m in zip(axes, METRICS):
        g = runs[runs["Risk Metric"] == m]
        for k in ks:
            t = g[g["K"] == k]
            if not (t["Feasible?"] == True).all():  # noqa: E712
                ax.scatter(pos[k], 0, marker="x", s=55, color=INK2, linewidth=1.6,
                           zorder=4, clip_on=False)
                ax.text(pos[k], 260, "infeasible", rotation=90, ha="center",
                        va="bottom", fontsize=8, color=INK2)
                continue
            sw = _wavg(t["Switching Cost $/day"], t["Weight"])
            rd = max(_wavg(t["Redispatch Cost vs All-On $/day"], t["Weight"]), 0.0)
            ax.bar(pos[k], sw, width=0.62, color=COLOR[m], linewidth=0)
            if rd > 1:
                ax.bar(pos[k], rd, bottom=sw + 60, width=0.62, color=REDISPATCH, linewidth=0)
            ax.text(pos[k], sw + rd + 160, f"{sw + rd:,.0f}", ha="center",
                    va="bottom", fontsize=8, color=INK)
        ax.set_xticks(range(len(ks)))
        ax.set_xticklabels([str(k) for k in ks])
        ax.set_title(NAME[m])
        ax.set_xlabel("K – maximum lines out at once")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Cost increase vs. all lines in service ($/day)")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    axes[0].set_ylim(0, 9200)
    from matplotlib.patches import Patch
    axes[0].legend(
        handles=[
            Patch(color=COLOR["cum"], label="switching (panel colour)"),
            Patch(color=REDISPATCH, label="redispatch"),
        ],
        loc="upper right", fontsize=8,
    )
    fig.suptitle(
        f"Extra switching freedom stops paying after K = 2 (CUME) and K = 4 (MEAN, MAX)",
        x=0.01, ha="left", fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, 0.01,
        f"Target {target:g}%, year-weighted average of five representative days. "
        "At K = 4 a fourth line replaces l12/l13 on the peak day, removing its redispatch.",
        fontsize=7.5, color=MUTED, ha="left",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "fig_F_k_sensitivity_cost")


# ----------------------------------------------------------------------------
# G - optimality-gap sensitivity (needs the optimality_gap_analysis results)
# ----------------------------------------------------------------------------
def fig_g() -> None:
    runs = pd.read_csv(GAP_RESULTS_DIR / "all_runs.csv")
    runs = runs[runs["Feasible?"] == True]  # noqa: E712
    gaps = sorted(runs["MIP Gap"].unique(), reverse=True)
    pos = {g: i for i, g in enumerate(gaps)}
    labels = ["1e-2", "1e-3", "1e-4", "1e-6", "1e-9"] if len(gaps) == 5 else [f"{g:.0e}" for g in gaps]

    fig, ax = plt.subplots(figsize=(7.6, 4.7))
    for m in METRICS:
        g = runs[runs["Risk Metric"] == m]
        if g.empty:
            continue
        stat = g.groupby("MIP Gap")["Stage-1 Runtime s"].agg(["median", "min", "max"]).loc[gaps]
        x = [pos[k] for k in stat.index]
        ax.fill_between(x, stat["min"], stat["max"], color=COLOR[m], alpha=0.16, linewidth=0)
        ax.plot(x, stat["median"], color=COLOR[m], linewidth=2, marker="o", markersize=6.5,
                markeredgecolor=SURFACE, markeredgewidth=1.2, label=NAME[m])
        ax.text(x[-1] + 0.12, stat["median"].iloc[-1], NAME[m], va="center",
                fontsize=9, fontweight="bold", color=INK)
        # mark gaps where the returned solution is NOT the reference solution
        dev = g.groupby("MIP Gap")["Objective Deviation vs Reference $/day"].max().loc[gaps]
        for k, v in dev.items():
            if v > 1.0:
                y = float(stat.loc[k, "median"])
                ax.scatter(pos[k], y, marker="X", s=150, color=HIGHLIGHT,
                           edgecolor=SURFACE, linewidth=1.2, zorder=6)
                ax.annotate(
                    f"{NAME[m]}: wrong solution\n+{v:,.0f} $/day in all seeds", (pos[k], y),
                    xytext=(14, -6), textcoords="offset points", fontsize=8.5,
                    color=INK, va="top",
                )
    ax.set_yscale("log")
    ax.set_xticks(range(len(gaps)))
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.3, len(gaps) - 1 + 0.75)
    ax.set_xlabel("Relative MIP gap (looser  →  tighter)")
    ax.set_ylabel("Solver time, Stage 1 (s, log scale)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower right", fontsize=8.5, title="line = median, band = min–max of 3 seeds",
              title_fontsize=8)
    fig.suptitle(
        "A 1% gap is fast but can return the wrong lines; tighter gaps cost time only for MEAN",
        x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK,
    )
    fig.text(0.01, 0.01, "Representative day 1, 10% target, K = 3, tie-break off. Three random seeds per gap.",
             fontsize=7.5, color=MUTED, ha="left")
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "fig_G_gap_vs_runtime")


# ----------------------------------------------------------------------------
# H - switching-cost sensitivity
# ----------------------------------------------------------------------------
def fig_h() -> None:
    runs = pd.read_csv(SW_RESULTS_DIR / "all_runs.csv")
    runs = runs[runs["Feasible?"] == True].copy()  # noqa: E712
    sws = sorted(runs["Switching Cost $/event"].unique())
    pos = {v: i for i, v in enumerate(sws)}

    def tick(v: float) -> str:
        return f"{v / 1000:g}k" if v >= 1000 else f"{v:g}"

    fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.5), sharey=True)
    ymax = 0.0
    for ax, m in zip(axes, METRICS):
        g = runs[runs["Risk Metric"] == m]
        rds = []
        for v in sws:
            t = g[g["Switching Cost $/event"] == v]
            events = _wavg(t["Total Switch Events"], t["Weight"])
            rds.append(_wavg(t["Redispatch Cost vs All-On $/day"], t["Weight"]))
            ymax = max(ymax, events)
            ax.bar(pos[v], events, width=0.66, color=COLOR[m], linewidth=0)
            ax.text(pos[v], events + 0.15, f"{events:.1f}", ha="center", va="bottom",
                    fontsize=8, color=INK)
        zero = g[g["Switching Cost $/event"] == min(sws)]
        dyn_share = 100 * zero.loc[zero["Is Dynamic?"] == True, "Weight"].sum() / zero["Weight"].sum()  # noqa: E712
        benefit = float(g["Dynamic Benefit vs Static (Stage-1) $/day"].abs().max())
        ax.text(
            0.97, 0.95,
            f"redispatch: {max(min(rds), 0):,.0f} $/day at every level\n"
            f"cost saved by hourly switching: ≤ {max(benefit, 0.01):.2f} $/day\n"
            f"at 0 $: topology changes within the day\n"
            f"on {dyn_share:.0f}% of the year",
            transform=ax.transAxes, ha="right", va="top", fontsize=8.5, color=INK2,
            linespacing=1.35,
        )
        ax.set_xticks(range(len(sws)))
        ax.set_xticklabels([tick(v) for v in sws], fontsize=8)
        ax.set_title(NAME[m])
        ax.set_xlabel("Switching cost ($ per event)")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylim(0, ymax * 1.32)
    axes[0].set_ylabel("Switching events per day (year-weighted)")
    fig.suptitle(
        "Any switching cost from 25 to 10,000 $ gives the same static solution; "
        "only free switching makes the topology move",
        x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, 0.01,
        "10% target, K = 3. Each point solved twice: hourly (dynamic) topology and topology fixed for the day (static).",
        fontsize=7.5, color=MUTED, ha="left",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "fig_H_switching_cost")


# ----------------------------------------------------------------------------
# I - load stress (needs the "stress" mode results of the master runner)
# ----------------------------------------------------------------------------
def fig_i() -> None:
    runs = pd.read_csv(STRESS_RESULTS_DIR / "all_runs.csv")
    runs = runs[(runs["Feasible?"] == True) & (runs["Experiment"] == "risk_target_sweep")]  # noqa: E712
    target = runs["Risk Reduction Target %"].max()
    runs = runs[runs["Risk Reduction Target %"] == target]
    levels = sorted(runs["Load Stress"].unique())
    pos = {v: i for i, v in enumerate(levels)}
    REDISPATCH = "#52514e"

    fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.4), sharey=True)
    ymax = 0.0
    for ax, m in zip(axes, METRICS):
        g = runs[runs["Risk Metric"] == m]
        for v in levels:
            t = g[g["Load Stress"] == v]
            sw = _wavg(t["Switching Cost $/day"], t["Weight"])
            rd = max(_wavg(t["Redispatch Cost vs All-On $/day"], t["Weight"]), 0.0)
            ax.bar(pos[v], sw, width=0.62, color=COLOR[m], linewidth=0)
            if rd > 1:
                ax.bar(pos[v], rd, bottom=sw + 80, width=0.62, color=REDISPATCH, linewidth=0)
            top = sw + rd + (80 if rd > 1 else 0)
            ymax = max(ymax, top)
            ax.text(pos[v], top + 180, f"{sw + rd:,.0f}", ha="center", va="bottom",
                    fontsize=8, color=INK)
        ax.set_xticks(range(len(levels)))
        ax.set_xticklabels([f"+{100 * (v - 1):.0f}%" if v > 1 else "base" for v in levels])
        ax.set_title(NAME[m])
        ax.set_xlabel("Load level")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylim(0, ymax * 1.2)
    axes[0].set_ylabel("Cost increase vs. all lines in service ($/day)")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    from matplotlib.patches import Patch
    axes[0].legend(
        handles=[Patch(color=COLOR["cum"], label="switching (panel colour)"),
                 Patch(color=REDISPATCH, label="redispatch")],
        loc="upper left", fontsize=8,
    )
    fig.suptitle(
        "Higher load makes the MEAN and MAX constraint more expensive; CUME stays free of redispatch",
        x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, 0.01,
        f"{target:g}% target, K = 3, year-weighted. At +20% load, day 1 sheds 15 MWh even with all lines "
        "in service, so it is not caused by switching; the increase shown excludes it.",
        fontsize=7.5, color=MUTED, ha="left",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "fig_I_load_stress")


def main() -> None:
    d = load()
    fig_a(d)
    fig_b(d)
    fig_c(d)
    fig_d(d)
    try:
        fig_e(d)
    except ModuleNotFoundError:
        print("gurobipy not found - figure E skipped.")
    if (K_RESULTS_DIR / "all_runs.csv").exists():
        fig_f()
    if (GAP_RESULTS_DIR / "all_runs.csv").exists():
        fig_g()
    if (SW_RESULTS_DIR / "all_runs.csv").exists():
        fig_h()
    if (STRESS_RESULTS_DIR / "all_runs.csv").exists():
        fig_i()


if __name__ == "__main__":
    main()
