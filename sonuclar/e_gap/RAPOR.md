# Rapor: `e_gap`

## 1. Amaç
ε MIP gap duyarlılığı (Stage 2 kapalı)

Ana koşularda kullanılan çok sıkı MIP gap (1e-9) gerçekten gerekli mi? Gap gevşetilirse (1e-6 … 1e-2)
Stage 1 aynı topolojiyi ve maliyeti buluyor mu, ne kadar zaman kazanılıyor; seçilen hatlar seed'e bağlı
mı? Ve sonuç, kullanıcının PC'sindeki `spatial_risk_ots/results_gap` ile aynı mı?

## 2. Sabit tutulanlar
RTS-24, 24 saat; gün 1; K=3, sw=2000, τ=10 %; metrik CUME / MEAN / MAX (3 vaka); **Stage 2 KAPALI**
(yalnız Stage 1, yani en düşük maliyet; eşit maliyetli topolojiler arasında risk tie-break yok)

## 3. Değiştirilenler
MIP gap ∈ {1e-9, 1e-6, 1e-4, 1e-3, 1e-2} × seed ∈ {0, 1, 2} × 3 vaka → 45 çözüm

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_optimality_gap_analysis_claude.py`, ortam: `{}`
- Kod sürümü: `c428fe2` (ε modeli `main` ile aynı), Gurobi 14.0.0, 4 çekirdek, süre 87.3 dk, çıkış kodu 0
  (toplam Stage-1 çözüm süresi: yeni 87.1 dk, PC 136.9 dk)
- Çıktılar: `sonuclar/e_gap/cikti/` (`all_runs.csv`, `comparison.csv`, `figures/` gap–sapma ve gap–süre)

## 5. Sonuçlar
- 45/45 çözüm uygun ve operasyonel olarak kabul edilebilir; yük atma yok.

| Vaka | Gap | Kapalı hatlar (3 seed) | Ek maliyet $/gün | Azaltım % | Medyan süre s (yeni / PC) |
|---|---|---|---|---|---|
| CUME | 1e-9 … 1e-3 | l21,l38 | 4 000 | 10.06 | 68–72 / 78–80 |
| CUME | 1e-2 | l2,l4,l6 | 6 000 | 10.36 | 3.5 / 12.3 |
| MEAN | 1e-9 … 1e-2 | l12,l18,l22 | 13 819.87 (±0.007) | 11.11 | 1e-3…1e-9: 335–354 / 302–783; 1e-2: 9.7 / 10.9 |
| MAX | 1e-9 … 1e-2 | l12,l18,l20 veya l13,l18,l20 (seed'e göre) | 13 819.88 | 10.47 | 30–32 / 42–47; 1e-2: 12.4 / 13.7 |

- **Gap ≤ 1e-3:** her vakada maliyet referansla aynı (sapma ≤ 0.0055 $, yani ek maliyetin %0.00004'ü).
  Gap 1e-3 ile 1e-9 arasında süre farkı yok denecek kadar az; sıkı gap pahalı değil.
- **Gap 1e-2:** CUME'da çözücü 3 hatlı, 2 000 $/gün daha pahalı bir çözümde duruyor (%1 gap 12 500 $'a
  izin veriyor). MEAN/MAX'ta 1e-2 bile doğru maliyeti buluyor. Yani 1e-2 güvenli değil.
- **Seed:** MAX'ta seed 1 l12'yi, seed 0/2 l13'ü seçiyor. Risk (`bres_max` = 1.0 tavanı) ve maliyet
  aynı; eşit çözümler.

## 6. Önceki sonuçla karşılaştırma
- Maliyet, hat sayısı, MEAN/MAX azaltımları ve yük atma eşleşti (Stage-1 amaç farkı ≤ 0.0055 $).
- **Seçilen hatlar 22 satırda farklı:**
  - 10 satır MAX: l12 ↔ l13, seed'e göre yer değiştiriyor. Eşit çözümler.
  - 12 satır CUME, gap 1e-9…1e-3: yeni l21,l38, PC l21,l31. Maliyet aynı (4 000 $), ama azaltım farklı
    (yeni %10.06, PC %11.00). Bu test Stage 2'yi kapattığı için eşit maliyetli topolojiler arasında
    seçimi çözücü yapıyor; Gurobi 14'te Stage 1 l21,l38'i buluyor. Bu, `e_sanity`/`e_full`'da gördüğümüz
    Stage-1 farkının aynısı (orada Stage 2 bunu l21,l31'e düzeltiyordu). Önceki bulut lex koşusu da
    Stage 1'de l21,l38 bulmuştu.
- Süreler bulutta genelde daha kısa; en büyük fark MEAN gap 1e-6/1e-9 (342–354 s vs PC 709–783 s,
  düğüm sayısı 71 vs 372).

## 7. Yorum ve sonraki adım
- Gap sonucu tekrarlandı: 1e-3 ve altı maliyet açısından yeterli, 1e-2 CUME'da kötü bir çözümde
  durabiliyor. Ana koşulardaki 1e-9, süreyi belirgin artırmadığı için uygun.
- Stage 2 kapalıyken eşit maliyetli topolojilerden hangisinin seçildiği ortama/seed'e bağlı (CUME
  l31↔l38, MAX l12↔l13). Bu, risk tie-break'inin (Stage 2) neden gerekli olduğunu destekliyor.
- Sıradaki test: `e_sw` (anahtarlama maliyeti; başlatıldı, uzun sürecek).
