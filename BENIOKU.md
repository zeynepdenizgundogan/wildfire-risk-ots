# calisma/yeniden-kosu: oku beni

Bu branch, bütün testlerin temiz bir düzende yeniden koşulduğu çalışma branch'idir. `main`'e kullanıcı kendisi merge eder.

- **Devir ve kurallar:** `DEVIR.md`
- **Hangi test bitti:** `durum.md`
- **Test listesi:** `pipeline/testler.py`
- **Her testin raporu:** `sonuclar/<test_id>/RAPOR.md`

| Klasör | İçerik |
|---|---|
| `spatial_risk_ots_epsilon/` | ε modeli (GitHub `main` ile aynı) + ε testleri |
| `spatial_risk_ots_lex/` | lex modeli + lex testleri + Exp5 (ε vs lex) |
| `spatial_risk_ots/` | `main`'in orijinal hali ve ε sonuçları (salt okunur referans) |
| `onceki_sonuclar/` | bulutta üretilmiş önceki ε tanı ve lex sonuçları (salt okunur referans) |
| `sonuclar/` | yeniden koşunun sonuçları ve raporları |

Komutlar:

```bash
python pipeline/calistir.py liste
python pipeline/calistir.py kos e_sanity
```
