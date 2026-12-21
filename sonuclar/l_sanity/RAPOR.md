# Rapor: `l_sanity`

> **Not (2026-12-21):** Bu test lex δ = 0.01 $ ile koşuldu. `l_sw` ve `l_delta_tani`, δ = 0.01'in çözücünün
> maliyet gürültüsüyle (≈ 0.01–0.04 $) aynı büyüklükte olduğunu gösterdi. δ seçimi lex δ taramasının (Pareto)
> sonucuna göre gözden geçirilecek; bu test gerekirse yeni δ ile yeniden koşulacak.

## 1. Amaç
lex sanity: kurulum çalışıyor mu

Lex modeli (`spatial_risk_ots_lex/`, Stage 2 = min R s.t. J1 ≤ J_ref + δ, oa formülasyonu) bulut
ortamında çalışıyor ve önceki bulut lex sonucunu (`onceki_sonuclar/lex/sanity_lex`) yeniden
üretiyor mu? `e_sanity` ile aynı küçük alt küme kullanıldığı için ε ile de doğrudan karşılaştırılabilir.

## 2. Sabit tutulanlar
RTS-24, 24 saat, 5 temsili gün, MIPGap 1e-9, seed 0, polish açık; K=3, sw=2000, yük ×1.00; lex Stage 2 (δ=0.01 $)

## 3. Değiştirilenler
hedef τ ∈ {0, 5, 10 %}; yalnız CUME, gün 1

## 4. Nasıl koşuldu
- Klasör: `spatial_risk_ots_lex`, komut: `python run_risk_constraint_experiments_claude.py`, ortam: `{'RISK_OTS_RUN_MODE': 'sanity', 'RISK_OTS_LEX_TOLERANCE': '0.01'}`
- Kod sürümü: `8e3adf0b2b21f633f5e153a0889ae5f4e6e7c5c1`, Gurobi 14.0.0, Python 3.13, 4 çekirdek, süre 1.75 dk, çıkış kodu 0
- Pipeline: `python pipeline/calistir.py kos l_sanity`
- Çıktılar: `sonuclar/l_sanity/cikti/`

## 5. Sonuçlar
- Otomatik kontrol: hepsi OPTIMAL; önceki ile aynı (ayrıntı: `karsilastirma.md`)
- `post_run_checks.csv`: 53/53 kontrol geçti.
- Lex Stage 2 gerçekten koştu: `Stage-2 Mode = lex`, `Lex Formulation = oa`, `Lex Tolerance $ = 0.01`,
  4/4 `Lex Stage-2 Status = OPTIMAL`, `Lex Risk Gap = 0`, 1 OA iterasyonu, bütçe sağlandı
  (bütçe ihlali −0.01 $, yani maliyet tam J_ref'te). Lex Stage 2 süresi ≤ 0.8 s.

| Senaryo | Stage-1 topolojisi | Lex sonrası kapalı hatlar | Event | Toplam amaç $/gün | Kalan risk |
|---|---|---|---|---|---|
| all-on baz (K=0) | — | — | 0 | 1 246 013.43 | 24.000 |
| τ = 0 % | — | — | 0 | 1 246 013.43 | 24.000 |
| τ = 5 % | l31 | l21 | 1 | 1 248 013.43 | 22.665 |
| τ = 10 % | l21, l38 | l21, l31 | 2 | 1 250 013.43 | 21.361 |

Not: `Primary Cost Tolerance $ = 10` sütunu ε yönteminden kalmadır ve lex modunda kullanılmaz;
lex toleransı `Lex Tolerance $` sütunundadır (0.01).

## 6. Önceki sonuçla karşılaştırma
- **Önceki bulut lex koşusuyla:** her şey aynı. Stage-1 topolojisi, nihai hatlar, event sayısı,
  kalan risk ve maliyet aynı (maliyet farkı 0).
- **Yeni ε koşusuyla (`e_sanity`):** nihai sonuç birebir aynı. Hatlar, event sayısı, kalan risk ve
  toplam amaç virgülden sonra bile aynı; topoloji aynı olduğu için son polish QP aynı dağıtımı veriyor.
- `e_sanity`'de görülen Stage-1 farkıyla ilgili ek kanıt: önceki bulut lex koşusunda da Stage 1
  l31 / l21+l38 bulmuştu, yani bulut ortamında Stage 1 bu topolojileri tutarlı biçimde buluyor;
  kullanıcının PC'sinde ise l21 / l21+l31 bulmuştu. Fark ortamdan (çözücü sürümü/platform)
  kaynaklanıyor ve iki Stage 2 yöntemi de bunu aynı nihai sonuca düzeltiyor.

## 7. Yorum ve sonraki adım
- Lex kurulumu doğru çalışıyor; Aşama 0 (kurulum) tamamlandı.
- Bu küçük alt kümede ε ve lex aynı nihai çözümü veriyor (önceki bulgu "86/90 aynı" ile tutarlı).
- Sıradaki test: `e_full` (ε ana deney, 90 senaryo, tahmini ~90 dk).
