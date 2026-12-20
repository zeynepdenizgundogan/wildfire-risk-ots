# Rapor: `e_robust`

## 1. Amaç
ε robust: üç metrik birlikte (şekil C 4. satır)

Risk kısıtı yalnız CUME için değil, CUME + MEAN + MAX için **aynı anda** konulursa (robust) hangi hatlar
kapanır, maliyet ne kadar artar? Tek metrikli çözüm diğer metrikleri de sağlıyor mu? Ve sonuç,
kullanıcının PC'sindeki `spatial_risk_ots/results_robust` ile aynı mı?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; metrik CUME; ε Stage 2

## 3. Değiştirilenler
hedef τ ∈ {0, 5, 10 %} × robust {kapalı, açık (CUME+MEAN+MAX aynı anda)} × gün 1–5

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'robust'}`
- Kod sürümü: `459de8f` (ε modeli `main` ile aynı), Gurobi 14.0.0, 4 çekirdek, süre 12.4 dk, çıkış kodu 0
  (toplam çözüm süresi: yeni 12.1 dk, PC 15.2 dk)
- Çıktılar: `sonuclar/e_robust/cikti/`

## 5. Sonuçlar
- 30 senaryo (25 hedef + 5 all-on baz): hepsi OPTIMAL. `post_run_checks` 395/395, `cross_run_checks`
  20/20 geçti. Yük atma yok; polish etkisi ≤ 1e-6 $.

Yıl ağırlıklı özet (ΔJ = all-on baza göre artış; hatlar gün 1 / 2 / 3 / 4 / 5):

| Robust | τ | ΔJ $/gün | Yeniden dağıtım $/gün | Ort. event | CUME min. azaltım % | MEAN / MAX min. azaltım % | Kapalı hatlar |
|---|---|---|---|---|---|---|---|
| hayır | 5 % | 2 000 | 0 | 1 | 5.56 | — | l21 / l12 / l12 / l21 / l21 |
| hayır | 10 % | 4 000 | 0 | 2 | 11.00 | — | l21,l31 / l12,l21 / l12,l21 / l21,l31 / l21,l31 |
| evet | 5 % | 4 000 | 0 | 2 | 11.00 | ≥ 5.21 / ≥ 5.24 | l21,l31 / l12,l21 / l12,l21 / l21,l31 / l21,l31 |
| evet | 10 % | 7 407 | 1 407 | 3 | 16.81 | ≥ 10.28 / ≥ 10.04 | l12,l20,l21 / l12,l18,l21 / l12,l18,l21 / l12,l20,l21 / l13,l18,l21 |

- Robust τ = 5 %: üç metriği birlikte %5 düşürmek için 2. bir hat gerekiyor (+2 000 $/gün); seçilen
  topoloji, yalnız CUME τ = 10 % çözümüyle aynı.
- Robust τ = 10 %: 3 hat ve 1 407 $/gün yeniden dağıtım gerekiyor (toplam 7 407 $/gün); bağlayıcı
  metrik MAX (en düşük azaltım ≈ %10.04). CUME bu durumda %16.8 düşüyor.

## 6. Önceki sonuçla karşılaştırma
- 30/30 aynı: kapalı hatlar ve saatleri, event sayısı, kalan risk (fark 0), ek metriklerin (MEAN, MAX)
  azaltımları, toplam amaç (en büyük fark 0.0004 $).
- Stage 1 (ara adım) 7 senaryoda farklı topoloji buldu; Stage 2 hepsini önceki ile aynı nihai sonuca
  getirdi (`e_sanity`/`e_full`'daki durumun aynısı).

## 7. Yorum ve sonraki adım
- Robust sonuç birebir tekrarlandı.
- Sıradaki test: `e_k` (K duyarlılığı; başlatıldı).
