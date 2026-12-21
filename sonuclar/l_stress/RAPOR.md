# Rapor: `l_stress`

> **Not (2026-12-21):** Bu test lex δ = 0.01 $ ile koşuldu. `l_sw` ve `l_delta_tani`, δ = 0.01'in çözücünün
> maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükte olduğunu gösterdi. δ seçimi lex δ taramasının (Pareto)
> sonucuna göre gözden geçirilecek; bu test gerekirse yeni δ ile yeniden koşulacak.

## 1. Amaç
lex yük stresi ×1.00–1.20

`e_stress` ile aynı soru (yük %5–20 artınca çözüm nasıl değişir), ama Stage 2 lex yöntemiyle. Özellikle:
`e_stress`'te yeni ε'nun PC'den ayrıştığı MEAN g2 ×1.20 satırında (l12 mi l13 mü) en düşük riskli
çözüm hangisi?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000;
lex Stage 2 (δ = 0.01 $, `oa` formülasyonu)

## 3. Değiştirilenler
`e_stress` ile aynı ızgara: yük çarpanı ∈ {1.00, 1.05, 1.10, 1.15, 1.20} × τ ∈ {0, 10 %} × metrik × gün 1–5
(+ all-on baz) → 225 senaryo

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'stress', 'RISK_OTS_LEX_TOLERANCE': '0.01'}`
- Kod sürümü: `1e299d5`, Gurobi 14.0.0, 4 çekirdek, çıkış kodu 0
- İki parça halinde koştu: ilk koşu 2 saatlik arka plan sınırında kesildi (224/225); ikinci koşu kalan
  1 senaryoyu 7.9 dk'da bitirdi. Toplam çözüm süresi: lex 123.9 dk, yeni ε 141.6 dk, PC ε 172.4 dk.
- Karşılaştırma dosyasındaki "önceki" = PC ε sonucu (`spatial_risk_ots/results_stress`); önceki bulutta
  lex stres koşusu yoktu.
- Çıktılar: `sonuclar/l_stress/cikti/`

## 5. Sonuçlar
- 225/225 OPTIMAL. `cross_run_checks` 75 çift, ihlal 0. `post_run_checks` 9/3000 başarısız: hepsi
  ×1.20 gün 1 yük atma (15 MWh/gün, kapasite yetersizliği; `e_stress` ve PC ile aynı, risk kısıtından değil).
- Lex Stage 2: 225/225 OPTIMAL, hepsi 1 OA iterasyonu, risk gap ≤ 1e-9, bütçe her senaryoda sağlanıyor,
  en uzun 1.2 s. Polish etkisi ≤ 3e-8 $.
- Stage 1 24 senaryoda nihai sonuçtan farklı topoloji buldu; lex Stage 2 bunları düzeltti.
- Bulgular `e_stress` ile aynı (tablo orada): kapanan hat sayısı yükten bağımsız (CUME 2, MEAN/MAX 3);
  CUME'da ΔJ sabit 4 000 $/gün, MEAN/MAX'ta yeniden dağıtım yükle artıyor (×1.15'te 4 773 $/gün).

**MEAN g2 ×1.20 (kontrol edilecek satır):**

| Çözüm | Stage 1 | Nihai hatlar | Kalan risk | Toplam amaç $/gün |
|---|---|---|---|---|
| lex (bu test) | l13,l18,l22 | **l12**,l18,l22 | 21.332975 | 1 167 622.7288 |
| yeni ε (`e_stress`) | l13,l18,l22 | l13,l18,l22 | 21.347372 | 1 167 622.7288 |
| PC ε | l12,l18,l22 | l12,l18,l22 | 21.332975 | 1 167 622.7290 |

Lex, Stage 1'in bulduğu l13'ü l12'ye çeviriyor: maliyet bütçesinin (J* + 0.01 $) 0.007 $'ını kullanarak
riski 0.0144 düşürüyor. Yani `e_stress`'te tahmin edildiği gibi doğru cevap l12; yeni ε'nun l13'te kalması
ε çözünürlük sınırından (çözücü gürültüsü ≈ 0.01 $ > ε·ΔR ≈ 0.006 $).

## 6. Önceki sonuçla karşılaştırma
- **PC ε ile:** 225/225 aynı durum; kalan risk 225 satırın hepsinde aynı (fark ≤ 4e-15), event sayısı aynı,
  toplam amaç farkı ≤ 0.0005 $. Hatlar 10 satırda farklı, hepsi MAX l12 ↔ l13 (aynı risk, aynı maliyet).
- **Yeni ε (`e_stress`) ile:** kalan risk 224/225 aynı; tek fark MEAN g2 ×1.20 (yukarıdaki tablo). Hatlar 3
  satırda farklı: bu satır + 2 MAX l12 ↔ l13. Toplam amaç farkı ≤ 2e-5 $.

## 7. Yorum ve sonraki adım
- Yük stresinde lex, her satırda en düşük riskli eşit maliyetli çözümü buluyor ve PC ε ile riskte birebir
  örtüşüyor. ε'daki tek sapma (MEAN g2 ×1.20) lex ile çözüldü.
- `l_k` ve `l_stress` birlikte: ε'nun iki çözünürlük sapmasının (biri yeni ε, biri PC ε aleyhine) ikisinde de
  lex doğru (daha düşük riskli) çözümü seçti. Bu, lex'in tie-break için daha güvenilir olduğunu destekliyor.
- Sıradaki test: `l_sw` (başlatıldı).
