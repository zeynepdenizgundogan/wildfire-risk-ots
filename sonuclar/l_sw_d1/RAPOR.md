# Rapor: `l_sw_d1`

## 1. Amaç
lex anahtarlama maliyeti taraması — δ = 1 $ (önceki = aynı test, δ = 0.01 $)

`l_sw` (sw ∈ {0 … 10 000} $/event) testini lex δ = 1 $ ile tekrarlar. Soru: δ = 0.01'de lex'in aynı maliyetle
daha düşük riskli çözümü kaçırdığı 2 satır (CUME g2 sw=1000, MEAN g3 sw=250) δ = 1 ile düzeliyor mu, ve
geri kalan 148 satır aynı kalıyor mu?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; lex Stage 2 (δ=1 $)

## 3. Değiştirilenler
e_sw ile aynı ızgara; δ = 1 $ (önceki koşu δ = 0.01 $)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_switching_cost_sensitivity_claude.py`, ortam: `{'RISK_OTS_LEX_TOLERANCE': '1', 'RISK_OTS_RESULTS_SUFFIX': '_d1'}`
- Kod sürümü: `ca2ba0b6c9aed01e2a1be82dcaf7ebbf4adb0b05`, Gurobi 14.0.0, çıkış kodu 0
- Üç parça halinde koştu: ilk iki parça 2 saatlik arka plan sınırında kesildi (103 ve 105. satıra kadar),
  her seferinde aynı `kos` komutu önbellekten (`_cache`) devam etti; son parça 109.6 dk. Toplam ≈ 350 dk.
  Yavaşlık beklenen: MEAN g1 dinamik çözümleri önceki koşuda da tek tek 1 000–5 000 s sürmüştü.
- Çıktılar: `sonuclar/l_sw_d1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; fark: Selected Lines, Static Selected Lines (ayrıntı: `karsilastirma.md`)

- 150/150 OPTIMAL. **Lex Stage 2: 150/150 OPTIMAL** (δ = 0.01'de 149/150), hepsi 1 OA iterasyonu, bütçe
  her satırda sağlanıyor, en uzun 2.1 s. Çıktılarda `Lex Tolerance $` = 1.0.
- Kullanılan tampon (J1 − J_ref) en çok 0.044 $ (MEAN g3 sw=250); ardından CUME g2 sw=1000 (0.010 $),
  CUME g2 sw=5000 (0.008 $). 1 $'lık tamponun en çok %4.4'ü kullanıldı.
- Ana bulgular `l_sw` / `e_sw` ile aynı: sw > 0'da her senaryo statik, dinamik kazanç ≈ 0, topoloji
  sw'den bağımsız, maliyet sw ile doğrusal. Şekiller: `cikti/figures/` (5 adet).

**δ = 0.01'de sorunlu 2 satır:**

| Satır | δ = 0.01 hatlar / risk / lex durumu | δ = 1 hatlar / risk / lex durumu | Toplam amaç farkı |
|---|---|---|---|
| CUME g2 sw=1000 | l2,l12 / 21.120193 / OPTIMAL | **l12,l21 / 20.856176** / OPTIMAL | 2e-6 $ |
| MEAN g3 sw=250 | l2,l12,l22 / 21.571711 / INFEASIBLE \| OA_NOT_CONVERGED | **l12,l18,l22 / 21.332975** / OPTIMAL | 6e-6 $ |

İki satır da `l_delta_tani` ve `l_delta_sweep`'te öngörülen değerlere birebir eşit; kalan risk %1.25 ve
%1.11 düştü, maliyet aynı.

## 6. Önceki sonuçla karşılaştırma
`l_sw` (δ = 0.01 $) ile 150/150 satır eşleşti:
- **Nihai hatlar:** 148/150 aynı; farklı olan yalnızca yukarıdaki 2 sorunlu satır (beklenen düzelme).
- **Kalan risk:** 148 satırda aynı; 2 satırda düştü (−0.264 ve −0.239 score-saat).
- **Toplam amaç:** 150/150'de fark ≤ 6e-6 $. Statik toplam amaç 150/150 birebir aynı; dinamik kazanç farkı ≤ 6e-6 $.
- **Statik hatlar:** 1 satırda farklı: MAX g4 sw=0, l12,l18,l22 → l13,l18,l20. Statik toplam amaç ve statik
  Stage 1 amacı ikisinde de birebir aynı (1 115 622.8246 $/gün). Bu, MAX metriğinin üst sınırlı (cap) olmasından
  doğan eşdeğer çözümlerden biri. Statik çözüm yalnızca dinamik kazancı hesaplamak için kullanılıyor ve
  bu satırdaki dinamik kazanç değişmedi. Bu yüzden sonucu etkilemiyor.

Değişiklik nedeni: δ = 0.01'de lex bütçesi (J_ref + 0.01) çözücünün maliyet gürültüsünden (≈ 0.01–0.04 $)
küçüktü ve aynı maliyetli düşük riskli topoloji bütçeye sığmıyordu. δ = 1'de bu topolojiler bütçeye rahatça giriyor.

## 7. Yorum ve sonraki adım
- δ = 1 $, `l_sw`'deki tek sorunu (2 satır) gideriyor ve başka hiçbir sonucu değiştirmiyor. Lex artık 150/150
  satırda en düşük riskli eşit maliyetli çözümü buluyor; Stage 2 başarısızlığı kalmadı.
- Böylece δ = 1 ile yeniden koşulan 6 lex testi tamamlandı: `l_sanity_d1`, `l_full_d1`, `l_robust_d1`,
  `l_k_d1`, `l_stress_d1` δ = 0.01 ile birebir aynı, `l_sw_d1` yalnızca 2 sorunlu satırda (beklenen yönde) farklı.
- Sıradaki adım: lex ana şekillerini (A–I) δ = 1 sonuçlarından çizmek (`python pipeline/sekil_ciz.py lex _d1`).
