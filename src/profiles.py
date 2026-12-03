from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


# =========================================================
# TÜRKÇE SAYI DÖNÜŞÜMÜ
# =========================================================

def to_float_tr(value: Any) -> float | None:
    """
    Türkçe sayı formatını float'a çevirir.

    Örnek:
        "32.707,51" -> 32707.51
        "0,875"     -> 0.875

    Sayı zaten int veya float ise doğrudan dönüştürülür.
    """

    if pd.isna(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()

    if not text:
        return None

    # Hem nokta hem virgül varsa Türkçe biçim kabul edilir:
    # 32.707,51 -> 32707.51
    if "." in text and "," in text:
        text = text.replace(".", "")
        text = text.replace(",", ".")

    # Yalnız virgül varsa ondalık ayırıcı kabul edilir
    elif "," in text:
        text = text.replace(",", ".")

    return float(text)


def normalize_column_names(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """DataFrame sütun adlarının başındaki ve sonundaki boşlukları siler."""

    result = dataframe.copy()

    result.columns = [
        str(column).strip()
        for column in result.columns
    ]

    return result


def validate_file_exists(
    file_path: str | Path,
    description: str,
) -> Path:
    """Dosyanın varlığını kontrol eder."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"{description} bulunamadı:\n{path}"
        )

    return path


# =========================================================
# TEMSİLÎ GÜNLER
# =========================================================

def load_representative_profiles(
    file_path: str | Path,
    sheet_name: str = "Representative Profiles",
) -> pd.DataFrame:
    """
    Representative day Excel dosyasını okur ve doğrular.

    Beklenen sütunlar:
        RepDay
        Hour
        Load Factor
        Weight
        Representative Date
    """

    path = validate_file_exists(
        file_path,
        "Representative day dosyası",
    )

    rep_df = pd.read_excel(
        path,
        sheet_name=sheet_name,
    )

    rep_df = normalize_column_names(rep_df)

    required_columns = {
        "RepDay",
        "Hour",
        "Load Factor",
        "Weight",
        "Representative Date",
    }

    missing_columns = (
        required_columns - set(rep_df.columns)
    )

    if missing_columns:
        raise ValueError(
            "Representative profile dosyasında eksik sütunlar:\n"
            + ", ".join(sorted(missing_columns))
            + "\n\nMevcut sütunlar:\n"
            + ", ".join(rep_df.columns)
        )

    rep_df["RepDay"] = pd.to_numeric(
        rep_df["RepDay"],
        errors="raise",
    ).astype(int)

    rep_df["Hour"] = pd.to_numeric(
        rep_df["Hour"],
        errors="raise",
    ).astype(int)

    rep_df["Weight"] = pd.to_numeric(
        rep_df["Weight"],
        errors="raise",
    ).astype(int)

    rep_df["Load Factor"] = (
        rep_df["Load Factor"]
        .apply(to_float_tr)
        .astype(float)
    )

    rep_df["Representative Date"] = pd.to_datetime(
        rep_df["Representative Date"],
        errors="coerce",
    )

    if rep_df["Representative Date"].isna().any():
        print(
            "UYARI: Bazı Representative Date değerleri "
            "tarih formatına dönüştürülemedi."
        )

    if (rep_df["Load Factor"] <= 0).any():
        raise ValueError(
            "Representative day Load Factor değerleri "
            "pozitif olmalıdır."
        )

    if (rep_df["Weight"] <= 0).any():
        raise ValueError(
            "Representative day Weight değerleri "
            "pozitif olmalıdır."
        )

    rep_df = rep_df.sort_values(
        ["RepDay", "Hour"]
    ).reset_index(drop=True)

    print("\n==========================================")
    print("REPRESENTATIVE PROFILE ÖZETİ")
    print("==========================================")
    print(f"Dosya             : {path}")
    print(f"Toplam satır      : {len(rep_df)}")
    print(
        "Representative day:",
        sorted(rep_df["RepDay"].unique()),
    )
    print(
        "Toplam weight     :",
        rep_df.groupby("RepDay")["Weight"].first().sum(),
    )
    print("==========================================")

    return rep_df


def build_repday_profile(
    rep_df: pd.DataFrame,
    rep_day: int,
) -> dict[str, Any]:
    """
    Seçilen representative day için 24 saatlik load profile oluşturur.
    """

    rep_day = int(rep_day)

    temp = (
        rep_df[
            rep_df["RepDay"] == rep_day
        ]
        .sort_values("Hour")
        .copy()
    )

    if temp.empty:
        raise ValueError(
            f"RepDay {rep_day} bulunamadı."
        )

    if len(temp) != 24:
        raise ValueError(
            f"RepDay {rep_day} için 24 satır beklenirken "
            f"{len(temp)} satır bulundu."
        )

    actual_hours = temp["Hour"].tolist()
    expected_hours = list(range(1, 25))

    if actual_hours != expected_hours:
        raise ValueError(
            f"RepDay {rep_day} saatleri 1-24 biçiminde değil.\n"
            f"Bulunan saatler: {actual_hours}"
        )

    unique_weights = temp["Weight"].unique()

    if len(unique_weights) != 1:
        raise ValueError(
            f"RepDay {rep_day} içinde birden fazla Weight bulundu: "
            f"{unique_weights.tolist()}"
        )

    unique_dates = temp[
        "Representative Date"
    ].dropna().unique()

    representative_date = (
        unique_dates[0]
        if len(unique_dates) > 0
        else None
    )

    load_profile = {
        int(row["Hour"]): float(row["Load Factor"])
        for _, row in temp.iterrows()
    }

    return {
        "rep_day": rep_day,
        "representative_date": representative_date,
        "weight": int(unique_weights[0]),
        "load_profile": load_profile,
        "profile_dataframe": temp,
    }


# =========================================================
# 8760 SAATLİK EPİAŞ PROFİLİ
# =========================================================

def load_hourly_epias_profile(
    file_path: str | Path,
    value_column: str | None = None,
) -> tuple[dict[int, float], pd.DataFrame]:
    """
    EPİAŞ saatlik tüketim dosyasından normalize yük profili oluşturur.

    value_column verilmezse üçüncü sütun tüketim sütunu kabul edilir.
    """

    path = validate_file_exists(
        file_path,
        "EPİAŞ saatlik tüketim dosyası",
    )

    hourly_df = pd.read_excel(path)
    hourly_df = normalize_column_names(hourly_df)

    if len(hourly_df.columns) < 3:
        raise ValueError(
            "EPİAŞ saatlik dosyasında en az üç sütun olmalıdır."
        )

    if value_column is None:
        value_column = hourly_df.columns[2]

    if value_column not in hourly_df.columns:
        raise ValueError(
            f"'{value_column}' sütunu bulunamadı.\n"
            f"Mevcut sütunlar: {hourly_df.columns.tolist()}"
        )

    hourly_df[value_column] = (
        hourly_df[value_column]
        .apply(to_float_tr)
    )

    hourly_df = hourly_df.dropna(
        subset=[value_column]
    ).reset_index(drop=True)

    if hourly_df.empty:
        raise ValueError(
            "EPİAŞ saatlik dosyasında geçerli tüketim değeri bulunamadı."
        )

    maximum_load = float(
        hourly_df[value_column].max()
    )

    if maximum_load <= 0:
        raise ValueError(
            "EPİAŞ maksimum tüketim değeri pozitif olmalıdır."
        )

    hourly_df["t"] = range(
        1,
        len(hourly_df) + 1,
    )

    hourly_df["load_factor"] = (
        hourly_df[value_column] / maximum_load
    )

    hourly_load_profile = dict(
        zip(
            hourly_df["t"],
            hourly_df["load_factor"],
        )
    )

    print("\n==========================================")
    print("EPİAŞ SAATLİK PROFİL ÖZETİ")
    print("==========================================")
    print(f"Dosya             : {path}")
    print(f"Tüketim sütunu    : {value_column}")
    print(f"Zaman adımı       : {len(hourly_load_profile)}")
    print(f"Maksimum tüketim  : {maximum_load:.3f}")
    print("==========================================")

    return hourly_load_profile, hourly_df


# =========================================================
# AYLIK VE GÜNLÜK ORTALAMA PROFİLLER
# =========================================================

def load_average_epias_data(
    file_path: str | Path,
) -> pd.DataFrame:
    """Aylık ve günlük ortalama EPİAŞ dosyasını okur."""

    path = validate_file_exists(
        file_path,
        "EPİAŞ ortalama tüketim dosyası",
    )

    average_df = pd.read_excel(path)
    average_df = normalize_column_names(average_df)

    numeric_columns = [
        "Aylık Ortalama",
        "Günlük ortalama",
    ]

    for column in numeric_columns:
        if column in average_df.columns:
            average_df[column] = (
                average_df[column]
                .apply(to_float_tr)
            )

    if "Tarih" in average_df.columns:
        average_df["Tarih"] = pd.to_datetime(
            average_df["Tarih"],
            dayfirst=True,
            errors="coerce",
        )

    sort_columns = [
        column
        for column in ["Tarih", "Saat no"]
        if column in average_df.columns
    ]

    if sort_columns:
        average_df = average_df.sort_values(
            sort_columns
        ).reset_index(drop=True)

    return average_df


def build_grouped_load_profile(
    dataframe: pd.DataFrame,
    value_column: str,
    group_column: str | None = None,
    profile_name: str = "Load Profile",
) -> tuple[dict[int, float], pd.DataFrame]:
    """
    Aylık, günlük veya başka bir gruplandırılmış yük profili üretir.
    """

    temp = normalize_column_names(dataframe)

    if value_column not in temp.columns:
        raise ValueError(
            f"{profile_name}: '{value_column}' sütunu bulunamadı.\n"
            f"Mevcut sütunlar: {temp.columns.tolist()}"
        )

    temp[value_column] = (
        temp[value_column]
        .apply(to_float_tr)
    )

    temp = temp.dropna(
        subset=[value_column]
    ).copy()

    if temp.empty:
        raise ValueError(
            f"{profile_name}: geçerli yük değeri bulunamadı."
        )

    if (
        group_column is not None
        and group_column in temp.columns
    ):
        profile_df = (
            temp.groupby(
                group_column,
                as_index=False,
            )[value_column]
            .mean()
            .sort_values(group_column)
            .reset_index(drop=True)
        )

    else:
        profile_df = (
            temp[[value_column]]
            .drop_duplicates()
            .reset_index(drop=True)
        )

    maximum_value = float(
        profile_df[value_column].max()
    )

    if maximum_value <= 0:
        raise ValueError(
            f"{profile_name}: maksimum yük pozitif olmalıdır."
        )

    profile_df["t"] = range(
        1,
        len(profile_df) + 1,
    )

    profile_df["load_factor"] = (
        profile_df[value_column]
        / maximum_value
    )

    load_profile = dict(
        zip(
            profile_df["t"],
            profile_df["load_factor"],
        )
    )

    print("\n==========================================")
    print(f"{profile_name.upper()} ÖZETİ")
    print("==========================================")
    print(f"Zaman adımı: {len(load_profile)}")
    print(profile_df)
    print("==========================================")

    return load_profile, profile_df