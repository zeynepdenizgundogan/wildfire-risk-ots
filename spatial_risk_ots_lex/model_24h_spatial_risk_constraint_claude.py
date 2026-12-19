from __future__ import annotations

FRAMEWORK_VERSION = "RISK_CONSTRAINT_V5_1_CLAUDE_2026-11-13"

import math
from numbers import Integral
from typing import Any

import gurobipy as gp
import pandas as pd
from gurobipy import GRB


POWER_BALANCE_TOLERANCE_MW = 1e-5
GENERATOR_LIMIT_TOLERANCE_MW = 1e-5
LINE_LIMIT_TOLERANCE_MW = 1e-5
CLOSED_LINE_FLOW_TOLERANCE_MW = 1e-5
RAMP_TOLERANCE_MW = 1e-5
OBJECTIVE_TOLERANCE = 1e-4

# Gurobi can return extremely small negative values for a variable whose
# mathematical lower bound is zero because feasibility is enforced within a
# numerical tolerance. Values within this threshold are treated as 0 only in
# reporting/validation; the optimization formulation itself is unchanged.
LOAD_SHEDDING_REPORT_TOLERANCE_MW = 1e-5
RISK_CONSTRAINT_TOLERANCE = 1e-9


def _validate_max_closed_lines(
    max_closed_lines: int,
    number_of_lines: int,
) -> int:
    if isinstance(max_closed_lines, bool) or not isinstance(
        max_closed_lines,
        Integral,
    ):
        raise TypeError(
            "max_closed_lines negatif olmayan bir tam sayı olmalıdır."
        )

    value = int(max_closed_lines)

    if value < 0:
        raise ValueError("max_closed_lines negatif olamaz.")

    if value > number_of_lines:
        raise ValueError(
            "max_closed_lines toplam hat sayısından büyük olamaz."
        )

    return value


def _validate_load_profile(
    load_profile: dict[int, float],
) -> list[int]:
    if not load_profile:
        raise ValueError("load_profile boş olamaz.")

    hours = sorted(load_profile)

    for hour in hours:
        # Integral (not int) so numpy/pandas integer hours are accepted too.
        if isinstance(hour, bool) or not isinstance(hour, Integral):
            raise TypeError(
                "load_profile anahtarları tam sayı saat olmalıdır."
            )

        factor = float(load_profile[hour])

        if not math.isfinite(factor) or factor <= 0:
            raise ValueError(
                f"Hour {hour} için load factor pozitif ve sonlu olmalıdır."
            )

    return hours


def _copy_lines_with_overrides(
    lines: dict[str, dict[str, Any]],
    line_limit_overrides: dict[str, float] | None,
) -> dict[str, dict[str, Any]]:
    scenario_lines = {
        line_id: values.copy()
        for line_id, values in lines.items()
    }

    for line_id, new_limit in (
        line_limit_overrides or {}
    ).items():
        if line_id not in scenario_lines:
            raise ValueError(
                f"Override verilen {line_id}, lines içinde bulunamadı."
            )

        new_limit = float(new_limit)

        if not math.isfinite(new_limit) or new_limit <= 0:
            raise ValueError(
                f"{line_id} override limiti pozitif ve sonlu olmalıdır."
            )

        scenario_lines[line_id]["limit"] = new_limit

    return scenario_lines


def _find_connected_components(
    buses: list[int],
    lines: dict[str, dict[str, Any]],
    active_line_ids: list[str],
) -> list[list[int]]:
    active = set(active_line_ids)

    adjacency = {
        bus: set()
        for bus in buses
    }

    for line_id, values in lines.items():
        if line_id not in active:
            continue

        from_bus = values["from"]
        to_bus = values["to"]

        adjacency[from_bus].add(to_bus)
        adjacency[to_bus].add(from_bus)

    unvisited = set(buses)
    components: list[list[int]] = []

    while unvisited:
        start = min(unvisited)
        stack = [start]
        unvisited.remove(start)
        component = []

        while stack:
            current = stack.pop()
            component.append(current)

            for neighbor in adjacency[current]:
                if neighbor in unvisited:
                    unvisited.remove(neighbor)
                    stack.append(neighbor)

        components.append(sorted(component))

    components.sort(
        key=lambda component: (
            -len(component),
            component[0] if component else math.inf,
        )
    )

    return components


def _components_to_text(
    components: list[list[int]],
) -> str:
    return " | ".join(
        "["
        + ", ".join(str(bus) for bus in component)
        + "]"
        for component in components
    )


def _hours_to_text(hours: list[int]) -> str:
    return (
        ", ".join(str(hour) for hour in hours)
        if hours
        else "None"
    )


_STATUS_NAMES = {
    GRB.LOADED: "LOADED",
    GRB.OPTIMAL: "OPTIMAL",
    GRB.INFEASIBLE: "INFEASIBLE",
    GRB.INF_OR_UNBD: "INF_OR_UNBD",
    GRB.UNBOUNDED: "UNBOUNDED",
    GRB.CUTOFF: "CUTOFF",
    GRB.ITERATION_LIMIT: "ITERATION_LIMIT",
    GRB.NODE_LIMIT: "NODE_LIMIT",
    GRB.TIME_LIMIT: "TIME_LIMIT",
    GRB.SOLUTION_LIMIT: "SOLUTION_LIMIT",
    GRB.INTERRUPTED: "INTERRUPTED",
    GRB.NUMERIC: "NUMERIC",
    GRB.SUBOPTIMAL: "SUBOPTIMAL",
    GRB.INPROGRESS: "INPROGRESS",
    GRB.USER_OBJ_LIMIT: "USER_OBJ_LIMIT",
}


def _status_name(status: int) -> str:
    return _STATUS_NAMES.get(int(status), f"STATUS_{int(status)}")


def _failure_result(
    scenario_name: str,
    model: Any,
    stage: str,
    **extra: Any,
) -> dict[str, Any]:
    """Uniform "not solved" result.

    "proven_infeasible" is True ONLY for GRB.INFEASIBLE. A time limit or a
    numerical failure is NOT evidence that the risk target is unreachable,
    so the runners must not report those as infeasible scenarios.
    """
    status = int(model.Status)
    return {
        "scenario": scenario_name,
        "feasible": False,
        "status": status,
        "status_name": _status_name(status),
        "proven_infeasible": status == GRB.INFEASIBLE,
        "message": (
            f"{scenario_name} {stage} çözülmedi. "
            f"Gurobi status: {status} ({_status_name(status)})"
        ),
        "model": model,
        **extra,
    }


def _clean_load_shedding_mw(value_mw: float) -> float:
    """Clean solver-scale numerical noise from reported load shedding.

    The optimization variable itself is not changed. Only values whose
    absolute magnitude is <= LOAD_SHEDDING_REPORT_TOLERANCE_MW are reported
    as exactly zero.
    """
    value = float(value_mw)
    if abs(value) <= LOAD_SHEDDING_REPORT_TOLERANCE_MW:
        return 0.0
    return value


