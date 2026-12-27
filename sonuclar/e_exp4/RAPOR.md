# Rapor: `e_exp4`

## 1. Amaç
Exp4ε: sw eşikleri δ ile ölçekleniyor mu

`e_exp2`'de ε Stage 2 açıkken event sayısı c* = ε·ΔR/ΔN eşiklerinde basamak basamak düşüyordu (ε = δ/24). Bu test eşiklerin δ ile **doğrusal** ölçeklenip ölçeklenmediğini sınıyor. Ölçekleniyorsa 0–25 $ arasındaki kademeli düşüş fiziksel bir ödünleşim değil, ε ağırlığının yarattığı bir model artefaktı demektir.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; ε Stage 2.
**Kapsam (kullanıcı kararı):** Yalnız CUME g2 ve CUME g1. MEAN g4 ve MAX g1 atlandı (bkz. §4).

## 3. Değiştirilenler
- δ ∈ {0.01, 0.1, 1, 100} $. δ = 10 satırları `e_exp2`'den alındı.
- sw ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 5, 10, 25} ("base" noktaları).
- Ek olarak, öngörülen her c* eşiğinin 0.8 ve 1.25 katında birer "theory-bracket" noktası.

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_eps_sensitivity_diagnostic.py`, ortam: `{}`.
- Betik, varsayılan ayarıyla 4 vakayı sırayla koşar: CUME g2 → CUME g1 → MEAN g4 → MAX g1.
  - CUME g2 (44 çözüm, 37.6 dk) ve CUME g1 (59 çözüm, 46.5 dk) bitti.
  - MEAN g4'ün ilk 3 çözümü yapılmıştı (28.9 dk; tek çözüm 840–890 sn) ve iş burada 2 saatlik arka plan sınırına takıldı.
  - MEAN g4'ün tamamı 10–20 saat süreceği için kullanıcı kararıyla MEAN g4 ve MAX g1 atlandı.
  - Rapor çıktıları `python run_eps_sensitivity_diagnostic.py --report-only` ile mevcut satırlardan üretildi. Betik değiştirilmedi.
- Toplam çözüm süresi: 113 dk, 106 çözüm. Kod sürümü `manifest.json`'da; Gurobi 14.0.0.
- Çıktılar: `sonuclar/e_exp4/cikti/`. İçerik: `runs.csv`, `combined_runs.csv`, `thresholds.csv`, `theory_slopes.csv`, `summary_*.csv` ve `figures/`.
- **Şekillerle ilgili not:** Şekillerde MEAN d4 ve MAX d1 panelleri de var ama eksik.
  - MEAN d4 paneli yalnız 3 adet δ = 0.01 noktası gösteriyor.
  - MAX d1 panelinde yalnız `e_exp2`'nin δ = 10 satırları var.
  - Bu iki panel ve `thresholds.csv`'deki MEAN/MAX satırları bu raporda yorumlanmadı.

## 5. Sonuçlar
- **103/103 CUME çözümü OPTIMAL.** Stage 2'nin hepsi ispatlı optimal ve event sayımı tutarlı. Yük atma yok.
- **Üretim maliyeti** her (gün, δ) grubunda sw'den bağımsız (fark ≤ 7e-8 $).
- **Birincil maliyet sapması** δ ile sınırlı. Bu sapma, ε'nin riske karşılık ödemeyi kabul ettiği anahtarlama maliyetinden geliyor. En büyük değerler:

  | δ ($) | En büyük sapma ($) |
  |---|---|
  | 0.1 | 0.004 |
  | 1 | 0.04 |
  | 100 | 5.0 |

  Sapma δ'yı hiçbir zaman aşmıyor.

### Event sayısının (sw, δ) ile değişimi

**CUME g2** (tek basamak, 3 → 2 event, ΔR = 1.3044 pay·saat):

| δ ($) | Öngörülen c* = (δ/24)·ΔR ($) | Gözlenen aralık ($) | Sınıf |
|---|---|---|---|
| 0.01 | 0.00054 | 0.00068 – 0.001 | çözünürlük altı: ε·ΔR = 0.0005 $ < 0.001 $ |
| 0.1 | 0.0054 | 0.0043 – 0.0068 | ε kaynaklı (tam) |
| 1 | 0.054 | 0.043 – 0.068 | ε kaynaklı (tam) |
| 10 (`e_exp2`) | 0.54 | 0.5 – 1 | ε kaynaklı (tam) |
| 100 | 5.43 | 5.0 – 6.79 | ε kaynaklı (tam) |

Eşik δ ile birebir doğrusal ölçekleniyor: c* = 0.0543·δ.

**CUME g1** (üç basamak: 9 → 5, 5 → 3, 3 → 2):

| δ ($) | 9 → 5 (c* = 0.00096·δ) | 5 → 3 (c* = 0.0058·δ) | 3 → 2 (c* = 0.0446·δ) |
|---|---|---|---|
| 1 | 0.00096 → 0.00077–0.001 ✓ | 0.0058 → 0.0046–0.0072 ✓ | 0.045 → 0.036–0.056 ✓ |
| 10 (`e_exp2`) | 0.0096 → 0.001–0.01 ✓ | 0.058 → 0.01–0.1 ✓ | 0.45 → 0.1–0.5 ✓ |
| 100 | 0.096 → 0.077–0.1 ✓ | 0.58 → 0.5–0.72 ✓ | 4.46 → 3.57–5.0 ✓ |

- δ ≥ 1'de 9 basamağın 9'u da öngörülen aralığa düşüyor (`thresholds.csv`: "eps-driven (exact)").
- **δ = 0.1:** Basamaklar çözücü çözünürlüğünün (≈ 0.001 $) altına iniyor.
  - 3 → 2 geçişi öngörülen 0.0045 $ yerine 0.001–0.0036 $ aralığında gözlendi. Sınıfı: "çözünürlük nedeniyle kaymış".
  - Diğer iki geçiş çözünürlük altında kalıyor.
- **δ = 0.01:** Bütün ödüller çözünürlüğün altında kalıyor. sw = 0'da 25 event çıkıyor (Stage 2 kapalıyken 33), ilk pozitif sw'de ise 3 ve 2'ye iniliyor. Yani Stage 2 burada neredeyse kapalı gibi davranıyor.

Şekiller (`cikti/figures/`):
- `events_vs_cost.png`: event sayısı ile sw, δ'ya göre renkli.
- `thresholds_theory_vs_observed.png`: öngörülen ile gözlenen eşik. CUME noktaları y = x çizgisi üzerinde.
- `risk_vs_cost.png` ve `primary_cost_deviation.png`.

## 6. Önceki sonuçla karşılaştırma
- Önceki koşu yalnız CUME g2'yi kapsıyordu (59 satır). Bu satırların 36'sı "base", 8'i "theory-bracket", 15'i "refine" (eşiği ikiye bölerek daraltan `--refine` noktaları).
- **Eşleşen 44 satır birebir aynı.** Seçilen hatlar 44/44 aynı. Event sayısı, kalan risk, toplam amaç ve birincil sapma farkı 0.
- **Yalnız önceki koşuda olan 15 satır:** Bunlar refine noktaları; bu koşuda refine kullanılmadı. Eşiği daha dar aralığa sıkıştırıyor ve teoriyi doğruluyor:

  | δ ($) | Öngörülen c* ($) | Refine ile bulunan aralık ($) |
  |---|---|---|
  | 0.1 | 0.0054 | 0.00514 – 0.00543 |
  | 1 | 0.054 | 0.0514 – 0.0543 |
  | 100 | 5.43 | 5.398 – 5.609 |

- **Yalnız yeni koşuda olan satırlar:** CUME g1'in 59 satırı ve MEAN g4'ün 3 satırı. CUME g1 için önceki sonuç yok.
- DEVIR §7 bulgusu doğrulandı: eşikler δ ile doğrusal ölçekleniyor, CUME g2'de c* = 0.0543·δ. Yeni koşu bunu CUME g1'in üç basamağına genişletiyor.

## 7. Yorum ve sonraki adım
- 0–25 $ aralığındaki kademeli event düşüşü tamamen ε ağırlığından kaynaklanıyor. Eşikler δ ile doğrusal ölçekleniyor, üretim maliyeti hiç değişmiyor. Bu fiziksel bir maliyet–risk ödünleşimi değil, Stage 2 cezasının anahtarlama maliyetiyle yarışmasının sonucu.
- Pratik sonuç:
  - δ = 10 $ ile en yüksek eşik 0.54 $/event. Ana koşulardaki sw = 2000 $ bunun çok üstünde, dolayısıyla ana sonuçlar etkilenmiyor.
  - Çok küçük δ (≤ 0.1 $) seçilirse Stage 2 ödülü çözücü çözünürlüğünün altına iner ve risk ayrımı kaybolur. Bu, lex için δ = 0.01'de görülen sorunun ε'deki karşılığı.
- MEAN g4 ve MAX g1 atlandı. `e_exp2`'ye göre bu vakalarda Stage 2 ödülü sıfır ya da negatif (MAX: l12/l13 eşitliği; MEAN: daha az event'li çözüm aynı zamanda daha az riskli). Yani ε eşiği yok ve δ ölçeklemesi bu vakalarda sınanacak bir şey içermiyor.
- Sıradaki test: `l_exp4` (lex formülasyonlarının güvenilirliği), ardından `l_exp5`. `e_exp6` en sona bırakıldı.
