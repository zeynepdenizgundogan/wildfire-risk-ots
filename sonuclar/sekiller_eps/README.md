# ε yöntemi — ana şekiller (A–I), yeniden koşu

Üretim: `python pipeline/sekil_ciz.py eps` (2026-12-21). Çizim kodu
`spatial_risk_ots_epsilon/make_figures_claude.py`, değiştirilmeden kullanıldı. Sarmalayıcı
yalnızca girdi yollarını repodaki `sonuclar/e_*/cikti/` kopyalarına yönlendiriyor.
Her şekil `.png` (300 dpi) ve `.pdf` olarak var.

| Şekil | İçerik | Girdi |
|---|---|---|
| A `fig_A_risk_share_by_line` | Hat başına risk payı, 3 metrik | risk tablosu + `e_full` |
| B `fig_B_cost_vs_risk_reduction` | Maliyet artışı – risk azaltımı (τ = 2.5–10 %) | `e_full` |
| C `fig_C_cross_metric_matrix` | Bir metrikle seçilen hatların diğer metriklerde başarısı (+ robust satırı) | `e_full`, `e_robust` |
| D `fig_D_map_selected_lines` | Kapatılan hatların haritası (yılın yüzdesi) | `e_full` |
| E `fig_E_reachable_reduction_vs_K` | K'ya göre ulaşılabilir en büyük azaltım (küçük MILP, `fig_E_data.csv`) | risk tablosu |
| F `fig_F_k_sensitivity_cost` | K duyarlılığı, anahtarlama + redispatch maliyeti | `e_k` |
| G `fig_G_gap_vs_runtime` | MIP gap – çözüm süresi | `e_gap` |
| H `fig_H_switching_cost` | Anahtarlama maliyeti duyarlılığı | `e_sw` |
| I `fig_I_load_stress` | Yük artışı altında maliyet | `e_stress` |

Şekil başlıkları kodda sabit metin. Hepsi bu koşunun sayılarıyla kontrol edildi ve tutarlı.
Lex şekilleri (`sonuclar/sekiller_lex/`) δ kararından ve olası lex yeniden koşusundan sonra çizilecek.
