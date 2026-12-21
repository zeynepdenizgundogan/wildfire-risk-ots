# Rapor: `l_sanity_d1`

## 1. Amaç
lex sanity: kurulum çalışıyor mu — δ = 1 $ (önceki = aynı test, δ = 0.01 $)

Lex Stage 2'nin δ = 1 $ ile (`l_delta_sweep` sonucu seçilen değer) kurulumun doğru çalıştığını, δ'nın gerçekten 1 $ olarak kullanıldığını ve ayrı `_d1` klasörüne yazıldığını kontrol etmek.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000, yük ×1.00; lex Stage 2 (δ=1 $)

## 3. Değiştirilenler
hedef τ ∈ {0, 5, 10 %}; yalnız CUME, gün 1; δ = 1 $ (önceki koşu δ = 0.01 $)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'sanity', 'RISK_OTS_LEX_TOLERANCE': '1', 'RISK_OTS_RESULTS_SUFFIX': '_d1'}`
- Kod sürümü: `5003e493dbe68e0e7fd09dfbad58ca5140b0fc61`, Gurobi 14.0.0, süre 1.88 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_sanity_d1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

4/4 OPTIMAL, lex Stage 2 her satırda OPTIMAL. `Lex Tolerance $` = 1.0 (δ = 1 gerçekten kullanıldı). Sonuç klasörü `risk_constraint_results_v5_claude_sanity_lex_d1`; δ = 0.01 klasörüne dokunulmadı.

| Senaryo | Seçilen hatlar | Lex bütçesi $ |
|---|---|---|
| all-on baz | – | 1 246 014 |
| τ = 0 % | – | 1 246 014 |
| τ = 5 % | l21 | 1 248 014 |
| τ = 10 % | l21,l31 | 1 250 014 |

## 6. Önceki sonuçla karşılaştırma
`l_sanity` (δ = 0.01) ile 4/4 satırda seçilen hatlar, toplam maliyet, minimum azaltım ve çözücü durumu birebir aynı.

## 7. Yorum ve sonraki adım
Kurulum δ = 1 ile sorunsuz. Bu basit vakada eşit maliyetli alternatif olmadığı için δ değişikliği sonucu etkilemiyor (beklenen). Sıradaki: `l_full_d1`, ardından `l_robust_d1`, `l_k_d1`, `l_stress_d1`, `l_sw_d1`.
