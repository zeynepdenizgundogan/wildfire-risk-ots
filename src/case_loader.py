from __future__ import annotations

import re
from pathlib import Path
from typing import Any


# =========================================================
# MATPOWER KOLON İNDEKSLERİ
# Python 0-index kullanılır.
# =========================================================

# Bus
BUS_I = 0
BUS_TYPE = 1
PD = 2

# Generator
GEN_BUS = 0
GEN_STATUS = 7
PMAX = 8
PMIN = 9

# Branch
F_BUS = 0
T_BUS = 1
BR_X = 3
RATE_A = 5
TAP = 8
BR_STATUS = 10


# =========================================================
# RTS-96 RAMP DEĞERLERİ
# Birim: MW/min
# =========================================================

DEFAULT_RAMP_RATE_MW_PER_MIN = {
    "U12": 1.0,
    "U20": 3.0,
    "U50": None,       # Hydro: ramp kısıtı uygulanmayacak
    "U76": 2.0,
    "U100": 7.0,
    "U155": 3.0,
    "U197": 3.0,
    "U350": 4.0,
    "U400": 20.0,
    "SynCond": None,   # Aktif güç ramp kısıtı uygulanmayacak
}


# =========================================================
# MATPOWER DOSYASI OKUMA FONKSİYONLARI
# =========================================================

def read_base_mva(text: str) -> float:
    """MATPOWER dosyasından baseMVA değerini okur."""

    match = re.search(
        r"mpc\.baseMVA\s*=\s*([0-9.]+)\s*;",
        text,
    )

    if not match:
        raise ValueError("mpc.baseMVA bulunamadı.")

    return float(match.group(1))


def read_matpower_matrix(
    text: str,
    name: str,
) -> list[list[float]]:
    """
    MATPOWER formatındaki bir matrisi okur.

    Örnekler:
        mpc.bus
        mpc.gen
        mpc.branch
        mpc.gencost
    """

    pattern = rf"mpc\.{name}\s*=\s*\[(.*?)\];"

    match = re.search(
        pattern,
        text,
        flags=re.DOTALL,
    )

    if not match:
        raise ValueError(f"mpc.{name} bulunamadı.")

    block = match.group(1)
    rows: list[list[float]] = []

    for raw_line in block.splitlines():
        line = raw_line.strip()

        if not line or line.startswith("%"):
            continue

        # Satır sonu yorumunu kaldır
        if "%" in line:
            line = line.split("%", 1)[0].strip()

        line = line.rstrip(";").strip()

        if not line:
            continue

        try:
            row = [float(value) for value in line.split()]
        except ValueError as exc:
            raise ValueError(
                f"mpc.{name} matrisinde okunamayan satır:\n{raw_line}"
            ) from exc

        rows.append(row)

    if not rows:
        raise ValueError(f"mpc.{name} matrisi boş.")

    return rows


def read_gen_unit_codes(text: str) -> list[str | None]:
    """
    mpc.gen satırlarının sonundaki Unit Code yorumlarını okur.

    Örnek:
        % U20
        % U76
        % SynCond
    """

    pattern = r"mpc\.gen\s*=\s*\[(.*?)\];"

    match = re.search(
        pattern,
        text,
        flags=re.DOTALL,
    )

    if not match:
        raise ValueError("mpc.gen bulunamadı.")

    block = match.group(1)
    unit_codes: list[str | None] = []

    for raw_line in block.splitlines():
        line = raw_line.strip()

        if not line or line.startswith("%"):
            continue

        if "%" in line:
            comment = line.split("%", 1)[1].strip()
            unit_codes.append(comment or None)
        else:
            unit_codes.append(None)

    return unit_codes


def load_matpower_case_from_m_file(
    case_file: str | Path,
) -> tuple[
    float,
    list[list[float]],
    list[list[float]],
    list[list[float]],
    list[list[float]],
    list[str | None],
]:
    """MATPOWER `.m` dosyasındaki temel matrisleri okur."""

    case_path = Path(case_file)

    if not case_path.exists():
        raise FileNotFoundError(
            f"MATPOWER case dosyası bulunamadı:\n{case_path}"
        )

    text = case_path.read_text(encoding="utf-8")

    sbase = read_base_mva(text)
    bus = read_matpower_matrix(text, "bus")
    gen = read_matpower_matrix(text, "gen")
    branch = read_matpower_matrix(text, "branch")
    gencost = read_matpower_matrix(text, "gencost")
    unit_codes = read_gen_unit_codes(text)

    return (
        sbase,
        bus,
        gen,
        branch,
        gencost,
        unit_codes,
    )


# =========================================================
# JENERATÖR MALİYETİ
# =========================================================

