# Rapor: `e_k`

## 1. Amaç
ε K duyarlılığı (K = 1–8, sw 2000)

Saat başına kapatılabilecek en fazla hat sayısı K değişince τ = 10 % hedefi sağlanabiliyor mu,
hangi hatlar kapanıyor ve maliyet nasıl değişiyor? Ana değer K = 3 bağlayıcı mı?
Sonuç kullanıcının PC'sindeki `spatial_risk_ots/results_k` ile aynı mı?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; sw=2000, τ=10 %; ε Stage 2

## 3. Değiştirilenler
K ∈ {1, 2, 3, 4, 5, 6, 8} × metrik {CUME, MEAN, MAX} × gün 1–5 (105 çözüm)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_k_sensitivity_claude.py`
- Kod sürümü: `0203d77` (ε modeli `main` ile aynı; bu commit yalnız `solve_cache.py` düzeltmesini
  içeriyor), Gurobi 14.0.0, 4 çekirdek, son parça 48.6 dk; toplam çözüm süresi 72.6 dk (PC 89.6 dk).
- Koşu iki kez kesildi: bir kez kasıtlı olarak (önbellek testi), bir kez container yeniden başlatıldı.
  İkisinde de biten çözümler `_cache/`'den okundu (`[RESUME] cached solve reused`); sonuçlar etkilenmedi.
- Çıktılar: `sonuclar/e_k/cikti/` (şekiller: `cikti/figures/`)

## 5. Sonuçlar
- 80 OPTIMAL + 25 INFEASIBLE. INFEASIBLE olanlar beklenen durum: K = 1 (üç metrik) ve K = 2
  (MEAN, MAX) ile saatlik %10 risk azaltımı hiçbir topolojiyle sağlanamıyor (çözücü kanıtladı).
  Uygun olan tüm çözümlerde Stage 2 kanıtlanmış optimal; yük atma yok.

Yıl ağırlıklı özet, uygun K'lar (ΔJ = all-on baza göre artış; hatlar gün 1 / 2 / 3 / 4 / 5):

| Metrik | K | ΔJ $/gün | Yeniden dağıtım $/gün | Ort. event | Min. azaltım % | Kapalı hatlar |
|---|---|---|---|---|---|---|
| CUME | 2–8 | 4 000 | 0 | 2.0 | 11.0 | l21,l31 / l12,l21 / l12,l21 / l21,l31 / l21,l31 (K'dan bağımsız) |
| MEAN | 3 | 7 407 | 1 407 | 3.0 | 11.1 | l12,l18,l22 (her gün) |
| MEAN | 4–8 | 6 418 | 79 | 3.2 | 11.1 | **l6,l8,l18,l22** / l12,l18,l22 ×4 |
| MAX | 3 | 7 407 | 1 407 | 3.0 | 10.5 | l13,l18,l20 / l13,l18,l20 / l12,l18,l20 / l13,l18,l20 / l13,l18,l20 |
| MAX | 4–8 | 6 418 | 79 | 3.2 | 10.5 | **l6,l8,l18,l20** / l12 ya da l13,l18,l20 |

- CUME için K = 2 yeterli; K bağlayıcı değil.
- MEAN ve MAX için K = 3 yalnız **gün 1'de** bağlayıcı: K ≥ 4 olunca gün 1'de 3 hat + pahalı yeniden
  dağıtım (≈ 5 800 $/gün) yerine 4 hat kapatılıyor ve yeniden dağıtım sıfıra iniyor
  (gün 1 maliyeti 1 259 833 → 1 254 013 $/gün). K ≥ 4'te sonuç K'dan bağımsız.

## 6. Önceki sonuçla karşılaştırma
- Çözücü durumları 105/105 aynı (aynı 25 INFEASIBLE). Uygun çözümlerde event sayısı aynı,
  toplam amaç farkı ≤ 0.0003 $.
- Kapalı hatlar 94/105 aynı. Farklı 11 satır:
  - **9 satır MAX metriğinde l12 ↔ l13:** bu iki hat MAX'ta (`bres_max` = 1.0) riskte eşit; kalan
    risk ve maliyet aynı (`e_full` ile aynı durum).
  - **2 satır MEAN gün 1, K = 4 ve 5: yeni l6,l8,l18,l22, önceki l6,l10,l18,l22.** l8 ve l10'un MEAN
    skoru neredeyse aynı (`bres_mean` 0.4715 / 0.4713; günlük kalan risk hatların hangi saatlerde
    kapalı olduğuna da bağlı). Maliyet ve event aynı; **yeni çözümün kalan riski 0.00038 skor-saat daha düşük**
    (20.98948 vs 20.98986). Bu fark ε Stage 2'nin çözünürlüğünden (0.003 skor-saat, `Tie-Break
    Resolution`) küçük, yani ε yöntemi bu iki çözümü güvenilir biçimde ayıramaz; hangisinin geleceği
    çözücüye bağlı. Önceki koşu K = 6, 8'de de l8'i seçmişti; yeni koşu K = 4–8'in hepsinde l8'i
    seçiyor (daha tutarlı). Lex yöntemi (min R) burada l8'i bulmalı; `l_k` testinde kontrol edilecek.

## 7. Yorum ve sonraki adım
- K duyarlılığı yeniden üretildi; ana mesaj değişmiyor: K = 3 yalnız MEAN/MAX gün 1'de bağlayıcı,
  K ≥ 4 ile ek fayda yok.
- MEAN g1 K=4/5 farkı ε yönteminin bilinen sınırının (çok küçük risk farklarını ayıramaması) somut bir
  örneği; δ taraması ve ε–lex karşılaştırmasında kullanılabilir.
- `solve_cache` düzeltmesi gerçek kesintilerde doğrulandı (container yeniden başlatması dahil).
- Sıradaki test: `e_stress`.
