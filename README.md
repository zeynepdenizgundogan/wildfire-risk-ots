# Yangın Riski Kısıtlı Hat Anahtarlama (24 saatlik DC-OPF)

IEEE RTS-24 sistemi İstanbul'a yerleştirilerek, hat bazlı orman yangını riski
(QGIS'ten üretilen `CUME` / `MEAN` / `MAX` metrikleri) için saatlik bir risk
bütçesi kısıtı altında optimal hat anahtarlama (OTS) problemi çözülür.
Model Gurobi ile çözülen bir karma tamsayılı DC-OPF'tir.

## Klasör yapısı

```
config.py                    veri dosyalarının yolları
src/case_loader.py           MATPOWER case24_ieee_rts.m okuyucu
src/profiles.py              temsili gün yük profilleri
data/case/                   case24_ieee_rts.m
data/load/                   representative_5_days_load_price.xlsx (5 temsili gün)
spatial_risk_ots/
  model_24h_spatial_risk_constraint_claude.py   model (V5.1)
  run_risk_constraint_experiments_claude.py     ana koşucu (RUN_MODE ile)
  run_k_sensitivity_claude.py                   K (aynı anda kapalı hat sayısı) duyarlılığı
  run_switching_cost_sensitivity_claude.py      anahtarlama maliyeti duyarlılığı
  run_optimality_gap_analysis_claude.py         MIP gap / seed analizi
  make_figures_claude.py                        A–I şekilleri
  verify_independent_dcopf.py                   cvxpy ile bağımsız DC-OPF kontrolü
  inputs/                                       risk CSV, bara koordinatları, kıyı çizgisi
  results_*/                                    koşu çıktıları (CSV)
  figures/                                      şekiller (PNG + PDF)
docs/                        sonuç özeti (Word) ve sunum (PDF)
```

## Model özeti

- Saatlik hat durumu `z[l,t]` (ikili), açma/kapama değişkenleri, big-M akış denklemleri.
- Tek-mal akışlı bağlantılılık kısıtı; aynı anda en fazla `K` hat kapalı.
- Risk kısıtı: her saat `Σ risk_l · z[l,t] ≤ (1 − τ) · toplam risk`.
- İki aşamalı çözüm: (1) maliyet, (2) maliyet + ε·risk (eşit maliyetli çözümler arasında
  riski düşük olanı seçer), ardından topoloji sabit QP ile düzeltme.
- Robust mod: üç metrik aynı anda kısıt. Stress mod: yük çarpanı 1,00–1,20.

## Çalıştırma

Gereksinimler: Python 3.10+, `gurobipy` (tam lisans), `pandas`, `numpy`, `matplotlib`,
`openpyxl`. Bağımsız kontrol için ayrıca `cvxpy` (Clarabel).

```bash
cd spatial_risk_ots
python run_risk_constraint_experiments_claude.py   # dosyadaki RUN_MODE: sanity / full / stress / robust ...
python run_k_sensitivity_claude.py
python run_switching_cost_sensitivity_claude.py
python run_optimality_gap_analysis_claude.py
python make_figures_claude.py                      # results_* klasörlerinden figures/ üretir
```

Yan koşucular modeli `run_risk_constraint_experiments_claude.py` üzerinden içe aktarır;
model dosyası koşucularla aynı klasörde olmalıdır.

## Ana sonuçlar (%10 hedef, K = 3, yıl ağırlıklı)

| Metrik | Kapanan hat | Ek maliyet ($/gün) | Yeniden dağıtım payı |
|---|---|---|---|
| CUME | 2 | 4.000 (%0,36) | 0 |
| MEAN / MAX | 3 | 7.407 (%0,66) | 1.407 |
| Robust (üçü birden) | 3 | 7.407 | 1.407 |

- Anahtarlama maliyeti 25–10.000 $ aralığında seçilen topolojiyi değiştirmiyor.
- %1 MIP gap'te CUME yanlış çözüm döndürüyor (+2.000 $); ana koşularda 1e-9 kullanıldı.

## Doğrulama ve varsayımlar

- Bağımsız cvxpy DC-OPF, tüm hatlar açıkken 5 günün maliyetini ve seçilen topolojilerin
  maliyetini 0,001 $ içinde tekrar üretiyor. MEAN 1. gün için 77 statik topolojinin
  tamamı tarandı; minimum, modelin bulduğu çözümle aynı.
- Yük faktörü temsili günlerin maksimumuna normalize (yıllık tepe değil).
- Rampa kısıtları bağlayıcı değil; birim taahhüdü (UC) yok, tüm üniteler Pmin üzerinde.
- DC trafo kademe gösterimi: `Pij = (θf/tap − θt)/x` (legacy).
