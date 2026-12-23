# Rapor: `e_exp1`

## 1. Amaç
Exp1: Stage 2 açık/kapalı × sw {0, 25}

sw = 0'da modelin çok sayıda anahtarlama yapması (event) Stage 2'den mi (ε·R risk ödülü) kaynaklanıyor, yoksa
maliyet açısından zaten eşdeğer çözümler arasındaki rastgele seçimden mi? sw = 25'te bu fazla anahtarlama neden
kayboluyor? Stage 2 açık/kapalı ve sw ∈ {0, 25} dört kombinasyonu karşılaştırılıyor.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %

## 3. Değiştirilenler
sw ∈ {0, 25} × Stage 2 {kapalı, açık} × metrik × gün 1–5

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_switching_stage2_diagnostic.py exp1`, ortam: `{}`
- Kod sürümü: `8c0a676352d167cd0f6b2bd36a322679d37e00fb`, Gurobi 14.0.0, süre 87.37 dk, çıkış kodu 0
- Süre: CUME 5.8 dk, MAX 4.1 dk, MEAN 77.4 dk (MEAN, Stage 2 kapalı sw = 0 çözümleri yavaş). Tahmin 60 dk idi.
- Çıktılar: `sonuclar/e_exp1/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; fark: Selected Lines (ayrıntı: `karsilastirma.md`)

- 60/60 OPTIMAL, hepsi uygun, yük atma yok. Event sayısı z[l,t]'den yeniden sayıldı ve modelin kendi
  anahtarlama değişkenleriyle 60/60 tutuyor.
- **Üretim kontrolü (`reproduction_check.csv`):** Stage 2 açık satırlar (30) `e_sw` üretim koşusuyla hat,
  event sayısı ve risk azaltımında 30/30 aynı; üretim maliyeti farkı ≤ 2e-10 $.
- **Üretim maliyeti** her (metrik, gün) için dört kombinasyonda aynı (fark ≤ 8e-6 $). Yani Stage 2 ve sw = 25
  üretim maliyetini değiştirmiyor; yalnızca eşdeğer maliyetli çözümler arasında seçim yapıyorlar.
- Çözücünün mutlak çözünürlüğü (MIPGap·|J| + MIPGapAbs) ≈ 0.0010–0.0013 $; tek bir event'in maliyeti
  (25 $) hiçbir satırda bunun altında değil.

**Yıl ağırlıklı günlük event sayısı** (gün başına; gün 1–5 aralığı parantezde):

| Metrik | sw=0, S2 kapalı | sw=0, S2 açık | sw=25, S2 kapalı | sw=25, S2 açık |
|---|---|---|---|---|
| CUME | 16.7 (3–33) | 6.9 (3–11) | 2 | 2 |
| MEAN | 46.5 (37–53) | 5.4 (3–11) | 3 | 3 |
| MAX | 29.1 (15–37) | 8.6 (5–13) | 3 | 3 |

**Yıl ağırlıklı ortalama saatlik risk azaltımı (%):**

| Metrik | sw=0, S2 kapalı | sw=0, S2 açık | sw=25, S2 kapalı | sw=25, S2 açık |
|---|---|---|---|---|
| CUME | 10.57 | 18.13 | 11.15 | 11.66 |
| MEAN | 10.94 | 11.11 | 10.80 | 11.11 |
| MAX | 10.43 | 10.47 | 10.44 | 10.47 |

- sw = 0, Stage 2 kapalı: event bedava ve amaçta risk yok; çözücü eşdeğer maliyetli çözümlerden herhangi
  birini döndürüyor, bu yüzden event sayısı çok yüksek ve günden güne dağınık (MEAN'de 53'e kadar).
- sw = 0, Stage 2 açık: ε·R ödülü düşük riskli bir topolojiye çekiyor ve event sayısı 3–6 kat düşüyor.
  CUME'da risk azaltımı %18'e çıkıyor (hedef %10), çünkü bedava anahtarlamayla daha çok hat kapatılabiliyor.
- sw = 25: Stage 2 açık ya da kapalı, event sayısı en küçük değere iniyor (CUME 2, MEAN/MAX 3; her hat bir kez,
  saat 1'de kapanıyor, gün içi değişim yok). Stage 2 bu durumda yalnızca aynı event sayılı topolojiler
  arasından düşük riskliyi seçiyor (ör. MEAN g2/g3: %10.1 → %11.1).
- Şekiller: `cikti/figures/exp1_{cum,mean,max}.png` (event sayısı, ortalama ve en küçük saatlik risk azaltımı).

## 6. Önceki sonuçla karşılaştırma
Önceki koşu: `onceki_sonuclar/epsilon/diag/exp1/runs.csv` (60 satır, 60/60 eşleşti).
- Durum 60/60 aynı (OPTIMAL). Üretim ve toplam maliyet 57/60 satırda aynı, 3'ünde fark ≤ 8e-6 $.
- **sw = 25 ve sw = 0 Stage 2 açık** satırlar (45) neredeyse tamamen aynı. Farklar:
  - Kalan riskte farklı olan sw = 25 satırları yalnızca Stage 2 kapalı olanlar (CUME g1, CUME g2, MEAN g3).
    Bunlar maliyeti eşit, riski farklı çözümler; Stage 2 kapalıyken çözücü aralarından keyfi birini seçiyor.
  - sw = 0, Stage 2 açık 2 satır: MEAN g1 (11 event / R = 21.33514; önceki 7 / 21.33563) ve MAX g3
    (5 / 21.48800; önceki 7 / 21.49037). Birleşik amaç (J + ε·R) farkı çözücü çözünürlüğünün altında.
  - sw = 25 Stage 2 açık MAX g1'de l12 ↔ l13 (aynı risk, MAX metriğinin üst sınırı yüzünden eşdeğer).
- **sw = 0, Stage 2 kapalı** satırlarda event sayısı önceki koşudan farklı (ör. CUME g1 33 / önceki 21,
  MEAN g2 37 / 45). Bu beklenen: amaçta ne event maliyeti ne risk var, çözücü sonsuz sayıdaki eşdeğer
  çözümden herhangi birini döndürüyor. Yıl ağırlıklı ortalama önceki koşuyla aynı düzeyde
  (CUME 16.7 / 14.7, MEAN 46.5 / 48.4, MAX 29.1 / 28.4).
- DEVIR §7'deki bulgu (Stage 2 kapalıyken 15–48, açıkken 5–9 event; üretim maliyeti dört durumda aynı)
  bu koşuda doğrulandı.

## 7. Yorum ve sonraki adım
- sw = 0'daki fazla anahtarlamanın fiziksel bir karşılığı yok: üretim maliyeti hiç değişmiyor. Event
  sayısı Stage 2 kapalıyken belirsiz (çözücünün keyfi seçimi); Stage 2 bunu azaltıyor ama sıfırlamıyor.
- Küçük bir pozitif anahtarlama maliyeti (25 $) fazla anahtarlamayı tamamen ortadan kaldırıyor ve Stage 2'den
  bağımsız olarak en az event'li çözümü veriyor. Bu, ana koşularda sw > 0 kullanmanın (sw = 2000) doğru
  olduğunu destekliyor.
- Sıradaki: `e_exp3` (başlatıldı). sw = 0, Stage 2 kapalıda event sayısına üst limit konunca maliyetin
  değişip değişmediğine bakacak; limitsiz referans olarak bu testin satırlarını kullanıyor. Sonra `e_exp2`
  (0–25 $ arasındaki düşüşün nerede olduğu).
