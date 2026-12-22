# Rapor: `l_stress_d1`

## 1. Amaç
lex yük stresi — δ = 1 $ (önceki = aynı test, δ = 0.01 $)

`l_stress` (yük ×1.00–1.20) testini lex δ = 1 $ ile tekrarlar. Soru: maliyet tamponunu 0.01 $'dan 1 $'a
çıkarmak yük stresi sonuçlarını (hat seçimi, kalan risk, maliyet) değiştiriyor mu? δ = 0.01 koşusunda
tamponun en çok kullanıldığı test buydu (MEAN g2 ×1.20: 0.007 $).

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; lex Stage 2 (δ=1 $)

## 3. Değiştirilenler
e_stress ile aynı ızgara; δ = 1 $ (önceki koşu δ = 0.01 $)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'stress', 'RISK_OTS_LEX_TOLERANCE': '1', 'RISK_OTS_RESULTS_SUFFIX': '_d1'}`
- Kod sürümü: `de44f1d4a4101dbee29579d51037c85aca786a1b`, Gurobi 14.0.0, süre 67.42 dk, çıkış kodu 0
- Çıktılar: `sonuclar/l_stress_d1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)

- 225/225 OPTIMAL. Lex Stage 2: 225/225 OPTIMAL, hepsi 1 OA iterasyonu, bütçe her senaryoda sağlanıyor,
  en uzun 2.9 s. Çıktılarda `Lex Tolerance $` = 1.0 (δ = 1 gerçekten uygulanmış).
- Kullanılan tampon (J1 − J_ref) en çok 0.0070 $; 1 $'lık tamponun yalnızca %0.7'si. En çok kullananlar:
  MEAN g2 ×1.20 (0.0070 $), CUME g2 ×1.05 (0.0045 $), CUME g3 ×1.15 (0.0027 $).
- Kontrol satırı MEAN g2 ×1.20: l12,l18,l22, kalan risk 21.332975, toplam amaç 1 167 622.73 $/gün
  (δ = 0.01 koşusuyla aynı).
- Konteyner yeniden başladığı için koşu iki parça halinde yapıldı (134 + 91 senaryo, resume ile); süre
  ikinci parça için 67.4 dk.

## 6. Önceki sonuçla karşılaştırma
`l_stress` (δ = 0.01 $) ile 225/225 satır eşleşti:
- Seçilen hatlar 225/225 aynı, çözücü durumu aynı.
- Kalan risk farkı ≤ 4e-15, toplam amaç farkı 0, kullanılan tampon birebir aynı (en çok 0.0070 $).

Yük stresinde hiçbir senaryoda 0.01 $ ile 1 $ arasında maliyeti olan daha düşük riskli bir topoloji yok;
bu, `l_delta_sweep`'in "δ ∈ [0.1, 10] aralığında sonuç değişmez" bulgusuyla uyumlu.

## 7. Yorum ve sonraki adım
- δ = 1 seçimi yük stresi bulgularını değiştirmiyor; `l_stress` raporundaki tüm yorumlar (kapanan hat
  sayısı yükten bağımsız, MEAN g2 ×1.20'de lex'in doğru l12 çözümünü seçmesi) δ = 1 için de geçerli.
- Sıradaki test: `l_sw_d1` (başlatıldı). Bu testte δ = 0.01'de sorun çıkan 2 satırın (CUME g2 sw=1000,
  MEAN g3 sw=250) değişmesi bekleniyor. Ardından lex şekilleri (A–I) δ = 1 sonuçlarından çizilecek.
