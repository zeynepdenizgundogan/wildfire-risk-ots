# Rapor: `l_exp5`

## 1. Amaç
Exp5: δ toleransı, ε vs lex

Aynı maliyet toleransı δ verildiğinde ε yöntemi (J1 + ε·R, ε = δ/24) ile lex yöntemi (min R s.t. J1 ≤ J_ref + δ, oa) ne kadar risk azaltabiliyor? Bu test, lex'in küçük δ'da bile en iyi riske ulaştığını, ε'un ise ancak büyük δ'da ulaştığını gösterip göstermediğini sınıyor.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; CUME g1-2, MEAN g4, MAX g1

## 3. Değiştirilenler
δ ∈ {0.001, 0.01, 0.1, 1, 10} × sw ∈ {0, 25} × yöntem {ε, lex}

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_tolerance_diagnostic.py`, ortam: `{}`
- Kod sürümü: `297217b60dffd544eedd6760ca6704d361309747`, Gurobi 14.0.0, süre 117.22 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_exp5/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 80 çözümün 80'i OPTIMAL. Lex'te 40 Stage 2 çözümünün 40'ı OPTIMAL, hepsi tek OA iterasyonunda bitti ve bütçe her satırda sağlandı.
- Toplam süre 117.1 dk: ε 63.0 dk, lex 54.2 dk. En uzun çözümler ε, MEAN g4, sw=25 hücreleri (620–671 sn).
- `make_exp5_pareto.py` de koşuldu. Şekiller `cikti/figures/pareto_*.png`, noktalar `cikti/pareto_points.csv` içinde.

**Kalan risk R** (sütunlar yöntem ve δ; δ birimi $):

| durum | ε 0.001 | ε 0.01 | ε 0.1 | ε 1 | ε 10 | lex 0.001 | lex 0.01 | lex 0.1 | lex 1 | lex 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CUME g1 sw0 | 21.2945 | 20.0518 | 20.0008 | 19.9212 | 19.9212 | 19.9212 | 19.9212 | 19.9212 | 19.9212 | 19.9212 |
| CUME g1 sw25 | 21.5856 | 21.5856 | 21.3611 | 21.3611 | 21.3611 | 21.3611 | 21.3611 | 21.3611 | 21.3611 | 21.3611 |
| CUME g2 sw0 | 20.5071 | 19.6314 | 19.6314 | 19.5518 | 19.5518 | 19.5518 | 19.5518 | 19.5518 | 19.5518 | 19.5518 |
| CUME g2 sw25 | 21.1202 | 21.1202 | 20.8562 | 20.8562 | 20.8562 | 20.8562 | 20.8562 | 20.8562 | 20.8562 | 20.8562 |
| MAX g1 sw0 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 |
| MAX g1 sw25 | 21.5268 | 21.5268 | 21.5268 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 | 21.4880 |
| MEAN g4 sw0 | 21.3744 | 21.3744 | 21.3744 | 21.3345 | 21.3345 | 21.3744 | 21.3330 | 21.3336 | 21.3330 | 21.3330 |
| MEAN g4 sw25 | 21.3330 | 21.3330 | 21.3330 | 21.3330 | 21.3330 | 21.3330 | 21.3330 | 21.3330 | 21.3330 | 21.3330 |

**Anahtarlama olayı sayısı:**

| durum | ε 0.001 | ε 0.01 | ε 0.1 | ε 1 | ε 10 | lex 0.001 | lex 0.01 | lex 0.1 | lex 1 | lex 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CUME g1 sw0 | 41 | 25 | 17 | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| CUME g2 sw0 | 23 | 7 | 7 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| MAX g1 sw0 | 13 | 13 | 13 | 13 | 13 | 33 | 31 | 23 | 27 | 25 |
| MEAN g4 sw0 | 53 | 53 | 53 | 5 | 5 | 53 | 3 | 7 | 3 | 3 |
| sw25 (tüm durumlar) | 2–3 | 2–3 | 2–3 | 2–3 | 2–3 | 2–3 | 2–3 | 2–3 | 2–3 | 2–3 |

**Bulgular:**
- **Lex, 40 hücrenin 38'inde o durumun en iyi riskine ulaşıyor.** İki istisna da MEAN g4 sw=0'da:
  - δ = 0.001: R 0.0414 kadar yüksek (21.3744).
  - δ = 0.1: R 0.0006 kadar yüksek (21.3336; en iyisi 21.3330). Fark çok küçük.
- **ε en iyi riske ancak δ ≥ 0.1–1'de ulaşıyor.**
  - CUME g1 sw0: δ = 1'de.
  - CUME g2 sw0: δ = 1'de.
  - CUME sw25: δ = 0.1'de.
  - MAX g1 sw25: δ = 1'de.
  - MEAN g4 sw0: δ = 10'da bile ulaşmıyor (21.3345, en iyisinden 0.0015 yüksek).
  - Küçük δ'da ε, Stage 1'in gereksiz anahtarlamalarını da temizleyemiyor (CUME g1 sw0'da 41 olay).
- **Maliyet farkı her yerde ≤ 0.004 $.** Stage 1'in üzerindeki en büyük maliyet ε'da 0.00365 $, lex'te 0.00364 $. Yani risk iyileşmesi neredeyse bedava.
- **MAX g1 sw0'da iki yöntemin riski aynı (21.4880), olay sayıları farklı.** Lex 23–33 olay, ε 13 olay veriyor. MAX metriği tavanlı olduğu için bu fazla anahtarlama risk getirmiyor. Lex'in amacında olay sayısı yok, ε'da ise ε·R dışında bir ceza da yok; aradaki seçim keyfi.
- **MEAN g4'te "Stage 1 üstü maliyet" δ = 0.001'de bile 0.0015 $.** Lex bütçesi yine de sağlanıyor. Bunun nedeni J_ref'in Stage 1 raporlanan amacından biraz farklı olması (bilinen J_ref konusu, isteğe bağlı düzeltme).

## 6. Önceki sonuçla karşılaştırma
Önceki koşu: `onceki_sonuclar/lex/diag/exp5_tolerance/runs.csv`, 80 satır.
- Eşleşen 80 satırın hepsinde seçilen hatlar, durum, R, üretim maliyeti, toplam amaç ve olay sayısı **birebir aynı**; en büyük sayısal fark 0.
- Süre: 117.1 dk, önceki 120.2 dk.
- DEVIR §7'deki önceki bulgu tamamen doğrulandı: "Lex neredeyse her δ'da en iyi riske ulaşıyor; tek istisna MEAN g4 sw=0 δ=0.001. ε en iyi riske ancak δ ≥ 0.1–1'de ulaşıyor. Maliyet farkı her yerde ≤ 0.004 $."
- Ek olarak, MEAN g4 sw=0 δ=0.1'deki 0.0006'lık küçük farkı da not ettim (önceki koşuda da aynı).

## 7. Yorum ve sonraki adım
- **Makale için:** Aynı maliyet toleransında lex, ε'dan tutarlı biçimde daha iyi. Lex δ = 0.01 $'da bile en iyi riski buluyor. ε'un aynı sonucu vermesi için δ'nın 10–100 kat büyük olması gerekiyor; bu, ε eşik artefaktının (c* = ε·ΔR/ΔN) doğrudan sonucu.
- Seçtiğimiz lex δ = 1 $ değeri, bu testte her durumda en iyi riske ulaşan bölgede kalıyor.
- MEAN g4'te çözünürlük sınırı var: risk farkları 0.001 düzeyinde. Bu yüzden δ = 0.001'de lex de takılabiliyor.
- **Sıradaki:** e_exp6. Önce kullanıcıya kapsamı soracağım: MEAN g4 dahil mi değil mi; ayrıca ε Exp5 satırlarının kaynağı.
