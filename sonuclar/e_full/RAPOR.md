# Rapor: `e_full`

## 1. Amaç
ε ana deney: 3 metrik × 5 gün × hedefler

Makaledeki ana sonuç tablosu: her risk metriği (CUME, MEAN, MAX) ve her risk azaltım hedefi τ için
hangi hatlar kapatılıyor, maliyet ne kadar artıyor, hedef sağlanıyor mu? Bulutta yeniden koşunun
kullanıcının PC'sinde üretilmiş `spatial_risk_ots/results_full` sonucunu tekrarlayıp tekrarlamadığı.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000, yük ×1.00; ε Stage 2 (δ=10 $)

## 3. Değiştirilenler
metrik {CUME, MEAN, MAX} × gün 1–5 × hedef τ ∈ {0, 2.5, 5, 7.5, 10 %} (+ all-on baz)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'full'}`
- Kod sürümü: `aa0e5b6` (ε modeli `main` ile aynı), Gurobi 14.0.0, Python 3.13, 4 çekirdek, süre 46.3 dk, çıkış kodu 0
  (önceki koşunun toplam çözüm süresi 58.7 dk)
- Pipeline: `python pipeline/calistir.py kos e_full`
- Çıktılar: `sonuclar/e_full/cikti/`

## 5. Sonuçlar
- 90 senaryo (75 hedef taraması + 15 all-on baz): hepsi OPTIMAL.
- `post_run_checks.csv`: 1185/1185 kontrol geçti; `cross_run_checks.csv`: maliyet monotonluğu ve
  harmanlanmış amaç iç içe geçme kontrolleri 150/150 geçti. Hiçbir senaryoda yük atma yok.
- Polish'in maliyete etkisi en fazla 0.0005 $.

Yıl ağırlıklı özet (ΔJ = all-on baza göre toplam amaç artışı; hatlar gün 1 / 2 / 3 / 4 / 5):

| Metrik | τ | ΔJ $/gün | Yeniden dağıtım $/gün | Ort. event | En kötü gün min. azaltım % | Kapalı hatlar (g1 / g2 / g3 / g4 / g5) |
|---|---|---|---|---|---|---|
| CUME | 2.5 % | 2 000 | 0 | 1.00 | 5.56 | l21 / l12 / l12 / l21 / l21 |
| CUME | 5 % | 2 000 | 0 | 1.00 | 5.56 | l21 / l12 / l12 / l21 / l21 |
| CUME | 7.5 % | 2 418 | 79 | 1.17 | 7.54 | l21,l31 / l12 / l12 / l12 / l12 |
| CUME | 10 % | 4 000 | 0 | 2.00 | 11.00 | l21,l31 / l12,l21 / l12,l21 / l21,l31 / l21,l31 |
| MEAN | 2.5 % | 2 000 | 0 | 1.00 | 3.59 | l22 / l12 / l12 / l22 / l22 |
| MEAN | 5 % | 4 000 | 0 | 2.00 | 7.08 | l18,l22 / l12,l22 / l12,l22 / l18,l22 / l18,l22 |
| MEAN | 7.5 % | 4 418 | 79 | 2.17 | 7.63 | l18,l22,l34 / l12,l22 / l12,l22 / l12,l22 / l12,l22 |
| MEAN | 10 % | 7 407 | 1 407 | 3.00 | 11.11 | l12,l18,l22 (her gün) |
| MAX | 2.5 % | 2 000 | 0 | 1.00 | 3.26 | l18 / l13 / l13 / l18 / l18 |
| MAX | 5 % | 4 000 | 0 | 2.00 | 6.45 | l18,l20 / l12,l18 / l12,l18 / l18,l20 / l18,l20 |
| MAX | 7.5 % | 6 000 | 0 | 3.00 | 9.32 | l8,l18,l20 / l13,l18,l20 / l13,l18,l20 / l8,l18,l20 / l8,l18,l20 |
| MAX | 10 % | 7 407 | 1 407 | 3.00 | 10.47 | l13,l18,l20 / l13,l18,l20 / l12,l18,l20 / l13,l18,l20 / l13,l18,l20 |

(τ = 0 %: hiçbir hat kapanmıyor, maliyet = all-on baz.) Maliyet artışının büyük kısmı anahtarlama
maliyeti (2000 $/event); yeniden dağıtım maliyeti yalnızca τ = 7.5 % (CUME, MEAN) ve τ = 10 %
(MEAN, MAX) durumlarında sıfırdan büyük.

## 6. Önceki sonuçla karşılaştırma
- **Aynı olanlar (90/90):** çözücü durumu, minimum risk azaltımı, kalan risk (fark 0), event sayısı
  (fark 0), toplam amaç (en büyük fark 0.0004 $).
- **Kapalı hatlar:** 85/90 aynı. Farklı 5 senaryonun hepsi MAX metriğinde ve hepsi **l12 ↔ l13**
  değişimi:

| Senaryo (MAX) | Yeni | Önceki | Kalan risk (ikisi de) | Maliyet farkı $ |
|---|---|---|---|---|
| g1, τ=10 % | l13,l18,l20 | l12,l18,l20 | 21.488 | 0.00002 |
| g2, τ=5 % | l12,l18 | l13,l18 | 22.253 | 0.0005 |
| g3, τ=5 % | l12,l18 | l13,l18 | 22.253 | 0.0002 |
| g3, τ=10 % | l12,l18,l20 | l13,l18,l20 | 21.488 | 0.00007 |
| g4, τ=10 % | l13,l18,l20 | l12,l18,l20 | 21.488 | 0.0001 |

  **Neden:** MAX metriği `bres_max` sütununu kullanıyor ve bu sütun 1.0'da kırpılmış; l12 (108–109)
  ve l13 (108–110) için ikisi de 1.0 (ham `risk_max`: 1.08 / 1.04). Yani MAX metriğinde bu iki hat
  **riskte tam eşit**, maliyette de eşit (fark ≤ 0.0005 $, çözücü toleransı). İki çözüm de gerçekten
  optimal; Stage 2 eşit riskli iki seçenek arasında ayrım yapamaz, hangisinin geleceği çözücüye
  bağlı. Paralel hat simetri kırma bunu kapsamaz, çünkü l12 ve l13 farklı baralara gidiyor.
  (DEVIR §7'deki "MAX'ta eşit riskli l12↔l13 değişimi" ile aynı durum.)
- **Stage 1 (ara adım):** 10 senaryoda Stage-1 topolojisi önceki koşudan farklı. CUME ve MEAN'deki
  6 tanesinde Stage 2 sonucu önceki ile aynı nihai topolojiye getirdi (`e_sanity`'de görülen durum);
  kalan farklar yukarıdaki MAX l12↔l13 eşitliği.

## 7. Yorum ve sonraki adım
- Ana ε sonuçları bulutta, farklı Gurobi sürümüyle yeniden üretildi: risk, event sayısı ve maliyet
  birebir aynı; tek fark MAX metriğinde eşit riskli iki hat arasındaki keyfi seçim.
- Makale için not: MAX metriğinde `bres_max` 1.0'da kırpıldığı için l12/l13 ayırt edilemiyor. Tabloda
  "l12 veya l13" diye belirtmek ya da ham `risk_max` (metrik `max_raw`) ile bir kontrol yapmak
  düşünülebilir; bu, hocanın 1. sorusunda (CUME/MEAN/MAX ayrı inceleme, Aşama 5) ele alınabilir.
- Sıradaki test: `l_full` (lex ana deney; kullanıcı onayıyla başlatıldı).