def parse_polynomial_generation_cost(
    cost_row: list[float],
) -> tuple[float, float, float]:
    """
    MATPOWER polynomial gencost satırını c2, c1, c0 biçimine çevirir.

    Desteklenen yapılar:
        n = 3 -> c2*P² + c1*P + c0
        n = 2 -> c1*P + c0
        n = 1 -> c0
    """

    if len(cost_row) < 5:
        raise ValueError(
            f"Geçersiz gencost satırı: {cost_row}"
        )

    model_type = int(cost_row[0])
    coefficient_count = int(cost_row[3])

    if model_type != 2:
        raise ValueError(
            "Yalnız MATPOWER polynomial cost modeli "
            f"(model=2) destekleniyor. Bulunan model={model_type}"
        )

    coefficients = cost_row[
        4 : 4 + coefficient_count
    ]

    if len(coefficients) != coefficient_count:
        raise ValueError(
            f"gencost katsayı sayısı uyuşmuyor: {cost_row}"
        )

    if coefficient_count == 3:
        c2, c1, c0 = coefficients

    elif coefficient_count == 2:
        c2 = 0.0
        c1, c0 = coefficients

    elif coefficient_count == 1:
        c2 = 0.0
        c1 = 0.0
        c0 = coefficients[0]

    else:
        raise ValueError(
            "DC-OPF modelinde en fazla ikinci dereceden "
            "üretim maliyeti destekleniyor. "
            f"Bulunan katsayı sayısı: {coefficient_count}"
        )

    return float(c2), float(c1), float(c0)


# =========================================================
# ANA CASE24 VERİ HAZIRLAMA FONKSİYONU
# =========================================================

