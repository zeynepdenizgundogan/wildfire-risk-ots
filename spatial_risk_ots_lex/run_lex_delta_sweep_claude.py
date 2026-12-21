"""Lex δ taraması (l_delta_sweep): maliyet tamponu δ ile risk arasında Pareto.

Izgara (kullanıcı onayı 2026-12-21):
  δ ∈ {0.1, 0.5, 1, 5, 10, 50, 100} $
  ana vakalar: metrik {cum, mean, max} × gün 1–5, K=3, sw=2000, τ=10 %, dinamik
  ek vakalar : cum g2 sw=1000, mean g3 sw=250 (l_sw'de δ=0.01 sorunlu satırlar)
Model kodu değişmez; δ yalnız RISK_OTS_LEX_TOLERANCE ile verilir. Bu değişken modül
yüklenirken okunduğu için her δ ayrı bir alt süreçte çözülür.

  python run_lex_delta_sweep_claude.py              (hepsi + Pareto analizi)
  python run_lex_delta_sweep_claude.py --tek 0.5    (tek δ, iç kullanım)
  python run_lex_delta_sweep_claude.py --analiz     (yalnız Pareto analizi)

Sonuç: sensitivity_results_claude/lex_delta_sweep/ (all_runs.csv her çözümden sonra
yazılır; tekrar koşunca biten satırlar atlanır). δ = 0.01 referansı yeniden
çözülmez: l_full (sw=2000) ve l_sw sonuçlarından okunur.
"""
from __future__ import annotations

import math
import os
import subprocess
import sys
from pathlib import Path

DELTAS = [0.1, 0.5, 1.0, 5.0, 10.0, 50.0, 100.0]
MAIN_SW = 2000.0
CASES = [(m, d, MAIN_SW) for m in ("cum", "mean", "max") for d in (1, 2, 3, 4, 5)] + [
    ("cum", 2, 1000.0), ("mean", 3, 250.0)]
K = 3
TARGET = 0.10

THIS_DIR = Path(__file__).resolve().parent
OUT_DIR = THIS_DIR / "sensitivity_results_claude" / "lex_delta_sweep"
OUT_CSV = OUT_DIR / "all_runs.csv"
REF_FULL = THIS_DIR / "risk_constraint_results_v5_claude_full_lex" / "00_master" / "all_runs.csv"
REF_SW = THIS_DIR / "sensitivity_results_claude" / "switching_cost_sensitivity_lex" / "all_runs.csv"
KEY = ["Risk Metric", "RepDay", "Switching Cost $/event"]


