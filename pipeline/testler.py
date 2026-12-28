"""Test listesi: otomasyonun tek doğru kaynağı.

Her test için:
  id         : kısa ad (sonuclar/<id>/ klasörü bu adla açılır)
  asama      : 0 kurulum, 1 ε ana, 2 ε tanı, 3 lex, 4 karşılaştırma
  klasor     : kodun çalıştığı klasör (repo köküne göre)
  komut      : python'dan sonraki argümanlar
  env        : ek ortam değişkenleri
  cikti      : testin yazdığı sonuç klasörü (klasor'e göre)
  ana_csv    : karşılaştırılacak tablo (cikti'ya göre)
  onceki     : önceki sonuç tablosu (repo köküne göre; None = karşılaştırma yok)
  anahtar    : satırları eşleştiren sütunlar
  karsilastir: eşitliği kontrol edilen sütunlar (yoksa atlanır)
  bagimli    : önce bitmesi gereken testler
  tahmini_dk : kabaca süre (bulut, 4 çekirdek)
  aciklama   : ne soruyor
"""
from __future__ import annotations

EPS = "spatial_risk_ots_epsilon"
LEX = "spatial_risk_ots_lex"
MAIN_CMP = ["Selected Lines", "Total Objective $/day", "Minimum Achieved Risk Reduction %",
            "Solver Status"]
MAIN_KEY = ["Scenario ID"]


def _main(id_, asama, klasor, mode, onceki, tahmini, aciklama, bagimli=()):
    lex = klasor == LEX
    return dict(
        id=id_, asama=asama, klasor=klasor,
        komut=["run_risk_constraint_experiments_claude.py"],
        env={"RISK_OTS_RUN_MODE": mode, **({"RISK_OTS_LEX_TOLERANCE": "0.01"} if lex else {})},
        cikti=f"risk_constraint_results_v5_claude_{mode}" + ("_lex" if lex else ""),
        ana_csv="00_master/all_runs.csv", onceki=onceki, anahtar=MAIN_KEY,
        karsilastir=MAIN_CMP, bagimli=list(bagimli), tahmini_dk=tahmini, aciklama=aciklama,
    )


def _diag(id_, asama, klasor, komut, cikti, onceki, tahmini, aciklama, bagimli=(),
          anahtar=("Scenario Key",), karsilastir=("Selected Lines", "Solver Status")):
    return dict(
        id=id_, asama=asama, klasor=klasor, komut=list(komut), env={},
        cikti=cikti, ana_csv="runs.csv", onceki=onceki, anahtar=list(anahtar),
        karsilastir=list(karsilastir), bagimli=list(bagimli), tahmini_dk=tahmini,
        aciklama=aciklama,
    )


