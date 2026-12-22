# Rapor: `l_k_d1`

## 1. Amaç
lex K duyarlılığı — δ = 1 $ (önceki = aynı test, δ = 0.01 $)

Lex K duyarlılığının (K ∈ {1, 2, 3, 4, 5, 6, 8} × 3 metrik × 5 gün, τ = 10 %, sw = 2000) δ = 1 $ ile δ = 0.01 $ sonucundan farklı çıkıp çıkmadığını görmek.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; sw=2000, τ=10 %; lex Stage 2 (δ=1 $)

## 3. Değiştirilenler
e_k ile aynı ızgara; δ = 1 $ (önceki koşu δ = 0.01 $)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_k_sensitivity_claude.py`, ortam: `{'RISK_OTS_LEX_TOLERANCE': '1', 'RISK_OTS_RESULTS_SUFFIX': '_d1'}`
- Kod sürümü: `b94906db1a7595975cd91d01e6aaffbffed39bd9`, Gurobi 14.0.0, süre 52.88 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_k_d1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: 25 OPTIMAL değil; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 80 OPTIMAL + 25 INFEASIBLE (K = 1–2'de hedefe ulaşılamayan vakalar; `l_k`, `e_k` ve PC ile aynı küme).
- Uygun 80 satırın hepsinde lex Stage 2 OPTIMAL, `Lex Tolerance $` = 1.0.
- Kullanılan tampon (final maliyet − J_ref) en fazla 0.0055 $; gerçek ödünleşim yok.
- Süre 52.9 dk. Şekiller `cikti/figures/` altında.

## 6. Önceki sonuçla karşılaştırma
`l_k` (δ = 0.01) ile 105/105 satırda seçilen hatlar, toplam maliyet, çözücü durumu ve kalan risk (en büyük fark 0) birebir aynı. MEAN g1 K = 4/5'teki l6,l8,l18,l22 seçimi (risk 20.989478) de korunuyor.

## 7. Yorum ve sonraki adım
K duyarlılığı sonuçları δ seçimine karşı sağlam. Sıradaki: `l_stress_d1` (koşuyor; δ = 0.01'de gürültünün 0.022 $'a çıktığı test), ardından `l_sw_d1`.
