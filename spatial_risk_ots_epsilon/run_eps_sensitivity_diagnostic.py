"""Experiment 4 (epsilon): sensitivity to the secondary risk weight.

Question: do the Stage-2-ON switching thresholds seen in Exp2 depend on the
artificial secondary risk weight?

The production model (unchanged) solves Stage 2 as

    J = generation + load shedding + switching cost + eps * R,
    eps = delta / 24      (risk shares sum to 1, so max R = 24 share-h)

where delta = PRIMARY_COST_TOLERANCE_DOLLARS is the largest operational
cost Stage 2 may give up for risk. Only delta and the switching cost are
varied here. Everything else is the production default: K = 3,
tau = 10 %, MIP gap, seed, polish and symmetry breaking.

Theory (identical production cost among candidates): let (N_i, R_i) be
the cost-equivalent solutions. Stage 2 picks the point on the lower convex
envelope of R(N) that minimises c*N + eps*R. The event count therefore
drops at

    c_k(delta) = eps * dR/dN = (delta / 24) * s_k,

with s_k the envelope slopes. These thresholds are linear in delta, so they
are a property of the chosen weight, not of the power system. A threshold
that does NOT move with delta (for example the Stage-2-OFF collapse at
c ~ solver resolution, or a production-cost difference) is model-physical.

The slopes s_k are taken from the Exp2 results (delta = 10), using every
observed solution with the economic production cost. They are re-estimated
from all runs at the end.

Reused, not re-solved:
    exp2/runs.csv  Stage 2 ON  -> delta = 10
    exp2/runs.csv  Stage 2 OFF -> economic baseline
The settings are verified first: K, target, 24 h, OPTIMAL and eps = 10/24.

Output: results_diag_switching/exp4_eps_sensitivity/
    runs.csv, hourly_topology.csv      (new solves only)
    combined_runs.csv                  (new + reused Exp2 rows)
    theory_slopes.csv, thresholds.csv  (theoretical vs observed)
    summary_<metric>_d<day>.csv
    figures/
Usage
    python run_eps_sensitivity_diagnostic.py                 # all cases
    python run_eps_sensitivity_diagnostic.py --cases cum:2   # CUME day 2 only
    python run_eps_sensitivity_diagnostic.py --cases cum:2 --refine 3
    python run_eps_sensitivity_diagnostic.py --report-only   # tables/plots
Runs are resumable: a scenario already in runs.csv is skipped.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))
sys.path.insert(0, str(THIS_DIR.parent))

import run_switching_stage2_diagnostic as D  # noqa: E402

R = D.R

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
K = D.K                      # 3
TARGET = D.TARGET            # 0.10
DELTAS = [0.01, 0.1, 1.0, 10.0, 100.0]
REUSED_DELTA = 10.0          # taken from Exp2
COSTS = [0.0, 0.001, 0.01, 0.1, 0.5, 1.0, 5.0, 10.0, 25.0]
CASES = [("cum", 2), ("cum", 1), ("mean", 4), ("max", 1)]   # CUME day 2 first
BRACKET = (0.8, 1.25)        # extra costs at 0.8x and 1.25x each predicted c_k
COST_RANGE = (1e-5, 100.0)   # bracket / refinement points outside are skipped
PROD_TOL = 1e-3              # $, "identical production cost" for theory
EVENT_TOL = 0

OUT = D.RESULTS_ROOT / "exp4_eps_sensitivity"
EXP2_DIR = next(
    (p for p in (D.RESULTS_ROOT / "exp2",
                 THIS_DIR.parent / "results_diag_switching" / "exp2")
     if (p / "runs.csv").exists()),
    D.RESULTS_ROOT / "exp2",
)
NAME = {"cum": "CUME", "mean": "MEAN", "max": "MAX"}
EV = "Switch Events Total (from z)"
RR = "Final Remaining Risk (share-h)"


def _key(metric, day, sw, delta) -> str:
    return f"{metric}|{day}|{sw:g}|ON|tol{delta:g}"


# ---------------------------------------------------------------------------
# Exp2 reuse
# ---------------------------------------------------------------------------
def load_exp2() -> pd.DataFrame:
    path = EXP2_DIR / "runs.csv"
    if not path.exists():
        raise SystemExit(f"Exp2 results not found: {path}")
    e2 = pd.read_csv(path)
    bad = e2[(e2["K"] != K) | (e2["Risk Reduction Target %"] != 100 * TARGET)
             | (e2["Hours"] != 24) | (e2["Solver Status"] != "OPTIMAL")]
    on = e2["Stage 2"] == "ON"
    bad_eps = e2[on & ((e2["Stage-2 eps $/(share-h)"] - REUSED_DELTA / 24).abs() > 1e-9)]
    bad_off = e2[~on & (e2["Stage-2 eps $/(share-h)"].abs() > 0)]
    if len(bad) or len(bad_eps) or len(bad_off):
        raise SystemExit(
            f"Exp2 settings differ from this experiment: {len(bad)} rows with "
            f"K/target/hours/status mismatch, {len(bad_eps)} ON rows with "
            f"eps != {REUSED_DELTA}/24, {len(bad_off)} OFF rows with eps != 0")
    e2 = e2.copy()
    e2["Delta $"] = np.where(on, REUSED_DELTA, np.nan)
    e2["Source"] = "exp2"
    e2["Scenario Key"] = [
        _key(m, d, c, REUSED_DELTA) if s == "ON" else f"{m}|{d}|{c:g}|OFF"
        for m, d, c, s in zip(e2["Risk Metric"], e2["RepDay"],
                              e2["Switching Cost $/event"], e2["Stage 2"])]
    print(f"Exp2 reuse OK: {len(e2)} rows from {path}")
    return e2


# ---------------------------------------------------------------------------
# Theory: lower convex envelope of R(N) among economic solutions
# ---------------------------------------------------------------------------
def envelope_slopes(df: pd.DataFrame, metric: str, day: int) -> list[dict]:
    g = df[(df["Risk Metric"] == metric) & (df["RepDay"] == day)
           & (df["Feasible?"] == True)]  # noqa: E712
    if g.empty:
        return []
    econ = g["Production Cost $/day"].min()
    g = g[(g["Production Cost $/day"] - econ).abs() <= PROD_TOL]
    pts = g.groupby(EV)[RR].min().sort_index()        # best R for each N
    pts = [(int(n), float(r)) for n, r in pts.items()]
    if len(pts) < 2:
        return []
    # lower convex hull, scanning from the fewest events
    hull: list[tuple[int, float]] = []
    for p in pts:
        while len(hull) >= 2:
            (n1, r1), (n2, r2) = hull[-2], hull[-1]
            if (r2 - r1) * (p[0] - n1) >= (p[1] - r1) * (n2 - n1):
                hull.pop()
            else:
                break
        hull.append(p)
    out = []
    for (n_lo, r_lo), (n_hi, r_hi) in zip(hull[:-1], hull[1:]):
        s = (r_lo - r_hi) / (n_hi - n_lo)       # share-h saved per extra event
        if s > 0:
            out.append({"Risk Metric": metric, "RepDay": day,
                        "N from": n_hi, "N to": n_lo, "dR share-h": r_lo - r_hi,
                        "dN": n_hi - n_lo, "Slope s (share-h/event)": s,
                        "c*/delta = s/24": s / 24})
    return out


def predicted(slopes: list[dict], delta: float) -> list[float]:
    return [delta * s["c*/delta = s/24"] for s in slopes]


# ---------------------------------------------------------------------------
# Observed thresholds
# ---------------------------------------------------------------------------
def observed_transitions(g: pd.DataFrame) -> list[dict]:
    """Event-count drops along increasing switching cost."""
    g = g.sort_values("Switching Cost $/event")
    c = g["Switching Cost $/event"].to_numpy(float)
    n = g[EV].to_numpy(int)
    out = []
    for i in range(1, len(c)):
        if n[i] < n[i - 1] - EVENT_TOL:
            out.append({"c_lo": c[i - 1], "c_hi": c[i], "N_before": n[i - 1],
                        "N_after": n[i]})
    return out


def _mid(lo, hi):
    return math.sqrt(lo * hi) if lo > 0 else hi / 10


# ---------------------------------------------------------------------------
def _solve(case_data, rep_df, scores, metric, day, sw, delta):
    row, hrs = D._solve_one(case_data, rep_df, scores, metric, day, sw, True,
                            primary_cost_tolerance=delta)
    key = _key(metric, day, sw, delta)
    row["Scenario Key"] = key
    row["Delta $"] = delta
    row["Source"] = "exp4"
    for h in hrs:
        h["Scenario Key"] = key
        h["Delta $"] = delta
    return row, hrs


def _enrich(df: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    eps = df["Stage-2 eps $/(share-h)"].astype(float)
    res = df["Solver Abs Resolution $"].astype(float)
    df["Tie-Break Resolution (share-h)"] = np.where(eps > 0, res / eps.where(eps > 0), np.inf)
    df["Max Stage-2 Reward $"] = eps * 24
    df["Reward Below Resolution?"] = df["Max Stage-2 Reward $"] < res
    dev = df["Primary Cost Deviation $"].astype(float)
    df["Primary Cost Cap OK?"] = dev <= df["Delta $"].fillna(0) + 1e-4
    # Economic production cost is independent of c (Exp1: identical to
    # 1e-6 $), so the case minimum of the Stage-2-OFF runs is the reference.
    econ_prod = base.groupby(["Risk Metric", "RepDay"])["Production Cost $/day"].min()
    ref = [econ_prod.get((m, d), np.nan)
           for m, d in zip(df["Risk Metric"], df["RepDay"])]
    df["Production vs Econ $"] = df["Production Cost $/day"].astype(float) - np.array(ref, float)
    # Primary operational cost given up in Stage 2 = final cost - Stage-1 optimum
    # of the same (c, delta) problem; bounded above by delta.
    return df


# ---------------------------------------------------------------------------
def report(new_runs: pd.DataFrame, e2: pd.DataFrame) -> None:
    base = e2[e2["Stage 2"] == "OFF"].drop_duplicates(
        ["Risk Metric", "RepDay", "Switching Cost $/event"])
    on = pd.concat([e2[e2["Stage 2"] == "ON"], new_runs], ignore_index=True)
    on = on[on["Feasible?"] == True]  # noqa: E712
    allrows = _enrich(pd.concat([on, base], ignore_index=True), base)
    allrows.to_csv(OUT / "combined_runs.csv", index=False)
    on = allrows[allrows["Stage 2"] == "ON"]

    slopes_all, thr = [], []
    for metric, day in CASES:
        # theory: Exp2 slopes (a priori) and all-run slopes (a posteriori)
        prior = envelope_slopes(e2, metric, day)
        post = envelope_slopes(allrows, metric, day)
        for s in prior:
            slopes_all.append({**s, "Source": "exp2 (a priori)"})
        for s in post:
            slopes_all.append({**s, "Source": "all runs (a posteriori)"})
        g_case = on[(on["Risk Metric"] == metric) & (on["RepDay"] == day)]
        sl = post or prior
        for delta, g in g_case.groupby("Delta $"):
            obs = observed_transitions(g)
            preds = [(delta * x["c*/delta = s/24"], x["dN"]) for x in sl]
            res = float(g["Solver Abs Resolution $"].iloc[0])
            used = set()
            for t in obs:
                lo, hi = t["c_lo"], t["c_hi"]
                exact = [p for p, _ in preds if lo < p <= hi]
                # the solver can pick any solution within `res` of the optimum,
                # so a threshold c* can be observed anywhere in c* +- res/dN
                shifted = [p for p, dn in preds if p not in exact
                           and lo < p + res / dn and hi > p - res / dn]
                used.update(exact + shifted)
                matched = [(p, dn) for p, dn in preds if p in exact + shifted]
                if matched and all(p * dn < res for p, dn in matched):
                    # eps*dR = c*.dN: the whole Stage-2 reward of this
                    # transition is below the solver's absolute resolution
                    cls = "unresolvable: eps*dR below solver resolution"
                elif exact:
                    cls = "eps-driven (exact)"
                elif shifted:
                    cls = "eps-driven, shifted by solver resolution"
                elif hi <= 10 * res:
                    cls = "resolution / tie artefact"
                else:
                    cls = "not explained by eps (check production cost: physical?)"
                after = g[(g["Switching Cost $/event"] == hi)]
                thr.append({
                    "Risk Metric": metric, "RepDay": day, "Delta $": delta,
                    "Observed c_lo": lo, "Observed c_hi": hi,
                    "Observed c_mid": _mid(lo, hi),
                    "N before": t["N_before"], "N after": t["N_after"],
                    "Predicted c*": ";".join(f"{p:.6g}" for p in exact + shifted),
                    "Class": cls,
                    "Explained by eps theory?": bool(exact or shifted),
                    "Bracket Ratio c_hi/c_lo": hi / lo if lo > 0 else np.inf,
                    "Solver Resolution $": res,
                    "Production vs Econ after drop $": float(
                        after["Production vs Econ $"].iloc[0]) if len(after) else np.nan,
                })
            for p, dn in preds:
                if p not in used:
                    thr.append({
                        "Risk Metric": metric, "RepDay": day, "Delta $": delta,
                        "Predicted c*": f"{p:.6g}",
                        "Class": "predicted, not observed",
                        "Explained by eps theory?": False,
                        "Note": ("below solver resolution: eps*dR < res"
                                 if p * dn < res else "outside grid / not resolved"),
                        "Solver Resolution $": res,
                    })
        _case_tables(allrows, metric, day)
    pd.DataFrame(slopes_all).to_csv(OUT / "theory_slopes.csv", index=False)
    thr_df = pd.DataFrame(thr)
    thr_df.to_csv(OUT / "thresholds.csv", index=False)
    _figures(allrows, base, thr_df, pd.DataFrame(slopes_all))


def _case_tables(allrows, metric, day):
    g = allrows[(allrows["Risk Metric"] == metric) & (allrows["RepDay"] == day)].copy()
    if g.empty:
        return
    g["Case"] = np.where(g["Stage 2"] == "OFF", "OFF (econ)",
                         "delta=" + g["Delta $"].map(lambda v: f"{v:g}"))
    cols = [EV, "Avg Hourly Risk Reduction %", RR, "Selected Lines",
            "Production vs Econ $", "Primary Cost Deviation $",
            "Stage-2 MIP Gap", "Stage-2 Best Bound $",
            "Tie-Break Resolution (share-h)"]
    g.sort_values(["Case", "Switching Cost $/event"]).loc[
        :, ["Case", "Switching Cost $/event"] + cols].to_csv(
        OUT / f"summary_{metric}_d{day}.csv", index=False)


# ---------------------------------------------------------------------------
def _figures(allrows, base, thr, slopes):
    deltas = sorted(allrows["Delta $"].dropna().unique())
    cmap = plt.get_cmap("viridis")
    col = {d: cmap(0.08 + 0.84 * i / max(len(deltas) - 1, 1))
           for i, d in enumerate(deltas)}

    def _x(ax):
        ax.set_xscale("symlog", linthresh=1e-3)
        ax.set_xlim(-1e-4, 40)
        ax.set_xlabel("Switching cost $/event")
        ax.grid(alpha=0.3)

    for ycol, fname, title in [
        (EV, "events_vs_cost", "Switching events"),
        ("Avg Hourly Risk Reduction %", "risk_vs_cost", "Avg hourly risk reduction %"),
    ]:
        fig, axes = plt.subplots(1, len(CASES), figsize=(4.4 * len(CASES), 4.2))
        for ax, (metric, day) in zip(np.atleast_1d(axes), CASES):
            g = allrows[(allrows["Risk Metric"] == metric) & (allrows["RepDay"] == day)]
            b = g[g["Stage 2"] == "OFF"].sort_values("Switching Cost $/event")
            ax.plot(b["Switching Cost $/event"], b[ycol], color="black", lw=2.6,
                    marker="s", ms=6, label="Stage 2 OFF (econ)")
            for d in deltas:
                h = g[g["Delta $"] == d].sort_values("Switching Cost $/event")
                if h.empty:
                    continue
                ax.plot(h["Switching Cost $/event"], h[ycol], color=col[d],
                        marker="o", ms=4, lw=1.5, drawstyle="steps-post",
                        label=f"delta={d:g} $")
            ax.set_title(f"{NAME[metric]} day {day}")
            _x(ax)
        np.atleast_1d(axes)[0].set_ylabel(title)
        np.atleast_1d(axes)[0].legend(fontsize=7)
        fig.suptitle(f"Exp4 eps sensitivity: {title.lower()} vs switching cost")
        fig.tight_layout()
        fig.savefig(OUT / "figures" / f"{fname}.png", dpi=150)
        plt.close(fig)

    # primary economic cost deviations
    fig, axes = plt.subplots(1, len(CASES), figsize=(4.4 * len(CASES), 4.2))
    for ax, (metric, day) in zip(np.atleast_1d(axes), CASES):
        g = allrows[(allrows["Risk Metric"] == metric) & (allrows["RepDay"] == day)]
        for d in deltas:
            h = g[g["Delta $"] == d].sort_values("Switching Cost $/event")
            if h.empty:
                continue
            ax.plot(h["Switching Cost $/event"], h["Primary Cost Deviation $"],
                    color=col[d], marker="o", ms=4, lw=1.5, label=f"delta={d:g}")
            ax.axhline(d, color=col[d], ls=":", lw=0.8)
        ax.axhline(float(g["Solver Abs Resolution $"].iloc[0]) if len(g) else 1e-3,
                   color="grey", ls="--", lw=1, label="solver resolution")
        ax.set_yscale("symlog", linthresh=1e-4)
        ax.set_title(f"{NAME[metric]} day {day}")
        _x(ax)
    ax0 = np.atleast_1d(axes)[0]
    ax0.set_ylabel("Final primary cost - Stage-1 optimum  $  (dotted: delta cap)")
    ax0.legend(fontsize=7)
    fig.suptitle("Exp4 eps sensitivity: primary operational cost given up for risk")
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "primary_cost_deviation.png", dpi=150)
    plt.close(fig)

    # theoretical vs observed thresholds
    if thr.empty or "Observed c_mid" not in thr:
        return
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    mk_case = {("cum", 2): "o", ("cum", 1): "D", ("mean", 4): "s", ("max", 1): "^"}
    for (metric, day), g in thr.groupby(["Risk Metric", "RepDay"]):
        ok = g[g["Explained by eps theory?"] & g["Observed c_mid"].notna()]
        for _, r in ok.iterrows():
            for p in str(r["Predicted c*"]).split(";"):
                p = float(p)
                ax.errorbar(p, r["Observed c_mid"],
                            yerr=[[r["Observed c_mid"] - r["Observed c_lo"]],
                                  [r["Observed c_hi"] - r["Observed c_mid"]]],
                            fmt=mk_case.get((metric, day), "o"), color=col.get(r["Delta $"], "k"),
                            ms=6, capsize=3, alpha=0.9)
        un = g[~g["Explained by eps theory?"] & g["Observed c_mid"].notna()]
        ax.scatter([], [], marker=mk_case.get((metric, day), "o"), color="grey",
                   label=f"{NAME[metric]} d{day}")
        for _, r in un.iterrows():
            ax2.errorbar(r["Delta $"], r["Observed c_mid"],
                         yerr=[[r["Observed c_mid"] - r["Observed c_lo"]],
                               [r["Observed c_hi"] - r["Observed c_mid"]]],
                         fmt=mk_case.get((metric, day), "o"), ms=6, capsize=3,
                         label=f"{NAME[metric]} d{day}")
    lim = [1e-5, 100]
    ax.plot(lim, lim, "k--", lw=1, label="observed = predicted")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Predicted c* = (delta/24) * dR/dN  [$/event]")
    ax.set_ylabel("Observed threshold (geometric mid of bracket) [$/event]")
    ax.set_title("eps-driven thresholds (colour = delta)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7)
    ax2.set_xscale("log"); ax2.set_yscale("symlog", linthresh=1e-4)
    ax2.set_xlabel("delta $")
    ax2.set_ylabel("Observed threshold [$/event]")
    ax2.set_title("Drops NOT explained by eps theory")
    ax2.grid(alpha=0.3, which="both")
    h, lab = ax2.get_legend_handles_labels()
    if h:
        uniq = dict(zip(lab, h))
        ax2.legend(uniq.values(), uniq.keys(), fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "thresholds_theory_vs_observed.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="*", default=None,
                    help="e.g. cum:2 cum:1 mean:4 max:1 (default: all, CUME day 2 first)")
    ap.add_argument("--deltas", nargs="*", type=float, default=None)
    ap.add_argument("--costs", nargs="*", type=float, default=None)
    ap.add_argument("--no-bracket", action="store_true",
                    help="do not add 0.8x / 1.25x points around predicted c*")
    ap.add_argument("--refine", type=int, default=0,
                    help="bisection steps on each observed event drop")
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args(argv)

    cases = ([(c.split(":")[0], int(c.split(":")[1])) for c in a.cases]
             if a.cases else CASES)
    deltas = [d for d in (a.deltas or DELTAS) if d != REUSED_DELTA]
    costs = a.costs if a.costs else COSTS

    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    runs_csv, hourly_csv = OUT / "runs.csv", OUT / "hourly_topology.csv"
    runs = pd.read_csv(runs_csv) if runs_csv.exists() else pd.DataFrame()
    hourly = pd.read_csv(hourly_csv) if hourly_csv.exists() else pd.DataFrame()
    done = set(runs["Scenario Key"]) if not runs.empty else set()

    print(f"config.py dir : {R.PROJECT_ROOT}")
    print(f"risk csv      : {R.RISK_CSV}")
    print(f"exp2 dir      : {EXP2_DIR}")
    print(f"output        : {OUT}")
    e2 = load_exp2()

    if not a.report_only:
        case_data = R.load_case24_data(case_file=R.CASE_FILE, time_step_minutes=60)
        rep_df = R.load_representative_profiles(
            file_path=R.REPRESENTATIVE_DAYS_FILE, sheet_name=R.REPRESENTATIVE_DAYS_SHEET)
        scores = {}
        for m in {m for m, _ in cases}:
            _, scores[m] = R.load_qgis_risk_scores(
                risk_csv=R.RISK_CSV, case_lines=case_data["lines"], metric=m,
                consequence_modifier_column=R.CONSEQUENCE_MODIFIER_COLUMN)

        def run(metric, day, sw, delta, tag=""):
            nonlocal runs, hourly
            key = _key(metric, day, sw, delta)
            if key in done:
                return
            row, hrs = _solve(case_data, rep_df, scores[metric], metric, day, sw, delta)
            row["Grid Point Type"] = tag or "base"
            runs = pd.concat([runs, pd.DataFrame([row])], ignore_index=True)
            hourly = pd.concat([hourly, pd.DataFrame(hrs)], ignore_index=True)
            runs.to_csv(runs_csv, index=False)
            hourly.to_csv(hourly_csv, index=False)
            done.add(key)
            print(f"{key} [{row['Grid Point Type']}]: {row['Solver Status']} "
                  f"events={row.get(EV)} R={row.get(RR, math.nan):.5f} "
                  f"lines={row.get('Selected Lines')} "
                  f"dev={row.get('Primary Cost Deviation $', math.nan):+.4f}$ "
                  f"gap2={row.get('Stage-2 MIP Gap', math.nan):.1e} "
                  f"({row['Wall Time s']:.1f}s)", flush=True)

        for metric, day in cases:
            slopes = envelope_slopes(e2, metric, day)
            print(f"\n== {NAME[metric]} day {day}: Exp2 slopes s/24 = "
                  f"{[round(s['c*/delta = s/24'], 6) for s in slopes]}")
            for delta in deltas:
                pts = {(c, "base") for c in costs}
                if not a.no_bracket:
                    for p in predicted(slopes, delta):
                        for f in BRACKET:
                            c = round(p * f, 10)
                            if COST_RANGE[0] <= c <= COST_RANGE[1]:
                                pts.add((c, "theory-bracket"))
                print(f"-- delta={delta:g}: predicted c* = "
                      f"{[round(p, 6) for p in predicted(slopes, delta)]}")
                for c, tag in sorted(pts):
                    run(metric, day, c, delta, tag)
                for _ in range(a.refine):
                    g = runs[(runs["Risk Metric"] == metric) & (runs["RepDay"] == day)
                             & (runs["Delta $"] == delta) & (runs["Feasible?"] == True)]  # noqa: E712
                    new = []
                    for t in observed_transitions(g):
                        lo, hi = t["c_lo"], t["c_hi"]
                        if lo > 0 and hi / lo < 1.05:
                            continue
                        m = round(_mid(lo, hi), 10)
                        if COST_RANGE[0] <= m <= COST_RANGE[1] \
                                and _key(metric, day, m, delta) not in done:
                            new.append(m)
                    if not new:
                        break
                    for m in new:
                        run(metric, day, m, delta, "refine")

    if runs.empty:
        print("no new runs yet; report uses Exp2 only")
    report(runs if not runs.empty else pd.DataFrame(columns=e2.columns), e2)
    print(f"done -> {OUT}")


if __name__ == "__main__":
    main()