TESTLER = [
    # ---- Aşama 0: kurulum kontrolü ----
    _main("e_sanity", 0, EPS, "sanity", "spatial_risk_ots/results_full/all_runs.csv", 10,
          "ε sanity (cum, gün 1, hedef 0/5/10 %): kurulum çalışıyor mu"),
    _main("l_sanity", 0, LEX, "sanity", "onceki_sonuclar/lex/sanity_lex/00_master/all_runs.csv", 10,
          "lex sanity: kurulum çalışıyor mu"),

    # ---- Aşama 1: ε ana testler (makaledeki sonuçlar) ----
    _main("e_full", 1, EPS, "full", "spatial_risk_ots/results_full/all_runs.csv", 90,
          "ε ana deney: 3 metrik × 5 gün × hedefler", ["e_sanity"]),
    _main("e_robust", 1, EPS, "robust", "spatial_risk_ots/results_robust/all_runs.csv", 60,
          "ε robust: üç metrik birlikte (şekil C 4. satır)", ["e_sanity"]),
    dict(id="e_k", asama=1, klasor=EPS, komut=["run_k_sensitivity_claude.py"], env={},
         cikti="sensitivity_results_claude/k_sensitivity", ana_csv="all_runs.csv",
         onceki="spatial_risk_ots/results_k/all_runs.csv",
         anahtar=["Risk Metric", "RepDay", "K"],
         karsilastir=["Selected Lines", "Total Objective $/day", "Solver Status"],
         bagimli=["e_sanity"], tahmini_dk=120, aciklama="ε K duyarlılığı (K = 1–8, sw 2000)"),
    _main("e_stress", 1, EPS, "stress", "spatial_risk_ots/results_stress/all_runs.csv", 240,
          "ε yük stresi ×1.00–1.20", ["e_sanity"]),
    dict(id="e_gap", asama=1, klasor=EPS, komut=["run_optimality_gap_analysis_claude.py"], env={},
         cikti="sensitivity_results_claude/optimality_gap_analysis", ana_csv="all_runs.csv",
         onceki="spatial_risk_ots/results_gap/all_runs.csv",
         anahtar=["Case ID", "MIP Gap", "Seed"],
         karsilastir=["Selected Lines", "Stage-1 Objective $/day"],
         bagimli=["e_sanity"], tahmini_dk=180, aciklama="ε MIP gap duyarlılığı (Stage 2 kapalı)"),
    dict(id="e_sw", asama=1, klasor=EPS, komut=["run_switching_cost_sensitivity_claude.py"], env={},
         cikti="sensitivity_results_claude/switching_cost_sensitivity", ana_csv="all_runs.csv",
         onceki="spatial_risk_ots/results_switching/all_runs.csv",
         anahtar=["Risk Metric", "RepDay", "Switching Cost $/event"],
         karsilastir=["Selected Lines", "Total Objective $/day", "Static Selected Lines"],
         bagimli=["e_sanity"], tahmini_dk=540, aciklama="ε anahtarlama maliyeti taraması + statik"),

    # ---- Aşama 2: ε tanı testleri ----
    _diag("e_exp1", 2, EPS, ["run_switching_stage2_diagnostic.py", "exp1"],
          "results_diag_switching/exp1", "onceki_sonuclar/epsilon/diag/exp1/runs.csv", 60,
          "Exp1: Stage 2 açık/kapalı × sw {0, 25}", ["e_sanity"]),
    _diag("e_exp2", 2, EPS, ["run_switching_stage2_diagnostic.py", "exp2"],
          "results_diag_switching/exp2", "onceki_sonuclar/epsilon/diag/exp2/runs.csv", 60,
          "Exp2: ince sw ızgarası", ["e_sanity"]),
    _diag("e_exp3", 2, EPS, ["run_switching_limit_diagnostic.py"],
          "results_diag_switching/exp3", None, 60,
          "Exp3: sw=0'da toplam event limiti maliyeti değiştiriyor mu", ["e_exp1"]),
    _diag("e_exp4", 2, EPS, ["run_eps_sensitivity_diagnostic.py"],
          "results_diag_switching/exp4_eps_sensitivity",
          "onceki_sonuclar/epsilon/diag/exp4_eps_sensitivity/runs.csv", 120,
          "Exp4ε: sw eşikleri δ ile ölçekleniyor mu", ["e_exp2"]),
    _diag("e_exp6", 2, EPS, ["run_eps_sw_sensitivity.py"],
          "results_diag_switching/exp6_eps_sw", "onceki_sonuclar/epsilon/diag/exp6_eps_sw/runs.csv",
          330, "Exp6: δ × sw birlikte", ["e_sanity"], anahtar=("Key",)),
    _diag("e_delta_sweep", 2, EPS, ["run_eps_delta_sweep_sw2000.py"],
          "results_diag_switching/exp7_delta_sw2000", None, 120,
          "ε δ taraması (Pareto), sw=2000: δ ∈ {0 … 10⁵} × CUME g1-2, MAX g1, MEAN g4",
          ["e_full"], anahtar=("Key",)),

    # ---- Aşama 3: lex ----
    _main("l_full", 3, LEX, "full", "onceki_sonuclar/lex/full_lex/00_master/all_runs.csv", 120,
          "lex ana deney", ["l_sanity"]),
    _main("l_robust", 3, LEX, "robust", "onceki_sonuclar/lex/robust_lex/00_master/all_runs.csv", 60,
          "lex robust", ["l_sanity"]),
    dict(id="l_k", asama=3, klasor=LEX, komut=["run_k_sensitivity_claude.py"],
         env={"RISK_OTS_LEX_TOLERANCE": "0.01"},
         cikti="sensitivity_results_claude/k_sensitivity_lex", ana_csv="all_runs.csv",
         onceki="spatial_risk_ots/results_k/all_runs.csv",
         anahtar=["Risk Metric", "RepDay", "K"],
         karsilastir=["Selected Lines", "Total Objective $/day", "Solver Status"],
         bagimli=["l_sanity"], tahmini_dk=120,
         aciklama="lex K duyarlılığı (önceki = ε sonucu: lex vs ε karşılaştırması)"),
    _main("l_stress", 3, LEX, "stress", "spatial_risk_ots/results_stress/all_runs.csv", 240,
          "lex yük stresi (önceki = ε sonucu)", ["l_sanity"]),
    dict(id="l_sw", asama=3, klasor=LEX, komut=["run_switching_cost_sensitivity_claude.py"],
         env={"RISK_OTS_LEX_TOLERANCE": "0.01"},
         cikti="sensitivity_results_claude/switching_cost_sensitivity_lex", ana_csv="all_runs.csv",
         onceki="spatial_risk_ots/results_switching/all_runs.csv",
         anahtar=["Risk Metric", "RepDay", "Switching Cost $/event"],
         karsilastir=["Selected Lines", "Total Objective $/day", "Static Selected Lines"],
         bagimli=["l_sanity"], tahmini_dk=540,
         aciklama="lex anahtarlama maliyeti taraması (önceki = ε sonucu)"),
    dict(id="l_delta_tani", asama=3, klasor=LEX, komut=["run_lex_delta_tani_claude.py"], env={},
         cikti="sensitivity_results_claude/lex_delta_tani", ana_csv="all_runs.csv",
         onceki=f"{LEX}/sensitivity_results_claude/switching_cost_sensitivity_lex/all_runs.csv",
         anahtar=["Risk Metric", "RepDay", "Switching Cost $/event", "Lex Tolerance $"],
         karsilastir=["Selected Lines", "Total Objective $/day", "Final Remaining Risk Score-Hours"],
         bagimli=["l_sw"], tahmini_dk=10,
         aciklama="lex δ tanısı: l_sw'de sorunlu 2 satır × δ ∈ {0.01, 0.05, 0.1} (önceki = l_sw, δ=0.01)"),
    dict(id="l_delta_sweep", asama=3, klasor=LEX, komut=["run_lex_delta_sweep_claude.py"], env={},
         cikti="sensitivity_results_claude/lex_delta_sweep", ana_csv="all_runs.csv", onceki=None,
         anahtar=["Risk Metric", "RepDay", "Switching Cost $/event", "Lex Tolerance $"],
         karsilastir=["Selected Lines", "Total Objective $/day"],
         bagimli=["l_full", "l_sw"], tahmini_dk=120,
         aciklama="lex δ taraması (Pareto): δ ∈ {0.1 … 100} × 15 ana vaka + 2 l_sw vakası"),

    # ---- Aşama 4: ε vs lex karşılaştırma ----
    _diag("l_exp4", 4, LEX, ["run_lexicographic_diagnostic.py", "pilot",
                           "--costs", "0", "0.1", "1", "25", "--deltas", "0", "0.01", "1",
                           "--variants", "qcshift", "oa", "qcraw_old"],  # önceki koşunun ızgarası (44 çözüm)
          "results_diag_switching/exp4_lex", "onceki_sonuclar/lex/diag/exp4_lex/runs.csv", 60,
          "Exp4lex: lex Stage 2 güvenilir çözülüyor mu", ["l_sanity"]),
    _diag("l_exp5", 4, LEX, ["run_tolerance_diagnostic.py"],
          "results_diag_switching/exp5_tolerance", "onceki_sonuclar/lex/diag/exp5_tolerance/runs.csv",
          180, "Exp5: δ toleransı, ε vs lex", ["l_sanity"], anahtar=("Key",)),
]