def _tek(delta: float) -> None:
    os.environ["RISK_OTS_STAGE2_MODE"] = "lex"
    os.environ["RISK_OTS_LEX_TOLERANCE"] = repr(delta)
    import pandas as pd

    sys.path.insert(0, str(THIS_DIR))
    root = next((p for p in THIS_DIR.parents if (p / "config.py").exists()), THIS_DIR.parent)
    sys.path.insert(1, str(root))
    from config import CASE_FILE, REPRESENTATIVE_DAYS_FILE, REPRESENTATIVE_DAYS_SHEET
    from src.case_loader import load_case24_data
    from src.profiles import build_repday_profile, load_representative_profiles
    import run_risk_constraint_experiments_claude as rx

    assert abs(rx.LEX_TOLERANCE_DOLLARS - delta) < 1e-15, rx.LEX_TOLERANCE_DOLLARS
    case_data = load_case24_data(case_file=CASE_FILE, time_step_minutes=60)
    rep_df = load_representative_profiles(file_path=REPRESENTATIVE_DAYS_FILE,
                                          sheet_name=REPRESENTATIVE_DAYS_SHEET)
    for metric, rd, sw in CASES:
        done = pd.read_csv(OUT_CSV) if OUT_CSV.exists() else pd.DataFrame()
        if not done.empty and ((done["Risk Metric"] == metric) & (done["RepDay"] == rd)
                               & (done["Switching Cost $/event"] == sw)
                               & (done["Lex Tolerance $"] == delta)).any():
            print(f"[SKIP] delta={delta:g} {metric} rd={rd} sw={sw:g}", flush=True)
            continue
        profile = build_repday_profile(rep_df=rep_df, rep_day=rd)
        load_profile = rx.build_load_profile(profile, 1.0)
        name = f"lex_delta_sweep__metric_{metric}__rd_{rd}__sw_{sw:g}__delta_{delta:g}"
        result, _, wall = rx.run_model_for_case(
            case_data=case_data, load_profile=load_profile, metric=metric, k=K, target=TARGET,
            switching_cost=sw, scenario_name=name, topology_mode="dynamic",
            note=f"Lex delta sweep; delta={delta}",
        )
        if not result.get("feasible", False):
            raise RuntimeError(f"infeasible: {name}")
        ls = result["line_status_summary"]
        lines = ",".join(ls[ls["Hours Out of Service"] > 0]["Line"].astype(str).tolist())
        row = {
            "Risk Metric": metric, "RepDay": rd, "Switching Cost $/event": sw,
            "Weight": rx.effective_weight({**profile, "rep_day": rd}),
            "Lex Tolerance $": delta,
            "Solver Status": str(result.get("status_name", "")),
            "Selected Lines": lines,
            "Total Objective $/day": float(result["objective_cost"]),
            "Production Cost $/day": float(result.get("production_cost", math.nan)),
            "Minimum Achieved Risk Reduction %": 100 * float(result["minimum_risk_reduction_fraction"]),
            "Wall Time s": wall,
        }
        row.update(rx.v5_diagnostic_columns(result))
        for k, v in result.items():
            if k.startswith("lex_") and isinstance(v, (int, float, str, bool)):
                row[k] = v
        new = pd.DataFrame([row])
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        allr = pd.concat([pd.read_csv(OUT_CSV), new], ignore_index=True) if OUT_CSV.exists() else new
        allr.to_csv(OUT_CSV, index=False)
        print(f"[DONE] delta={delta:g} {metric} rd={rd} sw={sw:g} | lines={lines} | "
              f"risk={row['Final Remaining Risk Score-Hours']:.6f} | obj={row['Total Objective $/day']:.6f} | "
              f"lex={row.get('Lex Stage-2 Status')} | {wall:.0f}s", flush=True)