def load_case24_data(
    case_file: str | Path,
    time_step_minutes: int = 60,
    ramp_rate_mw_per_min: dict[str, float | None] | None = None,
) -> dict[str, Any]:
    """
    IEEE RTS case24 MATPOWER dosyasını okuyarak optimizasyon için
    gerekli tüm veri yapılarını hazırlar.

    Döndürülen temel alanlar:
        Sbase
        buses
        gens
        lines
        gen_data
        load_mw
        slack_bus
        incidence
        ramp_up_mw
        ramp_down_mw
    """

    if (
        isinstance(time_step_minutes, bool)
        or not isinstance(time_step_minutes, int)
        or time_step_minutes <= 0
    ):
        raise ValueError(
            "time_step_minutes pozitif bir tam sayı olmalıdır."
        )

    (
        sbase,
        bus_raw,
        gen_raw,
        branch_raw,
        gencost_raw,
        gen_unit_codes_raw,
    ) = load_matpower_case_from_m_file(case_file)

    if len(gencost_raw) < len(gen_raw):
        raise ValueError(
            "gencost satır sayısı gen satır sayısından az."
        )

    ramp_rate_map = dict(
        DEFAULT_RAMP_RATE_MW_PER_MIN
    )

    if ramp_rate_mw_per_min is not None:
        ramp_rate_map.update(ramp_rate_mw_per_min)

    # -----------------------------------------------------
    # Bus verileri
    # -----------------------------------------------------

    buses = [
        int(row[BUS_I])
        for row in bus_raw
    ]

    if len(buses) != len(set(buses)):
        raise ValueError(
            "MATPOWER bus numaralarında tekrar bulundu."
        )

    slack_candidates = [
        int(row[BUS_I])
        for row in bus_raw
        if int(row[BUS_TYPE]) == 3
    ]

    if not slack_candidates:
        raise ValueError(
            "MATPOWER verisinde type=3 slack bus bulunamadı."
        )

    if len(slack_candidates) > 1:
        print(
            "UYARI: Birden fazla slack bus bulundu. "
            f"İlk değer kullanılacak: {slack_candidates[0]}"
        )

    slack_bus = slack_candidates[0]

    load_mw = {
        int(row[BUS_I]): float(row[PD])
        for row in bus_raw
    }

    load_pu = {
        bus_id: demand_mw / sbase
        for bus_id, demand_mw in load_mw.items()
    }

    # -----------------------------------------------------
    # Aktif jeneratörler
    # -----------------------------------------------------

    active_generator_records = []

    for original_index, gen_row in enumerate(gen_raw):
        if gen_row[GEN_STATUS] <= 0:
            continue

        unit_code = (
            gen_unit_codes_raw[original_index]
            if original_index < len(gen_unit_codes_raw)
            else None
        )

        active_generator_records.append({
            "original_index": original_index,
            "gen_row": gen_row,
            "cost_row": gencost_raw[original_index],
            "unit_code": unit_code,
        })

    if not active_generator_records:
        raise ValueError(
            "Aktif jeneratör bulunamadı."
        )

    gens = [
        f"g{index + 1}"
        for index in range(len(active_generator_records))
    ]

    gen_data: dict[str, dict[str, Any]] = {}
    ramp_up_mw: dict[str, float | None] = {}
    ramp_down_mw: dict[str, float | None] = {}

    for generator_id, record in zip(
        gens,
        active_generator_records,
    ):
        gen_row = record["gen_row"]
        unit_code = record["unit_code"]

        generator_bus = int(gen_row[GEN_BUS])

        if generator_bus not in load_mw:
            raise ValueError(
                f"{generator_id}, mevcut olmayan bus "
                f"{generator_bus} üzerinde tanımlanmış."
            )

        pmin = float(gen_row[PMIN])
        pmax = float(gen_row[PMAX])

        if pmin > pmax:
            raise ValueError(
                f"{generator_id} için Pmin > Pmax: "
                f"{pmin} > {pmax}"
            )

        c2, c1, c0 = parse_polynomial_generation_cost(
            record["cost_row"]
        )

        ramp_rate = ramp_rate_map.get(
            unit_code,
            None,
        )

        ramp_limit = (
            None
            if ramp_rate is None
            else float(ramp_rate) * time_step_minutes
        )

        gen_data[generator_id] = {
            "bus": generator_bus,
            "Pmin": pmin,
            "Pmax": pmax,
            "c2": c2,
            "c1": c1,
            "c0": c0,
            "unit_code": unit_code,
            "ramp_rate_mw_per_min": ramp_rate,
            "ramp_up_mw": ramp_limit,
            "ramp_down_mw": ramp_limit,
            "matpower_original_index": record["original_index"],
        }

        ramp_up_mw[generator_id] = ramp_limit
        ramp_down_mw[generator_id] = ramp_limit

    gens_at_bus = {
        bus_id: []
        for bus_id in buses
    }

    for generator_id in gens:
        generator_bus = gen_data[generator_id]["bus"]
        gens_at_bus[generator_bus].append(generator_id)

    # -----------------------------------------------------
    # Aktif hatlar
    # -----------------------------------------------------

    active_branch_records = [
        row
        for row in branch_raw
        if row[BR_STATUS] > 0
    ]

    if not active_branch_records:
        raise ValueError(
            "Aktif branch/hat bulunamadı."
        )

    lines: dict[str, dict[str, Any]] = {}

    for index, branch_row in enumerate(
        active_branch_records,
        start=1,
    ):
        line_id = f"l{index}"

        from_bus = int(branch_row[F_BUS])
        to_bus = int(branch_row[T_BUS])
        reactance = float(branch_row[BR_X])
        rate_a = float(branch_row[RATE_A])
        tap = float(branch_row[TAP])

        if from_bus not in load_mw:
            raise ValueError(
                f"{line_id} için from bus bulunamadı: {from_bus}"
            )

        if to_bus not in load_mw:
            raise ValueError(
                f"{line_id} için to bus bulunamadı: {to_bus}"
            )

        if abs(reactance) <= 1e-12:
            raise ValueError(
                f"{line_id} için reactance sıfır veya çok küçük."
            )

        if tap == 0.0:
            tap = 1.0

        # MATPOWER rateA=0: limit belirtilmemiş
        limit = (
            None
            if rate_a == 0.0
            else rate_a
        )

        lines[line_id] = {
            "from": from_bus,
            "to": to_bus,
            "x": reactance,
            "tap": tap,
            "limit": limit,
            "rateA_original": rate_a,
        }

    # -----------------------------------------------------
    # Incidence
    # sign=+1: hat bus'tan çıkıyor
    # sign=-1: hat bus'a giriyor
    # -----------------------------------------------------

    incidence = {
        bus_id: []
        for bus_id in buses
    }

    for line_id, values in lines.items():
        from_bus = values["from"]
        to_bus = values["to"]

        incidence[from_bus].append(
            (line_id, +1)
        )

        incidence[to_bus].append(
            (line_id, -1)
        )

    # -----------------------------------------------------
    # Genel kontrol özeti
    # -----------------------------------------------------

    total_base_load_mw = sum(load_mw.values())
    total_pmin_mw = sum(
        gen_data[g]["Pmin"]
        for g in gens
    )
    total_pmax_mw = sum(
        gen_data[g]["Pmax"]
        for g in gens
    )

    print("\n==========================================")
    print("CASE24 VERİ YÜKLEME ÖZETİ")
    print("==========================================")
    print(f"Case dosyası       : {Path(case_file)}")
    print(f"Base MVA           : {sbase}")
    print(f"Bus sayısı         : {len(buses)}")
    print(f"Aktif jeneratör    : {len(gens)}")
    print(f"Aktif hat          : {len(lines)}")
    print(f"Slack bus          : {slack_bus}")
    print(f"Toplam baz yük     : {total_base_load_mw:.3f} MW")
    print(f"Toplam Pmin        : {total_pmin_mw:.3f} MW")
    print(f"Toplam Pmax        : {total_pmax_mw:.3f} MW")
    print(f"Zaman adımı        : {time_step_minutes} dakika")
    print("==========================================")

    return {
        "Sbase": sbase,
        "buses": buses,
        "gens": gens,
        "lines": lines,
        "gen_data": gen_data,
        "load_mw": load_mw,
        "load_pu": load_pu,
        "slack_bus": slack_bus,
        "incidence": incidence,
        "gens_at_bus": gens_at_bus,
        "ramp_up_mw": ramp_up_mw,
        "ramp_down_mw": ramp_down_mw,
        "time_step_minutes": time_step_minutes,
        "bus_raw": bus_raw,
        "gen_raw": gen_raw,
        "branch_raw": branch_raw,
        "gencost_raw": gencost_raw,
    }