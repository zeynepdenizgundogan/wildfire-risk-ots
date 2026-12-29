# Rapor: `e_exp6`

## 1. Amaç
Exp6: δ × sw birlikte

ε yönteminde (ε = δ/24) tolerans δ ile anahtarlama maliyeti sw birlikte değiştiğinde Stage 2 ne kadar risk azaltabiliyor? Eşik teorisi (c* = ε·ΔR/ΔN) iki boyutta birden doğrulanıyor mu?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; ε Stage 2; CUME g1-2, MAX g1, MEAN g4

## 3. Değiştirilenler
δ ∈ {0.01, 0.1, 1, 10} × sw ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 25}

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_eps_sw_sensitivity.py`, ortam: `{}`
- Kod sürümü: `499599e00947d546d7ce0635f0630f6439a68942` (son parça), Gurobi 14.0.0, toplam süre 347 dk, çıkış kodu 0
- **Kapsam: tam ızgara, 112 çözüm** (CUME g1, CUME g2, MAX g1, MEAN g4).
  - Önce kullanıcı kararıyla MEAN g4 atlanmış ve CUME + MAX için ara rapor yazılmıştı (commit 31c38ec).
  - Sonra kullanıcı isteğiyle MEAN g4 de koşuldu ve bu rapor tam sonuçla güncellendi.
- 5 parçada koşuldu: 30 + 32 + 120 + 120 + 45 dk.
  - İlk parça 30 dk'lık varsayılan süre sınırında kesildi; iki parça 2 saatlik arka plan sınırında kesildi.
  - Her seferinde aynı komutla kaldığı yerden devam edildi. Betik biten satırları atlıyor.
- Betik, Exp5 ε satırlarını (`results_diag_switching/exp5_tolerance/runs.csv`) hazır almak istiyor. Bu dosya ε klasöründe yok, bu yüzden 112 satırın hepsi bu koşuda çözüldü (Source = exp6). Önceki koşuda 32 satır Exp5'ten kopyalanmıştı.
- Çıktılar: `sonuclar/e_exp6/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 112 çözümün 112'si OPTIMAL. Çözüm süresi toplamı 340.6 dk: CUME + MAX 60.2 dk, MEAN g4 280.5 dk. MEAN g4'te sw > 0 hücreleri tek başına 8–11 dk sürüyor.
- Stage 1'in üzerindeki maliyet her hücrede δ'yı aşmıyor. CUME ve MAX'ta en büyük değer δ = 10'da 0.50 $, δ = 1'de 0.010 $, δ = 0.1'de 0.001 $. MEAN g4'te en fazla 0.026 $.
- Şekiller `cikti/figures/` içinde: `risk_vs_sw`, `events_vs_sw`, `risk_above_best_vs_sw` ve iki ısı haritası.

**En iyi riskin üstü.** Referans, aynı durum ve aynı sw'de dört δ'nın verdiği en düşük R. 0, o sw'de ulaşılabilen en iyi riske ulaşıldığı anlamına geliyor:

| durum | δ | sw 0 | sw 0.001 | sw 0.01 | sw 0.1 | sw 0.5 | sw 1 | sw 25 |
|---|---|---|---|---|---|---|---|---|
| CUME g1 | 0.01 | 0.1306 | 1.5934 | 1.3476 | 1.0705 | 0 | 0 | 0.2245 |
| CUME g1 | 0.1 | 0.0796 | 0.3694 | 1.3476 | 1.0705 | 0 | 0 | 0 |
| CUME g1 | 1 | 0 | 0.0923 | 0.2770 | 1.0705 | 0 | 0 | 0 |
| CUME g1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| CUME g2 | 0.01 | 0.0796 | 1.5684 | 1.5684 | 2.0040 | 1.5684 | 0.2640 | 0.2640 |
| CUME g2 | 0.1 | 0.0796 | 0 | 1.3044 | 1.3044 | 1.3044 | 0 | 0 |
| CUME g2 | 1 | 0 | 0 | 0 | 1.3044 | 1.3044 | 0 | 0 |
| CUME g2 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| MAX g1 | 0.01 | 0 | 0.0388 | 0.0388 | 0.0388 | 0 | 0 | 0.0388 |
| MAX g1 | 0.1 | 0 | 0.0388 | 0.0388 | 0 | 0 | 0 | 0.0388 |
| MAX g1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| MAX g1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**Anahtarlama olayı sayısı:**

