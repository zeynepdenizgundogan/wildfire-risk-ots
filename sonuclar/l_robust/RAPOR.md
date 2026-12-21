# Rapor: `l_robust`

> **Not (2026-12-21):** Bu test lex δ = 0.01 $ ile koşuldu. `l_sw` ve `l_delta_tani`, δ = 0.01'in çözücünün
> maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükte olduğunu gösterdi. δ seçimi lex δ taramasının (Pareto)
> sonucuna göre gözden geçirilecek; bu test gerekirse yeni δ ile yeniden koşulacak.

## 1. Amaç
lex robust: üç metrik birlikte

`e_robust` ile aynı soru (CUME + MEAN + MAX risk kısıtı aynı anda), ama Stage 2 lex yöntemiyle
(önce en düşük maliyet, sonra maliyet J ≤ J* + 0.01 $ içinde riski en küçükle). Lex sonucu önceki bulut
lex koşusuyla ve yeni ε (`e_robust`) sonucuyla aynı mı?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; metrik CUME;
lex Stage 2 (δ = 0.01 $, `oa` formülasyonu)

## 3. Değiştirilenler
`e_robust` ile aynı ızgara: hedef τ ∈ {0, 5, 10 %} × robust {kapalı, açık} × gün 1–5 (+ all-on baz) → 30 senaryo

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'robust', 'RISK_OTS_LEX_TOLERANCE': '0.01'}`
- Kod sürümü: `3a960fa`, Gurobi 14.0.0, 4 çekirdek, süre 10.4 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_robust/cikti/`

## 5. Sonuçlar
- 30/30 OPTIMAL. `post_run_checks` 395/395, `cross_run_checks` 20/20 geçti. Yük atma yok; polish etkisi
  ≤ 3e-8 $.
- Lex Stage 2: 30/30 OPTIMAL, her biri 1 OA iterasyonu, risk gap ≤ 1.3e-8, bütçe her senaryoda sağlanıyor
  (maliyet J* + 0.01 $ sınırının altında), süre ≤ 1.7 s.
- Stage 1 13 senaryoda nihai sonuçtan farklı topoloji buldu; lex Stage 2 bunları düzeltti.
- Bulgular `e_robust` ile aynı (tablo orada): robust τ = 5 % → 2 hat, ΔJ 4 000 $/gün; robust τ = 10 % →
  3 hat, ΔJ 7 407 $/gün (1 407 yeniden dağıtım), bağlayıcı metrik MAX (≈ %10.04).

## 6. Önceki sonuçla karşılaştırma
- **Önceki bulut lex koşusu** (`onceki_sonuclar/lex/robust_lex`): 30/30 birebir aynı (hatlar, toplam
  amaç farkı 0, en düşük azaltım farkı 0, durumlar).
- **Yeni ε (`e_robust`)**: 30/30 aynı hatlar, aynı event sayısı, aynı kalan risk (fark 0); toplam amaç
  farkı ≤ 6e-8 $. Dolayısıyla PC ε sonucu (`spatial_risk_ots/results_robust`) ile de aynı.

## 7. Yorum ve sonraki adım
- Robust deneyinde ε ve lex aynı sonucu veriyor; eşit maliyetli alternatifler arasında risk farkları
  ε'nun ayırt edebileceği kadar büyük.
- Sıradaki test: `l_k` (başlatıldı). Burada ε'da çözünürlük sınırına takılan MEAN g1 K=4/5 satırları
  kontrol edilecek.