# ---- Aşama 3b: lex δ = 1 $ yeniden koşu (l_delta_sweep kararı, 2026-12-21) ----
# Her lex testinin aynısı; yalnız δ = 1 $ ve ayrı sonuç klasörü (sonek "_d1": δ=0.01
# klasörlerine yazmaz, onlardan devam etmez). Önceki = aynı testin δ=0.01 sonucu.
LEX_D1 = ["l_sanity", "l_full", "l_robust", "l_k", "l_stress", "l_sw"]


def _d1(t: dict) -> dict:
    y = dict(t)
    y["id"] = t["id"] + "_d1"
    y["env"] = {**t["env"], "RISK_OTS_LEX_TOLERANCE": "1", "RISK_OTS_RESULTS_SUFFIX": "_d1"}
    y["cikti"] = t["cikti"] + "_d1"
    y["onceki"] = f"sonuclar/{t['id']}/cikti/{t['ana_csv']}"
    y["bagimli"] = [b + "_d1" for b in t["bagimli"] if b in LEX_D1]
    y["aciklama"] = t["aciklama"].split(" (önceki")[0] + " — δ = 1 $ (önceki = aynı test, δ = 0.01 $)"
    return y


TESTLER += [_d1(next(t for t in TESTLER if t["id"] == i)) for i in LEX_D1]

