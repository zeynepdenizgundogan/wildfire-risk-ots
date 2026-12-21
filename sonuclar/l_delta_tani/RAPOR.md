# Rapor: `l_delta_tani`

## 1. Amaç
lex δ tanısı

`l_sw`'de lex, iki satırda aynı maliyetli ama daha düşük riskli topolojiyi kaçırdı (biri Stage 2
başarısız). Sorun lex toleransı δ = 0.01 $'ın sayısal gürültüden küçük olması mı? δ biraz büyütülünce
lex doğru (en düşük riskli) çözümü buluyor mu?

## 2. Sabit tutulanlar
RTS-24, 24 saat, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %, dinamik topoloji; lex Stage 2
(`oa` formülasyonu, J_ref = "polished"). Model kodu değişmedi; δ yalnız `RISK_OTS_LEX_TOLERANCE` ile verildi.

## 3. Değiştirilenler
δ ∈ {0.01, 0.05, 0.1} $ × {CUME gün 2 sw=1000, MEAN gün 3 sw=250} → 6 çözüm
(kullanıcı onayıyla eklenen yeni tanı testi)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_lex_delta_tani_claude.py` (yeni betik; her δ ayrı alt
  süreçte, çünkü δ modül yüklenirken okunuyor), ortam: `{}`
- Kod sürümü: `a82d07b` + bu testin betiği ve `pipeline/testler.py` kaydı, Gurobi 14.0.0, süre 3.0 dk,
  çıkış kodu 0
- Karşılaştırma: "önceki" = `l_sw` sonucu (yalnız δ = 0.01 satırları eşleşiyor).
- Çıktılar: `sonuclar/l_delta_tani/cikti/`

## 5. Sonuçlar

| Satır | δ $ | Hatlar | Kalan risk | Toplam amaç $/gün | Lex durumu | Bütçe − son maliyet $ |
|---|---|---|---|---|---|---|
| CUME g2 sw=1000 | 0.01 | l2,l12 | 21.120193 | 1 045 675.207283 | OPTIMAL | −0.0004 |
| | 0.05 | **l12,l21** | **20.856176** | 1 045 675.207281 | OPTIMAL | +0.040 |
| | 0.1 | **l12,l21** | **20.856176** | 1 045 675.207281 | OPTIMAL | +0.090 |
| MEAN g3 sw=250 | 0.01 | l2,l12,l22 | 21.571711 | 1 001 632.129506 | INFEASIBLE \| OA_NOT_CONVERGED (Stage 1'e düştü) | −0.0050 |
| | 0.05 | **l12,l18,l22** | **21.332975** | 1 001 632.129500 | OPTIMAL | +0.035 |
| | 0.1 | **l12,l18,l22** | **21.332975** | 1 001 632.129500 | OPTIMAL | +0.085 |

- δ = 0.01: `l_sw` birebir tekrarlandı (hatlar, risk, maliyet aynı; sorun deterministik).
- δ = 0.05 ve 0.1: iki satırda da lex, ε ve PC ε'nun bulduğu daha düşük riskli topolojiyi seçiyor
  (risk %1.3 ve %1.1 daha düşük). Maliyet artmıyor, hatta 2e-6 / 6e-6 $ daha düşük; yani bunlar gerçekten
  eşit maliyetli alternatifler. Lex Stage 2 hepsinde OPTIMAL, 1 OA iterasyonu, ≤ 0.9 s.
- **Kök neden:** lex'in referans maliyeti J_ref (Stage 1 topolojisi için lex modülünün içinde çözülen
  sabit-topoloji QP), raporlanan son polish maliyetinden düşük çıkıyor: CUME'da 0.0104 $, MEAN'de 0.0150 $.
  (CUME'da "polished" J_ref, Stage 1 MIP değeriyle aynı kalmış, yani düzeltme yapmamış.) Bu fark δ = 0.01'den
  büyük olduğu için eşit maliyetli alternatif bütçeye sığmıyor. δ ≥ 0.05 bu gürültüyü karşılıyor.

## 6. Önceki sonuçla karşılaştırma
- δ = 0.01 satırları `l_sw` ile 2/2 aynı (hatlar, toplam amaç farkı 0, risk farkı 0).

## 7. Yorum ve sonraki adım
- Sorun δ seçiminde: δ = 0.01 $ (1e6 $ maliyette göreli 1e-8) çözücünün maliyet gürültüsüyle (≈ 0.01–0.04 $)
  aynı büyüklükte. δ = 0.05 $ bu iki satırı düzeltmeye yetiyor; ekonomik olarak hâlâ ihmal edilebilir.
- Açık sorular (kullanıcıyla konuşulacak): (1) tüm lex testlerini δ = 0.05 veya 0.1 ile yeniden koşmak mı,
  (2) daha geniş bir δ taraması (planlı `l_exp5`: δ ∈ {0.001, 0.01, 0.1, 1, 10} × sw ∈ {0, 25} × {ε, lex}) mı,
  (3) J_ref hesabını son polish ile tutarlı hale getirmek (lex kodunda değişiklik) mi.
- Dikkat: δ büyüdükçe lex, maliyeti δ kadar artırıp riski düşüren *gerçekten daha pahalı* çözümleri de
  seçebilir (ör. sw küçükken). Bu yüzden yeni δ için tam yeniden koşu, sonuçları değiştirebilir; taramayla
  görülmeli.
