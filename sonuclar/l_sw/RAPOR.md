# Rapor: `l_sw`

> **Not (2026-12-21):** Bu test lex δ = 0.01 $ ile koşuldu. `l_sw` ve `l_delta_tani`, δ = 0.01'in çözücünün
> maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükte olduğunu gösterdi. δ seçimi lex δ taramasının (Pareto)
> sonucuna göre gözden geçirilecek; bu test gerekirse yeni δ ile yeniden koşulacak.

## 1. Amaç
lex anahtarlama maliyeti taraması + statik

`e_sw` ile aynı soru (sw değişince dinamik/statik topoloji ve maliyet), ama Stage 2 lex yöntemiyle.
Özellikle: `e_sw`'de sw = 0'da ε'nun ayırt edemediği eşit maliyetli çözümler arasında lex en düşük riskli
olanı seçiyor mu?

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, τ=10 %;
lex Stage 2 (δ = 0.01 $, `oa` formülasyonu, J_ref = "polished")

## 3. Değiştirilenler
`e_sw` ile aynı ızgara: sw ∈ {0, 25, 50, 100, 250, 500, 1000, 2000, 5000, 10000} × metrik × gün 1–5
→ 150 senaryo × {dinamik, statik}

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_switching_cost_sensitivity_claude.py`, ortam: `{'RISK_OTS_LEX_TOLERANCE': '0.01'}`
- Kod sürümü: `11394f9`, Gurobi 14.0.0, 4 çekirdek, çıkış kodu 0
- Üç parça halinde koştu (2 saatlik sınır iki kez kesti; `_cache/` ile kayıpsız devam: 103 → 106 → 150).
  Toplam çözüm süresi (dinamik + statik): lex 325.3 dk, yeni ε 339.0 dk, PC ε 427.1 dk.
- Karşılaştırma dosyasındaki "önceki" = PC ε sonucu; önceki bulutta lex sw koşusu yoktu.
- Çıktılar: `sonuclar/l_sw/cikti/`

## 5. Sonuçlar
- 150/150 OPTIMAL (Stage 1 + nihai), hepsi uygun, yük atma yok, polish etkisi ≤ 3e-8 $.
- Ana bulgular `e_sw` ile aynı: sw > 0'da her senaryo statik (hatlar 24 saat kapalı); dinamik kazanç 0
  (≤ 2e-5 $); topoloji sw'den bağımsız; maliyet sw ile doğrusal.
- **Lex Stage 2: 149/150 OPTIMAL, 1 başarısız** (aşağıda). OPTIMAL olanlar 1 OA iterasyonu, en uzun 14 s.

**sw = 0 eşitlikleri (beklenen kontrol): lex doğru çalıştı.**
- MEAN g1, g4, g5: lex l12,l18,l22 (kalan risk 21.332975) seçti; yeni ε (21.3351 / 21.3345) ve PC ε
  (21.3330 / 21.3356) bu üç satırda ya aynı ya da daha yüksek riskte. Lex her üçünde en düşük riski buldu.
- MAX sw = 0: risk her çözümde aynı (21.488); lex daha çok event'li bir çözüm seçiyor (13–31), ama sw = 0'da
  event bedava ve lex event sayısını en küçüklemiyor. Fark yalnız görünüşte.

## 6. Önceki sonuçla karşılaştırma
- Toplam amaç: yeni ε ile fark ≤ 6e-6 $, PC ε ile ≤ 0.0007 $ (150/150). Statik çözüm ε ile aynı.
- Hatlar: MAX l12 ↔ l13 eşitlikleri (aynı risk/maliyet) ve yukarıdaki sw = 0 satırları dışında
  **iki satırda lex, ε'dan DAHA YÜKSEK riskli çözümde kaldı:**

| Satır | lex hatlar / risk | ε (yeni = PC) hatlar / risk | Gerçek maliyet (polish sonrası) | Lex bütçesi J_ref + 0.01 | Lex durumu |
|---|---|---|---|---|---|
| CUME g2 sw=1000 | l2,l12 / 21.120 | l12,l21 / 20.856 | ikisi de 1 045 675.2073 | 1 045 675.2069 | OPTIMAL |
| MEAN g3 sw=250 | l2,l12,l22 / 21.572 | l12,l18,l22 / 21.333 | ikisi de 1 001 632.1295 | 1 001 632.1245 | INFEASIBLE \| OA_NOT_CONVERGED → Stage 1 topolojisi korundu |

- **Neden:** lex bütçesi J_ref + δ (δ = 0.01 $). J_ref, lex modülünün Stage 1 topolojisi için kendi içinde
  çözdüğü sabit-topoloji QP'nin maliyeti ("polished"). Bu iki satırda J_ref, raporlanan son polish
  maliyetinden 0.010 $ (CUME) ve 0.015 $ (MEAN) düşük çıktı. Daha düşük riskli topolojinin gerçek maliyeti
  (aynı maliyet!) bütçeyi 0.0004 $ / 0.005 $ aşıyor; lex onu seçemiyor. MEAN g3'te Stage 1 topolojisinin
  kendisi bile lex modelinde bütçeye sığmıyor → INFEASIBLE, çözüm Stage 1'de kalıyor.
- Yani 1e6 $ mertebesindeki maliyetlerde sayısal gürültü (≈ 0.01–0.04 $, göreli 1e-8) δ = 0.01 $ ile aynı
  büyüklükte. Diğer lex testlerinde bütçe payı pozitif kaldı (`l_full`, `l_k`, `l_robust`) ya da negatif
  olduğu 2 satır sonucu etkilemedi (`l_stress`: risk PC ile birebir). Sorun yalnız `l_sw`'de 2 satırı etkiliyor.
- Risk etkisi: CUME g2 sw=1000'de %1.3, MEAN g3 sw=250'de %1.1 daha yüksek kalan risk (aynı maliyetle).

## 7. Yorum ve sonraki adım
- Lex, sw = 0 eşitliklerini ε'dan daha iyi çözüyor (MEAN g1/g4/g5 en düşük risk).
- Ama δ = 0.01 $ sayısal gürültünün sınırında: 150 satırın 2'sinde lex, aynı maliyetle daha düşük riskli
  çözümü kaçırdı (1'inde Stage 2 başarısız). Bu **beklenmeyen** bir sonuç; kullanıcıya soruldu.
- Olası düzeltmeler (kullanıcı onayı bekleniyor): (a) bu 2 satırı δ ∈ {0.01, 0.05, 0.1} ile yeniden çözen
  küçük bir tanı testi; (b) J_ref'i son polish ile aynı şekilde hesaplamak (lex kodunda değişiklik);
  (c) olduğu gibi bırakıp analizde not etmek.
