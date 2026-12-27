# Rapor: `l_exp4`

## 1. Amaç
Exp4lex: lex Stage 2 güvenilir çözülüyor mu

Lex Stage 2 (min R s.t. J1 ≤ J_ref + δ) gerçek RTS-24 modelinde güvenilir çözülebiliyor mu, ve üç bütçe formülasyonundan (qcshift, oa, qcraw_old) hangisi doğru sonucu **ispatlı** veriyor? Bu test, lex testlerinde neden `oa` kullanıldığını gerekçelendiriyor. Ek olarak her sw için econ (Stage 2 kapalı) ve eps (δ = 10 $) referans satırları da koşuldu.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; CUME gün 1

## 3. Değiştirilenler
sw ∈ {0, 0.1, 1, 25} × δ ∈ {0, 0.01, 1} × lex formülasyonu (qcshift, oa, qcraw_old)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_lexicographic_diagnostic.py pilot --costs 0 0.1 1 25 --deltas 0 0.01 1 --variants qcshift oa qcraw_old`, ortam: `{}`
- Kod sürümü: `588b67ae243dbb872393b81576c0a1e84f77d291`, Gurobi 14.0.0, süre 31.66 dk (yalnız son parça), çıkış kodu 0
- Çıktılar: `sonuclar/l_exp4/cikti/`
- Toplam çözüm süresi 132.7 dk, 2 parça: ilk parça 2 saat sınırında 40/44'te kesildi, ikinci parça kalan 4 çözümü yaptı.
  - Formülasyonlara göre süre: oa 12 çözüm 4.8 dk (en uzun 44 s); qcraw_old 12 çözüm 48.2 dk; qcshift 12 çözüm 74.9 dk. Lex Stage 2 süre sınırı 1 800 s.
- **Komut notu:** Betiğin varsayılan `pilot` ızgarası 162 çözümdü (5 varyant × 5 δ × 6 sw). Komut, test tanımına ve önceki koşuya uyacak şekilde `pipeline/testler.py`'de 44 çözüme sabitlendi; betik değiştirilmedi.
  - Bu düzeltmeden önceki kısa denemeden `runs.csv`'de sw = 0.01 için econ/eps satırı kaldı (2 satır). Izgara dışındalar, yorumlanmadı.

## 5. Sonuçlar

`Solver Status` sütunu Stage 1'in durumu (46/46 OPTIMAL). Lex Stage 2'nin asıl durumu `lex_status` / `lex_proven_optimal` sütunlarında.

### Sayısal güvenilirlik (lex Stage 2 durumu, 12 hücre / formülasyon)

| δ | qcshift | oa | qcraw_old |
|---|---|---|---|
| 0 | sw = 0: **INFEASIBLE** (econ çözümüne düşüyor: 33 event, R = 21.4537); sw = 0.1 ve 1: **TIME_LIMIT** (1 800 s, ispat yok); sw = 25: OPTIMAL | 4/4 OPTIMAL, ispatlı, 1 OA iterasyonu | sw = 0: **SUBOPTIMAL** (703 s; 13 event, R = 19.92254, doğrusu 19.92121); sw = 25: **SUBOPTIMAL**, daha riskli topoloji (l21,l38, R = 21.5856; doğrusu 21.3611) |
| 0.01 | 4/4 OPTIMAL | 4/4 OPTIMAL | sw = 25: **SUBOPTIMAL** (l21,l38, R = 21.5856); diğer 3 OPTIMAL (32–92 s) |
| 1 | sw = 1: **yanlış ama "OPTIMAL ispatlı"**: R = 20.7605 (l8,l21,l31), oysa aynı bütçede R = 20.2906 (l2,l21,l31) mümkün; diğer 3 doğru | 4/4 OPTIMAL | sw = 1: **TIME_LIMIT** (1 825 s; R = 21.3328, l10,l21,l31; bound 20.2906) |

- **oa: 12/12 ispatlı OPTIMAL ve doğru.** Her hücrede tek OA iterasyonu yetiyor (MILP topolojisi sabit topoloji QP kontrolünü ilk seferde geçiyor). Bütçe ihlali ≤ 7.9e-9 $.
- **qcshift: 12'den 4'ü hatalı.** En tehlikelisi sw = 1, δ = 1 hücresi: çözücü "OPTIMAL, ispatlı" diyor ama sonuç 0.47 pay·saat daha riskli. `agreement.csv`'de bu hücre "Proven Agree? = False" olarak işaretli (oa 20.2906, qcshift 20.7605). Yani qcshift'in ispat sertifikasına güvenilemiyor.
- **qcraw_old (eski MIQCP): 12'den 4'ü hatalı.** δ = 0'da takılıyor, sw = 25'te δ = 0 ve 0.01 ile daha riskli bir topolojide kalıyor, sw = 1 δ = 1'de süre sınırına çarpıyor.
- **δ = 0 iç noktası olmayan bir problem.** Uygun küme Stage-1 optimum çözümlerin yüzü; QC formülasyonları bunu ispatlayamıyor. oa ise MILP + sabit topoloji kontrolüyle 1e-4 $ açık kontrol toleransı içinde kabul ediyor.

### Ekonomi: lex ve eps karşılaştırması (oa sonuçları; CUME g1)

| sw ($/event) | econ (Stage 2 kapalı) | eps (δ = 10) | lex δ = 0 / 0.01 | lex δ = 1 |
|---|---|---|---|---|
| 0 | 33 event, R 21.454 (keyfi) | 9, R 19.921 | 9, R 19.921 | 9, R 19.921 |
| 0.1 | 2, R 21.361 | 3, R 20.291 (+0.10 $) | 2, R 21.361 | 9, R 19.921 (+0.70 $) |
| 1 | 2, R 21.361 | 2, R 21.361 | 2, R 21.361 | 3, R 20.291 (+1.00 $) |
| 25 | 2, R 21.586 (l21,l38; keyfi) | 2, R 21.361 | 2, R 21.361 | 2, R 21.361 |

- sw = 0'da lex ve eps aynı cevabı veriyor. Stage 2 yalnız eşit maliyetli çözümler arasında seçim yapıyor.
- sw > 0'da iki yöntemin kabul kuralı farklı:
  - eps fazladan event'i c·ΔN < (δ_eps/24)·ΔR ise kabul ediyor.
  - lex, toplam maliyet artışı c·ΔN ≤ δ olduğu sürece en düşük riski alıyor. sw = 0.1, δ = 1'de 7 fazladan event için 0.70 $ ödeyip riski 21.36'dan 19.92'ye indiriyor.
- Maliyet sapması her zaman δ ile sınırlı (lex) ya da ε ödülüyle sınırlı (eps). En büyük sapma 1.00 $ (lex δ = 1, sw = 1).

Şekil: `cikti/figures/exp4_cum_d1.png`. Üç panel: event sayısı, ortalama risk azalması ve econ'a göre maliyet artışı.

## 6. Önceki sonuçla karşılaştırma
- Önceki koşu 40 çözümdü. qcraw_old'un 4 hücresi (sw = 1 / δ = 1 ve sw = 25'in üçü) koşulmamıştı; bu koşuda ilk kez koşuldu. Eşleşen 40 satırda Stage 1 durumu 40/40 aynı.
- **oa: 12/12 birebir aynı.** Hatlar, risk ve event sayısı aynı.
- **eps: 4/4 aynı.**
- **econ: 2 satır farklı** (sw = 0: 33 event / 21 event; sw = 25: l21,l38 / l21,l31). Stage 2 kapalıyken eşit maliyetli çözümler arasındaki seçim keyfi; beklenen bir fark.
- **qcshift: 4 hücrede farklı sonuç.**
  - δ = 0, sw = 0 / 0.1 / 1: Önceki koşuda üçü de "OPTIMAL"tı (sw = 0'da yanlış bir R = 21.351 ile). Şimdi sırasıyla INFEASIBLE, TIME_LIMIT ve TIME_LIMIT. Sonuç değişti ama ikisi de güvenilmez; önceki "OPTIMAL" de yanlıştı.
  - **δ = 1, sw = 1:** Önceki koşuda doğru (l2,l21,l31, R = 20.2906). Şimdi yanlış ama ispatlı görünen R = 20.7605 (l8,l21,l31). Aynı formülasyon, farklı ortam ya da Gurobi sürümünde farklı ve hatalı bir sertifika veriyor.
- **qcraw_old, δ = 0, sw = 0:** Önceki TIME_LIMIT (1 800 s, R = 19.931), şimdi SUBOPTIMAL (703 s, R = 19.9225). İkisi de ispatsız.
- DEVIR §7 bulgusu doğrulandı ve güçlendi: "oa en sağlam; δ = 0 sertifikalanamıyor; δ ≥ 0.01 güvenilir". Yeni ek: δ ≥ 0.01 yalnız **oa için** her hücrede güvenilir. qcshift (δ = 1) ve qcraw_old (δ = 0.01, sw = 25) δ > 0'da da yanlış sonuç verebiliyor.

## 7. Yorum ve sonraki adım
- **oa tek güvenilir formülasyon.** 12/12 ispatlı ve doğru, iki ortamda birebir aynı, ve en hızlısı (en uzun 44 s). Tüm lex testlerinde (`l_*`, `l_*_d1`) oa kullanılması doğru bir seçimdi.
- QC tabanlı formülasyonlar (qcshift, qcraw_old) yalnız yavaş değil, **yanlış sertifika** da verebiliyor. Bu, makalede oa'nın neden seçildiğinin somut gerekçesi: çözücü "OPTIMAL" dese bile QC bütçeli lex sonucu bağımsız bir kontrol olmadan kabul edilmemeli.
- δ = 0 kullanılmamalı (uygun kümenin iç noktası yok). δ = 1 $ (lex testlerinde seçilen) oa ile güvenilir.
- Sıradaki test: `l_exp5` (δ toleransı, ε ve lex karşılaştırması; 80 çözüm, önceki koşu 120 dk).
