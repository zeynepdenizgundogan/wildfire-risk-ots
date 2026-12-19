"""Test otomasyonu.

Kullanım (repo kökünden):
    python pipeline/calistir.py liste                 # testler ve durumları
    python pipeline/calistir.py kos e_sanity l_sanity # testleri sırayla koş
    python pipeline/calistir.py rapor e_sanity        # koşmadan çıktıyı kopyala + karşılaştır

Her test için:
  1. Bağımlılıklar bitmiş mi kontrol edilir.
  2. Test, kendi klasöründe (ε ya da lex) RISK_OTS_RESUME=1 ile koşulur. Kesilirse
     aynı komut kaldığı yerden devam eder (biten çözümler atlanır).
     Ekran çıktısı sonuclar/<id>/calisma_log.txt dosyasına eklenir.
  3. Çıktının küçük dosyaları (csv, png, md, txt, json; senaryo başı detay ve
     xlsx hariç) sonuclar/<id>/cikti/ altına kopyalanır.
  4. manifest.json yazılır: kod sürümü (git commit), parametreler, Gurobi ve
     Python sürümü, başlangıç/bitiş, süre, çıkış kodu.
  5. Önceki sonuçla karşılaştırılır: sonuclar/<id>/karsilastirma.md
  6. pipeline/durum.json ve durum.md güncellenir.

Gurobi lisansı ortamdan alınır (GRB_LICENSE_FILE ya da varsayılan konum);
lisans dosyası asla repoya kopyalanmaz.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from testler import RAPOR_BILGI, TEST, TESTLER  # noqa: E402

SONUC = ROOT / "sonuclar"
DURUM_JSON = ROOT / "pipeline" / "durum.json"
DURUM_MD = ROOT / "durum.md"
KOPYALA_UZANTI = {".csv", ".png", ".md", ".txt", ".json", ".pdf"}
ATLA_KLASOR = {"scenarios", "_cache", "__pycache__"}
# Gurobi WLS lisansı log'a lisans numarası ve kayıtlı e-posta yazar; repo public olduğu
# için bu satırlar calisma_log.txt'ye yazılmaz.
GIZLI_DESEN = re.compile(r"WLSAccessID|WLSSecret|LicenseID|license \d+|registered to|@", re.I)
ASAMA_AD = {0: "Kurulum", 1: "ε ana testler", 2: "ε tanı testleri", 3: "lex", 4: "ε vs lex"}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def durum_oku() -> dict:
    if DURUM_JSON.exists():
        return json.loads(DURUM_JSON.read_text(encoding="utf-8"))
    return {}


def durum_yaz(d: dict) -> None:
    DURUM_JSON.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    satir = ["# Test durumu", "", f"Son güncelleme: {_now()}", "",
             "| Aşama | Test | Açıklama | Durum | Süre | Karşılaştırma |",
             "|---|---|---|---|---|---|"]
    for t in TESTLER:
        s = d.get(t["id"], {})
        sure = s.get("sure_dk")
        satir.append(
            f"| {t['asama']} {ASAMA_AD[t['asama']]} | `{t['id']}` | {t['aciklama']} | "
            f"{s.get('durum', 'bekliyor')} | {'' if sure is None else f'{sure:.0f} dk'} | "
            f"{s.get('ozet', '')} |")
    DURUM_MD.write_text("\n".join(satir) + "\n", encoding="utf-8")


def _git_commit() -> str:
    try:
        c = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                           text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "spatial_risk_ots_epsilon",
                                "spatial_risk_ots_lex", "src", "config.py"], cwd=ROOT,
                               capture_output=True, text=True).stdout.strip()
        return c + (" (+yerel değişiklik)" if dirty else "")
    except Exception:
        return "bilinmiyor"


def _gurobi_surum() -> str:
    try:
        import gurobipy
        return ".".join(map(str, gurobipy.gurobi.version()))
    except Exception:
        return "bilinmiyor"


def log_temizle(yol: Path) -> int:
    """Var olan bir log dosyasından lisans/e-posta satırlarını siler; silinen satır sayısı."""
    if not yol.exists():
        return 0
    satirlar = yol.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    kalan = [s for s in satirlar if not GIZLI_DESEN.search(s)]
    if len(kalan) != len(satirlar):
        yol.write_text("".join(kalan), encoding="utf-8")
    return len(satirlar) - len(kalan)


def cikti_kopyala(t: dict) -> Path:
    kaynak = ROOT / t["klasor"] / t["cikti"]
    hedef = SONUC / t["id"] / "cikti"
    if hedef.exists():
        shutil.rmtree(hedef)
    if not kaynak.exists():
        return hedef
    for p in kaynak.rglob("*"):
        if p.is_file() and p.suffix.lower() in KOPYALA_UZANTI and \
                not (set(p.relative_to(kaynak).parts[:-1]) & ATLA_KLASOR):
            q = hedef / p.relative_to(kaynak)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, q)
            if q.suffix.lower() in {".txt", ".md", ".json"}:
                log_temizle(q)
    return hedef


def _norm(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    return v


def karsilastir(t: dict) -> tuple[str, str]:
    """Return (ozet, markdown)."""
    import pandas as pd

    yeni_p = ROOT / t["klasor"] / t["cikti"] / t["ana_csv"]
    if not yeni_p.exists():
        return "çıktı tablosu yok", f"Çıktı tablosu bulunamadı: `{yeni_p.relative_to(ROOT)}`\n"
    yeni = pd.read_csv(yeni_p)
    md = [f"# {t['id']}: karşılaştırma", "", f"Yeni: `{yeni_p.relative_to(ROOT)}` ({len(yeni)} satır)"]
    ozet = []
    if "Solver Status" in yeni.columns:
        st = yeni["Solver Status"].value_counts().to_dict()
        md.append(f"Çözücü durumları: {st}")
        nonopt = sum(v for k, v in st.items() if str(k) != "OPTIMAL")
        ozet.append("hepsi OPTIMAL" if nonopt == 0 else f"{nonopt} OPTIMAL değil")
    if not t.get("onceki"):
        md.append("\nÖnceki sonuç yok; karşılaştırma yapılmadı.")
        return "; ".join(ozet + ["önceki yok"]), "\n".join(md) + "\n"
    eski_p = ROOT / t["onceki"]
    if not eski_p.exists():
        md.append(f"\nÖnceki tablo bulunamadı: `{t['onceki']}`")
        return "; ".join(ozet + ["önceki bulunamadı"]), "\n".join(md) + "\n"
    eski = pd.read_csv(eski_p)
    md.append(f"Önceki: `{t['onceki']}` ({len(eski)} satır)")
    key = [k for k in t["anahtar"] if k in yeni.columns and k in eski.columns]
    if len(key) != len(t["anahtar"]):
        md.append(f"\nAnahtar sütunları eksik ({t['anahtar']}); karşılaştırma yapılmadı.")
        return "; ".join(ozet + ["anahtar eksik"]), "\n".join(md) + "\n"
    cols = [c for c in t["karsilastir"] if c in yeni.columns and c in eski.columns]
    m = yeni[key + cols].merge(eski[key + cols], on=key, how="outer",
                              suffixes=(" (yeni)", " (önceki)"), indicator=True)
    ortak = m[m["_merge"] == "both"]
    md.append(f"\nEşleşen satır: {len(ortak)} | sadece yeni: {(m['_merge'] == 'left_only').sum()} "
              f"| sadece önceki: {(m['_merge'] == 'right_only').sum()}")
    farklar = []
    md.append("\n| Sütun | Aynı | Farklı | En büyük fark |\n|---|---|---|---|")
    for c in cols:
        a, b = ortak[f"{c} (yeni)"], ortak[f"{c} (önceki)"]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            d = (a - b).abs()
            ayni = (d <= 1e-3) | (a.isna() & b.isna())
            md.append(f"| {c} | {int(ayni.sum())} | {int((~ayni).sum())} | {d.max():.4g} |")
        else:
            ayni = a.map(_norm).astype(str) == b.map(_norm).astype(str)
            md.append(f"| {c} | {int(ayni.sum())} | {int((~ayni).sum())} | |")
        if (~ayni).any():
            farklar.append(c)
            alt = ortak.loc[~ayni, key + [f"{c} (yeni)", f"{c} (önceki)"]].head(30)
            md.append("")
            md.append(f"<details><summary>{c}: farklı satırlar (ilk 30)</summary>\n")
            try:
                md.append(alt.to_markdown(index=False))
            except ImportError:
                md.append("```\n" + alt.to_string(index=False) + "\n```")
            md.append("\n</details>\n")
    ozet.append("önceki ile aynı" if not farklar else "fark: " + ", ".join(farklar))
    return "; ".join(ozet), "\n".join(md) + "\n"


def rapor_iskeleti(t: dict, ozet: str) -> None:
    """RAPOR.md iskeleti: amaç / sabit / değişen / sonuç. Yorum kısmını Claude doldurur.

    Var olan RAPOR.md'nin üstüne yazılmaz (doldurulmuş yorum kaybolmasın)."""
    p = SONUC / t["id"] / "RAPOR.md"
    if p.exists():
        return
    sabit, degisen = RAPOR_BILGI[t["id"]]
    m = SONUC / t["id"] / "manifest.json"
    man = json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}
    p.write_text("\n".join([
        f"# Rapor: `{t['id']}`", "",
        "## 1. Amaç", t["aciklama"], "", "_(Claude: bu testin cevapladığı soruyu 1–2 cümleyle yaz.)_", "",
        "## 2. Sabit tutulanlar", sabit, "",
        "## 3. Değiştirilenler", degisen, "",
        "## 4. Nasıl koşuldu",
        f"- Klasör: `{t['klasor']}`, komut: `python {' '.join(t['komut'])}`, ortam: `{t['env']}`",
        f"- Kod sürümü: `{man.get('kod_surumu', '?')}`, Gurobi {man.get('gurobi', '?')}, "
        f"süre {man.get('sure_dk', '?')} dk, çıkış kodu {man.get('cikis_kodu', '?')}",
        f"- Çıktılar: `sonuclar/{t['id']}/cikti/`", "",
        "## 5. Sonuçlar",
        f"- Otomatik kontrol: {ozet} (ayrıntı: `karsilastirma.md`)", "",
        "_(Claude: ana tablo/şekil, sayılarla bulgular.)_", "",
        "## 6. Önceki sonuçla karşılaştırma", "_(Claude: aynı mı, farklıysa neden.)_", "",
        "## 7. Yorum ve sonraki adım", "_(Claude: ne anlama geliyor, sıradaki test.)_", "",
    ]), encoding="utf-8")