TEST = {t["id"]: t for t in TESTLER}
assert len(TEST) == len(TESTLER), "tekrarlanan test id"
for _t in TESTLER:
    for _b in _t["bagimli"]:
        assert _b in TEST, f"{_t['id']}: bilinmeyen bağımlılık {_b}"


# ---- Rapor bilgisi: her testte neyin sabit tutulduğu, neyin değiştirildiği ----
# Ortak varsayılanlar (aksi yazılmadıkça): IEEE RTS-24, 24 saat, 5 temsili gün,
# K = 3, anahtarlama maliyeti 2000 $/event, yük ×1.00, dinamik topoloji,
# MIPGap 1e-9, MIPGapAbs 1e-6, seed 0, polish açık, paralel hat simetri kırma açık.
# ε Stage 2: J1 + ε·R, ε = δ/24, δ = 10 $.  lex Stage 2: min R s.t. J1 ≤ J_ref + δ, δ = 0.01 $ (oa).
_ORTAK = "RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık"
RAPOR_BILGI = {
    "e_sanity": (f"{_ORTAK}; K=3, sw=2000, yük ×1.00; ε Stage 2 (δ=10 $)",
                 "hedef τ ∈ {0, 5, 10 %}; yalnız CUME, gün 1"),
    "l_sanity": (f"{_ORTAK}; K=3, sw=2000, yük ×1.00; lex Stage 2 (δ=0.01 $)",
                 "hedef τ ∈ {0, 5, 10 %}; yalnız CUME, gün 1"),
    "e_full": (f"{_ORTAK}; K=3, sw=2000, yük ×1.00; ε Stage 2 (δ=10 $)",
               "metrik {CUME, MEAN, MAX} × gün 1–5 × hedef τ ∈ {0, 2.5, 5, 7.5, 10 %} (+ all-on baz)"),
    "e_robust": (f"{_ORTAK}; K=3, sw=2000; metrik CUME; ε Stage 2",
                 "hedef τ ∈ {0, 5, 10 %} × robust {kapalı, açık (CUME+MEAN+MAX aynı anda)} × gün 1–5"),
    "e_k": (f"{_ORTAK}; sw=2000, τ=10 %; ε Stage 2", "K ∈ {1, 2, 3, 4, 5, 6, 8} × metrik × gün"),
    "e_stress": (f"{_ORTAK}; K=3, sw=2000; ε Stage 2",
                 "yük çarpanı ∈ {1.00, 1.05, 1.10, 1.15, 1.20} × τ ∈ {0, 10 %} × metrik × gün"),
    "e_gap": (f"RTS-24, 24 saat, 5 gün; K=3, sw=2000, τ=10 %; Stage 2 KAPALI",
              "MIP gap toleransı (ve seed) değişiyor"),
    "e_sw": (f"{_ORTAK}; K=3, τ=10 %; ε Stage 2", "anahtarlama maliyeti taraması; dinamik ve statik topoloji"),
    "e_exp1": (f"{_ORTAK}; K=3, τ=10 %", "sw ∈ {0, 25} × Stage 2 {kapalı, açık} × metrik × gün 1–5"),
    "e_exp2": (f"{_ORTAK}; K=3, τ=10 %; CUME g1-2, MEAN g4, MAX g1",
               "sw ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 2, 5, 10, 15, 25} × Stage 2 {kapalı, açık}"),
    "e_exp3": (f"{_ORTAK}; K=3, τ=10 %; sw=0, Stage 2 kapalı",
               "günlük toplam anahtarlama sayısına üst limit (CUME 2/3/5, MEAN 3/5, MAX 3/5)"),
    "e_exp4": (f"{_ORTAK}; K=3, τ=10 %; ε Stage 2", "δ ∈ {0.01, 0.1, 1, 10, 100} × sw ızgarası"),
    "e_exp6": (f"{_ORTAK}; K=3, τ=10 %; ε Stage 2; CUME g1-2, MAX g1, MEAN g4",
               "δ ∈ {0.01, 0.1, 1, 10} × sw ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 25}"),
    "e_delta_sweep": (f"{_ORTAK}; K=3, τ=10 %, sw=2000; ε Stage 2; CUME g1-2, MAX g1, MEAN g4",
                      "δ ∈ {0 (Stage 2 kapalı), 0.01, 0.1, 1, 10, 100, 1 000, 10⁴, 10⁵} $"),
    "l_full": (f"{_ORTAK}; K=3, sw=2000; lex Stage 2 (δ=0.01 $)", "e_full ile aynı ızgara"),
    "l_robust": (f"{_ORTAK}; K=3, sw=2000; CUME; lex Stage 2", "e_robust ile aynı ızgara"),
    "l_k": (f"{_ORTAK}; sw=2000, τ=10 %; lex Stage 2", "e_k ile aynı ızgara"),
    "l_stress": (f"{_ORTAK}; K=3, sw=2000; lex Stage 2", "e_stress ile aynı ızgara"),
    "l_sw": (f"{_ORTAK}; K=3, τ=10 %; lex Stage 2", "e_sw ile aynı ızgara"),
    "l_delta_tani": ("RTS-24, 24 saat, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %, dinamik; lex Stage 2 (oa, J_ref polished)",
                     "δ ∈ {0.01, 0.05, 0.1} $ × {CUME g2 sw=1000, MEAN g3 sw=250}"),
    "l_delta_sweep": ("RTS-24, 24 saat, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %, yük ×1.00, dinamik; lex Stage 2 (oa, J_ref polished)",
                      "δ ∈ {0.1, 0.5, 1, 5, 10, 50, 100} $ × (metrik × gün 1–5, sw=2000 + CUME g2 sw=1000 + MEAN g3 sw=250); referans δ=0.01 = l_full/l_sw"),
    "l_exp4": (f"{_ORTAK}; K=3, τ=10 %; CUME gün 1",
               "sw ∈ {0, 0.1, 1, 25} × δ ∈ {0, 0.01, 1} × lex formülasyonu (qcshift, oa, qcraw_old)"),
    "l_exp5": (f"{_ORTAK}; K=3, τ=10 %; CUME g1-2, MEAN g4, MAX g1",
               "δ ∈ {0.001, 0.01, 0.1, 1, 10} × sw ∈ {0, 25} × yöntem {ε, lex}"),
}
for _i in LEX_D1:
    _s, _d = RAPOR_BILGI[_i]
    RAPOR_BILGI[_i + "_d1"] = (_s.replace("δ=0.01 $", "δ=1 $").replace("lex Stage 2", "lex Stage 2 (δ=1 $)", 1)
                               if "δ=0.01 $" not in _s else _s.replace("δ=0.01 $", "δ=1 $"),
                               _d + "; δ = 1 $ (önceki koşu δ = 0.01 $)")
assert set(RAPOR_BILGI) == set(TEST), "RAPOR_BILGI her testi kapsamalı"
