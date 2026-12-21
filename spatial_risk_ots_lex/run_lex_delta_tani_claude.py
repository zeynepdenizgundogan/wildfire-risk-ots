"""Lex δ tanı testi (l_delta_tani).

l_sw'de lex'in daha düşük riskli, aynı maliyetli topolojiyi kaçırdığı iki satırı
(CUME g2 sw=1000, MEAN g3 sw=250; K=3, τ=10 %, dinamik) farklı lex toleranslarıyla
yeniden çözer. Model kodu değişmez; δ yalnız RISK_OTS_LEX_TOLERANCE ile verilir.

RISK_OTS_LEX_TOLERANCE modül yüklenirken okunduğu için her δ ayrı bir alt süreçte
çözülür:  python run_lex_delta_tani_claude.py            (hepsi)
          python run_lex_delta_tani_claude.py --tek 0.05 (tek δ, iç kullanım)
Sonuç: sensitivity_results_claude/lex_delta_tani/all_runs.csv (her satır bitince
yazılır; tekrar koşunca biten satırlar atlanır).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

DELTAS = [0.01, 0.05, 0.1]
CASES = [("cum", 2, 1000.0), ("mean", 3, 250.0)]
K = 3
TARGET = 0.10

THIS_DIR = Path(__file__).resolve().parent
OUT_DIR = THIS_DIR / "sensitivity_results_claude" / "lex_delta_tani"
OUT_CSV = OUT_DIR / "all_runs.csv"


def _tek(delta: float) -> None:
    os.environ["RISK_OTS_STAGE2_MODE"] = "lex"
    os.environ["RISK_OTS_LEX_TOLERANCE"] = repr(delta)
    import math
    import pandas as pd

    sys.path.insert(0, str(THIS_DIR))
    project_root = next((p for p in THIS_DIR.parents if (p / "config.py").exists()), THIS_DIR.parent)
    sys.path.insert(1, str(project_root))
    from config import CASE_FILE, REPRESENTATIVE_DAYS_FILE, REPRESENTATIVE_DAYS_SHEET
    from src.case_loader import load_case24_data
    from src.profiles import build_repday_profile, load_representative_profiles
    import run_risk_constraint_experiments_claude as rx

    assert abs(rx.LEX_TOLERANCE_DOLLARS - delta) < 1e-15, rx.LEX_TOLERANCE_DOLLARS
    case_data = load_case24_data(case_file=CASE_FILE, time_step_minutes=60)
    rep_df = load_representative_profiles(file_path=REPRESENTATIVE_DAYS_FILE,
                                          sheet_name=REPRESENTATIVE_DAYS_SHEET)
    done = pd.read_csv(OUT_CSV) if OUT_CSV.exists() else pd.DataFrame()
    for metric, rd, sw in CASES:
        if not done.empty and ((done["Risk Metric"] == metric) & (done["RepDay"] == rd)
                               & (done["Switching Cost $/event"] == sw)
                               & (done["Lex Tolerance $"] == delta)).any():
            print(f"[SKIP] delta={delta} {metric} rd={rd} sw={sw:g}")
            continue
        profile = build_repday_profile(rep_df=rep_df, rep_day=rd)
        load_profile = rx.build_load_profile(profile, 1.0)
        name = f"lex_delta_tani__metric_{metric}__rd_{rd}__sw_{sw:g}__delta_{delta:g}"
        result, _, wall = rx.run_model_for_case(
            case_data=case_data, load_profile=load_profile, metric=metric, k=K, target=TARGET,
            switching_cost=sw, scenario_name=name, topology_mode="dynamic",
            note=f"Lex delta tanı; delta={delta}",
        )
        ls = result["line_status_summary"]
        lines = ",".join(ls[ls["Hours Out of Service"] > 0]["Line"].astype(str).tolist())
        row = {
            "Risk Metric": metric, "RepDay": rd, "Switching Cost $/event": sw,
            "Lex Tolerance $": delta,
            "Solver Status": str(result.get("status_name", "")),
            "Selected Lines": lines,
            "Total Objective $/day": float(result["objective_cost"]),
            "Final Remaining Risk Score-Hours": float(result["final_remaining_risk_objective"]),
            "Wall Time s": wall,
        }
        row.update(rx.v5_diagnostic_columns(result))
        for k, v in result.items():
            if k.startswith("lex_") and isinstance(v, (int, float, str, bool)):
                row[k] = v
        row["Lex Budget Slack vs Final $"] = (
            float(result.get("lex_budget", math.nan)) - float(result["objective_cost"]))
        new = pd.DataFrame([row])
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        allr = pd.concat([pd.read_csv(OUT_CSV), new], ignore_index=True) if OUT_CSV.exists() else new
        allr.to_csv(OUT_CSV, index=False)
        print(f"[DONE] delta={delta} {metric} rd={rd} sw={sw:g} | lines={lines} | "
              f"risk={row['Final Remaining Risk Score-Hours']:.6f} | obj={row['Total Objective $/day']:.6f} | "
              f"lex={row.get('Lex Stage-2 Status', result.get('lex_stage2_status'))}")


def main() -> None:
    if "--tek" in sys.argv:
        _tek(float(sys.argv[sys.argv.index("--tek") + 1]))
        return
    for d in DELTAS:
        r = subprocess.run([sys.executable, __file__, "--tek", repr(d)], cwd=THIS_DIR)
        if r.returncode != 0:
            sys.exit(r.returncode)


if __name__ == "__main__":
    main()
