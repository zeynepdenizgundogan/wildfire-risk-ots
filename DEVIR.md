# DEVİR: yeni sohbete geçiş dokümanı

Bu dosya, çalışmanın yeni bir Claude sohbetinde kaldığı yerden devam etmesi için gereken her şeyi içerir.
**Yeni sohbette ilk iş: bu dosyayı baştan sona oku, sonra `durum.md`'ye bak.**

Branch: `calisma/yeniden-kosu` (bu GitHub reposu, `wildfire-risk-ots`; public).

---

## 1. Yeni sohbeti başlatmak için (kullanıcının yapacakları)

1. claude.ai/code'da yeni bir oturum aç, repo olarak `wildfire-risk-ots` seç ve **`calisma/yeniden-kosu` branch'ini** seçtir.
2. Gurobi WLS lisans dosyasını (`gurobi.lic`) sohbete yükle. Lisans asla repoya girmez. (Not: önceki oturumda kullanılan lisansın yenilenmesi önerilmişti.)
3. İlk mesaj olarak şunu yaz:
   > `DEVIR.md` ve `durum.md` dosyalarını oku. Kuralları uygula ve sıradaki testten devam et.

## 2. Çalışma kuralları (yeni sohbet bunlara uymak ZORUNDA)

| Kural | Ayrıntı |
|---|---|
| Dil | Kullanıcı Türkçe yazar; açıklamalar ve raporlar Türkçe. |
| Git | Sadece `calisma/yeniden-kosu` branch'ine commit + push. **main'e asla push yok, merge yok, PR yok** (kullanıcı istemedikçe). Merge'ü kullanıcı kendisi yapar. |
| Repo public | Push edilen her şey herkese açık. Kişisel bilgi (e-posta vb.), lisans dosyası ve gizli anahtar commit'e girmez. `.gitignore` `*.lic` içerir. |
| Lisans | Sadece `GRB_LICENSE_FILE=<yüklenen dosyanın yolu>` ile kullan; içeriğini yazdırma, kopyalama. |
| Commit kimliği | `git -c user.name="wildfire-risk-ots" -c user.email="noreply@example.com" commit ...` |
| Test öncesi onay | Yeni bir test (ya da test listesinde olmayan bir ızgara) koşmadan önce **test caselerini kullanıcıya yaz ve onay al.** Listede olan testler sırayla koşulabilir. |
| Model ayrımı | ε ve lex **ayrı klasörlerde, ayrı model dosyalarında**. ε modeli GitHub `main` ile aynı tutulur; lex kodu ε klasörüne girmez. |
| Önceki sonuçlar | Hiçbir önceki sonucun üstüne yazılmaz. `spatial_risk_ots/` (main'in orijinal hali) ve `onceki_sonuclar/` salt okunur referanstır. |
| Rapor | Her test bitince `sonuclar/<test>/RAPOR.md` doldurulur ve kullanıcıya özetlenir (bkz. §5). |
| Çalışma yeri | Şimdilik **sadece bulut**. Kullanıcının PC'si gerekirse ayrıca konuşulur. |

## 3. Proje özeti

24 saatlik, yangın riski kısıtlı optimal iletim hattı anahtarlama (OTS): DC-OPF + Gurobi MIQP, IEEE RTS-24 (İstanbul'a yerleştirilmiş), 5 temsili gün (yıl ağırlıklı).

- Karar: her hat ve saat için açık/kapalı `z[l,t]`, anahtarlama olayı `switch[l,t]`. En fazla K hat kapalı (K=3).
- Kısıt: her saat kalan risk ≤ (1−τ) × toplam risk (τ = risk azaltım hedefi, ana değer %10).
- Risk metrikleri: CUME, MEAN, MAX (QGIS'ten hat bazlı skorlar, `inputs/region1_branches_risk_finall.csv`).
- Amaç: üretim maliyeti (karesel) + anahtarlama maliyeti (2000 $/olay) + yük atma cezası (1e5 $/MWh). Amaç ≈ 1e6 $/gün.
- **Stage 1:** en düşük maliyet J1*.
- **Stage 2:** aynı maliyetteki çözümler arasında en düşük riskli olanı seç.
  - **ε yöntemi** (GitHub'daki model, ana model): min J1 + ε·R, ε = δ/24, δ = 10 $. Ardından topoloji sabit "polish" QP.
  - **lex yöntemi** (alternatif, daha sadık): min R s.t. J1 ≤ J_ref + δ, δ = 0.01 $, oa formülasyonu (MILP + tanjant kesimleri + QP kontrolü).

## 4. Klasör yapısı (bu branch)

```
config.py, src/, data/             ortak altyapı (case, temsili günler)
spatial_risk_ots/                  main'in orijinal hali: ε kodu + KULLANICININ PC'sinde üretilmiş ε sonuçları
                                   (results_full, results_k, results_stress, results_gap, results_switching, results_robust)
                                   SALT OKUNUR referans
spatial_risk_ots_epsilon/          ε modeli + ε testleri (çalışma klasörü)
spatial_risk_ots_lex/              lex modeli + lex testleri + Exp5 (ε vs lex karşılaştırması)
onceki_sonuclar/epsilon/diag/      bulutta üretilmiş ε tanı sonuçları (Exp1, 2, 4ε, 6)
onceki_sonuclar/lex/               bulutta üretilmiş lex sonuçları (full, robust, sanity, Exp4lex, Exp5)
pipeline/testler.py                test listesi (tek doğru kaynak) + rapor bilgisi (sabit/değişen)
pipeline/calistir.py               koşturucu
sonuclar/<test_id>/                her testin raporu, manifest'i, küçük çıktıları (git'te)
durum.md                           hangi test bitti / koşuyor / fark var
DEVIR.md                           bu dosya
```

- ε modeli = `main`'deki `model_24h_spatial_risk_constraint_claude.py` + tek ek: Exp3 için `max_total_switch_events` (varsayılan kapalı, davranışı değiştirmez).
- ε klasöründe runner'lar Stage 2'yi her zaman ε koşar; `--lex` görürse durur.
- lex klasöründe runner'lar varsayılan olarak lex koşar. `run_tolerance_diagnostic.py` (Exp5) ve `run_lexicographic_diagnostic.py` (Exp4lex) ε baz satırlarını ε ile, lex satırlarını lex ile çözer.
- Runner'ların ham çıktı klasörleri (`risk_constraint_results_*`, `sensitivity_results_claude`, `results_diag_switching`, `figures`) `.gitignore`'da; pipeline küçük dosyaları `sonuclar/<id>/cikti/` altına kopyalar.

## 5. Otomasyon: nasıl koşulur

Repo kökünden:

Yeni container'da önce: `pip install gurobipy matplotlib` (2026-12-19'da Gurobi 14.0.0 kuruldu).
Gurobi WLS log'a lisans numarası ve maskeli e-posta yazar; `calistir.py` bu satırları `calisma_log.txt`'ye yazmaz
(`GIZLI_DESEN`). Commit'ten önce yine de `grep -rniE "licen|registered|@" sonuclar/<id>` ile kontrol et.

```bash
export GRB_LICENSE_FILE=<yüklenen lisans dosyasının yolu>
python pipeline/calistir.py liste            # testler ve durumları
python pipeline/calistir.py kos e_sanity     # bir veya daha fazla testi sırayla koş
python pipeline/calistir.py rapor e_sanity   # koşmadan çıktıyı kopyala + karşılaştır + rapor iskeleti
```

`kos` her test için şunları yapar:
1. Bağımlılıkları kontrol eder.
2. Testi kendi klasöründe `RISK_OTS_RESUME=1` ile koşar; ekran çıktısı `sonuclar/<id>/calisma_log.txt`.
3. Küçük çıktıları (csv, png, md, txt, json, pdf; senaryo başı detay ve xlsx hariç) `sonuclar/<id>/cikti/` altına kopyalar.
4. `manifest.json` yazar: kod sürümü (commit), parametreler, Gurobi ve Python sürümü, süre, çıkış kodu.
5. Önceki sonuçla karşılaştırır: `sonuclar/<id>/karsilastirma.md`.
6. `sonuclar/<id>/RAPOR.md` iskeletini yazar ve `durum.md`'yi günceller.

**Bulutta kesintiler:**
- Arka plan işleri 2 saatte kesilir. Testi `run_in_background` ile koş; kesilirse **aynı komutu tekrar çalıştır**, kaldığı yerden devam eder.
  - Ana runner: biten senaryoları atlar (`RESUME`).
  - K, sw, gap runner'ları: biten çözümler `_cache/` altında saklanır (`solve_cache.py`). İlk sürüm sonuçtaki Gurobi modelini pickle edemediği için hiçbir şey saklamıyordu; 2026-12-20'de düzeltildi (pickle edilemeyen `result["model"]` atlanıyor) ve `e_k`'da gerçek bir kesintiyle doğrulandı (log'da `[RESUME] cached solve reused`).
  - Tanı runner'ları (Exp1–6): `runs.csv` üzerinden devam eder.
- Kaybedilen en fazla, o anda çözülmekte olan tek çözümdür.
- Container geri alınırsa push edilmemiş her şey gider: **her test bitince commit + push**; uzun testlerde arada da push et.

### Her test bitince rapor (kullanıcının isteği)

`sonuclar/<id>/RAPOR.md` şu başlıkları içerir; iskeleti pipeline yazar, Claude doldurur:
1. **Amaç:** test hangi soruyu cevaplıyor.
2. **Sabit tutulanlar:** `pipeline/testler.py` → `RAPOR_BILGI`.
3. **Değiştirilenler:** aynı yerden.
4. **Nasıl koşuldu:** komut, kod sürümü, süre.
5. **Sonuçlar:** sayılarla, gerekirse tablo ve şekil.
6. **Önceki sonuçla karşılaştırma:** aynı mı, farklıysa neden.
7. **Yorum ve sonraki adım.**

Rapor yazıldıktan sonra: commit + push. Kullanıcıya Türkçe kısa özet ver ve bir sonraki teste geçmeden onay iste.

## 6. Test sırası

`pipeline/testler.py` sırası (tahmini süreler bulut, 4 çekirdek):

| Aşama | Testler |
|---|---|
| 0 Kurulum | `e_sanity`, `l_sanity` |
| 1 ε ana | `e_full` → `e_robust`, `e_k`, `e_stress`, `e_gap`, `e_sw` (+ şekiller A–I) |
| 2 ε tanı | `e_exp1`, `e_exp2`, `e_exp3` (Exp1'den sonra), `e_exp4` (Exp2'den sonra), `e_exp6` |
| 3 lex | `l_full`, `l_robust`, `l_k`, `l_stress`, `l_sw` |
| 4 ε vs lex | `l_exp4`, `l_exp5` (+ `make_exp5_pareto.py`) |
| 5 Analiz | hocanın 1. sorusu: CUME/MEAN/MAX ayrı ayrı inceleme; tüm testlerin ε–lex karşılaştırma raporu |

**Henüz listede olmayan, kullanıcının onayını bekleyen test:**
- **ε δ taraması, sw=2000:** δ ∈ {0 (Stage 2 kapalı), 0.01, 0.1, 1, 10, 100, 1 000, 10⁴, 10⁵} × CUME g1, CUME g2, MEAN g4, MAX g1 = 36 çözüm.
  - Amaç: maliyeti Stage-1 optimumundan ayırmadan riski en aza indiren δ aralığını bulmak ve 10 $'ın bu aralıkta olduğunu göstermek.
  - Üst sınır henüz hiç test edilmedi.
  - Yazılması gerekiyor. `spatial_risk_ots_epsilon/run_eps_sw_sensitivity.py` örnek alınabilir.

**Exp3:** Önceki sonucu kullanıcının PC'sinde, eski klasördeydi; burada önceki sonuç yok, yeni koşu referans olacak.

## 7. Şimdiye kadarki bulgular (yeniden koşuda doğrulanacak)

- **Exp1:** Üretim maliyeti dört durumda aynı (≤1e-6 $). sw=0'da event sayısı belirsiz: Stage 2 kapalıyken 15–48, açıkken 5–9. Stage 2 anahtarlamayı azaltıyor.
- **Exp2:**
  - Stage 2 kapalıyken düşüş 0 ile 0.001 $ arasında bitiyor.
  - Stage 2 açıkken kademeli merdiven var; eşikler c* = ε·ΔR/ΔN ile tam tutuyor (CUME g1: 0.0096, 0.058, 0.446 $).
- **Exp3:** sw=0'da event limiti maliyeti değiştirmiyor; fazla anahtarlama ekonomik olarak gereksiz.
- **Exp4ε:** Eşikler δ ile doğrusal ölçekleniyor (CUME g2: c* = 0.0543·δ). 0–25 $ arası kademeli düşüş ε ağırlığının yarattığı bir model artefaktı.
- **Exp4lex:** oa formülasyonu en sağlam. δ=0 sertifikalanamıyor; δ ≥ 0.01 güvenilir.
- **Full lex** (90 senaryo):
  - Hepsi OPTIMAL; 86/90 senaryoda hatlar ε ile aynı (4'ü MAX'ta eşit riskli l12↔l13 değişimi).
  - Event sayıları aynı, maliyet farkı ≤ 0.006 $. Ana sonuçlar değişmiyor.
- **Robust lex:** ε ile birebir aynı.
- **Exp5:**
  - Lex neredeyse her δ'da en iyi riske ulaşıyor; tek istisna MEAN g4 sw=0 δ=0.001.
  - ε en iyi riske ancak δ ≥ 0.1–1'de ulaşıyor.
  - Maliyet farkı her yerde ≤ 0.004 $.
- **Exp6:**
  - Asıl düşüş sw 0 ile 0.001 $ arasında. CUME'deki ara basamaklar δ'ya bağlı. sw ≥ 1'de her δ aynı sonucu veriyor.
  - Küçük δ ile ara sw birleşince ε daha riskli topoloji seçebiliyor.
- **Lex δ = 0.01 sorunu (2026-12-21, yeniden koşu):** `l_sw`'de 2/150 satırda (CUME g2 sw=1000, MEAN g3 sw=250) lex, aynı maliyetli ama %1.1–1.3 daha düşük riskli topolojiyi kaçırdı (MEAN g3'te lex Stage 2 INFEASIBLE). Neden: lex J_ref'i son polish maliyetinden 0.010–0.015 $ düşük; gürültü (≈ 0.01–0.04 $) δ=0.01 ile aynı büyüklükte. `l_delta_tani`: δ ≥ 0.05 iki satırı da düzeltiyor. **Şimdiye kadarki tüm lex testleri (l_sanity, l_full, l_robust, l_k, l_stress, l_sw) δ = 0.01 ile koşuldu;** kullanıcı kararı: lex δ sweep (0.1, 0.5, 1, 5, 10, 50, 100) ile Pareto çıkarılacak, en mantıklı δ'ya göre lex testleri belki yeniden koşulacak.
- **Sayısal not:** δ=0.01, 1e6 $'lık amaçta yaklaşık 1e-8 görecelidir. lex bütçesi nadiren çöker (kullanıcının yerel koşusunda CUME g2 sw=2000'de görüldü). δ=0.001 kullanılmamalı.
- **Hocaya ana mesaj:** sw=0'daki yüksek anahtarlama sayısı, aynı maliyetteki çözümlerden rastgele seçilmesinden geliyor. 0–25 $ arası kademeli düşüş ε ağırlığının yan etkisi; fiziksel bir ödünleşim değil.

## 8. Açık sorular / bekleyenler

1. Yeni ε δ taraması (sw=2000) için onay (§6).
2. Hocanın 1. sorusu: CUME, MEAN, MAX metriklerinin ayrı ayrı incelenmesi (Aşama 5).
3. Kullanıcının yerelde koştuğu lex K, stress ve sw sonuçları eski klasörde (`ieee_rts_24h_ESKI_2026-12-18\spatial_risk_ots\lex_test\`). Yeniden koşu bunların yerini alacak.
4. ~~`solve_cache.py` gerçek kesintide test edilmedi~~ → düzeltildi ve doğrulandı (§5).
