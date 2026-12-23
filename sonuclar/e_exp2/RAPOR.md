# Rapor: `e_exp2`

## 1. Amaç
Exp2: ince sw ızgarası

Exp1'de sw=0 ile sw=25 arasında event sayısı çöküyordu. Bu test çöküşün hangi sw değerinde ve hangi mekanizmayla olduğunu buluyor: Stage 2 kapalıyken tek basamaklı bir düşüş mü, açıkken ε ağırlığının belirlediği kademeli bir merdiven mi?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %, ε = δ/24 ile δ = 10 $.
Vakalar: CUME g1, CUME g2, **MEAN g1**, MAX g1. Bunlar betiğin `EXP2_DAYS` ayarı; betik main ile aynı ve değiştirilmedi. Önceki koşu MEAN için betiğin eski varsayılanı olan g4'ü kullanmıştı (bkz. §6).

## 3. Değiştirilenler
sw ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 2, 5, 10, 15, 25} × Stage 2 {kapalı, açık}. Toplam 4 vaka × 22 = 88 çözüm.

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_switching_stage2_diagnostic.py exp2`, ortam: `{}`
- Kod sürümü: `08ef6733882c445720dfa6d232780812b7eecd92`, Gurobi 14.0.0, çıkış kodu 0
- Toplam çözüm süresi 597.9 dk (önceki koşu 554.2 dk). Arka plan işleri 2 saatte kesildiği için test 6 parçada koşuldu (50, 3, 4, 4, 3 ve 24 çözüm). Betik `runs.csv`'de bulunan senaryoları atlayarak devam etti. `manifest.json`'daki "65.6 dk" yalnızca son parçanın süresi.
- Sürenin neredeyse tamamı MEAN g1'den geliyor: sw > 0 olan her çözüm 144–2 845 sn sürdü. CUME ve MAX çözümleri en fazla 76 sn.
- Çıktılar: `sonuclar/e_exp2/cikti/`. İçerik: `runs.csv`, `hourly_topology.csv`, `weighted_summary.csv` ve `figures/exp2_{cum,mean,max}.png`.

## 5. Sonuçlar
- **88/88 OPTIMAL.** Event sayımı kontrolü 88/88 tutarlı ve yük atma yok. Stage 2 açık olan 44 satırın hepsi ispatlı optimal (`Stage-2 Proven Optimal?`). Çözücü çözünürlüğü 0.0010–0.0013 $.
- **Üretim maliyeti sw ve Stage 2'den bağımsız.** Her vakada 22 satırın maliyeti aynı. Değişen yalnızca topoloji ve risk.

### Event sayısı (günlük)

| sw ($) | CUME g1 kapalı | CUME g1 açık | CUME g2 kapalı | CUME g2 açık | MEAN g1 kapalı | MEAN g1 açık | MAX g1 kapalı | MAX g1 açık |
|---|---|---|---|---|---|---|---|---|
| 0 | 33 | 9 | 3 | 3 | 43 | 11 | 33 | 13 |
| 0.001 | 3 | 9 | 2 | 3 | 3 | 3 | 3 | 3 |
| 0.01 | 2 | 5 | 2 | 3 | 3 | 3 | 3 | 3 |
| 0.1 | 2 | 3 | 2 | 3 | 3 | 3 | 3 | 3 |
| 0.5 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | 3 |
| 1 – 25 | 2 | 2 | 2 | 2 | 3 | 3 | 3 | 3 |

### Stage 2 kapalı: tek basamak
Event sayısı 0 ile 0.001 $ arasında doğrudan minimuma iniyor: CUME için 2, MEAN ve MAX için 3 (CUME g1'de 0.001 $'da 3, 0.01 $'dan itibaren 2). sw > 0 olunca kalan tek kriter maliyet ve event sayısı. Risk amaç fonksiyonunda yer almadığı için, eşit maliyetli 2–3 hatlık topolojiler arasında seçim keyfi. Örnekler:
- **CUME g2:** l2,l12 / l4,l13 / l12,l27. Ortalama risk azalması %10.18–%12.00.
- **MEAN g1:** sw = 2 ve 5'te l13,l20,l22 (%10.90), diğerlerinde l12,l18,l22 (%11.11).
- **MAX g1:** l12/l13 ve l20/l22 arasında gidip geliyor.
- **CUME g1, sw = 25:** l21,l38 (%10.06), diğer sw değerlerinde l21,l31 (%11.00).

### Stage 2 açık: ε ile belirlenen merdiven
ε = 10/24 = 0.4167 $/(pay·saat). N event'ten N' event'e geçiş, sw ≥ c* = ε·ΔR/ΔN olduğunda gerçekleşmeli. Burada ΔR, daha az event'li çözümün fazladan kalan riski; ΔN, kaybedilen event sayısı.

| Vaka | Geçiş | ΔR (pay·saat) | c* = ε·ΔR/ΔN ($) | Gözlenen aralık ($) |
|---|---|---|---|---|
| CUME g1 | 9 → 5 | 0.09235 | **0.0096** | 0.001 – 0.01 ✓ |
| CUME g1 | 5 → 3 | 0.27704 | **0.0577** | 0.01 – 0.1 ✓ |
| CUME g1 | 3 → 2 | 1.07052 | **0.446** | 0.1 – 0.5 ✓ |
| CUME g2 | 3 → 2 | 1.30435 | **0.543** | 0.5 – 1 ✓ |
| MEAN g1 | 11 → 3 | −0.00217 | < 0 | 0 – 0.001 ✓ |
| MAX g1 | 13 → 3 | 0 | 0 | 0 – 0.001 ✓ |

- CUME'da her basamak, öngörülen c* eşiğinin tam ızgara aralığına düşüyor. Merdiven tamamen ε ağırlığının ürünü.
- **MEAN g1, sw = 0, Stage 2 açık:** 11 event'li çözümün riski (21.33514), 3 event'li çözümün riskinden (21.33298) daha yüksek. Yani 3 event'li çözüm hem daha az anahtarlamalı hem daha az riskli. Çözücünün sw = 0'da onu bulamamasının sebebi farkın küçüklüğü: ε·ΔR = 0.0009 $, çözücü çözünürlüğünün (≈ 0.0012 $) altında kalıyor. sw = 0.001 $ olduğunda 8 event × 0.001 = 0.008 $'lık fark çözünürlüğü aşıyor ve 3 event'e iniliyor.
- **MAX g1:** l12 ile l13 her saatte eşit risk ve eşit maliyet veriyor (ΔR = 0). Bu yüzden ilk pozitif sw'de 3 event'e iniliyor; hangi hattın seçildiği keyfi.

Şekiller: `cikti/figures/exp2_cum.png`, `exp2_mean.png`, `exp2_max.png`. Her şekilde üç panel var: event sayısı, ortalama risk azalması ve ε·R terimi; x ekseni symlog sw.

## 6. Önceki sonuçla karşılaştırma
- **Eşleşme:** 66 satır eşleşti (CUME g1, CUME g2, MAX g1). Önceki koşu MEAN g4, yeni koşu MEAN g1 kullandığı için 22 + 22 satır eşleşmedi.
- **Stage 2 açık (33 eşleşen satır):** Kalan risk 33/33 birebir aynı (fark 0), event sayıları aynı. Merdiven ve eşikler önceki koşuyla aynı. Hat farkı yalnızca MAX g1'de l12↔l13 ve l20↔l22 değişimleri (4 satır); bunlar eşit riskli ikizler.
- **Stage 2 kapalı:** Event sayısı tek satırda farklı. CUME g1 sw = 0'da 33 event çıktı, öncekinde 21. sw = 0'da maliyeti eşit yüzlerce çözüm olduğundan bu fark beklenen bir sonuç. sw > 0 olan tüm satırlarda event sayısı aynı. 17 satırda seçilen hatlar farklı; bu, risk amaçta yer almadığında beklenen keyfi seçim.
- **Maliyet:** Toplam amaç ve üretim maliyeti farkı en fazla 5.8e-6 $.
- **MEAN:** Yeni g1 sonuçları önceki g4 sonuçlarıyla aynı yapıda. Stage 2 kapalıyken sw = 0'da 43 event (g4'te 51). Stage 2 açıkken sw = 0'da 11 event (g4'te 5) ve riski 3 event'li çözümden yüksek, g4'te de aynı durum vardı. sw ≥ 0.001'de 3 event ve l12,l18,l22 seçiliyor (21.332975). Stage 2 kapalıyken arada l13,l20,l22'ye kayıyor (21.384954): g1'de sw = 2 ve 5'te, g4'te sw = 10 ve 15'te. Bu kayma keyfi.
- **DEVIR §7 bulguları doğrulandı:** (i) Stage 2 kapalıyken düşüş 0 ile 0.001 $ arasında bitiyor. (ii) Stage 2 açıkken merdiven var; CUME g1 eşikleri 0.0096, 0.058 ve 0.446 $.

## 7. Yorum ve sonraki adım
- 0–25 $ aralığındaki kademeli düşüşün fiziksel bir karşılığı yok. Stage 2 kapalıyken event sayısı ilk pozitif sw'de minimuma iniyor. Stage 2 açıkken iniş ε·ΔR/ΔN eşiklerinde, basamak basamak oluyor ve eşikler δ = 10 $ ile ölçekleniyor. Bunu bir sonraki test olan `e_exp4` sınayacak (beklenti: c* ∝ δ).
- Üretim maliyeti tüm ızgarada sabit. Bu, `e_exp3`'ün sonucuyla tutarlı: sw = 0'daki fazla anahtarlama ekonomik olarak gereksiz.
- Pratik sonuç: Ana koşularda kullanılan sw = 2000 $ tüm bu eşiklerin çok üstünde kalıyor, dolayısıyla ana sonuçlar bu artefakttan etkilenmiyor.
- Sıradaki test: `e_exp4` (ε duyarlılığı; δ ∈ {0.01, 0.1, 1, 100}). Ardından `e_exp6`.