def _analiz() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    runs = pd.read_csv(OUT_CSV)
    # δ = 0.01 referansı: l_full (τ=10 %, sw=2000) ve l_sw (ek vakalar)
    cols = KEY + ["Weight", "Selected Lines", "Total Objective $/day",
                  "Final Remaining Risk Score-Hours", "Minimum Achieved Risk Reduction %",
                  "Total Switch Events", "Lex Stage-2 Status"]
    refs = []
    if REF_FULL.exists():
        f = pd.read_csv(REF_FULL)
        f = f[(f["Experiment"] == "risk_target_sweep") & (f["Risk Reduction Target %"] == 10)
              & (f["K"] == K)]
        refs.append(f[[c for c in cols if c in f.columns]])
    if REF_SW.exists():
        s = pd.read_csv(REF_SW).rename(columns={"Achieved Risk Reduction %": "Minimum Achieved Risk Reduction %"})
        s = s.merge(pd.DataFrame(CASES, columns=KEY), on=KEY)
        s = s[s["Switching Cost $/event"] != MAIN_SW]
        refs.append(s[[c for c in cols if c in s.columns]])
    ref = pd.concat(refs, ignore_index=True)
    ref["Lex Tolerance $"] = 0.01
    ref["Kaynak"] = "referans (l_full / l_sw)"
    runs["Kaynak"] = "l_delta_sweep"
    allr = pd.concat([ref, runs], ignore_index=True, sort=False)

    base = ref.set_index(KEY)[["Total Objective $/day", "Final Remaining Risk Score-Hours"]]
    base.columns = ["J_ref001", "R_ref001"]
    allr = allr.join(base, on=KEY)
    allr["Ek Maliyet vs δ=0.01 $/day"] = allr["Total Objective $/day"] - allr["J_ref001"]
    allr["Risk Azalışı vs δ=0.01 %"] = 100 * (1 - allr["Final Remaining Risk Score-Hours"] / allr["R_ref001"])
    allr = allr.sort_values(KEY + ["Lex Tolerance $"])
    allr.to_csv(OUT_DIR / "pareto_satirlar.csv", index=False)

    main = allr[allr["Switching Cost $/event"] == MAIN_SW]

    def _w(g: pd.DataFrame, c: str) -> float:
        return float((g[c] * g["Weight"]).sum() / g["Weight"].sum())

    rows = []
    for (metric, d), g in main.groupby(["Risk Metric", "Lex Tolerance $"]):
        rows.append({"Risk Metric": metric, "Lex Tolerance $": d, "Gün Sayısı": len(g),
                     "Ağırlıklı Ek Maliyet $/day": _w(g, "Ek Maliyet vs δ=0.01 $/day"),
                     "Ağırlıklı Kalan Risk": _w(g, "Final Remaining Risk Score-Hours"),
                     "Ağırlıklı Risk Azalışı vs δ=0.01 %": _w(g, "Risk Azalışı vs δ=0.01 %"),
                     "Ağırlıklı Min. Saatlik Azaltım %": _w(g, "Minimum Achieved Risk Reduction %"),
                     "Ağırlıklı Event": _w(g, "Total Switch Events"),
                     "Topolojisi Değişen Gün": int(sum(
                         a != b for a, b in zip(g["Selected Lines"], g.join(
                             ref.set_index(KEY)["Selected Lines"].rename("L0"), on=KEY)["L0"]))),
                     "Lex OPTIMAL Değil": int((g["Lex Stage-2 Status"].astype(str) != "OPTIMAL").sum())})
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT_DIR / "pareto_ozet.csv", index=False)

    fig_dir = OUT_DIR / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    colors = {"cum": "#2a6fdb", "mean": "#e07b00", "max": "#2e9e5b"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for metric, g in summ.groupby("Risk Metric"):
        g = g.sort_values("Lex Tolerance $")
        axes[0].plot(g["Ağırlıklı Ek Maliyet $/day"], g["Ağırlıklı Risk Azalışı vs δ=0.01 %"],
                     marker="o", color=colors.get(metric), label=metric.upper())
        for _, r in g.iterrows():
            axes[0].annotate(f"{r['Lex Tolerance $']:g}", (r["Ağırlıklı Ek Maliyet $/day"],
                             r["Ağırlıklı Risk Azalışı vs δ=0.01 %"]), fontsize=7,
                             xytext=(3, 3), textcoords="offset points")
        axes[1].plot(g["Lex Tolerance $"], g["Ağırlıklı Ek Maliyet $/day"], marker="o",
                     color=colors.get(metric), label=metric.upper())
    axes[0].set_xlabel("Ek maliyet (δ=0.01'e göre), yıl ağırlıklı $/gün")
    axes[0].set_ylabel("Ek risk azalışı (δ=0.01'e göre) %")
    axes[0].set_title("Pareto: δ etiketli (K=3, sw=2000, τ=10 %)")
    axes[1].set_xscale("log")
    axes[1].set_xlabel("δ ($)")
    axes[1].set_ylabel("Ek maliyet $/gün")
    axes[1].plot(summ["Lex Tolerance $"].sort_values().unique(),
                 summ["Lex Tolerance $"].sort_values().unique(), "k:", lw=1, label="ek maliyet = δ")
    axes[1].set_yscale("symlog", linthresh=0.01)
    axes[1].set_title("Lex tamponu ne kadar kullanıyor?")
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "pareto_delta.png", dpi=150)
    plt.close(fig)
    print(summ.to_string(index=False))


def main() -> None:
    if "--tek" in sys.argv:
        _tek(float(sys.argv[sys.argv.index("--tek") + 1]))
        return
    if "--analiz" not in sys.argv:
        for d in DELTAS:
            r = subprocess.run([sys.executable, __file__, "--tek", repr(d)], cwd=THIS_DIR)
            if r.returncode != 0:
                sys.exit(r.returncode)
    _analiz()


if __name__ == "__main__":
    main()