def rapor(t: dict, d: dict) -> None:
    log_temizle(SONUC / t["id"] / "calisma_log.txt")
    cikti_kopyala(t)
    ozet, md = karsilastir(t)
    (SONUC / t["id"]).mkdir(parents=True, exist_ok=True)
    (SONUC / t["id"] / "karsilastirma.md").write_text(md, encoding="utf-8")
    rapor_iskeleti(t, ozet)
    d.setdefault(t["id"], {})["ozet"] = ozet
    print(f"[{t['id']}] {ozet}")


def kos(t: dict, d: dict) -> bool:
    for b in t["bagimli"]:
        if d.get(b, {}).get("durum") != "bitti":
            print(f"[{t['id']}] atlandı: önce {b} bitmeli")
            return False
    klasor = SONUC / t["id"]
    klasor.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **t["env"], "RISK_OTS_RESUME": "1", "PYTHONUNBUFFERED": "1",
           "PYTHONIOENCODING": "utf-8"}
    baslangic = _now()
    d[t["id"]] = {**d.get(t["id"], {}), "durum": "koşuyor", "baslangic": baslangic}
    durum_yaz(d)
    print(f"[{t['id']}] başladı: {t['aciklama']}", flush=True)
    t0 = dt.datetime.now()
    with open(klasor / "calisma_log.txt", "a", encoding="utf-8") as log:
        log.write(f"\n===== {baslangic} | python {' '.join(t['komut'])} | env {t['env']} =====\n")
        p = subprocess.Popen([sys.executable, *t["komut"]], cwd=ROOT / t["klasor"], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace")
        for line in p.stdout:
            if GIZLI_DESEN.search(line):
                continue
            log.write(line)
            log.flush()
        kod = p.wait()
    sure = (dt.datetime.now() - t0).total_seconds() / 60
    manifest = {
        "test": t, "baslangic": baslangic, "bitis": _now(), "sure_dk": round(sure, 2),
        "cikis_kodu": kod, "kod_surumu": _git_commit(), "gurobi": _gurobi_surum(),
        "python": platform.python_version(), "isletim_sistemi": platform.system(),
        "cekirdek": os.cpu_count(),
    }
    (klasor / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False),
                                          encoding="utf-8")
    d[t["id"]].update(durum="bitti" if kod == 0 else f"hata (kod {kod})", sure_dk=sure)
    rapor(t, d)
    durum_yaz(d)
    print(f"[{t['id']}] {d[t['id']]['durum']} ({sure:.1f} dk)", flush=True)
    return kod == 0


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in {"liste", "kos", "rapor"}:
        print(__doc__)
        sys.exit(1)
    d = durum_oku()
    cmd, ids = sys.argv[1], sys.argv[2:]
    bilinmeyen = [i for i in ids if i not in TEST]
    if bilinmeyen:
        sys.exit(f"Bilinmeyen test: {bilinmeyen}. Liste için: python pipeline/calistir.py liste")
    if cmd == "liste":
        for t in TESTLER:
            s = d.get(t["id"], {})
            print(f"{t['asama']}  {t['id']:<10} {s.get('durum', 'bekliyor'):<12} "
                  f"~{t['tahmini_dk']:>4} dk  {t['aciklama']}")
        return
    for i in ids:
        if cmd == "kos":
            kos(TEST[i], d)
        else:
            rapor(TEST[i], d)
            durum_yaz(d)


if __name__ == "__main__":
    main()
