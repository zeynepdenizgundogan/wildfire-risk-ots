# Rapor: `e_sanity`

## 1. Amaç
ε sanity (cum, gün 1, hedef 0/5/10 %): kurulum çalışıyor mu

Bulut ortamı (yeni Gurobi sürümü, temiz klon) ana ε modelini, kullanıcının PC'sinde üretilmiş
`spatial_risk_ots/results_full` sonuçlarıyla aynı şekilde çözüyor mu? Daha uzun testlere geçmeden
önce kurulumu doğrulamak için en küçük alt küme (CUME, gün 1, τ ∈ {0, 5, 10 %} + all-on baz).

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000, yük ×1.00; ε Stage 2 (δ=10 $)

## 3. Değiştirilenler
hedef τ ∈ {0, 5, 10 %}; yalnız CUME, gün 1

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'sanity'}`
- Kod sürümü: `08cb6d284ffed0a0f9b8d9d27ae7aff3ef8ebd0f`, Gurobi 14.0.0, Python 3.13, 4 çekirdek, süre 1.8 dk, çıkış kodu 0
- Pipeline: `python pipeline/calistir.py kos e_sanity`
- Çıktılar: `sonuclar/e_sanity/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)
- `post_run_checks.csv`: 53/53 kontrol geçti (uygulanabilirlik, risk hedefi, maliyet tavanı, Stage 2 optimal, polish, …).
- `cross_run_checks.csv`: maliyet τ ile monoton, harmanlanmış amaç iç içe geçme kontrolü geçti.

| Senaryo | Kapalı hatlar | Event | Toplam amaç $/gün | Min. risk azaltımı % | Kalan risk (skor-saat) |
|---|---|---|---|---|---|
| all-on baz (K=0) | — | 0 | 1 246 013.43 | 0.00 | 24.000 |
| τ = 0 % | — | 0 | 1 246 013.43 | 0.00 | 24.000 |
| τ = 5 % | l21 (24 saat) | 1 | 1 248 013.43 | 5.56 | 22.665 |
| τ = 10 % | l21, l31 (24 saat) | 2 | 1 250 013.43 | 11.00 | 21.361 |

Üretim maliyeti dört senaryoda da aynı (1 246 013.43 $); artış tamamen anahtarlama maliyeti
(2000 $/event). Yük atma yok.

## 6. Önceki sonuçla karşılaştırma
Nihai sonuç **birebir aynı**: kapalı hatlar ve saatleri, event sayısı, risk azaltımı, kalan risk
aynı; toplam amaç farkı en fazla 0.00024 $ (çözücü toleransı düzeyinde).

Tek fark Stage 1'de (ara adım):

| Senaryo | Stage-1 topolojisi (yeni) | Stage-1 topolojisi (önceki) | Stage-2 sonrası (ikisi de) | Stage 2 risk iyileşmesi (yeni) |
|---|---|---|---|---|
| τ = 5 % | l31 | l21 | l21 | % 0.13 |
| τ = 10 % | l21, l38 | l21, l31 | l21, l31 | % 1.04 |

Yeni koşuda Stage 1 (yalnız maliyet), maliyeti aynı (fark ≤ 0.0006 $) ama riski biraz daha
yüksek bir topoloji buldu; önceki koşuda Stage 1 tesadüfen en düşük riskli olanı bulmuştu.
Stage 2 (ε yöntemi) iki koşuda da aynı en düşük riskli topolojiye ulaştı. Farkın nedeni büyük
olasılıkla Gurobi sürümü/platform farkı (yeni: Gurobi 14.0.0, Linux; önceki: kullanıcının PC'si,
sürüm kaydedilmemiş): aynı maliyetli çözümler arasında hangisinin önce bulunacağı çözücüye bağlı.

## 7. Yorum ve sonraki adım
- Bulut kurulumu doğru çalışıyor; ε modeli önceki sonuçları yeniden üretiyor.
- Stage-1 farkı, Stage 2'nin neden gerekli olduğunun doğrudan bir örneği: maliyet aynı olduğunda
  Stage 1'in seçtiği topoloji çözücüye göre değişebiliyor, Stage 2 ise sonucu tekilleştirip
  tekrarlanabilir kılıyor (§7 "hocaya ana mesaj" ile tutarlı).
- Not: Gurobi WLS lisansı log'a lisans numarası ve maskeli e-posta yazıyor. Pipeline'a filtre
  eklendi (`pipeline/calistir.py`, `GIZLI_DESEN`); bu testin log'u da temizlendi.
- Sıradaki test: `l_sanity` (lex kurulum kontrolü).