def run_24h_hourly_all_line_binary_risk_constraint(
    buses: list[int],
    gens: list[str],
    lines: dict[str, dict[str, Any]],
    gen_data: dict[str, dict[str, Any]],
    load_mw: dict[int, float],
    Sbase: float,
    slack_bus: int,
    incidence: dict[int, list[tuple[str, int]]],
    load_profile: dict[int, float],
    risk_score_by_line: dict[str, float],
    risk_reduction_target: float = 0.0,
    switching_cost_per_event: float = 1000.0,
    load_shedding_penalty_per_mwh: float = 100000.0,
    time_step_hours: float = 1.0,
    initial_line_status: int = 1,
    max_closed_lines_per_hour: int = 1,
    ramp_up_mw: dict[str, float | None] | None = None,
    ramp_down_mw: dict[str, float | None] | None = None,
    line_limit_overrides: dict[str, float] | None = None,
    force_zero_risk_lines_open: bool = True,
    enforce_connectivity: bool = True,
    scenario_name: str = (
        "Spatial-Risk-Constraint 24h Hourly All-Line Binary "
        "Switching Cost and Load Shedding"
    ),
    risk_score_source_note: str = (
        "Line-specific spatial wildfire risk score supplied by runner; risk enters as a constraint, not a monetary objective term."
    ),
    output_flag: int = 1,
    mip_gap: float = 1e-9,
    mip_gap_abs: float = 1e-6,
    lexicographic_tie_break: bool = True,
    primary_cost_tolerance_dollars: float = 10.0,
    random_seed: int = 0,
    threads: int | None = None,
    polish_fixed_topology: bool = True,
    static_topology: bool = False,
    terminal_line_status: int | None = None,
    risk_reduction_target_by_hour: dict[int, float] | None = None,
    additional_risk_scores: dict[str, dict[str, float]] | None = None,
    break_parallel_symmetry: bool = True,
    dc_tap_convention: str = "legacy",
    max_total_switch_events: int | None = None,
    stage2_mode: str = "epsilon",
    lex_formulation: str = "qc_shifted",
    lex_reference: str = "polished",
    lex_cost_tolerance_dollars: float = 0.0,
    lex_cost_scale: float = 1.0,
    lex_numeric_focus: int | None = None,
    lex_time_limit: float | None = None,
    lex_miqcp_method: int | None = None,
    lex_oa_max_iter: int = 50,
    lex_check_tol_dollars: float = 1e-4,
    gurobi_log_file: str | None = None,
) -> dict[str, Any]:
    """
    Entegre 24 saatlik, saatlik all-line binary switching modeli.

    Her hat ve her saat için:
        z[l,t] = 1 -> l hattı t saatinde devrede
        z[l,t] = 0 -> l hattı t saatinde devre dışı

    Her hat ve saat için ayrıca:
        switch[l,t] = 1
        -> hat durumu önceki saate göre değişti

    İlk saatin önceki durumu initial_line_status parametresidir.

    Her bus ve saat için:
        LS[i,t] >= 0
        LS[i,t] <= demand[i,t]

    Amaç:
        sum_t production_cost[t]
        + sum_t sum_l switching_cost_per_event * switch[l,t]
        + sum_t sum_i load_shedding_penalty_per_mwh
          * LS_MW[i,t] * time_step_hours

    Yangın riski parasal bir objective terimi değildir. Her saat için
    normalize edilmiş/pozitif line risk skorlarının en fazla
    (1 - risk_reduction_target) kadarı enerjili kalabilir:

        sum_l risk_score[l] * z[l,t]
        <= (1 - risk_reduction_target) * sum_l risk_score[l]

    Load shedding yalnızca çok yüksek cezasına rağmen gerekli ise
    seçilen acil durum fizibilite değişkenidir.

    Her saat için kapatma sınırı:
        sum_l (1 - z[l,t]) <= K

    Connectivity de her saat için ayrı kurulmaktadır.

    Bu sürümde switching cost vardır.
    Minimum açık/kapalı kalma süresi henüz yoktur.

    Varsayılan çözüm lexicographic iki-aşamalıdır:
      Aşama 1: gerçek operasyon maliyetini minimize et.
      Aşama 2: Aşama-1 optimum maliyetini primary_cost_tolerance_dollars
               içinde koruyarak kalan toplam risk skorunu minimize et.

    Böylece eşit/neredeyse eşit maliyetli topolojiler arasında daha güvenli
    çözüm seçilir; risk yine dolar cinsine çevrilmez.

    ---------------------------------------------------------------------
    V5 (CLAUDE) DEĞİŞİKLİKLERİ
    ---------------------------------------------------------------------
    1) primary_cost_tolerance_dollars varsayılanı 0.01 -> 10.0 $.
       Stage-2 ağırlığı eps = tol / (toplam_risk * saat). Eski 0.01 $ ile
       eps ~ 4e-4 $/risk-saat idi; iki topoloji arasındaki tipik risk farkı
       (~0.1-1 risk-saat) ~1e-4 $ sinyal üretiyordu, bu da MIPGap (1e-9 *
       1.1e6 $ ~ 1e-3 $) altındaydı: tie-break çözücü gürültüsüyle ayırt
       edilemiyordu. 10 $ ile sinyal ~0.05-0.4 $ olur. Sonuç dict'indeki
       "tie_break_resolution_risk_hours" çözücünün ayırabildiği en küçük risk
       farkıdır (küçük olması iyidir).
    2) polish_fixed_topology: Nihai topoloji sabitlenir (z, switch) ve LS=0
       olan düğümler 0'a kilitlenip QP sıkı toleransla yeniden çözülür.
       Böylece "LS = -1e-9 pu * 1e5 $/MWh" toleransı sömürüsü raporlanan
       maliyetten temizlenir.
    3) IntFeasTol = 1e-9 ve Seed/Threads kontrolü (tekrarlanabilirlik).
    4) break_parallel_symmetry: Özdeş paralel devreler (aynı uç, x, tap,
       limit, risk) için z[a,t] <= z[b,t] sıralaması. Özdeş hatlar arasındaki
       keyfi seçimi kaldırır; sw/risk/K açısından kayıpsızdır.
    5) static_topology: z[l,t] = z[l,ilk saat]  (gün boyu sabit topoloji).
    6) terminal_line_status: gün sonunda hatların bu duruma geri döndürülmesi
       için ek switching maliyeti (döngüsel gün).
    7) risk_reduction_target_by_hour: saatlik hedef profili tau_t.
    8) additional_risk_scores: ek risk metrikleri için AYNI ANDA sağlanması
       gereken kısıtlar (dayanıklı/robust formülasyon). Tie-break yalnızca
       ana metrik risk_score_by_line üzerindendir.

    V5.1 DÜZELTMELERİ
    ---------------------------------------------------------------------
    a) Üretim maliyeti artık time_step_hours ile çarpılır (c2*P^2+c1*P+c0
       $/saat'tir). Önceden yalnızca load shedding terimi çarpılıyordu;
       time_step_hours != 1 iken amaç fonksiyonu tutarsızdı. 1.0 için
       sonuçlar değişmez.
    b) Çözülemeyen durumlarda "status_name" ve "proven_infeasible" döner;
       INF_OR_UNBD, DualReductions=0 ile yeniden çözülerek netleştirilir.
    c) load_profile saat anahtarları numpy tam sayıları da olabilir.
    d) dc_tap_convention: "legacy" (varsayılan, eski sonuçlarla aynı)
           Pij = (delta_from / tap - delta_to) / x
       "matpower" (standart DC yaklaşımı, açı kaydırmasına karşı değişmez)
           Pij = (delta_from - delta_to) / (x * tap)
    """

    dc_tap_convention = str(dc_tap_convention).strip().lower()
    if dc_tap_convention not in {"legacy", "matpower"}:
        raise ValueError(
            "dc_tap_convention 'legacy' veya 'matpower' olmalıdır."
        )

    bus_list = list(buses)
    gen_list = list(gens)
    line_ids = list(lines)

    if not bus_list or not gen_list or not line_ids:
        raise ValueError("buses, gens ve lines boş olamaz.")

    if slack_bus not in bus_list:
        raise ValueError(
            f"Slack bus {slack_bus}, buses içinde bulunamadı."
        )

    Sbase = float(Sbase)

    if not math.isfinite(Sbase) or Sbase <= 0:
        raise ValueError("Sbase pozitif ve sonlu olmalıdır.")

    hours = _validate_load_profile(load_profile)

    max_closed_lines_per_hour = _validate_max_closed_lines(
        max_closed_lines=max_closed_lines_per_hour,
        number_of_lines=len(line_ids),
    )

    risk_reduction_target = float(risk_reduction_target)
    if (
        not math.isfinite(risk_reduction_target)
        or risk_reduction_target < 0.0
        or risk_reduction_target > 1.0
    ):
        raise ValueError(
            "risk_reduction_target 0 ile 1 arasında sonlu bir değer olmalıdır."
        )

    switching_cost_per_event = float(
        switching_cost_per_event
    )

    if (
        not math.isfinite(switching_cost_per_event)
        or switching_cost_per_event < 0
    ):
        raise ValueError(
            "switching_cost_per_event negatif olmayan "
            "sonlu bir değer olmalıdır."
        )

    load_shedding_penalty_per_mwh = float(
        load_shedding_penalty_per_mwh
    )

    if (
        not math.isfinite(load_shedding_penalty_per_mwh)
        or load_shedding_penalty_per_mwh <= 0
    ):
        raise ValueError(
            "load_shedding_penalty_per_mwh pozitif ve "
            "sonlu olmalıdır."
        )

    time_step_hours = float(time_step_hours)

    if (
        not math.isfinite(time_step_hours)
        or time_step_hours <= 0
    ):
        raise ValueError(
            "time_step_hours pozitif ve sonlu olmalıdır."
        )

    if isinstance(initial_line_status, bool):
        initial_line_status = int(initial_line_status)

    if initial_line_status not in (0, 1):
        raise ValueError(
            "initial_line_status yalnızca 0 veya 1 olabilir."
        )

    mip_gap = float(mip_gap)
    mip_gap_abs = float(mip_gap_abs)

    if not math.isfinite(mip_gap) or mip_gap < 0:
        raise ValueError(
            "mip_gap negatif olmayan sonlu bir değer olmalıdır."
        )

    if not math.isfinite(mip_gap_abs) or mip_gap_abs < 0:
        raise ValueError(
            "mip_gap_abs negatif olmayan sonlu bir değer olmalıdır."
        )

    primary_cost_tolerance_dollars = float(
        primary_cost_tolerance_dollars
    )
    if (
        not math.isfinite(primary_cost_tolerance_dollars)
        or primary_cost_tolerance_dollars < 0
    ):
        raise ValueError(
            "primary_cost_tolerance_dollars negatif olmayan sonlu "
            "bir değer olmalıdır."
        )

    lexicographic_tie_break = bool(lexicographic_tie_break)

    # OPTIONAL DIAGNOSTIC (Experiment 4): stage2_mode="lex" replaces the
    # epsilon-weighted Stage 2 with a cost-budget-constrained risk
    # minimisation (lexicographic_stage2.py). Default "epsilon" = production.
    stage2_mode = str(stage2_mode)
    if stage2_mode not in ("epsilon", "lex"):
        raise ValueError("stage2_mode must be 'epsilon' or 'lex'.")
    if stage2_mode == "lex" and not polish_fixed_topology:
        raise ValueError("stage2_mode='lex' requires polish_fixed_topology=True.")

    random_seed = int(random_seed)
    if threads is not None:
        threads = int(threads)
        if threads < 0:
            raise ValueError("threads negatif olamaz.")
    polish_fixed_topology = bool(polish_fixed_topology)
    static_topology = bool(static_topology)
    break_parallel_symmetry = bool(break_parallel_symmetry)

    if terminal_line_status is not None:
        if isinstance(terminal_line_status, bool):
            terminal_line_status = int(terminal_line_status)
        if terminal_line_status not in (0, 1):
            raise ValueError(
                "terminal_line_status None, 0 veya 1 olabilir."
            )

    if risk_reduction_target_by_hour is None:
        risk_target_by_hour = {
            hour: risk_reduction_target
            for hour in hours
        }
    else:
        missing_target_hours = (
            set(hours) - set(risk_reduction_target_by_hour)
        )
        if missing_target_hours:
            raise ValueError(
                "risk_reduction_target_by_hour şu saatleri içermiyor: "
                + ", ".join(str(h) for h in sorted(missing_target_hours))
            )
        risk_target_by_hour = {}
        for hour in hours:
            value = float(risk_reduction_target_by_hour[hour])
            if not math.isfinite(value) or value < 0.0 or value > 1.0:
                raise ValueError(
                    f"Hour {hour} için saatlik risk hedefi 0-1 arasında "
                    "sonlu bir değer olmalıdır."
                )
            risk_target_by_hour[hour] = value

    scenario_lines = _copy_lines_with_overrides(
        lines=lines,
        line_limit_overrides=line_limit_overrides,
    )

    unknown_risk_lines = (
        set(risk_score_by_line) - set(line_ids)
    )

    if unknown_risk_lines:
        raise ValueError(
            "Risk sözlüğünde bilinmeyen hatlar var: "
            + ", ".join(sorted(unknown_risk_lines))
        )

    risk_score: dict[str, float] = {}

    for line_id in line_ids:
        score = float(
            risk_score_by_line.get(line_id, 0.0)
        )

        if not math.isfinite(score) or score < 0:
            raise ValueError(
                f"{line_id} risk score negatif olamaz ve sonlu olmalıdır."
            )

        risk_score[line_id] = score

    total_risk_score = float(sum(risk_score.values()))
    if total_risk_score <= 0.0:
        raise ValueError(
            "Toplam line risk score pozitif olmalıdır."
        )

    # Additional (robust) risk metrics: each must satisfy the SAME hourly
    # reduction target simultaneously with the primary metric.
    additional_scores: dict[str, dict[str, float]] = {}
    for metric_name, metric_scores in (additional_risk_scores or {}).items():
        unknown_additional = set(metric_scores) - set(line_ids)
        if unknown_additional:
            raise ValueError(
                f"Ek risk metriği {metric_name!r} bilinmeyen hatlar içeriyor: "
                + ", ".join(sorted(unknown_additional))
            )
        cleaned_scores: dict[str, float] = {}
        for line_id in line_ids:
            value = float(metric_scores.get(line_id, 0.0))
            if not math.isfinite(value) or value < 0:
                raise ValueError(
                    f"{metric_name}/{line_id} risk score negatif olamaz "
                    "ve sonlu olmalıdır."
                )
            cleaned_scores[line_id] = value
        if sum(cleaned_scores.values()) <= 0.0:
            raise ValueError(
                f"Ek risk metriği {metric_name!r} toplamı pozitif olmalıdır."
            )
        additional_scores[str(metric_name)] = cleaned_scores

    additional_totals = {
        name: float(sum(scores.values()))
        for name, scores in additional_scores.items()
    }

    # A line is "zero risk" only if it carries no risk in ANY metric.
    zero_risk_line = {
        line_id: (
            risk_score[line_id] <= 0
            and all(
                scores[line_id] <= 0
                for scores in additional_scores.values()
            )
        )
        for line_id in line_ids
    }

    gens_at_bus = {
        bus: []
        for bus in bus_list
    }

    for generator in gen_list:
        generator_bus = gen_data[generator]["bus"]

        if generator_bus not in gens_at_bus:
            raise ValueError(
                f"{generator} için geçersiz bus: {generator_bus}"
            )

        gens_at_bus[generator_bus].append(generator)

    model = gp.Model(scenario_name)
    model.Params.OutputFlag = int(output_flag)
    model.Params.MIPGap = mip_gap
    model.Params.MIPGapAbs = mip_gap_abs

    # Reduce tiny lower-bound violations such as LS = -1e-7 p.u.
    # This does not change the mathematical model; it only tightens
    # Gurobi's primal feasibility tolerance.
    model.Params.FeasibilityTol = 1e-9

    # V5: with the default IntFeasTol=1e-5 a "binary" z=1-1e-5 relaxes the
    # big-M flow equation by M*1e-5 (M ~ 4e2 pu -> ~0.4 MW) and can also bend
    # the hourly risk budget after rounding. Tighten it and fix seed/threads
    # so reruns are reproducible.
    model.Params.IntFeasTol = 1e-9
    model.Params.Seed = random_seed
    if threads:
        model.Params.Threads = threads
    if gurobi_log_file:
        # Diagnostic only: full log to file; console stays as output_flag.
        model.Params.LogToConsole = int(output_flag)
        model.Params.OutputFlag = 1
        model.Params.LogFile = str(gurobi_log_file)

    Pg = model.addVars(
        gen_list,
        hours,
        lb=-GRB.INFINITY,
        name="Pg",
    )

    delta = model.addVars(
        bus_list,
        hours,
        lb=-math.pi,
        ub=math.pi,
        name="delta",
    )

    Pij = model.addVars(
        line_ids,
        hours,
        lb=-GRB.INFINITY,
        name="Pij",
    )

    # LS p.u. cinsindedir. Üst sınırı her bus ve saat için
    # ilgili talep kadar aşağıda atanacaktır.
    LS = model.addVars(
        bus_list,
        hours,
        lb=0.0,
        name="LoadShedding",
    )

    # 38 hat x 24 saat için binary kararlar.
    z = model.addVars(
        line_ids,
        hours,
        vtype=GRB.BINARY,
        name="z_line",
    )

    # switch[l,t] = 1 ise hat durumu önceki saate göre değişmiştir.
    switch = model.addVars(
        line_ids,
        hours,
        vtype=GRB.BINARY,
        name="switch_line",
    )

    if terminal_line_status is not None:
        # Continuous is enough: the cost is positive and the two lower-bound
        # constraints below make it equal to |z_last - terminal status|.
        terminal_switch = model.addVars(
            line_ids,
            lb=0.0,
            ub=1.0,
            name="terminal_switch",
        )
    else:
        terminal_switch = None

    if enforce_connectivity:
        connectivity_capacity = len(bus_list) - 1

        conn_forward = model.addVars(
            line_ids,
            hours,
            lb=0.0,
            ub=connectivity_capacity,
            name="conn_forward",
        )

        conn_reverse = model.addVars(
            line_ids,
            hours,
            lb=0.0,
            ub=connectivity_capacity,
            name="conn_reverse",
        )
    else:
        connectivity_capacity = None
        conn_forward = None
        conn_reverse = None

    # =====================================================
    # JENERATÖR SINIRLARI
    # =====================================================

    for generator in gen_list:
        pmin = float(gen_data[generator]["Pmin"])
        pmax = float(gen_data[generator]["Pmax"])

        if pmin > pmax:
            raise ValueError(
                f"{generator} için Pmin > Pmax."
            )

        for hour in hours:
            Pg[generator, hour].LB = pmin / Sbase
            Pg[generator, hour].UB = pmax / Sbase

    # =====================================================
    # SLACK BUS
    # =====================================================

    for hour in hours:
        model.addConstr(
            delta[slack_bus, hour] == 0.0,
            name=f"slack_{hour}",
        )

    # =====================================================
    # SAATLİK HAT SWITCHING KISITLARI
    # =====================================================

    for line_id, values in scenario_lines.items():
        from_bus = values["from"]
        to_bus = values["to"]
        reactance = float(values["x"])
        tap = float(values.get("tap", 1.0))

        if tap == 0:
            tap = 1.0

        limit_mw = values.get("limit")

        if (
            limit_mw is None
            or not math.isfinite(float(limit_mw))
            or float(limit_mw) <= 0
        ):
            raise ValueError(
                f"{line_id} için pozitif sonlu limit gereklidir."
            )

        if abs(reactance) <= 1e-12:
            raise ValueError(
                f"{line_id} reactance sıfır veya çok küçük."
            )

        limit_pu = float(limit_mw) / Sbase

        if dc_tap_convention == "matpower":
            big_m = (
                2.0 * math.pi / (abs(reactance) * abs(tap))
                + limit_pu
            )
        else:
            big_m = (
                (
                    math.pi / abs(tap)
                    + math.pi
                )
                / abs(reactance)
                + limit_pu
            )

        for hour in hours:
            # z=0 -> Pij=0, z=1 -> kapasite aktif.
            model.addConstr(
                Pij[line_id, hour]
                <= limit_pu * z[line_id, hour],
                name=f"line_upper_{line_id}_{hour}",
            )

            model.addConstr(
                Pij[line_id, hour]
                >= -limit_pu * z[line_id, hour],
                name=f"line_lower_{line_id}_{hour}",
            )

            if dc_tap_convention == "matpower":
                dc_flow = (
                    delta[from_bus, hour]
                    - delta[to_bus, hour]
                ) / (reactance * tap)
            else:
                dc_flow = (
                    delta[from_bus, hour] / tap
                    - delta[to_bus, hour]
                ) / reactance

            # z=1 iken DC akış eşitliği aktif.
            # z=0 iken iki uç açısı birbirinden ayrılır.
            model.addConstr(
                Pij[line_id, hour] - dc_flow
                <= big_m * (1 - z[line_id, hour]),
                name=f"flow_switch_upper_{line_id}_{hour}",
            )

            model.addConstr(
                Pij[line_id, hour] - dc_flow
                >= -big_m * (1 - z[line_id, hour]),
                name=f"flow_switch_lower_{line_id}_{hour}",
            )

            if (
                force_zero_risk_lines_open
                and zero_risk_line[line_id]
            ):
                model.addConstr(
                    z[line_id, hour] == 1,
                    name=(
                        f"force_open_zero_risk_"
                        f"{line_id}_{hour}"
                    ),
                )

            if enforce_connectivity:
                model.addConstr(
                    conn_forward[line_id, hour]
                    + conn_reverse[line_id, hour]
                    <= (
                        connectivity_capacity
                        * z[line_id, hour]
                    ),
                    name=(
                        f"connectivity_capacity_"
                        f"{line_id}_{hour}"
                    ),
                )

    # =====================================================
    # SWITCHING KISITLARI
    # =====================================================

    first_hour = hours[0]

    for line_id in line_ids:
        # İlk saat, verilen başlangıç durumuyla karşılaştırılır.
        model.addConstr(
            switch[line_id, first_hour]
            >= z[line_id, first_hour] - initial_line_status,
            name=f"switch_first_pos_{line_id}_{first_hour}",
        )
        model.addConstr(
            switch[line_id, first_hour]
            >= initial_line_status - z[line_id, first_hour],
            name=f"switch_first_neg_{line_id}_{first_hour}",
        )
        model.addConstr(
            switch[line_id, first_hour]
            <= z[line_id, first_hour] + initial_line_status,
            name=f"switch_first_upper1_{line_id}_{first_hour}",
        )
        model.addConstr(
            switch[line_id, first_hour]
            <= 2 - z[line_id, first_hour] - initial_line_status,
            name=f"switch_first_upper2_{line_id}_{first_hour}",
        )

        for hour_index in range(1, len(hours)):
            previous_hour = hours[hour_index - 1]
            current_hour = hours[hour_index]

            # Tam XOR lineerleştirmesi:
            # switch = |z_t - z_(t-1)|
            model.addConstr(
                switch[line_id, current_hour]
                >= (
                    z[line_id, current_hour]
                    - z[line_id, previous_hour]
                ),
                name=f"switch_pos_{line_id}_{current_hour}",
            )
            model.addConstr(
                switch[line_id, current_hour]
                >= (
                    z[line_id, previous_hour]
                    - z[line_id, current_hour]
                ),
                name=f"switch_neg_{line_id}_{current_hour}",
            )
            model.addConstr(
                switch[line_id, current_hour]
                <= (
                    z[line_id, current_hour]
                    + z[line_id, previous_hour]
                ),
                name=f"switch_upper1_{line_id}_{current_hour}",
            )
            model.addConstr(
                switch[line_id, current_hour]
                <= (
                    2
                    - z[line_id, current_hour]
                    - z[line_id, previous_hour]
                ),
                name=f"switch_upper2_{line_id}_{current_hour}",
            )

    # =====================================================
    # HER SAAT EN FAZLA K HAT KAPALI
    # =====================================================

    for hour in hours:
        model.addConstr(
            gp.quicksum(
                1 - z[line_id, hour]
                for line_id in line_ids
            )
            <= max_closed_lines_per_hour,
            name=f"max_closed_lines_{hour}",
        )

    # =====================================================
    # V5: STATİK TOPOLOJİ / PARALEL SİMETRİ / TERMINAL SWITCHING
    # =====================================================

    if static_topology:
        for line_id in line_ids:
            for hour in hours[1:]:
                model.addConstr(
                    z[line_id, hour] == z[line_id, first_hour],
                    name=f"static_topology_{line_id}_{hour}",
                )

    # Identical parallel circuits: enforce "lower index goes out first".
    # Valid because relabelling identical lines hour by hour never increases
    # the number of switch events (sum_t |n_t - n_{t-1}| is a lower bound),
    # and K / risk budget / flow feasibility depend only on the COUNT.
    parallel_groups: list[list[str]] = []
    if break_parallel_symmetry:
        signature_groups: dict[tuple, list[str]] = {}
        for line_id in line_ids:
            values = scenario_lines[line_id]
            tap_value = float(values.get("tap", 1.0))
            if tap_value == 0:
                tap_value = 1.0
            signature = (
                values["from"],
                values["to"],
                round(float(values["x"]), 12),
                round(tap_value, 12),
                round(float(values["limit"]), 9),
                round(risk_score[line_id], 15),
                tuple(
                    round(additional_scores[name][line_id], 15)
                    for name in sorted(additional_scores)
                ),
            )
            signature_groups.setdefault(signature, []).append(line_id)

        parallel_groups = [
            group
            for group in signature_groups.values()
            if len(group) > 1
        ]
        for group in parallel_groups:
            for first_line, second_line in zip(group[:-1], group[1:]):
                for hour in hours:
                    model.addConstr(
                        z[first_line, hour] <= z[second_line, hour],
                        name=(
                            f"parallel_order_{first_line}_"
                            f"{second_line}_{hour}"
                        ),
                    )

    if terminal_line_status is not None:
        last_hour = hours[-1]
        for line_id in line_ids:
            model.addConstr(
                terminal_switch[line_id]
                >= z[line_id, last_hour] - terminal_line_status,
                name=f"terminal_pos_{line_id}",
            )
            model.addConstr(
                terminal_switch[line_id]
                >= terminal_line_status - z[line_id, last_hour],
                name=f"terminal_neg_{line_id}",
            )

    # =====================================================
    # HER SAAT YANGIN RISK BUDGET / REDUCTION KISITI
    # =====================================================

    risk_budget_by_hour = {
        hour: (1.0 - risk_target_by_hour[hour]) * total_risk_score
        for hour in hours
    }

    for hour in hours:
        model.addConstr(
            gp.quicksum(
                risk_score[line_id] * z[line_id, hour]
                for line_id in line_ids
            )
            <= risk_budget_by_hour[hour],
            name=f"risk_budget_{hour}",
        )

    # Robust mode: every additional metric must meet the same target too.
    for metric_name, metric_scores in additional_scores.items():
        for hour in hours:
            model.addConstr(
                gp.quicksum(
                    metric_scores[line_id] * z[line_id, hour]
                    for line_id in line_ids
                )
                <= (
                    (1.0 - risk_target_by_hour[hour])
                    * additional_totals[metric_name]
                ),
                name=f"risk_budget_{metric_name}_{hour}",
            )

    # =====================================================
    # HER SAAT CONNECTIVITY
    # =====================================================

    if enforce_connectivity:
        for hour in hours:
            incoming = {
                bus: []
                for bus in bus_list
            }

            outgoing = {
                bus: []
                for bus in bus_list
            }

            for line_id, values in scenario_lines.items():
                from_bus = values["from"]
                to_bus = values["to"]

                outgoing[from_bus].append(
                    conn_forward[line_id, hour]
                )
                incoming[to_bus].append(
                    conn_forward[line_id, hour]
                )

                outgoing[to_bus].append(
                    conn_reverse[line_id, hour]
                )
                incoming[from_bus].append(
                    conn_reverse[line_id, hour]
                )

            for bus in bus_list:
                incoming_sum = gp.quicksum(
                    incoming[bus]
                )
                outgoing_sum = gp.quicksum(
                    outgoing[bus]
                )

                if bus == slack_bus:
                    model.addConstr(
                        outgoing_sum - incoming_sum
                        == len(bus_list) - 1,
                        name=(
                            f"connectivity_root_"
                            f"{bus}_{hour}"
                        ),
                    )
                else:
                    model.addConstr(
                        incoming_sum - outgoing_sum == 1,
                        name=(
                            f"connectivity_bus_"
                            f"{bus}_{hour}"
                        ),
                    )

    # =====================================================
    # BUS GÜÇ DENGELERİ
    # =====================================================

    for hour in hours:
        factor = float(load_profile[hour])

        for bus in bus_list:
            demand_pu = (
                float(load_mw[bus])
                * factor
                / Sbase
            )

            generation_pu = gp.quicksum(
                Pg[generator, hour]
                for generator in gens_at_bus[bus]
            )

            # Bir bus'ta en fazla o saatteki talep kadar yük atılabilir.
            LS[bus, hour].UB = demand_pu

            net_outflow_pu = gp.quicksum(
                sign * Pij[line_id, hour]
                for line_id, sign in incidence[bus]
            )

            model.addConstr(
                generation_pu
                + LS[bus, hour]
                - demand_pu
                == net_outflow_pu,
                name=f"balance_{bus}_{hour}",
            )

    # =====================================================
    # RAMP KISITLARI
    # =====================================================

    for hour_index in range(1, len(hours)):
        previous_hour = hours[hour_index - 1]
        current_hour = hours[hour_index]

        for generator in gen_list:
            if ramp_up_mw is not None:
                ramp_up = ramp_up_mw.get(generator)

                if ramp_up is not None:
                    model.addConstr(
                        Pg[generator, current_hour]
                        - Pg[generator, previous_hour]
                        <= float(ramp_up) / Sbase,
                        name=(
                            f"ramp_up_{generator}_"
                            f"{current_hour}"
                        ),
                    )

            if ramp_down_mw is not None:
                ramp_down = ramp_down_mw.get(generator)

                if ramp_down is not None:
                    model.addConstr(
                        Pg[generator, previous_hour]
                        - Pg[generator, current_hour]
                        <= float(ramp_down) / Sbase,
                        name=(
                            f"ramp_down_{generator}_"
                            f"{current_hour}"
                        ),
                    )

    # -----------------------------------------------------
    # OPTIONAL DIAGNOSTIC: total daily switching-event cap
    # -----------------------------------------------------
    # Default None = no constraint (production behaviour unchanged).
    # Used only by the switching diagnostic (Experiment 3).
    if max_total_switch_events is not None:
        switch_event_total = gp.quicksum(
            switch[line_id, hour] for line_id in line_ids for hour in hours
        )
        if terminal_line_status is not None:
            switch_event_total += gp.quicksum(
                terminal_switch[line_id] for line_id in line_ids
            )
        model.addConstr(
            switch_event_total <= int(max_total_switch_events),
            name="diag_max_total_switch_events",
        )

    # =====================================================
    # AMAÇ FONKSİYONU
    # =====================================================

    production_objective = gp.QuadExpr()

    for hour in hours:
        for generator in gen_list:
            p_mw = Pg[generator, hour] * Sbase

            # $/h cost curve -> $ per time step (V5.1: was missing, so
            # only the LS term scaled with time_step_hours).
            production_objective += time_step_hours * (
                float(gen_data[generator]["c2"])
                * p_mw
                * p_mw
                + float(gen_data[generator]["c1"])
                * p_mw
                + float(gen_data[generator]["c0"])
            )

    switching_objective = gp.quicksum(
        switching_cost_per_event
        * switch[line_id, hour]
        for line_id in line_ids
        for hour in hours
    )

    if terminal_line_status is not None:
        switching_objective = switching_objective + gp.quicksum(
            switching_cost_per_event * terminal_switch[line_id]
            for line_id in line_ids
        )

    load_shedding_objective = gp.quicksum(
        load_shedding_penalty_per_mwh
        * LS[bus, hour]
        * Sbase
        * time_step_hours
        for bus in bus_list
        for hour in hours
    )

    # -----------------------------------------------------
    # LEXICOGRAPHIC TWO-STAGE OPTIMIZATION
    # -----------------------------------------------------
    # Stage 1 minimizes only actual operational cost.
    primary_operational_objective = (
        production_objective
        + switching_objective
        + load_shedding_objective
    )

    # Stage 2 is NOT a monetized risk term. It is only a tie-break objective
    # among Stage-1-cost-equivalent solutions. Since the runner normalizes
    # line risk shares to sum to one, this quantity is dimensionless
    # risk-score-hours.
    secondary_remaining_risk_objective = gp.quicksum(
        risk_score[line_id] * z[line_id, hour]
        for line_id in line_ids
        for hour in hours
    )

    model.setObjective(primary_operational_objective, GRB.MINIMIZE)
    model.optimize()

    if model.Status == GRB.INF_OR_UNBD:
        # Disambiguate "infeasible or unbounded" so a genuinely infeasible
        # risk target is reported as INFEASIBLE.
        model.Params.DualReductions = 0
        model.optimize()

    if model.Status != GRB.OPTIMAL:
        return _failure_result(
            scenario_name, model, "Stage-1 operational optimum"
        )

    stage1_primary_optimum = float(model.ObjVal)
    stage1_primary_bound = float(model.ObjBound)
    stage1_mip_gap = float(model.MIPGap)
    # Solver-side effort of the Stage-1 solve (excludes model building,
    # Stage 2, polish and reporting) - used by the optimality-gap study.
    stage1_runtime_s = float(model.Runtime)
    stage1_node_count = float(model.NodeCount)
    stage1_remaining_risk_objective = float(
        secondary_remaining_risk_objective.getValue()
    )

    # Preserve the Stage-1 topology before the secondary tie-break solve.
    # This is diagnostic only; it lets us verify whether Stage 2 actually
    # changed an operationally cost-equivalent solution.
    stage1_z_values = {
        (line_id, hour): int(round(z[line_id, hour].X))
        for line_id in line_ids
        for hour in hours
    }
    stage1_selected_lines = [
        line_id
        for line_id in line_ids
        if any(stage1_z_values[line_id, hour] == 0 for hour in hours)
    ]
    stage1_selected_line_hours = {
        line_id: sum(
            1 for hour in hours
            if stage1_z_values[line_id, hour] == 0
        )
        for line_id in stage1_selected_lines
    }
    stage1_minimum_risk_reduction_fraction = min(
        1.0
        - (
            sum(
                risk_score[line_id] * stage1_z_values[line_id, hour]
                for line_id in line_ids
            )
            / total_risk_score
        )
        for hour in hours
    )

    # Stage 2 uses an epsilon-weighted MIQP instead of adding the quadratic
    # Stage-1 operating-cost expression as a QCP constraint. The previous
    # QCP formulation was numerically fragile (Gurobi status 13 / SUBOPTIMAL
    # on the 5% and 10% sanity cases).
    #
    # Let R_max be the largest possible remaining-risk objective. Because the
    # runner normalizes line scores to sum to one, R_max = number of hours.
    # We choose epsilon so the ENTIRE secondary term can change the blended
    # objective by at most primary_cost_tolerance_dollars. Therefore Stage 2
    # can sacrifice no more than that monetary tolerance relative to the true
    # Stage-1 operating-cost optimum, while still preferring lower remaining
    # risk among practically cost-equivalent solutions.
    stage2_risk_weight_dollars = 0.0
    tie_break_resolution_risk_hours = float("inf")
    stage2_blended_bound = stage1_primary_bound
    lex_info: dict[str, Any] | None = None

    if stage2_mode == "lex":
        import sys as _sys
        from pathlib import Path as _Path

        _here = str(_Path(__file__).resolve().parent)
        if _here not in _sys.path:
            _sys.path.insert(0, _here)
        from lexicographic_stage2 import solve_lexicographic_stage2

        lex_info = solve_lexicographic_stage2(
            model=model, z=z, switch=switch, Pg=Pg, LS=LS,
            gen_list=gen_list, hours=hours, gen_data=gen_data,
            Sbase=Sbase, time_step_hours=time_step_hours,
            primary_expr=primary_operational_objective,
            switching_expr=switching_objective,
            load_shedding_expr=load_shedding_objective,
            risk_expr=secondary_remaining_risk_objective,
            stage1_primary_optimum=stage1_primary_optimum,
            stage1_primary_bound=stage1_primary_bound,
            ls_pin_tol_mw=LOAD_SHEDDING_REPORT_TOLERANCE_MW,
            formulation=lex_formulation,
            reference=lex_reference,
            tolerance_dollars=lex_cost_tolerance_dollars,
            cost_scale=lex_cost_scale,
            numeric_focus=lex_numeric_focus,
            time_limit=lex_time_limit,
            miqcp_method=lex_miqcp_method,
            oa_max_iter=lex_oa_max_iter,
            check_tol_dollars=lex_check_tol_dollars,
        )
        stage2_tie_break_optimal = bool(lex_info["lex_proven_optimal"])
        stage2_mip_gap = float(lex_info.get("lex_risk_gap", float("nan")))
        stage2_blended_bound = float(
            lex_info.get("lex_risk_bound", float("nan"))
        )
        stage2_remaining_risk_objective = float(
            lex_info.get("lex_risk_objective", float("nan"))
        )
    elif lexicographic_tie_break:
        maximum_secondary_risk = max(
            float(total_risk_score) * len(hours),
            1e-12,
        )
        stage2_risk_weight_dollars = (
            primary_cost_tolerance_dollars / maximum_secondary_risk
        )

        # Smallest remaining-risk difference (risk-score-hours) whose blended
        # objective effect (eps * dR) exceeds the solver's absolute
        # resolution (MIPGap*|obj| + MIPGapAbs). If this is not << the typical
        # risk difference between candidate topologies (~0.1-1), the
        # tie-break cannot be trusted.
        if stage2_risk_weight_dollars > 0.0:
            tie_break_resolution_risk_hours = (
                mip_gap * abs(stage1_primary_optimum) + mip_gap_abs
            ) / stage2_risk_weight_dollars

        blended_objective = (
            primary_operational_objective
            + stage2_risk_weight_dollars
            * secondary_remaining_risk_objective
        )
        # Warm start: the Stage-1 topology is feasible for Stage 2.
        stage1_switch_values = {
            key: int(round(var.X))
            for key, var in switch.items()
        }
        for key, value in stage1_z_values.items():
            z[key].Start = value
        for key, value in stage1_switch_values.items():
            switch[key].Start = value

        model.setObjective(blended_objective, GRB.MINIMIZE)
        model.optimize()

        if model.Status != GRB.OPTIMAL:
            # Robust fallback: do not discard an otherwise valid scenario
            # merely because the optional tie-break could not be proven
            # optimal. Re-solve the primary MIQP and report the Stage-1
            # economic optimum without a secondary tie-break.
            model.setObjective(primary_operational_objective, GRB.MINIMIZE)
            model.optimize()
            if model.Status != GRB.OPTIMAL:
                return _failure_result(
                    scenario_name,
                    model,
                    "Stage-2 tie-break ve fallback Stage-1",
                    stage1_primary_optimum=stage1_primary_optimum,
                )
            stage2_tie_break_optimal = False
            stage2_mip_gap = float(model.MIPGap)
            stage2_blended_bound = float(model.ObjBound)
        else:
            stage2_tie_break_optimal = True
            stage2_mip_gap = float(model.MIPGap)
            stage2_blended_bound = float(model.ObjBound)

        stage2_remaining_risk_objective = float(
            secondary_remaining_risk_objective.getValue()
        )
    else:
        stage2_tie_break_optimal = False
        stage2_mip_gap = stage1_mip_gap
        stage2_blended_bound = stage1_primary_bound
        stage2_remaining_risk_objective = stage1_remaining_risk_objective

    # -----------------------------------------------------
    # V5: FIXED-TOPOLOGY POLISH
    # -----------------------------------------------------
    # Re-solve the continuous QP with the final z/switch fixed and LS pinned
    # to 0 wherever it is numerically zero. This removes the solver's ability
    # to harvest "LS = -1e-9 pu" (1e-9 pu * 100 MW * 1e5 $/MWh = 1e-2 $ per
    # variable) and tightens dispatch optimality, so the reported cost is the
    # honest cost of the chosen topology.
    pre_polish_primary_cost = (
        float("nan") if lex_info is not None
        else float(primary_operational_objective.getValue())
    )
    polish_applied = False
    polish_ls_fixed_count = 0

    if polish_fixed_topology:
        last_stage_objective = (
            blended_objective
            if (
                lex_info is None
                and lexicographic_tie_break
                and stage2_tie_break_optimal
            )
            else primary_operational_objective
        )
        if lex_info is not None:
            # The lex helper already restored the model; its solution is
            # passed as plain values (no fallback re-solve in lex mode).
            polish_z = dict(lex_info["z"])
            polish_switch = dict(lex_info["switch"])
            polish_ls_keys = list(lex_info["ls_pin_keys"])
        else:
            polish_z = {
                key: int(round(var.X))
                for key, var in z.items()
            }
            polish_switch = {
                key: int(round(var.X))
                for key, var in switch.items()
            }
            polish_ls_keys = [
                key
                for key, var in LS.items()
                if abs(float(var.X) * Sbase)
                <= LOAD_SHEDDING_REPORT_TOLERANCE_MW
            ]
        saved_ls_upper = {key: LS[key].UB for key in polish_ls_keys}
        all_model_vars = model.getVars()
        saved_var_values = (
            None if lex_info is not None
            else model.getAttr("X", all_model_vars)
        )
        saved_tolerances = (
            model.Params.OptimalityTol,
            model.Params.BarConvTol,
            model.Params.BarQCPConvTol,
        )

        for key, value in polish_z.items():
            z[key].LB = value
            z[key].UB = value
        for key, value in polish_switch.items():
            switch[key].LB = value
            switch[key].UB = value
        for key in polish_ls_keys:
            LS[key].UB = 0.0

        model.Params.OptimalityTol = 1e-9
        model.Params.BarConvTol = 1e-10
        model.Params.BarQCPConvTol = 1e-10
        model.setObjective(primary_operational_objective, GRB.MINIMIZE)
        model.optimize()

        if model.Status != GRB.OPTIMAL and lex_info is not None:
            # Retry once without LS pinning, still at fixed topology.
            for key, upper in saved_ls_upper.items():
                LS[key].UB = upper
            polish_ls_keys = []
            model.optimize()
            if model.Status != GRB.OPTIMAL:
                return _failure_result(
                    scenario_name,
                    model,
                    "lex Stage-2 fixed-topology polish",
                    stage1_primary_optimum=stage1_primary_optimum,
                    **{k: v for k, v in lex_info.items()
                       if k not in ("z", "switch", "ls_pin_keys")},
                )

        if model.Status == GRB.OPTIMAL:
            polish_applied = True
            polish_ls_fixed_count = len(polish_ls_keys)
            if lex_info is not None:
                pre_polish_primary_cost = float(model.ObjVal)
        else:
            # Rare numerical failure: undo the fixing and recover the
            # un-polished solution via a warm-started re-solve.
            polish_failure_status = model.Status
            for key in polish_z:
                z[key].LB = 0.0
                z[key].UB = 1.0
            for key in polish_switch:
                switch[key].LB = 0.0
                switch[key].UB = 1.0
            for key, upper in saved_ls_upper.items():
                LS[key].UB = upper
            (
                model.Params.OptimalityTol,
                model.Params.BarConvTol,
                model.Params.BarQCPConvTol,
            ) = saved_tolerances
            model.setAttr("Start", all_model_vars, saved_var_values)
            model.setObjective(last_stage_objective, GRB.MINIMIZE)
            model.optimize()
            if model.Status != GRB.OPTIMAL:
                return _failure_result(
                    scenario_name,
                    model,
                    f"polish (status {polish_failure_status}) ve kurtarma",
                    stage1_primary_optimum=stage1_primary_optimum,
                )

    z_values = {
        (line_id, hour): int(
            round(z[line_id, hour].X)
        )
        for line_id in line_ids
        for hour in hours
    }

    final_selected_lines = [
        line_id
        for line_id in line_ids
        if any(z_values[line_id, hour] == 0 for hour in hours)
    ]
    final_selected_line_hours = {
        line_id: sum(
            1 for hour in hours
            if z_values[line_id, hour] == 0
        )
        for line_id in final_selected_lines
    }
    tie_break_changed_topology = any(
        stage1_z_values[key] != z_values[key]
        for key in stage1_z_values
    )

    switch_values = {
        (line_id, hour): int(
            round(switch[line_id, hour].X)
        )
        for line_id in line_ids
        for hour in hours
    }

    if terminal_line_status is not None:
        terminal_switch_values = {
            line_id: abs(
                z_values[line_id, hours[-1]] - terminal_line_status
            )
            for line_id in line_ids
        }
    else:
        terminal_switch_values = {
            line_id: 0
            for line_id in line_ids
        }
    terminal_switching_cost_total = float(
        switching_cost_per_event
        * sum(terminal_switch_values.values())
    )

    decision_rows = []
    hourly_topology_rows = []
    line_status_rows = []
    connectivity_rows = []

    all_hours_connected = True
    maximum_component_count = 1

    # =====================================================
    # SAATLİK TOPOLOJİ VE CONNECTIVITY SONUÇLARI
    # =====================================================

    for hour in hours:
        closed_lines = [
            line_id
            for line_id in line_ids
            if z_values[line_id, hour] == 0
        ]

        active_lines = [
            line_id
            for line_id in line_ids
            if z_values[line_id, hour] == 1
        ]

        components = _find_connected_components(
            buses=bus_list,
            lines=scenario_lines,
            active_line_ids=active_lines,
        )

        connected = len(components) == 1
        all_hours_connected = (
            all_hours_connected and connected
        )
        maximum_component_count = max(
            maximum_component_count,
            len(components),
        )

        if enforce_connectivity and not connected:
            raise RuntimeError(
                "Connectivity model içinde aktif olmasına rağmen "
                f"Hour {hour} için islanding tespit edildi."
            )

        hourly_topology_rows.append({
            "Scenario": scenario_name,
            "Hour": hour,
            "Closed Line Count": len(closed_lines),
            "Closed Lines": _hours_to_text(
                closed_lines
            ),
            "Connected?": connected,
            "Number of Components": len(components),
            "Components": _components_to_text(
                components
            ),
        })

        for line_id, values in scenario_lines.items():
            previous_status = (
                initial_line_status
                if hour == hours[0]
                else z_values[
                    line_id,
                    hours[hours.index(hour) - 1],
                ]
            )

            decision_rows.append({
                "Scenario": scenario_name,
                "Hour": hour,
                "Line": line_id,
                "From": values["from"],
                "To": values["to"],
                "Risk Score If In Service": (
                    risk_score[line_id]
                ),
                "Switching Cost Per Event $": (
                    switching_cost_per_event
                ),
                "Previous z_line": previous_status,
                "Risk Score Source": (
                    risk_score_source_note
                ),
                "Risk Reduction Target %": (
                    100.0 * risk_reduction_target
                ),
                "z_line": z_values[line_id, hour],
                "switch_line": switch_values[line_id, hour],
                "Switching Cost $/h": (
                    switching_cost_per_event
                    * switch_values[line_id, hour]
                ),
                "Decision": (
                    "In service"
                    if z_values[line_id, hour] == 1
                    else "Out of service"
                ),
                "Eligible for Switching?": (
                    not force_zero_risk_lines_open
                    or not zero_risk_line[line_id]
                ),
                "Zero Risk In All Metrics?": zero_risk_line[line_id],
            })

            if enforce_connectivity:
                connectivity_rows.append({
                    "Scenario": scenario_name,
                    "Hour": hour,
                    "Line": line_id,
                    "From": values["from"],
                    "To": values["to"],
                    "z_line": z_values[line_id, hour],
                    "Forward Connectivity Flow": (
                        conn_forward[line_id, hour].X
                    ),
                    "Reverse Connectivity Flow": (
                        conn_reverse[line_id, hour].X
                    ),
                    "Total Connectivity Flow": (
                        conn_forward[line_id, hour].X
                        + conn_reverse[line_id, hour].X
                    ),
                })

    # =====================================================
    # HAT BAZINDA 24 SAATLİK DURUM ÖZETİ
    # =====================================================

    for line_id, values in scenario_lines.items():
        status_sequence = [
            z_values[line_id, hour]
            for hour in hours
        ]

        out_hours = [
            hour
            for hour in hours
            if z_values[line_id, hour] == 0
        ]

        status_change_count = sum(
            status_sequence[index]
            != status_sequence[index - 1]
            for index in range(1, len(status_sequence))
        )

        switch_event_count = sum(
            switch_values[line_id, hour]
            for hour in hours
        )

        line_status_rows.append({
            "Line": line_id,
            "From": values["from"],
            "To": values["to"],
            "Risk Score If In Service": (
                risk_score[line_id]
            ),
            "Hours In Service": sum(status_sequence),
            "Hours Out of Service": len(out_hours),
            "Out-of-Service Hours": (
                _hours_to_text(out_hours)
            ),
            "Status Change Count Between Hours": (
                status_change_count
            ),
            "Switch Event Count Including Initial": (
                switch_event_count
            ),
            "Terminal Restore Event": int(
                terminal_switch_values[line_id]
            ),
            "Switching Cost Total $": (
                switching_cost_per_event
                * (
                    switch_event_count
                    + int(terminal_switch_values[line_id])
                )
            ),
            "Eligible for Switching?": (
                not force_zero_risk_lines_open
                or not zero_risk_line[line_id]
            ),
        })

    df_decisions = pd.DataFrame(decision_rows)
    df_hourly_topology = pd.DataFrame(
        hourly_topology_rows
    )
    df_line_status = pd.DataFrame(
        line_status_rows
    )
    df_connectivity = pd.DataFrame(
        connectivity_rows
    )

    # =====================================================
    # FİZİKSEL SONUÇLAR
    # =====================================================

    hourly_rows = []
    bus_rows = []
    load_shedding_rows = []
    gen_rows = []
    branch_rows = []
    ramp_rows = []

    for hour in hours:
        factor = float(load_profile[hour])

        closed_lines = [
            line_id
            for line_id in line_ids
            if z_values[line_id, hour] == 0
        ]

        total_load = sum(
            float(load_mw[bus]) * factor
            for bus in bus_list
        )

        total_generation = sum(
            Pg[generator, hour].X * Sbase
            for generator in gen_list
        )

        # Keep raw solver values for equation/objective auditing, but clean
        # numerical noise for reported physical load shedding.
        raw_load_shedding_by_bus_mw = {
            bus: float(LS[bus, hour].X * Sbase)
            for bus in bus_list
        }

        clean_load_shedding_by_bus_mw = {
            bus: _clean_load_shedding_mw(value)
            for bus, value in raw_load_shedding_by_bus_mw.items()
        }

        total_load_shedding_mw_raw = sum(
            raw_load_shedding_by_bus_mw.values()
        )

        total_load_shedding_mw = sum(
            clean_load_shedding_by_bus_mw.values()
        )

        total_served_load_mw = (
            total_load - total_load_shedding_mw
        )

        # Cost of this time step ($), consistent with the objective and
        # with the load-shedding cost column.
        production_cost_hour = time_step_hours * sum(
            float(gen_data[generator]["c2"])
            * (Pg[generator, hour].X * Sbase) ** 2
            + float(gen_data[generator]["c1"])
            * (Pg[generator, hour].X * Sbase)
            + float(gen_data[generator]["c0"])
            for generator in gen_list
        )

        remaining_risk_score_hour = sum(
            risk_score[line_id]
            * z_values[line_id, hour]
            for line_id in line_ids
        )
        remaining_risk_fraction_hour = (
            remaining_risk_score_hour / total_risk_score
        )
        risk_reduction_fraction_hour = (
            1.0 - remaining_risk_fraction_hour
        )

        switching_cost_hour = sum(
            switching_cost_per_event
            * switch_values[line_id, hour]
            for line_id in line_ids
        )

        load_shedding_energy_mwh = (
            total_load_shedding_mw
            * time_step_hours
        )

        load_shedding_cost_hour = (
            load_shedding_penalty_per_mwh
            * load_shedding_energy_mwh
        )

        active_loadings = []

        for line_id, values in scenario_lines.items():
            flow_mw = (
                Pij[line_id, hour].X
                * Sbase
            )

            abs_flow_mw = abs(flow_mw)
            limit_mw = float(values["limit"])

            loading = (
                100.0
                * abs_flow_mw
                / limit_mw
            )

            branch_rows.append({
                "Scenario": scenario_name,
                "Hour": hour,
                "Line": line_id,
                "From": values["from"],
                "To": values["to"],
                "Risk Score If In Service": (
                    risk_score[line_id]
                ),
                "z_line": z_values[line_id, hour],
                "Line Status": (
                    "In service"
                    if z_values[line_id, hour] == 1
                    else "Out of service"
                ),
                "Flow MW": flow_mw,
                "Abs Flow MW": abs_flow_mw,
                "Limit MW": limit_mw,
                "Loading %": loading,
            })

            if z_values[line_id, hour] == 1:
                active_loadings.append(loading)

        additional_hour_columns: dict[str, float] = {}
        for metric_name, metric_scores in additional_scores.items():
            remaining_additional = (
                sum(
                    metric_scores[line_id] * z_values[line_id, hour]
                    for line_id in line_ids
                )
                / additional_totals[metric_name]
            )
            additional_hour_columns[
                f"Remaining Risk Fraction [{metric_name}]"
            ] = remaining_additional
            additional_hour_columns[
                f"Risk Reduction % [{metric_name}]"
            ] = 100.0 * (1.0 - remaining_additional)

        hourly_rows.append({
            "Scenario": scenario_name,
            "Hour": hour,
            "Load Multiplier": factor,
            **additional_hour_columns,
            "Total Load MW": total_load,
            "Served Load MW": total_served_load_mw,
            "Load Shedding MW": total_load_shedding_mw,
            "Load Shedding Energy MWh": (
                load_shedding_energy_mwh
            ),
            "Load Shedding Cost $/h": (
                load_shedding_cost_hour
            ),
            "Total Generation MW": total_generation,
            "Mismatch MW": (
                total_generation
                + total_load_shedding_mw_raw
                - total_load
            ),
            "Production Cost $/h": production_cost_hour,
            "Remaining Risk Score": remaining_risk_score_hour,
            "Remaining Risk Fraction": remaining_risk_fraction_hour,
            "Risk Reduction Fraction": risk_reduction_fraction_hour,
            "Risk Reduction %": 100.0 * risk_reduction_fraction_hour,
            "Risk Reduction Target %": (
                100.0 * risk_target_by_hour[hour]
            ),
            "Risk Target Satisfied?": (
                remaining_risk_score_hour
                <= risk_budget_by_hour[hour] + RISK_CONSTRAINT_TOLERANCE
            ),
            "Switching Cost $/h": switching_cost_hour,
            "Total Objective $/h": (
                production_cost_hour
                + switching_cost_hour
                + load_shedding_cost_hour
            ),
            "Closed Line Count": len(closed_lines),
            "Closed Lines": _hours_to_text(
                closed_lines
            ),
            "Max Active Branch Loading %": (
                max(active_loadings)
                if active_loadings
                else None
            ),
        })

        for bus in bus_list:
            generation_mw = sum(
                Pg[generator, hour].X * Sbase
                for generator in gens_at_bus[bus]
            )

            demand_mw = (
                float(load_mw[bus])
                * factor
            )

            load_shedding_mw_raw = (
                LS[bus, hour].X
                * Sbase
            )

            load_shedding_mw = _clean_load_shedding_mw(
                load_shedding_mw_raw
            )

            served_load_mw = (
                demand_mw - load_shedding_mw
            )

            load_shedding_energy_mwh_bus = (
                load_shedding_mw
                * time_step_hours
            )

            load_shedding_cost_bus = (
                load_shedding_penalty_per_mwh
                * load_shedding_energy_mwh_bus
            )

            net_outflow_mw = sum(
                sign
                * Pij[line_id, hour].X
                * Sbase
                for line_id, sign in incidence[bus]
            )

            # Validate the actual solved nodal equation with the raw solver
            # value; use the cleaned value only for physical reporting.
            nodal_residual = (
                generation_mw
                + load_shedding_mw_raw
                - demand_mw
                - net_outflow_mw
            )

            load_shedding_percent = (
                0.0
                if demand_mw <= 1e-12
                else (
                    100.0
                    * load_shedding_mw
                    / demand_mw
                )
            )

            bus_rows.append({
                "Scenario": scenario_name,
                "Hour": hour,
                "Bus": bus,
                "Load MW": demand_mw,
                "Served Load MW": served_load_mw,
                "Load Shedding MW": load_shedding_mw,
                "Load Shedding %": load_shedding_percent,
                "Generation MW": generation_mw,
                "Net Injection MW": (
                    generation_mw
                    + load_shedding_mw
                    - demand_mw
                ),
                "Net Outflow MW": net_outflow_mw,
                "Nodal Balance Residual MW": (
                    nodal_residual
                ),
                "Voltage Angle deg": math.degrees(
                    delta[bus, hour].X
                ),
                "LMP $/MWh": None,
            })

            load_shedding_rows.append({
                "Scenario": scenario_name,
                "Hour": hour,
                "Bus": bus,
                "Demand MW": demand_mw,
                "Served Load MW": served_load_mw,
                "Load Shedding MW": load_shedding_mw,
                "Raw Solver Load Shedding MW": (
                    load_shedding_mw_raw
                ),
                "Load Shedding Energy MWh": (
                    load_shedding_energy_mwh_bus
                ),
                "Load Shedding %": (
                    load_shedding_percent
                ),
                "Penalty $/MWh": (
                    load_shedding_penalty_per_mwh
                ),
                "Load Shedding Cost $": (
                    load_shedding_cost_bus
                ),
                "Positive Load Shedding?": (
                    load_shedding_mw > 1e-6
                ),
            })

        for generator in gen_list:
            pg_mw = (
                Pg[generator, hour].X
                * Sbase
            )

            gen_rows.append({
                "Scenario": scenario_name,
                "Hour": hour,
                "Gen": generator,
                "Bus": gen_data[generator]["bus"],
                "Unit Code": (
                    gen_data[generator].get(
                        "unit_code"
                    )
                ),
                "Pg MW": pg_mw,
                "Pmin MW": gen_data[generator]["Pmin"],
                "Pmax MW": gen_data[generator]["Pmax"],
            })

    # =====================================================
    # RAMP VALIDASYONU
    # =====================================================

    for hour_index in range(1, len(hours)):
        previous_hour = hours[hour_index - 1]
        current_hour = hours[hour_index]

        for generator in gen_list:
            previous_pg = (
                Pg[generator, previous_hour].X
                * Sbase
            )

            current_pg = (
                Pg[generator, current_hour].X
                * Sbase
            )

            delta_pg = current_pg - previous_pg

            ramp_up = (
                None
                if ramp_up_mw is None
                else ramp_up_mw.get(generator)
            )

            ramp_down = (
                None
                if ramp_down_mw is None
                else ramp_down_mw.get(generator)
            )

            up_violation = (
                0.0
                if ramp_up is None
                else max(
                    delta_pg - float(ramp_up),
                    0.0,
                )
            )

            down_violation = (
                0.0
                if ramp_down is None
                else max(
                    -delta_pg - float(ramp_down),
                    0.0,
                )
            )

            ramp_rows.append({
                "Scenario": scenario_name,
                "Previous Hour": previous_hour,
                "Hour": current_hour,
                "Gen": generator,
                "Previous Pg MW": previous_pg,
                "Current Pg MW": current_pg,
                "Delta Pg MW": delta_pg,
                "Ramp Up Limit MW": ramp_up,
                "Ramp Down Limit MW": ramp_down,
                "Ramp Up Violation MW": up_violation,
                "Ramp Down Violation MW": down_violation,
            })

    df_hourly = pd.DataFrame(hourly_rows)
    df_bus = pd.DataFrame(bus_rows)
    df_load_shedding = pd.DataFrame(
        load_shedding_rows
    )
    df_gen = pd.DataFrame(gen_rows)
    df_branch = pd.DataFrame(branch_rows)
    df_ramp = pd.DataFrame(ramp_rows)

    # =====================================================
    # MALİYET VE VALIDASYON
    # =====================================================

    production_cost_total = float(
        df_hourly["Production Cost $/h"].sum()
    )

    switching_cost_total = float(
        df_hourly["Switching Cost $/h"].sum()
    ) + terminal_switching_cost_total

    load_shedding_cost_total = float(
        df_hourly[
            "Load Shedding Cost $/h"
        ].sum()
    )

    total_load_shedding_mwh = float(
        df_hourly[
            "Load Shedding Energy MWh"
        ].sum()
    )

    total_load_shedding_mw_hours = int(
        (
            df_hourly["Load Shedding MW"]
            > 1e-6
        ).sum()
    )

    # Reported LS cost uses cleaned physical values. For strict solver
    # objective validation, evaluate the original Gurobi objective terms
    # directly so tiny feasibility-tolerance artifacts do not create a false
    # decomposition failure.
    raw_production_objective = float(production_objective.getValue())
    raw_switching_objective = float(switching_objective.getValue())
    raw_load_shedding_objective = float(
        load_shedding_objective.getValue()
    )

    decomposed_objective_raw = (
        raw_production_objective
        + raw_switching_objective
        + raw_load_shedding_objective
    )

    final_remaining_risk_objective = float(
        secondary_remaining_risk_objective.getValue()
    )
    primary_cost_deviation = float(
        decomposed_objective_raw - stage1_primary_optimum
    )
    allowed_primary_cost_cap = float(
        stage1_primary_optimum + primary_cost_tolerance_dollars
    )
    primary_cost_cap_satisfied = bool(
        decomposed_objective_raw
        <= allowed_primary_cost_cap + OBJECTIVE_TOLERANCE
    )
    expected_final_solver_objective = (
        decomposed_objective_raw
        + stage2_risk_weight_dollars * final_remaining_risk_objective
        if (
            lex_info is None
            and lexicographic_tie_break
            and stage2_tie_break_optimal
            and not polish_applied
        )
        else decomposed_objective_raw
    )
    secondary_objective_consistent = bool(
        abs(float(model.ObjVal) - expected_final_solver_objective)
        <= max(OBJECTIVE_TOLERANCE, 1e-8)
    )
    lex_result: dict[str, Any] = {"stage2_mode": stage2_mode}
    if lex_info is not None:
        lex_result.update({
            k: v for k, v in lex_info.items()
            if k not in ("z", "switch", "ls_pin_keys")
        })
        # Independent check in UNSCALED dollars on the polished final
        # dispatch: true final cost versus J_ref + delta.
        lex_result["lex_budget_violation_dollars"] = float(
            decomposed_objective_raw - lex_info["lex_budget"]
        )
        lex_result["lex_budget_satisfied"] = bool(
            decomposed_objective_raw
            <= lex_info["lex_budget"] + lex_check_tol_dollars
        )
        lex_result["lex_cost_above_stage1_bound"] = float(
            decomposed_objective_raw - stage1_primary_bound
        )
        lex_result["lex_final_risk_matches_stage2"] = bool(
            abs(final_remaining_risk_objective
                - lex_info.get("lex_risk_objective", float("nan")))
            <= 1e-6
        )

    tie_break_risk_improvement = float(
        stage1_remaining_risk_objective
        - final_remaining_risk_objective
    )
    tie_break_risk_improvement_pct = (
        0.0
        if abs(stage1_remaining_risk_objective) <= 1e-12
        else 100.0
        * tie_break_risk_improvement
        / stage1_remaining_risk_objective
    )

    reported_total_objective = (
        production_cost_total
        + switching_cost_total
        + load_shedding_cost_total
    )

    closed_branch_rows = df_branch[
        df_branch["z_line"] == 0
    ]

    max_closed_flow = (
        0.0
        if closed_branch_rows.empty
        else float(
            closed_branch_rows[
                "Abs Flow MW"
            ].max()
        )
    )

    active_branch_rows = df_branch[
        df_branch["z_line"] == 1
    ]

    max_line_violation = float(
        max(
            (
                active_branch_rows["Abs Flow MW"]
                - active_branch_rows["Limit MW"]
            ).clip(lower=0.0).max(),
            0.0,
        )
    )

    max_gen_violation = float(
        max(
            (
                df_gen["Pmin MW"]
                - df_gen["Pg MW"]
            ).clip(lower=0.0).max(),
            (
                df_gen["Pg MW"]
                - df_gen["Pmax MW"]
            ).clip(lower=0.0).max(),
            0.0,
        )
    )

    max_load_shedding_upper_violation = float(
        max(
            (
                df_load_shedding[
                    "Load Shedding MW"
                ]
                - df_load_shedding[
                    "Demand MW"
                ]
            ).clip(lower=0.0).max(),
            0.0,
        )
    )

    max_load_shedding_lower_violation = float(
        max(
            (
                -df_load_shedding[
                    "Load Shedding MW"
                ]
            ).clip(lower=0.0).max(),
            0.0,
        )
    )

    max_load_shedding_bound_violation = max(
        max_load_shedding_upper_violation,
        max_load_shedding_lower_violation,
    )

    max_hourly_mismatch = float(
        df_hourly["Mismatch MW"].abs().max()
    )

    max_nodal_residual = float(
        df_bus[
            "Nodal Balance Residual MW"
        ].abs().max()
    )

    max_ramp_up_violation = (
        0.0
        if df_ramp.empty
        else float(
            df_ramp[
                "Ramp Up Violation MW"
            ].max()
        )
    )

    max_ramp_down_violation = (
        0.0
        if df_ramp.empty
        else float(
            df_ramp[
                "Ramp Down Violation MW"
            ].max()
        )
    )

    max_closed_count = int(
        df_hourly[
            "Closed Line Count"
        ].max()
    )

    maximum_remaining_risk_fraction = float(
        df_hourly["Remaining Risk Fraction"].max()
    )
    minimum_risk_reduction_fraction = float(
        df_hourly["Risk Reduction Fraction"].min()
    )
    average_remaining_risk_fraction = float(
        df_hourly["Remaining Risk Fraction"].mean()
    )
    average_risk_reduction_fraction = float(
        df_hourly["Risk Reduction Fraction"].mean()
    )
    risk_target_satisfied = bool(
        df_hourly["Risk Target Satisfied?"].all()
    )
    minimum_risk_margin_fraction = float(
        (
            df_hourly["Risk Reduction Fraction"]
            - df_hourly["Risk Reduction Target %"] / 100.0
        ).min()
    )

    additional_risk_min_reduction: dict[str, float] = {}
    additional_risk_satisfied = True
    for metric_name, metric_scores in additional_scores.items():
        metric_reductions = []
        for hour in hours:
            remaining_fraction = (
                sum(
                    metric_scores[line_id] * z_values[line_id, hour]
                    for line_id in line_ids
                )
                / additional_totals[metric_name]
            )
            metric_reductions.append(1.0 - remaining_fraction)
            if (
                remaining_fraction
                > (1.0 - risk_target_by_hour[hour])
                + RISK_CONSTRAINT_TOLERANCE
            ):
                additional_risk_satisfied = False
        additional_risk_min_reduction[metric_name] = float(
            min(metric_reductions)
        )

    zero_risk_closed = df_decisions[
        (df_decisions["z_line"] == 0)
        & (df_decisions["Zero Risk In All Metrics?"])
    ]

    numerical_validation_passed = (
        max_hourly_mismatch
        <= POWER_BALANCE_TOLERANCE_MW
        and max_nodal_residual
        <= POWER_BALANCE_TOLERANCE_MW
        and max_gen_violation
        <= GENERATOR_LIMIT_TOLERANCE_MW
        and max_load_shedding_bound_violation
        <= POWER_BALANCE_TOLERANCE_MW
        and max_line_violation
        <= LINE_LIMIT_TOLERANCE_MW
        and max_closed_flow
        <= CLOSED_LINE_FLOW_TOLERANCE_MW
        and max_ramp_up_violation
        <= RAMP_TOLERANCE_MW
        and max_ramp_down_violation
        <= RAMP_TOLERANCE_MW
        and primary_cost_cap_satisfied
        and secondary_objective_consistent
        and max_closed_count
        <= max_closed_lines_per_hour
        and risk_target_satisfied
        and additional_risk_satisfied
        and (
            not force_zero_risk_lines_open
            or zero_risk_closed.empty
        )
    )

    operationally_acceptable = (
        numerical_validation_passed
        and all_hours_connected
    )

    validation = pd.DataFrame([{
        "Scenario": scenario_name,
        "Solver Status": model.Status,
        "Numerical Validation Passed?": (
            numerical_validation_passed
        ),
        "Operationally Acceptable?": (
            operationally_acceptable
        ),
        "All Hours Connected?": (
            all_hours_connected
        ),
        "Maximum Component Count": (
            maximum_component_count
        ),
        "Connectivity Enforced in Model?": (
            enforce_connectivity
        ),
        "Max Closed Lines Per Hour Allowed": (
            max_closed_lines_per_hour
        ),
        "Maximum Closed Line Count in Any Hour": (
            max_closed_count
        ),
        "Risk Reduction Target %": (
            100.0 * risk_reduction_target
        ),
        "Maximum Remaining Risk Fraction": (
            maximum_remaining_risk_fraction
        ),
        "Minimum Achieved Risk Reduction %": (
            100.0 * minimum_risk_reduction_fraction
        ),
        "Average Remaining Risk Fraction": (
            average_remaining_risk_fraction
        ),
        "Average Achieved Risk Reduction %": (
            100.0 * average_risk_reduction_fraction
        ),
        "Risk Target Satisfied All Hours?": (
            risk_target_satisfied
        ),
        "Zero-Risk Closed Line-Hours": (
            len(zero_risk_closed)
        ),
        "Max Hourly Mismatch MW": (
            max_hourly_mismatch
        ),
        "Max Nodal Balance Residual MW": (
            max_nodal_residual
        ),
        "Max Generator Limit Violation MW": (
            max_gen_violation
        ),
        "Max Load Shedding Bound Violation MW": (
            max_load_shedding_bound_violation
        ),
        "Total Load Shedding MWh": (
            total_load_shedding_mwh
        ),
        "Hours With Load Shedding": (
            total_load_shedding_mw_hours
        ),
        "Load Shedding Used?": (
            total_load_shedding_mwh > 1e-6
        ),
        "Max Line Limit Violation MW": (
            max_line_violation
        ),
        "Max Closed Line Abs Flow MW": (
            max_closed_flow
        ),
        "Max Ramp Up Violation MW": (
            max_ramp_up_violation
        ),
        "Max Ramp Down Violation MW": (
            max_ramp_down_violation
        ),
        "Lexicographic Tie-Break Enabled?": lexicographic_tie_break,
        "Primary Cost Tolerance $": primary_cost_tolerance_dollars,
        "Stage-1 Optimal Operational Cost $": stage1_primary_optimum,
        "Final Operational Cost Raw $": decomposed_objective_raw,
        "Primary Cost Deviation $": primary_cost_deviation,
        "Primary Cost Cap Satisfied?": primary_cost_cap_satisfied,
        "Stage-1 Remaining Risk Score-Hours": (
            stage1_remaining_risk_objective
        ),
        "Final Remaining Risk Score-Hours": (
            final_remaining_risk_objective
        ),
        "Tie-Break Risk Improvement Score-Hours": (
            tie_break_risk_improvement
        ),
        "Tie-Break Risk Improvement %": (
            tie_break_risk_improvement_pct
        ),
        "Secondary Objective Consistent?": (
            secondary_objective_consistent
        ),
        "MIP Gap Target": mip_gap,
        "MIP Gap Abs Target $": mip_gap_abs,
        "Stage-1 Achieved MIP Gap": stage1_mip_gap,
        "Stage-1 Best Bound $": stage1_primary_bound,
        "Stage-2 Achieved MIP Gap": stage2_mip_gap,
        "Stage-2 Best Bound (Blended Objective)": stage2_blended_bound,
        "DC Tap Convention": dc_tap_convention,
        "Random Seed": random_seed,
        "Static Topology Enforced?": static_topology,
        "Terminal Line Status": str(terminal_line_status),
        "Parallel Symmetry Groups": len(parallel_groups),
        "Polish Applied?": polish_applied,
        "Pre-Polish Operational Cost $": pre_polish_primary_cost,
        "Polish Cost Change $": (
            decomposed_objective_raw - pre_polish_primary_cost
        ),
        "Tie-Break Resolution (risk-score-hours)": (
            tie_break_resolution_risk_hours
        ),
        "Minimum Risk Margin %": 100.0 * minimum_risk_margin_fraction,
        "Additional Risk Metrics": ",".join(additional_scores),
        "Additional Risk Metrics Satisfied?": additional_risk_satisfied,
    }])

    total_closed_line_hours = int(
        (df_decisions["z_line"] == 0).sum()
    )

    total_status_changes = int(
        df_line_status[
            "Status Change Count Between Hours"
        ].sum()
    )

    run_summary = pd.DataFrame([{
        "Scenario": scenario_name,
        "Feasible?": True,
        "Solver Status": model.Status,
        "Hour Count": len(hours),
        "Line Count": len(line_ids),
        "Binary Variable Count": (
            len(line_ids) * len(hours)
        ),
        "Hourly Topology Decisions?": True,
        "Max Closed Lines Per Hour": (
            max_closed_lines_per_hour
        ),
        "Total Closed Line-Hours": (
            total_closed_line_hours
        ),
        "Total Status Changes Between Hours": (
            total_status_changes
        ),
        "Initial Line Status": initial_line_status,
        "Switching Cost Per Event $": (
            switching_cost_per_event
        ),
        "Total Switch Events Including Initial": int(
            sum(switch_values.values())
            + sum(terminal_switch_values.values())
        ),
        "Production Cost Total $": (
            production_cost_total
        ),
        "Risk Reduction Target %": (
            100.0 * risk_reduction_target
        ),
        "Minimum Achieved Risk Reduction %": (
            100.0 * minimum_risk_reduction_fraction
        ),
        "Average Achieved Risk Reduction %": (
            100.0 * average_risk_reduction_fraction
        ),
        "Maximum Remaining Risk Fraction": (
            maximum_remaining_risk_fraction
        ),
        "Average Remaining Risk Fraction": (
            average_remaining_risk_fraction
        ),
        "Risk Target Satisfied All Hours?": (
            risk_target_satisfied
        ),
        "Switching Cost Total $": switching_cost_total,
        "Load Shedding Penalty $/MWh": (
            load_shedding_penalty_per_mwh
        ),
        "Time Step Hours": time_step_hours,
        "Total Load Shedding MWh": (
            total_load_shedding_mwh
        ),
        "Hours With Load Shedding": (
            total_load_shedding_mw_hours
        ),
        "Load Shedding Cost Total $": (
            load_shedding_cost_total
        ),
        "Load Shedding Used?": (
            total_load_shedding_mwh > 1e-6
        ),
        "Total Objective $": float(
            reported_total_objective
        ),
        "Lexicographic Tie-Break Enabled?": lexicographic_tie_break,
        "Primary Cost Tolerance $": primary_cost_tolerance_dollars,
        "Stage-1 Optimal Operational Cost $": stage1_primary_optimum,
        "Final Operational Cost Raw $": decomposed_objective_raw,
        "Primary Cost Deviation $": primary_cost_deviation,
        "Stage-1 Remaining Risk Score-Hours": (
            stage1_remaining_risk_objective
        ),
        "Final Remaining Risk Score-Hours": (
            final_remaining_risk_objective
        ),
        "Tie-Break Risk Improvement %": (
            tie_break_risk_improvement_pct
        ),
        "Raw Solver LS Objective Contribution $": (
            raw_load_shedding_objective
        ),
        "LS Numerical Cleaning Tolerance MW": (
            LOAD_SHEDDING_REPORT_TOLERANCE_MW
        ),
        "Primary Cost Cap Satisfied?": primary_cost_cap_satisfied,
        "Stage-2 Tie-Break Proven Optimal?": stage2_tie_break_optimal,
        "Stage-2 Risk Weight $/risk-score-hour": stage2_risk_weight_dollars,
        "Secondary Objective Consistent?": secondary_objective_consistent,
        "All Hours Connected?": (
            all_hours_connected
        ),
        "Operationally Acceptable?": (
            operationally_acceptable
        ),
        "Max Active Branch Loading %": float(
            active_branch_rows[
                "Loading %"
            ].max()
        ),
        "Line Limit Overrides": str(
            line_limit_overrides or {}
        ),
        "Risk Score Source": (
            risk_score_source_note
        ),
        "Risk Score Total (All Lines On)": total_risk_score,
        "DC Tap Convention": dc_tap_convention,
        "Random Seed": random_seed,
        "Static Topology Enforced?": static_topology,
        "Terminal Line Status": str(terminal_line_status),
        "Terminal Switching Cost Total $": terminal_switching_cost_total,
        "Parallel Symmetry Groups": len(parallel_groups),
        "Polish Applied?": polish_applied,
        "Pre-Polish Operational Cost $": pre_polish_primary_cost,
        "Polish Cost Change $": (
            decomposed_objective_raw - pre_polish_primary_cost
        ),
        "Tie-Break Resolution (risk-score-hours)": (
            tie_break_resolution_risk_hours
        ),
        "Minimum Risk Margin %": 100.0 * minimum_risk_margin_fraction,
        "Additional Risk Metrics": ",".join(additional_scores),
    }])

    return {
        "framework_version": FRAMEWORK_VERSION,
        "scenario": scenario_name,
        "feasible": True,
        "status": model.Status,
        "status_name": _status_name(model.Status),
        "proven_infeasible": False,
        "dc_tap_convention": dc_tap_convention,
        "objective_cost": float(reported_total_objective),
        "stage1_primary_optimum": stage1_primary_optimum,
        "final_operational_cost_raw": decomposed_objective_raw,
        "primary_cost_deviation": primary_cost_deviation,
        "primary_cost_tolerance_dollars": primary_cost_tolerance_dollars,
        "primary_cost_cap_satisfied": primary_cost_cap_satisfied,
        "stage1_remaining_risk_objective": (
            stage1_remaining_risk_objective
        ),
        "stage1_selected_lines": stage1_selected_lines,
        "stage1_selected_line_hours": stage1_selected_line_hours,
        "stage1_minimum_risk_reduction_fraction": (
            stage1_minimum_risk_reduction_fraction
        ),
        "final_selected_lines": final_selected_lines,
        "final_selected_line_hours": final_selected_line_hours,
        "tie_break_changed_topology": tie_break_changed_topology,
        "final_remaining_risk_objective": (
            final_remaining_risk_objective
        ),
        "tie_break_risk_improvement_pct": (
            tie_break_risk_improvement_pct
        ),
        "stage1_mip_gap": stage1_mip_gap,
        "stage1_runtime_s": stage1_runtime_s,
        "stage1_node_count": stage1_node_count,
        "stage1_primary_bound": stage1_primary_bound,
        "stage2_mip_gap": stage2_mip_gap,
        "stage2_risk_bound": stage2_blended_bound,
        "stage2_blended_bound": stage2_blended_bound,
        "stage2_risk_weight_dollars": stage2_risk_weight_dollars,
        "stage2_tie_break_optimal": stage2_tie_break_optimal,
        "tie_break_resolution_risk_hours": tie_break_resolution_risk_hours,
        "polish_applied": polish_applied,
        "polish_ls_fixed_count": polish_ls_fixed_count,
        "pre_polish_operational_cost": pre_polish_primary_cost,
        "polish_cost_change": (
            decomposed_objective_raw - pre_polish_primary_cost
        ),
        "random_seed": random_seed,
        "max_total_switch_events": max_total_switch_events,
        **lex_result,
        "static_topology": static_topology,
        "terminal_line_status": terminal_line_status,
        "terminal_switching_cost": terminal_switching_cost_total,
        "parallel_groups": parallel_groups,
        "risk_target_by_hour": dict(risk_target_by_hour),
        "minimum_risk_margin_fraction": minimum_risk_margin_fraction,
        "additional_risk_min_reduction": additional_risk_min_reduction,
        "additional_risk_satisfied": additional_risk_satisfied,
        "production_cost": production_cost_total,
        "risk_reduction_target": risk_reduction_target,
        "minimum_risk_reduction_fraction": minimum_risk_reduction_fraction,
        "average_risk_reduction_fraction": average_risk_reduction_fraction,
        "maximum_remaining_risk_fraction": maximum_remaining_risk_fraction,
        "average_remaining_risk_fraction": average_remaining_risk_fraction,
        "risk_target_satisfied": risk_target_satisfied,
        "total_risk_score": total_risk_score,
        "switching_cost": switching_cost_total,
        "load_shedding_cost": (
            load_shedding_cost_total
        ),
        "total_load_shedding_mwh": (
            total_load_shedding_mwh
        ),
        "z_values": z_values,
        "switch_values": switch_values,
        "run_summary": run_summary,
        "hourly_topology": df_hourly_topology,
        "line_status_summary": df_line_status,
        "decisions": df_decisions,
        "hourly_summary": df_hourly,
        "bus": df_bus,
        "load_shedding": df_load_shedding,
        "gen": df_gen,
        "branch": df_branch,
        "ramp_validation": df_ramp,
        "connectivity_flow": df_connectivity,
        "validation": validation,
        "model": model,
    }
