# Rapor: `e_sw`

## 1. Amaç
ε anahtarlama maliyeti taraması + statik

Anahtarlama maliyeti (sw, $/event) değiştikçe çözüm nasıl değişir: hatlar saat saat açılıp kapanıyor mu
(dinamik), yoksa gün boyu tek topoloji mi (statik) yeterli? Dinamik anahtarlamanın statik topolojiye göre
maliyet kazancı var mı? Ve sonuç, kullanıcının PC'sindeki `spatial_risk_ots/results_switching` ile aynı mı?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; ε Stage 2 (δ = 10 $)

## 3. Değiştirilenler
sw ∈ {0, 25, 50, 100, 250, 500, 1000, 2000, 5000, 10000} $/event × metrik (CUME, MEAN, MAX) × gün 1–5
→ 150 senaryo; her senaryo dinamik ve statik (gün boyu tek topoloji) olarak iki kez çözülüyor (300 çözüm).

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_switching_cost_sensitivity_claude.py`, ortam: `{}`
- Kod sürümü: `2090692` (ε modeli `main` ile aynı), Gurobi 14.0.0, 4 çekirdek, çıkış kodu 0
- Üç parça halinde koştu: 2 saatlik arka plan sınırı iki kez kesti; `_cache/` (solve_cache) ile biten
  çözümler yeniden kullanıldı (103 → 105 → 150 senaryo; kayıp yok). Son parça 109.8 dk.
- Toplam çözüm süresi (dinamik + statik): yeni 339.0 dk, PC 427.1 dk. En zor vakalar MEAN gün 1,
  sw = 25–250 (dinamik; tek çözüm 50–80 dk; PC'de 30–65 dk).
- Çıktılar: `sonuclar/e_sw/cikti/` (`all_runs.csv`, `weighted_summary.csv`, `figures/`)

## 5. Sonuçlar
- 150/150 OPTIMAL (dinamik ve statik), hepsi uygun, risk hedefi her saatte sağlanıyor, yük atma yok,
  polish etkisi ≤ 1.3e-5 $.

Yıl ağırlıklı özet:

| sw $/event | CUME: hat / event / ΔJ | MEAN: hat / event / ΔJ | MAX: hat / event / ΔJ |
|---|---|---|---|
| 0 | 3.7 / 6.9 / 0 | 3.9 / 5.4 / 1 407 | 4.0 / 8.6 / 1 407 |
| 25 | 2 / 2 / 50 | 3 / 3 / 1 482 | 3 / 3 / 1 482 |
| 100 | 2 / 2 / 200 | 3 / 3 / 1 707 | 3 / 3 / 1 707 |
| 1 000 | 2 / 2 / 2 000 | 3 / 3 / 4 407 | 3 / 3 / 4 407 |
| 2 000 | 2 / 2 / 4 000 | 3 / 3 / 7 407 | 3 / 3 / 7 407 |
| 10 000 | 2 / 2 / 20 000 | 3 / 3 / 31 407 | 3 / 3 / 31 407 |

(ΔJ = all-on baza göre artış, $/gün = yeniden dağıtım + anahtarlama. Yeniden dağıtım sw'den bağımsız:
CUME 0, MEAN/MAX 1 407 $/gün.)

- **sw > 0:** her senaryoda çözüm statik: hatlar gün başında kapanıp 24 saat kapalı kalıyor (event =
  hat sayısı). Topoloji sw'den bağımsız (CUME 2 hat, MEAN/MAX 3 hat); maliyet sw ile doğrusal artıyor.
- **sw = 0:** anahtarlama bedava olduğu için gün içinde farklı topolojiler kullanılan, maliyeti aynı
  birçok çözüm var (CUME 3 günde, MEAN 3 günde, MAX 5 günde "dinamik"). Ama maliyet statik çözümle aynı.
- **Dinamik kazanç = 0:** hiçbir sw değerinde, hiçbir günde dinamik anahtarlama statik topolojiden ucuz
  değil (fark ≤ 0.0007 $). Bu ağda, bu risk verisiyle saatlik anahtarlamanın ekonomik değeri yok.

## 6. Önceki sonuçla karşılaştırma
- 150/150 eşleşti: çözücü durumu, toplam amaç (en büyük fark 0.0007 $), statik çözümün amacı
  (≤ 0.0003 $), dinamik kazanç, hat sayısı (sw > 0), yük atma.
- **Seçilen hatlar 26 satırda (statik çözümde 28 satırda) farklı:**
  - Dinamikte 23 satır (sw > 0) ve statikte 28 satır MAX: l12 ↔ l13 (`bres_max` ikisi için de 1.0; aynı risk,
    aynı maliyet).
  - 3 satır sw = 0 (MAX g2, MAX g3, MEAN g1): yeni koşu gün içinde bir kez topoloji değiştiren bir
    çözüm, PC statik bir çözüm buldu. Maliyet aynı; sw = 0'da event sayısı amaçta yer almıyor.
- **Kalan risk 3 satırda farklı, hepsi sw = 0:**
  - MEAN g1: yeni 21.3351, PC 21.3330 (PC 0.0022 daha düşük).
  - MEAN g4 ve g5: yeni 21.3345, PC 21.3356 (yeni 0.0011 daha düşük).
  - Bu farklar ε ağırlığıyla 0.0005–0.0009 $ ediyor; çözücünün ham maliyet gürültüsünün (≈ 0.01 $)
    çok altında. `e_k`/`e_stress`'teki ε çözünürlük sınırının aynısı; hata değil.

## 7. Yorum ve sonraki adım
- Anahtarlama maliyeti sonucu tekrarlandı: sw > 0 olduğu sürece en iyi çözüm statik topoloji; dinamik
  anahtarlama hiçbir koşulda maliyet kazancı sağlamıyor. sw yalnızca toplam maliyeti doğrusal olarak
  ölçekliyor, seçilen topolojiyi değiştirmiyor.
- sw = 0'daki eşit maliyetli çözümler arasında risk ayrımı ε ile yapılamıyor; `l_sw`'de lex'in bu
  satırlarda en düşük riskli çözümü seçip seçmediği kontrol edilecek.
- ε ana testleri (Aşama 1) tamamlandı. Kullanıcı onayıyla lex testlerine geçildi: `l_robust`
  (başlatıldı) → `l_k` → `l_stress` → `l_sw`.
