from pathlib import Path


# =========================================================
# PROJE KLASÖRLERİ
# =========================================================

PROJECT_DIR = Path(__file__).resolve().parent

DATA_DIR = PROJECT_DIR / "data/"
OUTPUT_DIR = PROJECT_DIR / "outputs"
PLOT_DIR = PROJECT_DIR / "plots"


# =========================================================
# GİRDİ DOSYALARI
# Dosyaları birazdan data klasörüne koyacağız.
# =========================================================

CASE_FILE = DATA_DIR / "case/case24_ieee_rts.m"

REPRESENTATIVE_DAYS_FILE = (
    DATA_DIR / "load/representative_5_days_load_price.xlsx"
)

REPRESENTATIVE_DAYS_SHEET = "Representative Profiles"

EPIAS_AVERAGE_LOAD_FILE = (
    DATA_DIR / "load/epias_2025_tuketim.xlsx"
)

EPIAS_HOURLY_LOAD_FILE = (
    DATA_DIR / "load/epias_2025_tuketim2.xlsx"
)


# =========================================================
# ÇIKTI KLASÖRLERİNİ OLUŞTUR
# =========================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PLOT_DIR.mkdir(parents=True, exist_ok=True)