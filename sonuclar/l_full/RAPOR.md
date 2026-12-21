# Rapor: `l_full`

> **Not (2026-12-21):** Bu test lex δ = 0.01 $ ile koşuldu. `l_sw` ve `l_delta_tani`, δ = 0.01'in çözücünün
> maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükte olduğunu gösterdi. δ seçimi lex δ taramasının (Pareto)
> sonucuna göre gözden geçirilecek; bu test gerekirse yeni δ ile yeniden koşulacak.

## 1. Amaç
lex ana deney

`e_full` ile aynı 90 senaryo, Stage 2 lex yöntemiyle (min R s.t. J1 ≤ J_ref + δ, δ = 0.01 $, oa).
Sorular: (a) bulut lex sonucu (`onceki_sonuclar/lex/full_lex`) yeniden üretiliyor mu, (b) lex ile ε
ana sonuçta farklı topoloji/maliyet/risk veriyor mu?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; lex Stage 2 (δ=0.01 $)

## 3. Değiştirilenler
e_full ile aynı ızgara: metrik {CUME, MEAN, MAX} × gün 1–5 × τ ∈ {0, 2.5, 5, 7.5, 10 %} (+ all-on baz)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'full', 'RISK_OTS_LEX_TOLERANCE': '0.01'}`
- Kod sürümü: `aa0e5b6`, Gurobi 14.0.0, Python 3.13, 4 çekirdek, süre 33.6 dk, çıkış kodu 0
  (toplam çözüm süresi: yeni lex 33.0 dk, önceki lex 36.8 dk, yeni ε 45.6 dk)
- Pipeline: `python pipeline/calistir.py kos l_full`
- Çıktılar: `sonuclar/l_full/cikti/`

## 5. Sonuçlar
- 90/90 OPTIMAL; `post_run_checks.csv` 1185/1185, `cross_run_checks.csv` 150/150 geçti. Yük atma yok.
- Lex Stage 2: 90/90 `OPTIMAL`, bütçe 90/90 sağlandı, risk açığı en fazla 1.6e-8, her senaryoda
  1 OA iterasyonu yetti, lex Stage 2 süresi en fazla 3.9 s.
- Polish'in maliyete etkisi en fazla 3e-8 $ (ε'da 5e-4 $): lex dağıtımı zaten neredeyse tam optimal.
- Metrik × τ özet tablosu `e_full` raporundakiyle aynı (risk, event, maliyet aynı; bkz. §6).

## 6. Önceki sonuçla karşılaştırma
**Önceki bulut lex koşusuyla:** 90/90 birebir aynı. Stage-1 topolojisi, nihai hatlar ve saatleri,
event sayısı, kalan risk ve toplam amaç aynı (fark 0.0). Aynı ortam (bulut) ve aynı çözücü
davranışı olduğu için beklenen sonuç bu.

**Yeni ε koşusuyla (`e_full`):**

| Karşılaştırılan | Sonuç |
|---|---|
| Stage-1 topolojisi | 90/90 aynı (aynı Gurobi, aynı Stage 1) |
| Kalan risk | 90/90 aynı (fark 0) |
| Event sayısı | 90/90 aynı |
| Toplam amaç | en büyük fark 1.3e-6 $ |
| Kapalı hatlar | 87/90 aynı |

Farklı 3 senaryonun hepsi yine MAX metriğinde l12 ↔ l13 (bu iki hat MAX'ta riskte eşit, `bres_max`
ikisi de 1.0):

| Senaryo (MAX) | lex | ε | Kalan risk (ikisi de) |
|---|---|---|---|
| g2, τ=5 % | l13,l18 | l12,l18 | 22.253 |
| g2, τ=7.5 % | l12,l18,l20 | l13,l18,l20 | 21.488 |
| g3, τ=5 % | l13,l18 | l12,l18 | 22.253 |

Önceki bulgu "86/90 aynı, farklar MAX'ta l12↔l13" idi; yeni koşuda 87/90 ve farkların niteliği aynı.

## 7. Yorum ve sonraki adım
- Ana sonuç değişmiyor: δ = 10 $ ile ε ve δ = 0.01 $ ile lex aynı risk, aynı event sayısı ve aynı
  maliyeti veriyor. Tek fark MAX metriğinde riskte eşit iki hat arasındaki keyfi seçim; bu bir
  yöntem farkı değil, metriğin (1.0'da kırpılmış `bres_max`) bu iki hattı ayırt edememesi.
- Lex bulutta tam tekrarlanabilir: önceki koşuyla bit bit aynı.
- Sıradaki testler (Aşama 1, ε): `e_robust`, `e_k`, `e_stress`, `e_gap`, `e_sw`.
