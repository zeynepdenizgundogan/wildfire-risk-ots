# Lex yöntemi — ana şekiller (A–I), δ = 1 $ yeniden koşusu

Üretim: `python pipeline/sekil_ciz.py lex _d1` (2026-12-22). Çizim kodu
`spatial_risk_ots_lex/make_figures_claude.py`, değiştirilmeden kullanıldı. Sarmalayıcı
yalnızca girdi yollarını repodaki `sonuclar/l_*_d1/cikti/` kopyalarına yönlendiriyor.
Her şekil `.png` (300 dpi) ve `.pdf` olarak var.

**Girdiler lex δ = 1 $ koşularıdır** (`l_delta_sweep` sonucu seçilen δ). δ = 0.01 $ koşuları
(`l_full`, `l_robust`, …) şekillerde kullanılmadı.

| Şekil | İçerik | Girdi |
|---|---|---|
| A `fig_A_risk_share_by_line` | Hat başına risk payı, 3 metrik | risk tablosu + `l_full_d1` |
| B `fig_B_cost_vs_risk_reduction` | Maliyet artışı – risk azaltımı (τ = 2.5–10 %) | `l_full_d1` |
| C `fig_C_cross_metric_matrix` | Bir metrikle seçilen hatların diğer metriklerde başarısı (+ robust satırı) | `l_full_d1`, `l_robust_d1` |
| D `fig_D_map_selected_lines` | Kapatılan hatların haritası (yılın yüzdesi) | `l_full_d1` |
| E `fig_E_reachable_reduction_vs_K` | K'ya göre ulaşılabilir en büyük azaltım (küçük MILP, `fig_E_data.csv`) | risk tablosu |
| F `fig_F_k_sensitivity_cost` | K duyarlılığı, anahtarlama + redispatch maliyeti | `l_k_d1` |
| G — | **Çizilmedi**: lex için MIP gap testi yok (gap testi yalnız ε'da, `e_gap`) | — |
| H `fig_H_switching_cost` | Anahtarlama maliyeti duyarlılığı | `l_sw_d1` |
| I `fig_I_load_stress` | Yük artışı altında maliyet | `l_stress_d1` |

## Kontrol

Şekil başlıkları kodda sabit metin. Hepsi bu koşunun sayılarıyla kontrol edildi ve tutarlı.

## ε şekilleriyle farklar (`sonuclar/sekiller_eps/`)

- **A, B, C, E, F, I:** sayılar ε ile aynı. Maliyet ve risk her satırda eşit; E zaten yöntemden bağımsız.
- **D:** MAX panelinde l12/l13 yüzdeleri ε'dan biraz farklı. Nedeni 3 satırdaki l12 ↔ l13 eşitliği
  (aynı risk, aynı maliyet; MAX metriği üstten sınırlı).
- **H, MEAN paneli:** sw = 0'da lex g1, g4 ve g5'te statik l12,l18,l22 çözümünü seçiyor. Bu çözüm ε'nun
  dinamik çözümüyle aynı maliyette ve biraz daha düşük riskli (21.3330 / 21.3351). Bu yüzden lex'te MEAN
  sw = 0 çubuğu 3.0 event ve "topoloji gün içinde değişiyor: yılın %0'ı" yazıyor. ε'da bu panelde gün içi
  değişim görünüyordu. Diğer panellerde H aynı.