| durum | δ | sw 0 | sw 0.001 | sw 0.01 | sw 0.1 | sw 0.5 | sw 1 | sw 25 |
|---|---|---|---|---|---|---|---|---|
| CUME g1 | 0.01 | 25 | 3 | 2 | 2 | 2 | 2 | 2 |
| CUME g1 | 0.1 | 17 | 3 | 2 | 2 | 2 | 2 | 2 |
| CUME g1 | 1 | 9 | 5 | 3 | 2 | 2 | 2 | 2 |
| CUME g1 | 10 | 9 | 9 | 5 | 3 | 2 | 2 | 2 |
| CUME g2 | 0.01 | 7 | 2 | 2 | 2 | 2 | 2 | 2 |
| CUME g2 | 0.1 | 7 | 3 | 2 | 2 | 2 | 2 | 2 |
| CUME g2 | 1 | 3 | 3 | 3 | 2 | 2 | 2 | 2 |
| CUME g2 | 10 | 3 | 3 | 3 | 3 | 3 | 2 | 2 |
| MAX g1 | tüm δ | 13 | 3 | 3 | 3 | 3 | 3 | 3 |

**MEAN g4** (kalan risk R; parantez içinde en iyinin üstü ve olay sayısı):

| δ | sw 0 | sw 0.001 – 25 (hepsi) |
|---|---|---|
| 0.01 | 21.3744 (+0.0398; 53 olay) | 21.3330 (0; 3 olay) |
| 0.1 | 21.3744 (+0.0398; 53 olay) | 21.3330 (0; 3 olay) |
| 1 | 21.3345 (0; 5 olay) | 21.3330 (0; 3 olay) |
| 10 | 21.3345 (0; 5 olay) | 21.3330 (0; 3 olay) |

**Bulgular:**
- **δ ve sw aynı eşiğin iki yüzü.** Bir hattı daha açmak (ΔN olay, ΔR risk kazancı) ancak sw < ε·ΔR/ΔN = (δ/24)·ΔR/ΔN ise seçiliyor. Bu yüzden δ'yı 10 kat artırmak, eşiği 10 kat yukarı taşıyor.
  - Örnek, CUME g1, 2→3 olay (ΔR = 1.07): gereken δ > 24·0.1/1.07 ≈ 2.2. Bu yüzden sw = 0.1'de δ ≤ 1 iken 2 olayda kalıyor (R 21.36), δ = 10'da 3 olaya geçiyor. Bu, e_exp2 ve e_exp4'teki eşiklerle (c* ≈ 0.045·δ) tutarlı.
  - Olay sayısı tablosundaki merdiven çapraz kayıyor. δ büyüdükçe aynı olay sayısı daha yüksek sw'de görülüyor (CUME g1: 5 olay δ = 1'de sw = 0.001'de, δ = 10'da sw = 0.01'de).
