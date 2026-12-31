# Lex yöntemi: Stage 1'den Stage 2'ye geçerken ne sabitleniyor?

Tarih: 2026-12-31 · Branch: `calisma/toplanti`
Kaynak kod: `spatial_risk_ots_lex/lexicographic_stage2.py` ve `spatial_risk_ots_lex/model_24h_spatial_risk_constraint_claude.py` (Stage 2 ve polish blokları).
Bu bir kod okuma raporudur. Yeni bir test koşulmadı.

## Kısa cevap

**Topoloji sabitlenmiyor.** Stage 2'de hat durumları (z), anahtarlama olayları (switch), üretim (P) ve yük atma (LS) yeniden serbest karar değişkeni. Sabitlenen tek şey Stage 1'in bulduğu **maliyet**: Stage 2, maliyeti Stage 1 maliyeti + δ'yı geçmeyecek şekilde riski en aza indiriyor.

Ardından gelen **polish** adımında ise Stage 2'nin topolojisi (z ve switch) sabitlenip yalnızca üretim yeniden optimize ediliyor.

## 1. Üç adımın özeti

| Adım | Amaç | Serbest olanlar | Sabit ya da kısıt |
|---|---|---|---|
| **Stage 1** | min J1 = üretim + anahtarlama (sw × olay) + yük atma cezası | z, switch, P, LS | Bütün fiziksel ve operasyonel kısıtlar (aşağıda §2) |
| **Stage 2 (lex)** | min R = Σ_l Σ_t r_l · z_lt (enerjili kalan risk) | z, switch, P, LS | Stage 1'in bütün kısıtları **+ maliyet bütçesi J1 ≤ J_ref + δ** |
| **Polish** | min J1 (yalnız üretim) | P (ve yükü sıfır olmayan LS) | Stage 2'nin z ve switch değerleri **sabit**; ≈0 olan LS = 0'a sabit |

## 2. Stage 1'den aynen taşınan kısıtlar

Stage 2 aynı Gurobi modeli üzerinde çözülüyor. Stage 1'in hiçbir kısıtı kaldırılmıyor ya da değiştirilmiyor:

- DC güç akışı, hat ve trafo kapasite sınırları (hat kapalıysa akış 0, big-M).
- Bara güç dengeleri, üretici alt ve üst sınırları, rampa kısıtları.
- **Her saat en fazla K hat kapalı**: Σ_l (1 − z_lt) ≤ K (K = 3).
- **Her saat risk azaltma hedefi**: Σ_l r_l · z_lt ≤ (1 − τ_t) · Σ_l r_l (τ = %10). Stage 2 bu hedefi sıkılaştırmıyor; hedefi zaten sağlayan çözümler arasından daha az riskliyi arıyor.
- Bağlantılılık (ada oluşmaması).
- Anahtarlama olayı tanımı: |z_lt − z_l,t−1|, ilk saat için başlangıç durumu = 1 (bütün hatlar açık).
- Varsa statik topoloji, paralel hat simetri kırma ve günlük olay sınırı (`max_total_switch_events`, yalnız tanı testlerinde).
- Çözücü ayarları: MIPGap 1e-9, MIPGapAbs 1e-6 (Stage 1 ile aynı). Stage 2'ye ek olarak 3600 s zaman sınırı.

## 3. Stage 1'den Stage 2'ye aktarılan bilgiler

| Aktarılan | Ne için kullanılıyor | Sabit mi? |
|---|---|---|
| **J_ref**: Stage 1 topolojisinin "dürüst" maliyeti. Stage 1'in z ve switch değerleri sabitlenip, ≈0 olan LS'ler 0'a çekilerek ayrı bir QP ile çözülüyor (`lex_reference = "polished"`). | Bütçe B = J_ref + δ | Evet, Stage 2 boyunca sabit bir sayı |
| **δ** (maliyet tamponu) | Bütçe. Ana lex koşularında δ = 1 $ (`*_d1` klasörleri); ilk koşularda 0.01 $. | Evet |
| **P\***: Stage 1'in üretim değerleri | `oa` formülasyonunda maliyet, P\* etrafında yazılıyor (y = P − P\*). Böylece katsayılar 1e6 $ yerine δ büyüklüğünde oluyor ve sayısal hata azalıyor. Teğet kesimler de P\* çevresinden başlıyor. | Yalnızca referans noktası; P yine serbest |
| **Stage 1 çözümünün tamamı** | Stage 2'ye başlangıç çözümü (warm start). Kâğıt üzerinde Stage 1 topolojisi, J_ref'i veren üretimle bütçeyi sağlar, yani Stage 2'nin uygun bir çözümü vardır. Ancak δ çözücü gürültüsü kadar küçükse (0.01 $) bu sayısal olarak kaybolabiliyor (§5). | Hayır, yalnızca başlangıç noktası |
| **Stage 1 riski R1 ve topolojisi** | Yalnızca raporlama: "Stage 2 topolojiyi değiştirdi mi?" sütunu | – |

## 4. Bütçe kısıtı tam olarak ne diyor?

J1(P, switch, LS) = üretim maliyeti + sw · (olay sayısı) + yük atma cezası ≤ J_ref + δ

