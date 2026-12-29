# Rapor: `e_exp4`

## 1. Amaç
Exp4ε: sw eşikleri δ ile ölçekleniyor mu

`e_exp2`'de ε Stage 2 açıkken event sayısı c* = ε·ΔR/ΔN eşiklerinde basamak basamak düşüyordu (ε = δ/24). Bu test eşiklerin δ ile **doğrusal** ölçeklenip ölçeklenmediğini sınıyor. Ölçekleniyorsa 0–25 $ arasındaki kademeli düşüş fiziksel bir ödünleşim değil, ε ağırlığının yarattığı bir model artefaktı demektir.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; ε Stage 2.
**Kapsam:** Betiğin 4 vakasının tamamı: CUME g2, CUME g1, MEAN g4, MAX g1. MEAN g4 ve MAX g1 önce atlanmıştı. Sonra kullanıcı kararıyla tamamlandı (bkz. §4).

## 3. Değiştirilenler
- δ ∈ {0.01, 0.1, 1, 100} $. δ = 10 satırları `e_exp2`'den alındı.
- sw ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 5, 10, 25} ("base" noktaları).
- Ek olarak, öngörülen her c* eşiğinin 0.8 ve 1.25 katında birer "theory-bracket" noktası.

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_eps_sensitivity_diagnostic.py`, ortam: `{}`. Betik değiştirilmedi.
- Betik 4 vakayı sırayla koşar: CUME g2 → CUME g1 → MEAN g4 → MAX g1. Koşu tamamlanmış satırları atlayarak devam edebiliyor, bu yüzden iş 6 parçada bitti:
  1. **İlk parça** (2026-12-23). CUME g2 (44 çözüm, 37.6 dk) ve CUME g1 (59 çözüm, 46.5 dk) bitti, MEAN g4'ün ilk 3 çözümü yapıldı. Ardından 2 saatlik arka plan sınırına takıldı. Kullanıcı ilk başta MEAN g4 ve MAX g1'i atlamaya karar verdi ve rapor CUME verisiyle yazıldı (commit defe772).
  2. **Devam parçaları** (2026-12-29). Kullanıcı "MEAN g4 de olsun" dedi. Aynı `kos e_exp4` komutu 5 kez çalıştırıldı: 4 × 120 dk (sınıra takıldı) ve 14.9 dk (bitti).
- **MEAN g4 yavaş.** Stage 2'deki tek çözüm 576–1512 sn sürdü, MEAN g4 toplamda 475 dk. MAX g1 ise çözüm başına ≈ 1 dk sürdü (32 dk). CUME toplamı 84 dk.
- Toplam: 175 çözüm. Çözüm süresi toplamı 591 dk, duvar saati ≈ 615 dk. Kod sürümü `manifest.json`'da; Gurobi 14.0.0.
- Çıktılar: `sonuclar/e_exp4/cikti/`. İçerik: `runs.csv` (175 satır), `combined_runs.csv` (`e_exp2`'nin δ = 10 ve Stage 2 kapalı satırları dahil), `thresholds.csv`, `theory_slopes.csv`, `summary_*.csv` ve `figures/`. Dört şekil artık 4 vakanın hepsini içeriyor.
- **MEAN g4'ün δ = 10 değeri:** `e_exp2` MEAN için g1'i koştuğundan MEAN g4 panelinde δ = 10 çizgisi ve Stage 2 kapalı çizgisi yok. MEAN g4'ün δ = 10 değerleri `e_exp6`'da var; §6'da karşılaştırıldı.

## 5. Sonuçlar
- **175/175 çözüm OPTIMAL** (CUME 103, MEAN g4 36, MAX g1 36). Stage 2'nin hepsi ispatlı optimal ve event sayımı tutarlı. Yük atma yok.
- **Üretim maliyeti** her (gün, δ) grubunda sw'den bağımsız. Fark CUME'de ≤ 7e-8 $, MEAN g4'te ≤ 2e-5 $, MAX g1'de ≤ 6e-6 $.
- **Birincil maliyet sapması** δ ile sınırlı. Bu sapma, ε'nin riske karşılık ödemeyi kabul ettiği anahtarlama maliyetinden geliyor. En büyük değerler:

  | δ ($) | En büyük sapma ($) |
  |---|---|
  | 0.1 | 0.004 |
  | 1 | 0.04 |
  | 100 | 5.0 |

  Sapma δ'yı hiçbir zaman aşmıyor. MEAN g4 ve MAX g1'de sapma her δ'da ≤ 0.02 $. Bunlar polish adımının yarattığı küçük negatif farklar, gerçek bir maliyet ödenmiyor.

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


**MEAN g4** (`thresholds.csv`: "resolution / tie artefact"; ε eşiği yok):

- sw > 0'da 4 δ'nın hepsi ve 8 maliyetin hepsi aynı sonucu veriyor: l12,l18,l22, 3 event, R = 21.3330. Burada daha az event'li çözüm aynı zamanda en az riskli çözüm. Stage 1 bunu zaten seçiyor, yani Stage 2'nin ödülü sıfır. sw ile δ arasında sınanacak bir eşik yok.
- Tek fark sw = 0'da çıkıyor. Orada anahtarlama ücretsiz olduğu için Stage 1 eşit maliyetli pek çok topoloji arasından rastgele birini seçiyor. Stage 2 en az riskliyi ancak ödül çözünürlüğü aşarsa buluyor:

  | δ ($) | sw = 0 sonucu | ε·ΔR, en iyiye göre ($) | Çözünürlük ≈ 0.0011 $ ile kıyas |
  |---|---|---|---|
  | 0.01, 0.1 | 53 event, R = 21.3744 | 53 → 3: (δ/24)·0.0414 = 1.7e-5 / 1.7e-4 | altında: ayırt edilemiyor |
  | 1 | 5 event, R = 21.3345 | 53 → 5: 0.0017 ✓; 5 → 3: (1/24)·0.0016 = 6.5e-5 | ilki üstünde, ikincisi altında |
  | 10 (`e_exp6`) | 5 event, R = 21.3345 | 5 → 3: 6.5e-4 | altında |
  | 100 | 3 event, R = 21.3330 | 5 → 3: 0.0065 ✓ | üstünde: en iyiye ulaşıyor |

  Her satır çözünürlük kuralına birebir uyuyor: ε·ΔR > çözünürlük ise Stage 2 o farkı görüyor, değilse görmüyor.

**MAX g1** (`thresholds.csv`: "resolution / tie artefact"; ε eşiği yok):

- sw > 0'da hep 3 event seçiliyor. Fark yalnızca hangi 3 hattın seçildiğinde:
  - En iyisi R = 21.4880: l12,l18,l20 ya da l13,l18,l20. Bu ikisi eşit, çünkü MAX metriği 1.0'da kırpıldığı için l12 ile l13 aynı riski veriyor.
  - Daha kötüsü R = 21.5268: l12/l13,l18,l22.
  - Fark ΔR = 0.0388 ve ΔN = 0, yani ε'nin anahtarlama maliyetiyle yarıştığı bir eşik yok.
- Stage 2'nin ayırt etmesi gereken ödül (δ/24)·0.0388. Bu δ = 0.01'de 1.6e-5 $, δ = 0.1'de 1.6e-4 $, ikisi de çözünürlüğün (0.00125 $) altında. δ = 1'de 0.0016 $, yani çözünürlüğün üstünde.
- Gözlenen tablo bununla birebir aynı:
  - **δ = 0.01:** 9 maliyetin 4'ünde kötü topoloji (R 21.5268). Bunlar sw 0.001, 0.01, 0.1 ve 25.
  - **δ = 0.1:** 3'ünde kötü topoloji. Bunlar sw 0.001, 0.01 ve 25.
  - **δ ≥ 1:** 36 satırın hepsinde (δ = 10'da `e_exp2` dahil) en iyi R = 21.4880.
  - Stage 2 kapalıyken kötü topoloji sw 0.001–0.1 ve 25'te çıkıyor (`risk_vs_cost.png`'deki siyah çizgi). Yani küçük δ'lu Stage 2 buradaki rastgele seçimi kısmen düzeltebiliyor, ama güvenilir değil.
- sw = 0'da event sayısı 13 (δ = 100'de 17). R her durumda 21.4880, yani bunlar eşit riskli seçenekler arasında anahtarlama ücretsiz olduğu için çıkan rastgele farklar.

Şekiller (`cikti/figures/`):
- `events_vs_cost.png`: event sayısı ile sw, δ'ya göre renkli.
- `thresholds_theory_vs_observed.png`: öngörülen ile gözlenen eşik. CUME noktaları y = x çizgisi üzerinde. MEAN ve MAX'ta öngörülen eşik olmadığı için bu şekilde nokta yok.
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

- **Yalnız yeni koşuda olan 131 satır:** CUME g1'in 59, MEAN g4'ün 36, MAX g1'in 36 satırı. Bu vakalar için önceki sonuç yok.
- **MEAN g4, `e_exp6` ile tutarlı.** `e_exp6` aynı günü δ = 10'da koşmuştu. sw > 0'da l12,l18,l22 ve R = 21.3330, sw = 0'da R = 21.3345 vermişti. Bu koşudaki δ = 1 ve δ = 100 satırları bu iki değerin iki yanında kalıyor (§5 tablosu).
- **MAX g1, `e_exp2` ile tutarlı.** `e_exp2`'nin δ = 10 satırlarının hepsinde R = 21.4880; bu, δ = 1 ve δ = 100'le aynı.
- DEVIR §7 bulgusu doğrulandı: eşikler δ ile doğrusal ölçekleniyor, CUME g2'de c* = 0.0543·δ. Yeni koşu bunu CUME g1'in üç basamağına genişletiyor. MEAN g4 ve MAX g1'de ise ölçeklenecek bir eşik olmadığı veriyle de gösterildi.

## 7. Yorum ve sonraki adım
- 0–25 $ aralığındaki kademeli event düşüşü tamamen ε ağırlığından kaynaklanıyor. Eşikler δ ile doğrusal ölçekleniyor, üretim maliyeti hiç değişmiyor. Bu fiziksel bir maliyet–risk ödünleşimi değil, Stage 2 cezasının anahtarlama maliyetiyle yarışmasının sonucu.
- **MEAN g4 ve MAX g1'de ε eşiği yok.** En az riskli topoloji en az event'li olanla aynı, ya da aynı event sayısında. Bu yüzden δ'nın tek etkisi çözünürlük üzerinden oluyor: ε·ΔR, çözünürlüğü (≈ 0.001 $) aşmazsa Stage 2 daha iyi topolojiyi göremiyor.
  - MAX g1'de bunun için δ ≥ 1 gerekiyor.
  - MEAN g4'te sw = 0'daki küçük (0.0016) farkı görmek için δ ≥ 100 gerekiyor, ama bu yalnız sw = 0'da önemli.
- Pratik sonuç:
  - δ = 10 $ ile en yüksek eşik 0.54 $/event. Ana koşulardaki sw = 2000 $ bunun çok üstünde, dolayısıyla ana sonuçlar etkilenmiyor.
  - Çok küçük δ (≤ 0.1 $) seçilirse Stage 2 ödülü çözücü çözünürlüğünün altına iner ve risk ayrımı kaybolur. Bu, lex için δ = 0.01'de görülen sorunun ε'deki karşılığı, şimdi MAX g1'de de doğrudan görüldü.
  - Bu sonuç `e_delta_sweep`'in alt sınırıyla (δ ≥ 1) uyumlu.
- Bu test ile durum.md'deki bütün yeniden koşu testleri tam kapsamıyla bitti. Sıradaki iş: toplantı notları için ayrı branch.
