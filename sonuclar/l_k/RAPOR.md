# Rapor: `l_k`

> **Not (2026-12-21):** Bu test lex δ = 0.01 $ ile koşuldu. `l_sw` ve `l_delta_tani`, δ = 0.01'in çözücünün
> maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükte olduğunu gösterdi. δ seçimi lex δ taramasının (Pareto)
> sonucuna göre gözden geçirilecek; bu test gerekirse yeni δ ile yeniden koşulacak.

## 1. Amaç
lex K duyarlılığı

`e_k` ile aynı soru (saatte en fazla K hat kapatılabilirse sonuç nasıl değişir), ama Stage 2 lex
yöntemiyle. Özellikle: `e_k`'da PC ile yeni ε'nun ayrıştığı MEAN g1 K=4/5 satırlarında (l8 mi l10 mu)
gerçek en düşük riskli çözüm hangisi?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; sw=2000, τ=10 %;
lex Stage 2 (δ = 0.01 $, `oa` formülasyonu)

## 3. Değiştirilenler
`e_k` ile aynı ızgara: K ∈ {1, 2, 3, 4, 5, 6, 8} × metrik × gün 1–5 → 105 çözüm

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_k_sensitivity_claude.py`, ortam: `{'RISK_OTS_LEX_TOLERANCE': '0.01'}`
- Kod sürümü: `a73765d`, Gurobi 14.0.0, 4 çekirdek, süre 62.6 dk, çıkış kodu 0
  (toplam çözüm süresi: lex 62.5 dk, yeni ε 72.6 dk, PC ε 89.6 dk)
- Çıktılar: `sonuclar/l_k/cikti/`
- Karşılaştırma dosyasındaki "önceki" = PC ε sonucu (`spatial_risk_ots/results_k`); önceki bulutta lex K
  koşusu yoktu.

## 5. Sonuçlar
- 80 OPTIMAL, 25 INFEASIBLE. INFEASIBLE olanlar `e_k` ve PC ile aynı: K=1 her metrikte, K=2 MEAN/MAX'ta
  (o K ile %10 risk azaltımı bazı saatlerde mümkün değil; beklenen).
- Lex Stage 2: 80/80 OPTIMAL, hepsi 1 OA iterasyonu, risk gap ≤ 3.5e-8, bütçe her senaryoda sağlanıyor,
  en uzun 20.1 s. Yük atma yok; polish etkisi ≤ 3e-8 $.
- Bulgular `e_k` ile aynı: CUME için K=2 yeterli; MEAN/MAX'ta K=3 yalnız gün 1'de bağlayıcı, K ≥ 4 ile gün 1
  4 hatla ve yeniden dağıtımsız çözülüyor.

**MEAN g1 K=4/5 (kontrol edilecek satırlar):**

| Çözüm | Hatlar | Kalan risk (risk-skor-saat) | Toplam amaç $/gün |
|---|---|---|---|
| lex (bu test) | l6,l8,l18,l22 | 20.989478 | 1 254 013 |
| yeni ε (`e_k`) | l6,l8,l18,l22 | 20.989478 | 1 254 013 |
| PC ε | l6,l10,l18,l22 | 20.989861 | 1 254 013 |

Lex, riski doğrudan en küçüklediği için l8'i seçiyor: yeni ε'nun çözümü gerçekten daha düşük riskli
(0.00038 fark). PC ε'nun l10 seçimi, ε çözünürlüğünün altında kalan bir eşitlikti.

## 6. Önceki sonuçla karşılaştırma
- **Yeni ε (`e_k`) ile:** 105/105 aynı durum; 80 OPTIMAL satırın hepsinde aynı hatlar (MAX l12/l13 seçimleri
  dahil), aynı kalan risk (fark 0), aynı event sayısı; toplam amaç farkı ≤ 5e-7 $.
- **PC ε ile:** 105/105 aynı durum, toplam amaç farkı ≤ 0.0003 $. Hatlar 11 satırda farklı: 9 satır MAX
  l12 ↔ l13 (aynı risk, aynı maliyet) ve 2 satır MEAN g1 K=4/5 (yukarıdaki tablo; lex yeni ε'yu doğruluyor).

## 7. Yorum ve sonraki adım
- K duyarlılığında ε ve lex aynı sonucu veriyor. `e_k`'daki tek açık nokta (MEAN g1 K=4/5) çözüldü: doğru
  cevap l6,l8,l18,l22.
- Sıradaki test: `l_stress` (başlatıldı). Burada MEAN g2 ×1.20 satırında lex'in l12'yi (PC ε'nun seçimi,
  daha düşük risk) seçmesi bekleniyor.