- **Anahtarlama maliyeti bütçenin içinde.** Stage 2 yeni bir anahtarlama olayı eklerse sw kadar ödemek zorunda. Ana koşularda sw = 2000 $ ve δ = 1 $ olduğundan **Stage 2 olay sayısını artıramıyor.** Yapabildiği şunlar:
  - aynı sayıda olayla daha az riskli hatları seçmek,
  - olay sayısını azaltmak (bu maliyeti düşürür, bütçeye sığar),
  - üretimi en fazla δ $ pahalılaştıracak şekilde yeniden dağıtmak.
- Yani pratikte lex Stage 2, **"aynı anahtarlama sayısıyla ve en fazla 1 $ ek maliyetle en az riskli topoloji"** anlamına geliyor.
- Yük atma cezası çok yüksek olduğu için Stage 2 yük atmaya başvuramıyor.

## 5. `oa` formülasyonu adım adım

`oa` lex testlerinde kullanılan formülasyon; gerekçesi `l_exp4`'te.

1. Kuadratik üretim maliyeti, teğet doğrularla alttan yaklaşıklanıyor. Problem bir MILP'e dönüşüyor: min R, yaklaşık bütçe altında.
2. MILP'in bulduğu topoloji, sabit-topoloji QP ile **gerçek dolar maliyetiyle** kontrol ediliyor.
3. Gerçek maliyet ≤ B + 1e-4 $ ise topoloji kabul ediliyor ve optimal. MILP riski geçerli bir alt sınır olduğu için bu ispatlı optimal.
4. Değilse iki şey ekleniyor: bu z desenini yasaklayan bir "no-good" kesim (o topolojinin en ucuz hâli bile bütçeyi aşıyor) ve yeni teğet kesimler. Sonra 1. adıma dönülüyor (en fazla 50 iterasyon).
5. Hiç çözüm bulunamazsa Stage 1 topolojisi geri dönüyor ve "fallback" diye işaretleniyor. Bütün lex sonuçlarında bu 4 kez oldu, δ = 1 ile koşulan `*_d1` testlerinde ve `l_delta_sweep`'te hiç olmadı:
   - **`l_exp4`'te 3 satır:** CUME g1, δ = 0, `qcshift` formülasyonu. Bu formülasyonun güvenilmezliği `oa`'nın seçilme nedenlerinden biri.
   - **`l_delta_tani`'de 1 satır:** MEAN g3, sw = 250, δ = 0.01, `oa`. Stage 2 INFEASIBLE çıktı; bütçe, J_ref gürültüsünden (≈ 0.01 $) daha dar kalmıştı. Bu da δ = 0.01'in yetersiz olduğunun bir başka göstergesi.

Stage 2 bitince eklenen değişken ve kısıtlar modelden siliniyor, parametreler eski hâline getiriliyor.

## 6. Polish: son raporlanan değerler nereden geliyor?

- Stage 2'nin z ve switch değerleri **sabitleniyor**. ≈0 olan LS'ler 0'a çekiliyor (sayısal "−1e-9 pu yük atma" kazancını engellemek için).
- min J1 sıkı toleranslarla (OptimalityTol 1e-9, BarConvTol 1e-10) yeniden çözülüyor.
- Raporlanan **maliyet ve üretim** bu polish çözümünden, **topoloji ve risk** ise Stage 2'den geliyor. Topoloji sabit olduğu için risk de değişmiyor.

## 7. ε yöntemiyle farkı

| | ε yöntemi | Lex yöntemi |
|---|---|---|
| Stage 2 amacı | min J1 + ε·R, ε = δ/24 | min R |
| Maliyet kontrolü | Örtük: ε·R terimi en fazla δ $ değiştirebilir | Açık kısıt: J1 ≤ J_ref + δ |
| Sabitlenen | Hiçbir şey (Stage 1 çözümü yalnız başlangıç) | Yalnız maliyet bütçesi |
| Zayıf nokta | ε·ΔR çözücü çözünürlüğünün (≈ 0.001 $) altındaysa risk farkını göremiyor. Bu yüzden δ ≥ 1 gerekiyor (`e_exp4`, `e_delta_sweep`). | J_ref, son polish maliyetinden 0.01–0.015 $ düşük çıkabiliyor. δ bundan küçükse eşit maliyetli alternatif bütçeye sığmıyor. Bu yüzden δ = 0.01 yetersiz, δ = 1 seçildi (`l_delta_tani`, `l_delta_sweep`). |

## 8. Açık noktalar

- **J_ref ile polish arasındaki tutarsızlık.** J_ref, lex modülünün kendi QP'siyle hesaplanıyor. Bazı durumlarda (CUME) Stage 1 MIP değeriyle aynı kalıyor, yani düzeltme yapmıyor. δ = 1 $ bu farkı (≈ 0.01 $) rahatça karşıladığı için sonuçlara etkisi yok. Kodda isteğe bağlı bir düzeltme olarak bekliyor.
- **Pseudocode.** `docs/Model_V5_1_Pseudocode.tex` yalnızca ε yöntemini içeriyor. Hocaya gönderilecek sürüme bu rapordaki lex adımları (bütçe, `oa` döngüsü, polish) eklenmeli.
