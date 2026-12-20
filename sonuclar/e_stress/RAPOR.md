# Rapor: `e_stress`

## 1. Amaç
ε yük stresi ×1.00–1.20

Talep (yük) %5–20 arttığında risk kısıtlı OTS çözümü nasıl değişir: aynı hatlar mı kapanır, maliyet
artışı (özellikle yeniden dağıtım) ne kadar büyür, çözüm hâlâ uygulanabilir mi? Ve sonuç, kullanıcının
PC'sindeki `spatial_risk_ots/results_stress` ile aynı mı?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000; ε Stage 2 (δ = 10 $)

## 3. Değiştirilenler
yük çarpanı ∈ {1.00, 1.05, 1.10, 1.15, 1.20} × τ ∈ {0, 10 %} × metrik (CUME, MEAN, MAX) × gün 1–5
(+ her çarpan/metrik/gün için all-on baz) → 225 senaryo

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'stress'}`
- Kod sürümü: `3d0bc0b` (ε modeli `main` ile aynı), Gurobi 14.0.0, 4 çekirdek, çıkış kodu 0
- İki parça halinde koştu: ilk koşu 2 saatlik arka plan sınırında kesildi (205/225 bitmişti); ikinci
  koşu biten 205 senaryoyu atlayıp kalan 20'yi 23.5 dk'da bitirdi (`RISK_OTS_RESUME=1`).
  Toplam çözüm süresi: yeni 141.6 dk, PC 172.4 dk.
- Çıktılar: `sonuclar/e_stress/cikti/`

## 5. Sonuçlar
- 225 senaryo: hepsi OPTIMAL. Polish etkisi ≤ 5e-6 $. `cross_run_checks`: 75 çift, maliyet monotonluğu
  ve blended-nesting ihlali 0.
- `post_run_checks` 9/3000 başarısız: hepsi "No Material Load Shedding", hepsi **×1.20, gün 1**
  (3 metrik × {all-on, τ=0, τ=10 %}). Bu günde tüm hatlar kapalıyken bile 15 MWh/gün yük atılıyor
  (kapasite yetmiyor); risk kısıtı yük atmayı artırmıyor (τ=10 % da 15 MWh). PC'de de aynı.

τ = 10 % yıl ağırlıklı özet (ΔJ = all-on baza göre artış, $/gün):

| Metrik | ×1.00 | ×1.05 | ×1.10 | ×1.15 | ×1.20 |
|---|---|---|---|---|---|
| CUME ΔJ (yeniden dağıtım) | 4 000 (0) | 4 000 (0) | 4 000 (0) | 4 000 (0) | 4 000 (0) |
| MEAN ΔJ (yeniden dağıtım) | 7 407 (1 407) | 7 754 (1 754) | 9 779 (3 779) | 10 773 (4 773) | 9 566 (3 566) |
| MAX ΔJ (yeniden dağıtım) | 7 407 (1 407) | 7 754 (1 754) | 9 779 (3 779) | 10 773 (4 773) | 9 566 (3 566) |
| All-on baz maliyet | 1 108 723 | 1 148 669 | 1 194 545 | 1 246 674 | 1 568 872 |

- Kapanan hat sayısı yükle değişmiyor: CUME her gün 2 hat, MEAN/MAX her gün 3 hat (her hat 24 saat kapalı,
  event sayısı = hat sayısı). En düşük saatlik azaltım: CUME %11.00, MAX %10.47, MEAN %11.11 (×1.20 g2: %11.05).
- CUME'da maliyet artışı yalnız anahtarlama (4 000 $); yük arttıkça bazı günlerde l12,l21 yerine l21,l31
  seçiliyor (×1.15 g2, ×1.20 g2–3), maliyet yine 4 000.
- MEAN/MAX'ta yeniden dağıtım maliyeti yükle ×1.15'e kadar artıyor (1 407 → 4 773 $/gün), ×1.20'de
  biraz düşüyor (3 566). ×1.20'de gün 1 yük atma nedeniyle çok pahalı bir baz (all-on maliyeti 1.57 M);
  burada hat kapatmanın ek etkisi göreli olarak küçülüyor. Monotonluk kırılması bu yüzden fiziksel,
  sayısal değil.

## 6. Önceki sonuçla karşılaştırma
- 225/225 eşleşti: çözücü durumu, event sayısı (fark 0), yük atma (fark ≤ 5e-10 MWh), toplam amaç
  (en büyük fark 0.0005 $).
- **Kapalı hatlar 11 satırda farklı:**
  - 10 satır MAX, τ=10 %: l12 ↔ l13. `bres_max` ikisi için de 1.0 (tavan), yani risk ve maliyet aynı;
    eşit çözümler (`e_full`/`e_k`'daki durumun aynısı).
  - 1 satır **MEAN, gün 2, ×1.20**: yeni l13,l18,l22, PC l12,l18,l22.
- **O satırın ayrıntısı (tek gerçek risk farkı):**
  - Kalan risk: yeni 21.3474, PC 21.3330 risk-skor-saat (PC 0.0144 daha düşük, %0.07). En düşük
    azaltım: %11.05 / %11.11; ikisi de τ=10 %'u sağlıyor.
  - Polish sonrası maliyet: yeni 0.0002 $ daha ucuz.
  - ε ağırlığı 0.4167 $/risk-skor-saat ile PC'nin seçimi blended amaçta 0.006 $ daha iyi olmalı. Yani
    tam aritmetikte doğru ε cevabı PC'ninki (l12).
  - Yeni koşuda Stage 1 l13'ü buldu, Stage 2 değiştirmedi. Nedeni: polish öncesi ham maliyetler çözücü
    toleransı yüzünden ≈ 0.01 $ oynuyor (yeni ham maliyet 0.007 $ daha düşük çıktı). Bu gürültü 0.006 $'lık
    risk ödülünden büyük. Raporlanan "tie-break çözünürlüğü" (0.0028) tam maliyet varsayıyor; pratikte
    ε'nun ayırt edebildiği risk farkı ≈ 0.01 $ / 0.4167 ≈ 0.024 risk-skor-saat.
  - Sonuç: bu ε yönteminin bilinen bir sınırı (δ = 10 $ çok küçük risk farklarını çözemiyor). Model ya da
    ortam hatası değil. Lex (δ = 0.01 $, risk doğrudan en küçükleniyor) bu satırda l12'yi seçmeli;
    `l_stress`'te kontrol edilecek.
- Stage 1 (ara adım) 23 senaryoda farklı topoloji buldu (PC'de 21); Stage 2 bunların hepsini
  PC ile aynı nihai sonuca getirdi (yukarıdaki MEAN satırı Stage 1'de zaten farklıydı ve öyle kaldı).

## 7. Yorum ve sonraki adım
- Yük stresi sonuçları tekrarlandı: kapanan hat sayısı yükten bağımsız; maliyet artışı CUME'da sabit
  (yalnız anahtarlama), MEAN/MAX'ta yeniden dağıtım nedeniyle yükle artıyor. ×1.20 gün 1'deki yük atma
  risk kısıtından değil kapasiteden.
- ε tie-break'inin çözünürlük sınırı ikinci kez görüldü (`e_k` MEAN g1 K=4/5'te yeni koşu lehine, burada
  PC lehine). İkisi de `l_k` / `l_stress` ile doğrulanacak; analizde (Aşama 5) not edilmeli.
- Sıradaki test: `e_gap` (başlatıldı), sonra `e_sw`.
