# Rapor: `e_exp3`

## 1. Amaç
Exp3: sw=0'da toplam event limiti maliyeti değiştiriyor mu

sw = 0 ve Stage 2 kapalıyken model günde 15–53 anahtarlama yapıyor (`e_exp1`). Bu fazla anahtarlama ekonomik
olarak gerekli mi? Günlük toplam event sayısına üst limit (N) konunca maliyet artıyor mu?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %; sw=0, Stage 2 kapalı

## 3. Değiştirilenler
günlük toplam anahtarlama sayısına üst limit (CUME 2/3/5, MEAN 3/5, MAX 3/5)

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_epsilon`, komut: `python run_switching_limit_diagnostic.py`, ortam: `{}`
- Kod sürümü: `6229d42d59eb15cab96d3e84d58779b6e0af9392`, Gurobi 14.0.0, süre 51.62 dk, çıkış kodu 0
- 35 yeni çözüm. Limitsiz referans (15 satır) yeniden çözülmedi, `e_exp1`'in sw = 0 / Stage 2 kapalı satırlarından
  alındı (`RESOLVE_BASELINE = False`; betik ayarların eşleştiğini kontrol ediyor). `runs.csv` bu yüzden 50 satır.
- Limit kısıtı (Σ switch ≤ N) yalnızca bu tanı için açılan isteğe bağlı bir kısıt; üretim modelinde kapalı.
- Çıktılar: `sonuclar/e_exp3/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki yok (ayrıntı: `karsilastirma.md`)

- 35/35 OPTIMAL, hepsi uygun, yük atma yok.
- **Maliyet:** limitli her çözümün toplam maliyeti limitsiz optimumla aynı: |Δ| ≤ 1.2e-6 $ (çözücü
  toleransı ≈ 0.001 $). 35/35 satır "maliyet-eşdeğer".
- **Kanıt (bound):** 33/35 satırda limitli modelin alt sınırı da limitsiz optimuma tolerans içinde eşit, yani
  çözücü limit altında daha ucuz çözüm olmadığını kanıtladı. 2 satırda (MEAN g1 ve g4, N = 5) alt sınır
  0.017 $ ve 0.014 $ geride kaldı; bulunan çözümün maliyeti yine aynı (Δ ≤ 1.2e-6 $), yalnızca kanıt
  çözücü toleransından gevşek (pratik eşik 0.05 $ içinde). Bu iki çözüm en uzun sürenler (1 323 s, 951 s).

| Metrik | N limiti | Maliyet-eşdeğer gün | Kanıtlı gün | En büyük \|Δ\| $ | Yıl ağ. event (limitli / limitsiz) |
|---|---|---|---|---|---|
| CUME | 2 | 5/5 | 5/5 | 1e-10 | 2.0 / 16.7 |
| CUME | 3 | 5/5 | 5/5 | 2e-9 | 3.0 / 16.7 |
| CUME | 5 | 5/5 | 5/5 | 2e-10 | 3.0 / 16.7 |
| MEAN | 3 | 5/5 | 5/5 | 7e-7 | 3.0 / 46.5 |
| MEAN | 5 | 5/5 | 3/5 | 1.2e-6 | 3.0 / 46.5 |
| MAX | 3 | 5/5 | 5/5 | 2e-7 | 3.0 / 29.1 |
| MAX | 5 | 5/5 | 5/5 | 2e-7 | 3.6 / 29.1 |

- En sıkı limitler (CUME 2, MEAN/MAX 3) zaten gereken en az hat sayısına eşit: her hat saat 1'de bir kez
  kapanıyor, gün içinde değişim yok (tek topoloji). Bu limitte bile maliyet değişmiyor.
- Limit gevşeyince (N = 5) çözücü genelde yine 3 event'te kalıyor; yalnızca MAX g5'te 5 event kullanıyor.
- Risk azaltımı her satırda hedefin (%10) üstünde (en küçük saatlik %10.03). Limit seçilen hatları
  değiştirebiliyor (ör. CUME N = 3: l18,l20,l38, ortalama %12.3), ama Stage 2 kapalı olduğundan bu, maliyeti
  eşit çözümler arasından keyfi bir seçim.
- Şekiller: `cikti/figures/exp3_{cum,mean,max}.png`; gün bazında tablo: `cikti/comparison.csv`.

## 6. Önceki sonuçla karşılaştırma
Bu test için repoda önceki sonuç yok (önceki koşu kullanıcının PC'sinde, eski klasördeydi; DEVIR §6). Bu koşu
referans olacak.
- DEVIR §7'deki önceki bulgu ("sw = 0'da event limiti maliyeti değiştirmiyor; fazla anahtarlama ekonomik olarak
  gereksiz") bu koşuda doğrulandı.
- Limitsiz referans satırları `e_exp1` ile aynı (aynı dosyadan alındı).

## 7. Yorum ve sonraki adım
- sw = 0'daki 15–53 event'lik anahtarlama tamamen gereksiz: aynı maliyet en az sayıda event'le (gereken
  hat sayısı kadar, günde 2–3) elde ediliyor. Fazla event'ler, amaçta anahtarlamanın bedeli olmadığı için
  çözücünün eşdeğer çözümler arasından keyfi seçiminden geliyor; fiziksel bir gereklilik değil.
- `e_exp1` ile birlikte: küçük bir pozitif sw (veya bir event limiti) üretim maliyetini değiştirmeden bu
  belirsizliği ortadan kaldırıyor. Ana koşularda sw = 2000 kullanılması bu açıdan güvenli.
- Sıradaki: `e_exp2` (başlatıldı): 0–25 $ arasında event sayısının hangi sw değerlerinde, hangi basamaklarla
  düştüğü (Stage 2 açık/kapalı).
