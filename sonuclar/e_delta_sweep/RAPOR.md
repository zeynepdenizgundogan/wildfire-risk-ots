# Rapor: `e_delta_sweep`

## 1. Amaç
ε δ taraması (Pareto), sw=2000: δ ∈ {0 … 10⁵} × CUME g1-2, MAX g1, MEAN g4

Ana deneylerin çalışma noktasında (sw = 2000 $/event) ε Stage 2'nin δ'ya ne kadar duyarlı olduğu ölçüldü (ε = δ/24 $/risk-saat). Üç soru cevaplanıyor:
- Hangi δ aralığı maliyeti Stage 1 optimumunda tutarken riski en aza indiriyor?
- Ana deneylerdeki δ = 10 $ bu aralıkta mı?
- ε hangi δ'dan sonra riski azaltmak için maliyetten ödün vermeye başlıyor?

Toplantı notundaki "Pareto optimality ile ε ve δ değerini bul" maddesinin ε tarafı bu test; lex tarafı `l_delta_sweep`.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %, sw=2000; ε Stage 2; CUME g1-2, MAX g1, MEAN g4

## 3. Değiştirilenler
δ ∈ {0 (Stage 2 kapalı), 0.01, 0.1, 1, 10, 100, 1 000, 10⁴, 10⁵} $

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_eps_delta_sweep_sw2000.py`, ortam: `{}`
- Kod sürümü: `87f9ab6b98f8fa0f84e0cbaf235affa2a0f795b4`, Gurobi 14.0.0, süre 29.85 dk, çıkış kodu 0
- Yeni betik: `spatial_risk_ots_epsilon/run_eps_delta_sweep_sw2000.py`. Çözüm fonksiyonu `diag_common_eps.py` ile aynı.
  - Tek fark: δ = 0'da Stage 2 kapatılıyor (`lexicographic_tie_break=False`). `e_exp1` de Stage 2'yi bu şekilde kapatıyor.
  - Model koduna dokunulmadı.
  - Şekiller sonradan `--report-only` ile yeniden çizildi: Pareto şeklinde etiketler okunaklı hale getirildi, sayılar değişmedi.
- Çıktılar: `sonuclar/e_delta_sweep/cikti/`
  - `runs.csv` (36 satır), `summary.csv`, `hourly_topology.csv`
  - `figures/delta_sweep_sw2000.png`: δ'ya karşı risk, ek maliyet ve olay sayısı
  - `figures/pareto_cost_risk_sw2000.png`: maliyet–risk Pareto

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki yok (ayrıntı: `karsilastirma.md`)

- 36 çözümün 36'sı OPTIMAL. δ > 0 olan 32 satırın hepsinde Stage 2 ispatlı optimal.
- Toplam süre 29.8 dk; en uzun çözüm 98 sn. sw = 2000'de MEAN g4 de hızlı (34–61 sn).

**Seçilen hatlar ve kalan risk R** (Stage-1 üstü maliyet $/gün; olay sayısı):

| durum | δ = 0 (S2 kapalı) – 0.1 | δ = 1 – 10⁴ | δ = 10⁵ |
|---|---|---|---|
| CUME g1 | l21,l38 — R 21.5856 (0 $; 2) | l21,l31 — R 21.3611 (0 $; 2) | l2,l21,l31 — R 20.2906 (+2000 $; 3) |
| CUME g2 | l2,l12 — R 21.1202 (0 $; 2) | l12,l21 — R 20.8562 (0 $; 2) | l12,l21,l31 — R 19.5518 (+2000 $; 3) |
| MAX g1 | l13,l18,l20 — R 21.4880 (0 $; 3) | aynı | aynı |
| MEAN g4 | l12,l18,l22 — R 21.3330 (0 $; 3) | aynı | aynı |

Sütunlardaki "0 $" en fazla 0.0024 $ demek; bu çözücü gürültüsü.

**1. Alt sınır: δ ≥ 1 gerekiyor.**
- CUME'de δ ≤ 0.1 iken Stage 2, Stage 1'in topolojisini değiştiremiyor; δ = 0.01 ve 0.1 Stage 2 kapalıyla aynı sonucu veriyor.
- δ = 1'de aynı maliyetli ama daha düşük riskli topolojiye geçiyor: CUME g1'de −0.2245, CUME g2'de −0.2640.
- Neden ε'un çözünürlük sınırı. Ayırt edilebilen en küçük risk farkı ≈ (MIPGap·|J1| + MIPGapAbs)/ε.
  - CUME g1 (|J1| ≈ 1.25·10⁶ $): ≈ 0.030/δ. δ = 0.1'de 0.30 > 0.2245, yani fark görünmüyor. δ = 1'de 0.030 < 0.2245, görünüyor.
  - CUME g2 (|J1| ≈ 1.05·10⁶ $): ≈ 0.025/δ. δ = 0.1'de 0.25, aradaki farkla (0.264) aynı büyüklükte; seçim yapılamıyor.
- MAX g1 ve MEAN g4'te Stage 2 hiçbir δ'da topolojiyi değiştirmiyor; Stage 1 zaten en düşük riskli eşit maliyetli seçenekte.

**2. Plato: δ = 1 – 10⁴ $ arasında sonuç hiç değişmiyor.** Ek maliyet 0, risk sabit. Ana deneylerdeki δ = 10 platonun içinde.

**3. Üst sınır: δ = 10⁴ ile 10⁵ arasında ε maliyetten ödün vermeye başlıyor.**
- δ = 10⁵'te CUME'de üçüncü bir hat kapatılıyor: +1 anahtarlama olayı, yani tam +2000 $. Ek redispatch maliyeti yok.
- Eşik teorisi: ε ek hattı ancak ε·ΔR > sw·ΔN ise açar, yani δ > 24·sw·ΔN/ΔR.
  - CUME g1 (ΔR = 1.0705): δ* ≈ 44 800 $.
  - CUME g2 (ΔR = 1.3044): δ* ≈ 36 800 $.
  - İkisi de 10⁴ < δ* < 10⁵ aralığında; gözlemle tam tutarlı.
- Bu noktada artık "eşitlik bozma" değil, risk için bilinçli olarak para ödeniyor: CUME g1'de 2000 $/gün'e R −1.07 (−5.0 %).

**4. Not, test edilmedi: bu 4 vakada plato geniş, ama başka vakalarda üst sınır daha düşük olabilir.**
- `l_delta_sweep`'te bulunan ilk gerçek ödünleşim CUME g5'te: anahtarlama yok, yalnız redispatch, +11.21 $/gün'e ΔR = 0.505.
- Aynı formülle ε bu ödünleşimi δ > 24·11.21/0.505 ≈ 530 $'da yapar.
- Yani 15 ana vakanın hepsi için güvenli aralığın tahmini δ ≈ 1 – 500 $. δ = 10 yine bunun içinde.
- Bunu doğrudan görmek için tarama 15 ana vakaya genişletilebilir.

## 6. Önceki sonuçla karşılaştırma
Bu test yeni, önceki koşusu yok. Tutarlılık kontrolleri:
- **`e_full` (δ = 10, aynı 4 vaka, K = 3, τ = 10 %):** 4/4 vakada topoloji, R ve olay sayısı bu taramanın δ = 10 satırıyla aynı.
- **`l_delta_sweep` (lex, sw = 2000, aynı 4 vaka):** Lex δ = 0.1–100'ün hepsinde ε'un δ = 1–10⁴ platosuyla aynı topolojiyi ve R'yi veriyor.
  - Fark alt sınırda: lex δ = 0.1'de bile doğru topolojiyi buluyor, ε ise δ = 0.1'de bulamıyor.
  - Lex bütçe kısıtıyla çalıştığı için çözünürlük sınırı yok. Bu, l_exp5'teki bulgunun sw = 2000'deki karşılığı.
- **`e_full` Stage 1 topolojisi:** δ = 0 (Stage 2 kapalı) satırları, `e_full`'deki Stage-1 topolojisiyle 4/4 vakada aynı (CUME g1 l21,l38; CUME g2 l2,l12; MAX g1 l13,l18,l20; MEAN g4 l12,l18,l22).

## 7. Yorum ve sonraki adım
- **Makale için:** ε yönteminde δ'nın geçerli aralığı iki sınırla belirleniyor.
  - Alt sınır çözücü çözünürlüğü: δ ≳ 24·MIPGap·|J1|/ΔR_min ≈ 0.1–1 $.
  - Üst sınır ilk gerçek maliyet–risk ödünleşimi: δ ≲ 24·Δc/ΔR. Bu, sw = 2000'de anahtarlamayla ≈ 3.7–4.5·10⁴ $, yalnız redispatch ödünleşiminde (CUME g5) tahmini ≈ 530 $.
  - δ = 10 $ iki sınırdan da en az bir büyüklük mertebesi uzakta. Bu yüzden ana sonuçlar δ seçimine karşı sağlam.
- **Lex ile karşılaştırma:** Lex'te aynı plato δ = 0.1'den başlıyor (`l_delta_sweep`, seçilen δ = 1). Bu, lex'i çözünürlük açısından daha güvenli yapıyor.
  - Sw = 2000'deki ana sonuçlarda iki yöntem aynı topolojiyi veriyor.
- **Sıradaki:** `e_exp4`'ün eksik MEAN g4 ve MAX g1 kısmı (koşuyor).
- **İsteğe bağlı:** taramayı 15 ana vakaya genişletmek. Böylece CUME g5'teki ≈ 530 $ tahmini doğrudan doğrulanır ve ε ile lex Pareto'su vaka vaka karşılaştırılır.
