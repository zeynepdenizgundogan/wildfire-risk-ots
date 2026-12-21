# Rapor: `l_full_d1`

## 1. Amaç
lex ana deney — δ = 1 $ (önceki = aynı test, δ = 0.01 $)

Lex ana deneyin (3 metrik × 5 gün × τ ∈ {0, 2.5, 5, 7.5, 10 %} + all-on baz), `l_delta_sweep` ile seçilen δ = 1 $ ile δ = 0.01 $ sonucundan farklı çıkıp çıkmadığını görmek.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; lex Stage 2 (δ=1 $)

## 3. Değiştirilenler
e_full ile aynı ızgara; δ = 1 $ (önceki koşu δ = 0.01 $)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'full', 'RISK_OTS_LEX_TOLERANCE': '1', 'RISK_OTS_RESULTS_SUFFIX': '_d1'}`
- Kod sürümü: `8bbad73e675ac0160f1309ffe41b579cf14275aa`, Gurobi 14.0.0, süre 34.84 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_full_d1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 90/90 OPTIMAL; lex Stage 2 90/90 OPTIMAL; `Lex Tolerance $` = 1.0 tüm satırlarda.
- Lex tamponunun kullanılan kısmı (final maliyet − J_ref): en fazla 0.0055 $ (çözücü gürültüsü). 1 $'lık tamponun ancak yaklaşık %0.5'i kullanıldı; gerçek maliyet–risk ödünleşimi yok.
- Çözüm süresi toplam 34.1 dk.

## 6. Önceki sonuçla karşılaştırma
`l_full` (δ = 0.01) ile 90/90 satırda seçilen hatlar, toplam maliyet, minimum azaltım, çözücü durumu ve kalan risk (en büyük fark 0) birebir aynı. Bu `l_delta_sweep` bulgusunu doğruluyor: sw = 2000 ana ızgarasında δ = 0.01 ile 1 arasında sonuç değişmiyor; bu test için δ = 0.01 sorunu yoktu.

## 7. Yorum ve sonraki adım
Ana lex sonuçları δ seçimine karşı sağlam; makaledeki ana tablo/şekiller için δ = 1 ile δ = 0.01 arasında fark yok. Sıradaki: `l_robust_d1` (koşuyor), ardından `l_k_d1`, `l_stress_d1`, `l_sw_d1`.
