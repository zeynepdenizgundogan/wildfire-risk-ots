# Test durumu

Son güncelleme: 2026-12-29 13:13:07 UTC

| Aşama | Test | Açıklama | Durum | Süre | Karşılaştırma |
|---|---|---|---|---|---|
| 0 Kurulum | `e_sanity` | ε sanity (cum, gün 1, hedef 0/5/10 %): kurulum çalışıyor mu | bitti | 2 dk | hepsi OPTIMAL; önceki ile aynı |
| 0 Kurulum | `l_sanity` | lex sanity: kurulum çalışıyor mu | bitti | 2 dk | hepsi OPTIMAL; önceki ile aynı |
| 1 ε ana testler | `e_full` | ε ana deney: 3 metrik × 5 gün × hedefler | bitti | 46 dk | hepsi OPTIMAL; fark: Selected Lines |
| 1 ε ana testler | `e_robust` | ε robust: üç metrik birlikte (şekil C 4. satır) | bitti | 12 dk | hepsi OPTIMAL; önceki ile aynı |
| 1 ε ana testler | `e_k` | ε K duyarlılığı (K = 1–8, sw 2000) | bitti | 49 dk | 25 OPTIMAL değil; fark: Selected Lines |
| 1 ε ana testler | `e_stress` | ε yük stresi ×1.00–1.20 | bitti | 24 dk | hepsi OPTIMAL; fark: Selected Lines, Minimum Achieved Risk Reduction % |
| 1 ε ana testler | `e_gap` | ε MIP gap duyarlılığı (Stage 2 kapalı) | bitti | 87 dk | fark: Selected Lines, Stage-1 Objective $/day |
| 1 ε ana testler | `e_sw` | ε anahtarlama maliyeti taraması + statik | bitti | 110 dk | hepsi OPTIMAL; fark: Selected Lines, Static Selected Lines |
| 2 ε tanı testleri | `e_exp1` | Exp1: Stage 2 açık/kapalı × sw {0, 25} | bitti | 87 dk | hepsi OPTIMAL; fark: Selected Lines |
| 2 ε tanı testleri | `e_exp2` | Exp2: ince sw ızgarası | bitti | 66 dk | hepsi OPTIMAL; fark: Selected Lines |
| 2 ε tanı testleri | `e_exp3` | Exp3: sw=0'da toplam event limiti maliyeti değiştiriyor mu | bitti | 52 dk | hepsi OPTIMAL; önceki yok |
| 2 ε tanı testleri | `e_exp4` | Exp4ε: sw eşikleri δ ile ölçekleniyor mu | bitti | 615 dk | hepsi OPTIMAL (175, 4 vaka tam); önceki ile aynı |
| 2 ε tanı testleri | `e_exp6` | Exp6: δ × sw birlikte | bitti | 45 dk | hepsi OPTIMAL; önceki ile aynı |
| 2 ε tanı testleri | `e_delta_sweep` | ε δ taraması (Pareto), sw=2000: δ ∈ {0 … 10⁵} × CUME g1-2, MAX g1, MEAN g4 | bitti | 30 dk | hepsi OPTIMAL; önceki yok |
| 3 lex | `l_full` | lex ana deney | bitti | 34 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_robust` | lex robust | bitti | 10 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_k` | lex K duyarlılığı (önceki = ε sonucu: lex vs ε karşılaştırması) | bitti | 63 dk | 25 OPTIMAL değil; fark: Selected Lines |
| 3 lex | `l_stress` | lex yük stresi (önceki = ε sonucu) | bitti | 8 dk | hepsi OPTIMAL; fark: Selected Lines |
| 3 lex | `l_sw` | lex anahtarlama maliyeti taraması (önceki = ε sonucu) | bitti | 86 dk | hepsi OPTIMAL; fark: Selected Lines, Static Selected Lines |
| 3 lex | `l_delta_tani` | lex δ tanısı: l_sw'de sorunlu 2 satır × δ ∈ {0.01, 0.05, 0.1} (önceki = l_sw, δ=0.01) | bitti | 3 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_delta_sweep` | lex δ taraması (Pareto): δ ∈ {0.1 … 100} × 15 ana vaka + 2 l_sw vakası | bitti | 103 dk | hepsi OPTIMAL; önceki yok |
| 4 ε vs lex | `l_exp4` | Exp4lex: lex Stage 2 güvenilir çözülüyor mu | bitti | 32 dk | hepsi OPTIMAL; fark: Selected Lines |
| 4 ε vs lex | `l_exp5` | Exp5: δ toleransı, ε vs lex | bitti | 117 dk | hepsi OPTIMAL; önceki ile aynı |
| 0 Kurulum | `l_sanity_d1` | lex sanity: kurulum çalışıyor mu — δ = 1 $ (önceki = aynı test, δ = 0.01 $) | bitti | 2 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_full_d1` | lex ana deney — δ = 1 $ (önceki = aynı test, δ = 0.01 $) | bitti | 35 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_robust_d1` | lex robust — δ = 1 $ (önceki = aynı test, δ = 0.01 $) | bitti | 9 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_k_d1` | lex K duyarlılığı — δ = 1 $ (önceki = aynı test, δ = 0.01 $) | bitti | 53 dk | 25 OPTIMAL değil; önceki ile aynı |
| 3 lex | `l_stress_d1` | lex yük stresi — δ = 1 $ (önceki = aynı test, δ = 0.01 $) | bitti | 67 dk | hepsi OPTIMAL; önceki ile aynı |
| 3 lex | `l_sw_d1` | lex anahtarlama maliyeti taraması — δ = 1 $ (önceki = aynı test, δ = 0.01 $) | bitti | 110 dk | hepsi OPTIMAL; fark: Selected Lines, Static Selected Lines |
