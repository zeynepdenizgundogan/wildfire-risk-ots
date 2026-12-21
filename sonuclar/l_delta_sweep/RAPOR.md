# Rapor: `l_delta_sweep`

## 1. Amaç
Lex Stage 2'deki maliyet tamponu δ'nın (J1 ≤ J_ref + δ) ne kadar olması gerektiğini bulmak. δ büyüdükçe ne kadar ek maliyetle ne kadar ek risk azalışı elde edildiğine (Pareto) ve sonuçların hangi δ aralığında değişmediğine bakıldı. Çıkış noktası `l_sw` / `l_delta_tani` oldu: orada δ = 0.01 $ çözücünün maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükteydi ve 2 satırda daha düşük riskli, aynı maliyetli topoloji kaçırılmıştı.

## 2. Sabit tutulanlar
RTS-24, 24 saat, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %, yük ×1.00, dinamik; lex Stage 2 (oa, J_ref polished). Model kodu değişmedi; δ yalnızca `RISK_OTS_LEX_TOLERANCE` ortam değişkeniyle verildi (her δ ayrı süreçte).

## 3. Değiştirilenler
- δ ∈ {0.1, 0.5, 1, 5, 10, 50, 100} $
- Vakalar: 3 metrik (CUME, MEAN, MAX) × gün 1–5, sw = 2000 $/event (15 ana vaka), ayrıca `l_sw`'deki iki sorunlu vaka: CUME g2 sw=1000 ve MEAN g3 sw=250.
- Referans δ = 0.01 $: yeniden çözülmedi, `l_full` (ana vakalar) ve `l_sw`'den (2 ek vaka) okundu.

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_lex_delta_sweep_claude.py` (pipeline: `kos l_delta_sweep`), ortam: `{}`
- Kod sürümü: `7ca2d04d749c4234858e8d8aeca194913206afc3`, Gurobi 14.0.0, süre 103.0 dk, çıkış kodu 0
- 119 çözüm (7 δ × 17 vaka); her çözüm bittiğinde satır kaydedildi. Analiz: `python run_lex_delta_sweep_claude.py --analiz`
- Çıktılar: `sonuclar/l_delta_sweep/cikti/`
  - `all_runs.csv` (119 satır, tüm `lex_*` tanı sütunları)
  - `pareto_satirlar.csv` (δ=0.01 referansı dahil, satır bazında ek maliyet / risk azalışı)
  - `pareto_ozet.csv` (metrik × δ, yıl ağırlıklı)
  - `figures/pareto_delta.png`

## 5. Sonuçlar
**Çözücü:** 119/119 OPTIMAL. Lex Stage 2 her satırda OPTIMAL, 1 OA iterasyonu, en uzun 3.8 s. Bütçe ihlali yok.

**Yıl ağırlıklı özet (sw = 2000, 15 ana vaka; ağırlıklar g1–g5 = 62/82/33/74/114 gün):**

| Metrik | δ = 0.01 … 10 $ | δ = 50 ve 100 $ |
|---|---|---|
| CUME | referansla aynı (ek maliyet 0, kalan risk 21.2020) | +3.50 $/gün, kalan risk 21.0443 (−0.74 %), 1 günde topoloji değişti |
| MEAN | referansla aynı (21.3330) | aynı |
| MAX | referansla aynı (21.4880) | aynı |

**Tek değişiklik: CUME g5, δ ≥ 50 $**
- Topoloji l21,l31 yerine l12,l21 oldu. Anahtarlama sayısı aynı kaldı (2 event); fark yalnızca redispatch.
- Maliyet +11.21 $/gün (1 107 822.79 → 1 107 834.00 $ üretim maliyeti).
- Günlük kalan risk 21.3611'den 20.8562'ye indi (−2.36 %). Saatlik minimum azaltım %11.00'den %13.10'a çıktı.
- Yani bu verideki ilk gerçek maliyet–risk ödünleşimi **11.21 $** eşiğinde. δ = 10 bu eşiğin hemen altında kalıyor, δ = 50 üstünde.

**İki sorunlu `l_sw` vakası:** δ = 0.1 $'dan itibaren düzeliyor ve δ = 100'e kadar aynı kalıyor (`l_delta_tani`'yi doğruluyor).
- CUME g2 sw=1000: l12,l21, risk 20.8562
- MEAN g3 sw=250: l12,l18,l22, risk 21.3330, lex OPTIMAL

**Lex tamponu ne kadar kullanıyor (final maliyet − J_ref):**
- δ ≤ 10 $ olan bütün satırlarda en fazla 0.015 $. Bu, tamamen çözücü gürültüsü; tampon yalnızca gürültüyü yutmak için kullanılıyor.
- Tek gerçek kullanım CUME g5, δ ≥ 50 $: 11.21 $.

**Şekil:** `cikti/figures/pareto_delta.png`. Sol panel Pareto eğrisi. Sağ panel δ'ya karşı ek maliyeti log eksende gösteriyor; noktalı çizgi ek maliyet = δ. δ = 0.1–10 arasında eğri düz bir plato.

## 6. Önceki sonuçla karşılaştırma
- **δ = 0.01 referansı (`l_full`):** 15 ana vakanın 15'inde δ = 0.1…10 sonuçları topoloji, maliyet ve risk olarak birebir aynı. Sw = 2000'deki ana sonuçlar δ = 0.01'den etkilenmemiş.
- **`l_sw` (δ = 0.01):** sorunlu 2 satır δ ≥ 0.1'de düzeliyor. İkisi de aynı maliyetle daha düşük risk veriyor (CUME g2 sw=1000 için −0.264, MEAN g3 sw=250 için −0.239 risk-skor-saat).
- **`l_delta_tani`:** δ = 0.1 sonuçları birebir tekrarlandı.
- **ε yöntemi (örtük tavan ≈ 10 $):** δ = 10 (ve 0.1–5) ile lex, `e_full`'deki ε sonuçlarıyla (K=3, τ=10 %) 15/15 vakada aynı topoloji ve aynı kalan riski veriyor (CUME g5 = l21,l31 dahil). Bu tutarlı: 11.21 $'lık ödünleşim ε'nin örtük 10 $ tavanının da üstünde.

## 7. Yorum ve sonraki adım
**Yorum**
- Bu modelde maliyet manzarası çok "basamaklı". Eşit maliyetli alternatifler ya gürültü düzeyinde ayrışıyor (≤ 0.04 $) ya da en yakın gerçek alternatif ≥ 11 $ uzakta. Arada (0.04 $ ile 11 $ arasında) hiç topoloji yok.
- Bu yüzden δ ∈ [0.1, 10] $ aralığının tamamı aynı sonucu veriyor; sonuç δ seçimine karşı **sağlam**.
- δ = 0.01 bu platonun altında kalıyor: gürültüden küçük olduğu için bazı satırlarda en düşük riskli eşit maliyetli topolojiyi kaçırabiliyor.
- δ ≥ 50 artık "tampon" değil, bilinçli maliyet–risk ödünleşimi. CUME g5'te 11.21 $/gün'e %2.4 risk azalışı alınıyor; bu ayrı bir politika sorusu (ağırlıklı yöntem veya ε-kısıt taraması konusu), lex tamponunun işi değil.

**Öneri: δ = 1 $**
- En büyük gözlenen gürültünün (0.044 $) yaklaşık 20 katı, ilk gerçek ödünleşimin (11.21 $) yaklaşık 10 katı altında; iki taraftan da güvenli pay bırakıyor.
- Günlük maliyetin (~10⁶ $) yaklaşık 1 ppm'i; "göreli tolerans 10⁻⁶" olarak savunması kolay.
- δ = 0.1 de bu veride aynı sonucu veriyor, ancak gürültüye karşı payı yalnızca 2–3 kat.

**Sonraki adım (kullanıcı kararı)**
- δ = 0.01 ile koşulan lex testlerinin (`l_sanity`, `l_full`, `l_robust`, `l_k`, `l_stress`, `l_sw`) seçilen δ ile yeniden koşulup koşulmayacağı kararlaştırılacak.
- Bu taramaya göre yalnızca gürültünün 0.01'i aştığı satırlar değişebilir. `l_sw`'de 2 satır kesin değişiyor; `l_stress`'te gürültü 0.022 $'a çıkmıştı, kontrol gerekebilir.