- **sw ≥ 0.5'te CUME g1'de bütün δ'lar aynı 2 olaylı topolojiyi veriyor** (R 21.3611). Tablodaki 0 değerleri burada "o sw'deki en iyiye ulaştı" demek. Mutlak risk ise sw = 0'daki 19.92'den yüksek. Yani bu sw'de δ ≤ 10 Stage 2'ye risk azaltma imkânı bırakmıyor.
- **Küçük ama sıfırdan büyük sw (0.001–0.1) ile küçük δ en kötü bölge.** sw = 0'da Stage 2 gereksiz olayları maliyetsiz temizleyebiliyor. sw > 0 olduğunda, olay sayısını azaltan ama riski 1.3–2.0 yükselten topolojiler seçiliyor (CUME g2 δ = 0.01, sw = 0.1'de +2.00).
- **sw = 0 ayrı bir rejim.** Olay sayısı yüksek (CUME g1 9–25, MAX g1 13), çünkü anahtarlamanın bir bedeli yok ve δ küçükken ε·R gereksiz olayları ayıramıyor.
- **MEAN g4 sw > 0'da tamamen duyarsız.** 4 δ × 6 sw'nin hepsinde aynı topoloji (l12, l18, l22), 3 olay, R = 21.3330.
  - sw = 0'da δ ≤ 0.1 iken Stage 1'in 53 olayı temizlenemiyor. δ ≥ 1'de 5 olaya iniyor.
  - sw = 0'da ε, δ = 10'da bile 21.3330'a değil 21.3345'e ulaşıyor. Bu, sw > 0'daki çözümden ve l_exp5'te lex'in sw = 0'da bulduğu 21.3330'dan 0.0015 yüksek.
  - Nedeni ε'un çözünürlük sınırı: MEAN'de topolojiler arasındaki risk farkları 0.001 düzeyinde (l_exp5 ve e_exp2 ile aynı bulgu).
- **MAX g1 neredeyse duyarsız.** Tavanlı metrik yüzünden fark yalnızca 0.0388 ve δ ≥ 1'de her sw'de en iyiye ulaşılıyor.

## 6. Önceki sonuçla karşılaştırma
Önceki koşu: `onceki_sonuclar/epsilon/diag/exp6_eps_sw/runs.csv`, 112 satır.
- Eşleşen 112 satırın hepsinde seçilen hatlar, durum, R, üretim maliyeti, toplam amaç ve olay sayısı **birebir aynı**; en büyük sayısal fark 0.
- Önceki koşuda 32 satır Exp5'ten kopyalanmıştı. Bu koşuda hepsi yeniden çözüldü ve aynı çıktı; Exp5 ile Exp6 aynı çözüm fonksiyonunu kullanıyor ve sonuçlar tekrarlanabiliyor.
- Süre: CUME + MAX önceki koşuda 59.2 dk, şimdi 60.2 dk. MEAN g4 önceki koşuda 258.3 dk, şimdi 280.5 dk.
- DEVIR §7'deki önceki bulgu doğrulandı: "Asıl düşüş sw 0 ile 0.001 $ arasında. CUME'deki ara basamaklar δ'ya bağlı. sw ≥ 1'de her δ aynı sonucu veriyor. Küçük δ ile ara sw birleşince ε daha riskli topoloji seçebiliyor."
  - Tek ayrıntı: CUME g2 δ = 0.01'de sw = 1'de bile en iyinin 0.264 üstünde kalıyor. "sw ≥ 1'de her δ aynı" ifadesi bu hücre için tam geçerli değil; önceki koşuda da aynıydı.

## 7. Yorum ve sonraki adım
- **Makale için:** ε yönteminin sonucu δ ve sw'ye birlikte bağlı ve tek bir eşik formülüyle (sw ≶ (δ/24)·ΔR/ΔN) açıklanıyor. Bu yüzden ε'da δ seçimi tek başına yorumlanamaz; sw ile birlikte rapor edilmeli. Lex'te (l_exp5, l_sw_d1) böyle bir etkileşim yok, çünkü olay sayısı lex'in Stage 2 amacına girmiyor.
- Ana deneylerdeki sw = 2000 için, ε'da δ = 10 ile hiçbir ek hat açılamaz; Stage 2 yalnızca eşit maliyetli seçenekler arasında seçim yapar. Bu, ana sonuçların yorumuyla tutarlı.
- **Sıradaki:** `e_delta_sweep` (sw = 2000'de ε δ taraması, kullanıcı onayıyla), ardından `e_exp4`'ün eksik MEAN g4 ve MAX g1 kısmı.
