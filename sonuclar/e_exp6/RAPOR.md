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
- Kod sürümü: `ac1bfd3393f909c09c4b6d732d6c66e8976096ef`, Gurobi 14.0.0, süre 62 dk (iki parça: 30 + 32 dk), çıkış kodu yok (elle durduruldu)
- **Kapsam (kullanıcı kararı): MEAN g4 olmadan.**
  - Betiğin durum seçme seçeneği yok, ama MEAN g4 planın sonunda. Bu yüzden betik değiştirilmeden koşuldu ve 84. çözümden sonra (CUME g1, CUME g2, MAX g1 tamam) elle durduruldu.
  - Durdurma anına kadar MEAN g4'ün 3 hızlı sw=0 çözümü de yazıldı (δ 0.01, 0.1, 1). Bunlar tabloya alınmadı; şekillerdeki MEAN paneli bu yüzden eksik.
- İlk koşu 30 dk'lık arka plan süre sınırında, 45. çözümde kesildi. Aynı komutla kaldığı yerden devam ettirildi.
- Rapor dosyaları `python run_eps_sw_sensitivity.py --report-only` ile üretildi.
- Betik, Exp5 ε satırlarını (`results_diag_switching/exp5_tolerance/runs.csv`) hazır almak istiyor. Bu dosya ε klasöründe yok, bu yüzden 87 satırın hepsi bu koşuda çözüldü (Source = exp6). Önceki koşuda 32 satır Exp5'ten kopyalanmıştı.
- Çıktılar: `sonuclar/e_exp6/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 87 çözümün 87'si OPTIMAL. Çözüm süresi toplamı 60.2 dk.
- Stage 1'in üzerindeki maliyet her hücrede δ'yı aşmıyor. En büyük değer δ = 10'da 0.50 $, δ = 1'de 0.010 $, δ = 0.1'de 0.001 $.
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

**Bulgular:**
- **δ ve sw aynı eşiğin iki yüzü.** Bir hattı daha açmak (ΔN olay, ΔR risk kazancı) ancak sw < ε·ΔR/ΔN = (δ/24)·ΔR/ΔN ise seçiliyor. Bu yüzden δ'yı 10 kat artırmak, eşiği 10 kat yukarı taşıyor.
  - Örnek, CUME g1, 2→3 olay (ΔR = 1.07): gereken δ > 24·0.1/1.07 ≈ 2.2. Bu yüzden sw = 0.1'de δ ≤ 1 iken 2 olayda kalıyor (R 21.36), δ = 10'da 3 olaya geçiyor. Bu, e_exp2 ve e_exp4'teki eşiklerle (c* ≈ 0.045·δ) tutarlı.
  - Olay sayısı tablosundaki merdiven çapraz kayıyor. δ büyüdükçe aynı olay sayısı daha yüksek sw'de görülüyor (CUME g1: 5 olay δ = 1'de sw = 0.001'de, δ = 10'da sw = 0.01'de).
- **sw ≥ 0.5'te CUME g1'de bütün δ'lar aynı 2 olaylı topolojiyi veriyor** (R 21.3611). Tablodaki 0 değerleri burada "o sw'deki en iyiye ulaştı" demek. Mutlak risk ise sw = 0'daki 19.92'den yüksek. Yani bu sw'de δ ≤ 10 Stage 2'ye risk azaltma imkânı bırakmıyor.
- **Küçük ama sıfırdan büyük sw (0.001–0.1) ile küçük δ en kötü bölge.** sw = 0'da Stage 2 gereksiz olayları maliyetsiz temizleyebiliyor. sw > 0 olduğunda, olay sayısını azaltan ama riski 1.3–2.0 yükselten topolojiler seçiliyor (CUME g2 δ = 0.01, sw = 0.1'de +2.00).
- **sw = 0 ayrı bir rejim.** Olay sayısı yüksek (CUME g1 9–25, MAX g1 13), çünkü anahtarlamanın bir bedeli yok ve δ küçükken ε·R gereksiz olayları ayıramıyor.
- **MAX g1 neredeyse duyarsız.** Tavanlı metrik yüzünden fark yalnızca 0.0388 ve δ ≥ 1'de her sw'de en iyiye ulaşılıyor.

## 6. Önceki sonuçla karşılaştırma
Önceki koşu: `onceki_sonuclar/epsilon/diag/exp6_eps_sw/runs.csv`, 112 satır.
- Eşleşen 87 satırın hepsinde seçilen hatlar, durum, R, üretim maliyeti, toplam amaç ve olay sayısı **birebir aynı**; en büyük sayısal fark 0.
- Sadece önceki koşuda olan 25 satır, bu koşuda kasıtlı olarak atlanan MEAN g4 hücreleri.
- Önceki koşuda 32 satır Exp5'ten kopyalanmıştı; bu koşuda hepsi yeniden çözüldü ve aynı çıktı. Bu, Exp5 ile Exp6'nın aynı çözüm fonksiyonunu kullandığını ve sonuçların tekrarlanabildiğini gösteriyor.
- Süre: CUME ve MAX bölümü önceki koşuda 59.2 dk, şimdi 60.2 dk.

## 7. Yorum ve sonraki adım
- **Makale için:** ε yönteminin sonucu δ ve sw'ye birlikte bağlı ve tek bir eşik formülüyle (sw ≶ (δ/24)·ΔR/ΔN) açıklanıyor. Bu yüzden ε'da δ seçimi tek başına yorumlanamaz; sw ile birlikte rapor edilmeli. Lex'te (l_exp5, l_sw_d1) böyle bir etkileşim yok, çünkü olay sayısı lex'in Stage 2 amacına girmiyor.
- Ana deneylerdeki sw = 2000 için, ε'da δ = 10 ile hiçbir ek hat açılamaz; Stage 2 yalnızca eşit maliyetli seçenekler arasında seçim yapar. Bu, ana sonuçların yorumuyla tutarlı.
- **Test listesi bu raporla tamamlandı.** Kalan işler listede değil ve onay bekliyor: sw = 2000'de yeni ε δ sweep'i ve Aşama 5 analizleri.
