"""Ana şekilleri (A–I) yeniden koşu sonuçlarından çizer.

Kullanım:  python pipeline/sekil_ciz.py eps   (veya lex)
           python pipeline/sekil_ciz.py lex _d1   (δ = 1 $ yeniden koşuları: l_*_d1)

`make_figures_claude.py` dosyasına dokunulmaz: modül içe aktarılır ve
girdi/çıktı yolları, repoya işlenmiş `sonuclar/<test>/cikti/` kopyalarına
yönlendirilir. Çıktı: `sonuclar/sekiller_<yontem>/` (png + pdf, E şekli için
fig_E_data.csv). E şekli gurobipy ister (GRB_LICENSE_FILE ortamdan).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SONUC = ROOT / "sonuclar"

AYAR = {
    "eps": dict(klasor="spatial_risk_ots_epsilon", onek="e"),
    "lex": dict(klasor="spatial_risk_ots_lex", onek="l"),
}


def main() -> None:
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in AYAR:
        sys.exit("kullanım: python pipeline/sekil_ciz.py eps|lex [ek, örn. _d1]")
    yontem = sys.argv[1]
    ek = sys.argv[2] if len(sys.argv) == 3 else ""  # test klasörü eki (örn. "_d1")
    a = AYAR[yontem]
    betik = ROOT / a["klasor"] / "make_figures_claude.py"
    spec = importlib.util.spec_from_file_location("make_figures_claude", betik)
    mf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mf)

    o = a["onek"]
    mf.RESULTS_DIR = SONUC / f"{o}_full{ek}" / "cikti" / "00_master"
    mf.ROBUST_RESULTS_DIR = SONUC / f"{o}_robust{ek}" / "cikti" / "00_master"
    mf.STRESS_RESULTS_DIR = SONUC / f"{o}_stress{ek}" / "cikti" / "00_master"
    mf.K_RESULTS_DIR = SONUC / f"{o}_k{ek}" / "cikti"
    mf.GAP_RESULTS_DIR = SONUC / f"{o}_gap{ek}" / "cikti"
    mf.SW_RESULTS_DIR = SONUC / f"{o}_sw{ek}" / "cikti"
    mf.FIG_DIR = SONUC / f"sekiller_{yontem}"

    for ad in ["RESULTS_DIR", "ROBUST_RESULTS_DIR", "STRESS_RESULTS_DIR",
               "K_RESULTS_DIR", "GAP_RESULTS_DIR", "SW_RESULTS_DIR"]:
        p = getattr(mf, ad) / "all_runs.csv"
        print(f"{ad:20s} {'var ' if p.exists() else 'YOK '} {p.relative_to(ROOT)}")
    mf.main()


if __name__ == "__main__":
    main()
