# Rapor: `l_robust_d1`

## 1. Amaç
lex robust — δ = 1 $ (önceki = aynı test, δ = 0.01 $)

Lex robust deneyinin (CUME; τ ∈ {0, 5, 10 %} × robust {kapalı, açık} × gün 1–5) δ = 1 $ ile δ = 0.01 $ sonucundan farklı çıkıp çıkmadığını görmek.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; CUME; lex Stage 2 (δ=1 $)

## 3. Değiştirilenler
e_robust ile aynı ızgara; δ = 1 $ (önceki koşu δ = 0.01 $)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'robust', 'RISK_OTS_LEX_TOLERANCE': '1', 'RISK_OTS_RESULTS_SUFFIX': '_d1'}`
- Kod sürümü: `922ae36e81aa11017bb7188d0130877bfca5f821`, Gurobi 14.0.0, süre 9.32 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_robust_d1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 30/30 OPTIMAL; lex Stage 2 30/30 OPTIMAL; `Lex Tolerance $` = 1.0 tüm satırlarda.
- Kullanılan tampon (final maliyet − J_ref) en fazla 0.0004 $; gerçek ödünleşim yok.
- Süre 9.3 dk.

## 6. Önceki sonuçla karşılaştırma
`l_robust` (δ = 0.01) ile 30/30 satırda seçilen hatlar, toplam maliyet, minimum azaltım, çözücü durumu ve kalan risk (en büyük fark 0) birebir aynı. `l_robust`'ta gürültü zaten çok küçüktü (≈ 0.0004 $), bu yüzden δ = 0.01 burada da sorun yaratmamıştı.

## 7. Yorum ve sonraki adım
Robust sonuçları δ seçimine karşı sağlam. Sıradaki: `l_k_d1` (koşuyor), ardından `l_stress_d1`, `l_sw_d1`.
