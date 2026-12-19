"""
Diagnostic lexicographic / cost-tolerant hierarchical Stage 2 (Experiment 4).

Called only when run_24h_hourly_all_line_binary_risk_constraint(...,
stage2_mode="lex") is requested. The production default (stage2_mode =
"epsilon") never imports or executes this module.

Problem solved here (after Stage 1 has found the economic optimum J1*):

    min  R(z) = sum_{l,t} r_l z_lt                   (remaining risk)
    s.t. all Stage-1 constraints
         J1(P, switch, LS) <= B,   B = J_ref + delta

J1 is the true operational cost (quadratic production + switching + load
shedding). delta = 0 is *strict* lexicographic optimisation; delta > 0 is
cost-tolerant hierarchical optimisation. No monetary weight on risk is used.

Reference J_ref ("lex_reference"):
  "polished"  : cost of the Stage-1 topology re-solved as a fixed-topology QP
                with LS pinned to 0 where it is numerically zero (the same
                honest cost the production polish reports). Default.
  "incumbent" : the raw Stage-1 MIP objective J1* (reproduces the earlier
                MIQCP formulation, which compared against the incumbent).

Formulations ("lex_formulation"):
  "qc_raw"      : one convex quadratic constraint  J1/s <= B/s  written in the
                  original variables (s = lex_cost_scale). Reproduces the old
                  MIQCP formulation when s = 1 and reference = "incumbent".
  "qc_shifted"  : same constraint written around the Stage-1 dispatch P*:
                  y = P - P*,  sum a y^2 + b y + (sw - sw*) + (LS - LS*)
                  <= B - J1(P*). Every coefficient/RHS is O(delta), not
                  O(1e6 $), so absolute tolerances become meaningful.
  "epi_shifted" : per generator-hour epigraph  d_gt >= a y^2 + b y  (convex
                  QC, rotated-SOC-like) plus a LINEAR budget on sum d.
  "oa"          : outer approximation: tangent cuts of a y^2 + b y replace the
                  quadratic, giving a MILP. Each MILP topology is checked with
                  a fixed-topology QP in true dollars. If the true cost fits the
                  budget the topology is optimal (the OA risk is a valid lower
                  bound). Otherwise tangent cuts and a no-good cut (valid
                  because that topology's minimum cost exceeds B) are added.

Nothing here falls back to an epsilon-weighted objective. If Stage 2 is not
proven optimal the status is reported; if no Stage-2 solution exists the
Stage-1 topology is returned and flagged.
"""

from __future__ import annotations

import math
import time
from typing import Any

import gurobipy as gp
from gurobipy import GRB


LEX_FORMULATIONS = ("qc_raw", "qc_shifted", "epi_shifted", "oa")
LEX_REFERENCES = ("polished", "incumbent")

_STATUS = {
    getattr(GRB, name): name
    for name in (
        "LOADED", "OPTIMAL", "INFEASIBLE", "INF_OR_UNBD", "UNBOUNDED",
        "CUTOFF", "ITERATION_LIMIT", "NODE_LIMIT", "TIME_LIMIT",
        "SOLUTION_LIMIT", "INTERRUPTED", "NUMERIC", "SUBOPTIMAL",
        "INPROGRESS", "USER_OBJ_LIMIT", "WORK_LIMIT", "MEM_LIMIT",
    )
    if hasattr(GRB, name)
}


def _sname(status: int) -> str:
    return _STATUS.get(int(status), f"STATUS_{int(status)}")


def _safe_attr(model: Any, name: str) -> float:
    try:
        return float(getattr(model, name))
    except Exception:  # attribute unavailable for this status / model type
        return float("nan")


def _fixed_topology_qp(
    model, z, switch, LS, primary_expr, z_vals, sw_vals, ls_pin_keys,
    disabled_constrs=(),
) -> dict[str, Any]:
    """Minimum true operational cost of a fixed topology (QP).

    disabled_constrs: linear constraints whose RHS is temporarily set to
    +inf (the OA budget), so the check measures cost, not feasibility.
    Restores every bound / parameter / RHS it touches.
    """
    saved_z = {k: (v.LB, v.UB) for k, v in z.items()}
    saved_sw = {k: (v.LB, v.UB) for k, v in switch.items()}
    saved_ls = {k: LS[k].UB for k in ls_pin_keys}
    saved_rhs = [(c, c.RHS) for c in disabled_constrs]
    saved_par = (
        model.Params.OptimalityTol,
        model.Params.BarConvTol,
        model.Params.BarQCPConvTol,
    )
    for k, v in z_vals.items():
        z[k].LB = z[k].UB = v
    for k, v in sw_vals.items():
        switch[k].LB = switch[k].UB = v
    for k in ls_pin_keys:
        LS[k].UB = 0.0
    for c, _ in saved_rhs:
        c.RHS = GRB.INFINITY
    model.Params.OptimalityTol = 1e-9
    model.Params.BarConvTol = 1e-10
    model.Params.BarQCPConvTol = 1e-10
    model.setObjective(primary_expr, GRB.MINIMIZE)
    model.optimize()
    out: dict[str, Any] = {
        "status": int(model.Status),
        "status_name": _sname(model.Status),
        "runtime": float(model.Runtime),
        "cost": float("nan"),
    }
    if model.Status == GRB.OPTIMAL:
        out["cost"] = float(model.ObjVal)
        out["Pg_x"] = None  # filled by caller if needed
    out["_vals"] = (
        model.getAttr("X", model.getVars()) if model.SolCount > 0 else None
    )
    # restore
    for k, (lb, ub) in saved_z.items():
        z[k].LB, z[k].UB = lb, ub
    for k, (lb, ub) in saved_sw.items():
        switch[k].LB, switch[k].UB = lb, ub
    for k, ub in saved_ls.items():
        LS[k].UB = ub
    for c, rhs in saved_rhs:
        c.RHS = rhs
    (
        model.Params.OptimalityTol,
        model.Params.BarConvTol,
        model.Params.BarQCPConvTol,
    ) = saved_par
    # Gurobi applies attribute changes lazily; without this a following
    # read of LB/UB would still see the fixed values.
    model.update()
    return out


def solve_lexicographic_stage2(
    *,
    model,
    z, switch, Pg, LS,
    gen_list, hours, gen_data, Sbase, time_step_hours,
    primary_expr, switching_expr, load_shedding_expr, risk_expr,
    stage1_primary_optimum: float,
    stage1_primary_bound: float,
    ls_pin_tol_mw: float,
    formulation: str = "qc_shifted",
    reference: str = "polished",
    tolerance_dollars: float = 0.0,
    cost_scale: float = 1.0,
    numeric_focus: int | None = None,
    time_limit: float | None = None,
    miqcp_method: int | None = None,
    oa_max_iter: int = 50,
    check_tol_dollars: float = 1e-4,
) -> dict[str, Any]:
    if formulation not in LEX_FORMULATIONS:
        raise ValueError(f"lex_formulation must be one of {LEX_FORMULATIONS}")
    if reference not in LEX_REFERENCES:
        raise ValueError(f"lex_reference must be one of {LEX_REFERENCES}")
    delta = float(tolerance_dollars)
    if not math.isfinite(delta) or delta < 0:
        raise ValueError("lex_cost_tolerance_dollars must be finite and >= 0")
    cost_scale = float(cost_scale)
    if not math.isfinite(cost_scale) or cost_scale <= 0:
        raise ValueError("lex_cost_scale must be finite and > 0")

    t_wall = time.perf_counter()
    all_vars = model.getVars()

    # ---------- Stage-1 incumbent snapshot ----------
    x1 = model.getAttr("X", all_vars)
    z1 = {k: int(round(v.X)) for k, v in z.items()}
    sw1 = {k: int(round(v.X)) for k, v in switch.items()}
    P_star = {k: float(v.X) for k, v in Pg.items()}
    J1_inc = float(primary_expr.getValue())
    sw_star = float(switching_expr.getValue())
    ls_star = float(load_shedding_expr.getValue())
    R1 = float(risk_expr.getValue())
    ls1_pin = [
        k for k, v in LS.items()
        if abs(float(v.X) * Sbase) <= ls_pin_tol_mw
    ]

    # ---------- honest reference cost of the Stage-1 topology ----------
    ref_qp = _fixed_topology_qp(
        model, z, switch, LS, primary_expr, z1, sw1, ls1_pin
    )
    if ref_qp["status"] != GRB.OPTIMAL:
        ref_qp_unpinned = _fixed_topology_qp(
            model, z, switch, LS, primary_expr, z1, sw1, []
        )
        J_ref_polished = ref_qp_unpinned["cost"]
    else:
        J_ref_polished = ref_qp["cost"]
    J_ref = J_ref_polished if reference == "polished" else J1_inc
    if not math.isfinite(J_ref):
        J_ref = J1_inc
    budget = J_ref + delta

    # ---------- per generator-hour quadratic data (dollars) ----------
    # f(P) = dt*(c2 (S P)^2 + c1 S P + c0);  f(P)-f(P*) = a y^2 + b y
    a_coef, b_coef, y_lo, y_hi = {}, {}, {}, {}
    for g in gen_list:
        c2 = float(gen_data[g]["c2"])
        c1 = float(gen_data[g]["c1"])
        for t in hours:
            ps = P_star[g, t]
            a_coef[g, t] = time_step_hours * c2 * Sbase * Sbase
            b_coef[g, t] = time_step_hours * (
                2.0 * c2 * Sbase * Sbase * ps + c1 * Sbase
            )
            y_lo[g, t] = float(Pg[g, t].LB) - ps
            y_hi[g, t] = float(Pg[g, t].UB) - ps

    def g_val(key, y):
        return a_coef[key] * y * y + b_coef[key] * y

    # rhs of the shifted budget: sum(a y^2 + b y) + sw + LS <= rhs
    shifted_rhs = (budget - J1_inc) + sw_star + ls_star

    added_constrs: list = []
    added_qconstrs: list = []
    added_vars: list = []
    budget_constr = None
    y = d = None

    def _add_y():
        nonlocal y
        y = model.addVars(
            gen_list, hours, lb=-GRB.INFINITY, name="lex_y"
        )
        added_vars.extend(y.values())
        for key in y.keys():
            y[key].LB = y_lo[key]
            y[key].UB = y_hi[key]
            added_constrs.append(
                model.addConstr(
                    y[key] == Pg[key] - P_star[key], name="lex_ydef"
                )
            )

    if formulation == "qc_raw":
        expr = (1.0 / cost_scale) * primary_expr
        added_qconstrs.append(
            model.addQConstr(expr <= budget / cost_scale, name="lex_budget")
        )
    elif formulation == "qc_shifted":
        _add_y()
        q = gp.QuadExpr()
        for key in y.keys():
            if a_coef[key] != 0.0:
                q.add(y[key] * y[key], a_coef[key])
            q.add(y[key], b_coef[key])
        q.add(switching_expr)
        q.add(load_shedding_expr)
        added_qconstrs.append(
            model.addQConstr(q <= shifted_rhs, name="lex_budget")
        )
    else:  # epi_shifted / oa
        _add_y()
        d = model.addVars(gen_list, hours, lb=-GRB.INFINITY, name="lex_d")
        added_vars.extend(d.values())
        for key in d.keys():
            if formulation == "epi_shifted" and a_coef[key] != 0.0:
                added_qconstrs.append(
                    model.addQConstr(
                        a_coef[key] * y[key] * y[key]
                        + b_coef[key] * y[key] - d[key] <= 0.0,
                        name="lex_epi",
                    )
                )
            elif a_coef[key] == 0.0:
                added_constrs.append(
                    model.addConstr(d[key] == b_coef[key] * y[key])
                )
        budget_constr = model.addConstr(
            d.sum() + switching_expr + load_shedding_expr <= shifted_rhs,
            name="lex_budget",
        )
        added_constrs.append(budget_constr)

    def _add_tangent(key, y0):
        # tangent of a y^2 + b y at y0:  (2 a y0 + b) y - a y0^2
        added_constrs.append(
            model.addConstr(
                d[key] >= (2.0 * a_coef[key] * y0 + b_coef[key]) * y[key]
                - a_coef[key] * y0 * y0,
                name="lex_oa_tan",
            )
        )

    n_tangents = 0
    if formulation == "oa":
        for key in d.keys():
            if a_coef[key] == 0.0:
                continue
            pts = {0.0}
            if y_lo[key] < -1e-9:
                pts.add(y_lo[key])
            if y_hi[key] > 1e-9:
                pts.add(y_hi[key])
            for p in pts:
                _add_tangent(key, p)
                n_tangents += 1

    # ---------- Stage-2 parameters ----------
    saved_params = {
        "NumericFocus": model.Params.NumericFocus,
        "TimeLimit": model.Params.TimeLimit,
        "MIQCPMethod": model.Params.MIQCPMethod,
    }
    if numeric_focus is not None:
        model.Params.NumericFocus = int(numeric_focus)
    if time_limit is not None:
        model.Params.TimeLimit = float(time_limit)
    if miqcp_method is not None:
        model.Params.MIQCPMethod = int(miqcp_method)

    model.update()

    def _warm_start():
        model.setAttr("Start", all_vars, x1)
        if y is not None:
            for key in y.keys():
                y[key].Start = 0.0
        if d is not None:
            for key in d.keys():
                d[key].Start = 0.0

    # Model-side value of the budget at a solution (for reporting
    # violations as the solver sees them).
    def _model_budget_slack() -> float:
        if formulation == "qc_raw":
            return budget - float(primary_expr.getValue())
        if formulation == "qc_shifted":
            lhs = sum(
                g_val(k, y[k].X) for k in y.keys()
            ) + switching_expr.getValue() + load_shedding_expr.getValue()
            return shifted_rhs - float(lhs)
        lhs = sum(d[k].X for k in d.keys()) + switching_expr.getValue() \
            + load_shedding_expr.getValue()
        return shifted_rhs - float(lhs)

    info: dict[str, Any] = {
        "lex_formulation": formulation,
        "lex_reference": reference,
        "lex_tolerance_dollars": delta,
        "lex_cost_scale": cost_scale,
        "lex_numeric_focus": numeric_focus,
        "lex_miqcp_method": miqcp_method,
        "lex_time_limit": time_limit,
        "lex_check_tol_dollars": check_tol_dollars,
        "lex_J1_incumbent": J1_inc,
        "lex_J1_bound": float(stage1_primary_bound),
        "lex_J1_ref_polished": J_ref_polished,
        "lex_J_ref": J_ref,
        "lex_budget": budget,
        "lex_shifted_rhs": shifted_rhs,
        "lex_stage1_risk": R1,
        "lex_oa_iterations": 0,
        "lex_oa_tangents": n_tangents,
        "lex_oa_nogoods": 0,
        "lex_oa_ambiguous_exclusions": 0,
        "lex_fallback": "none",
        "lex_stage2_runtime": 0.0,
        "lex_stage2_nodes": 0.0,
    }

    model.setObjective(risk_expr, GRB.MINIMIZE)

    final_x = None
    status = None
    if formulation != "oa":
        _warm_start()
        model.optimize()
        status = int(model.Status)
        info["lex_stage2_runtime"] = float(model.Runtime)
        info["lex_stage2_nodes"] = _safe_attr(model, "NodeCount")
        info["lex_status"] = _sname(status)
        info["lex_solcount"] = int(model.SolCount)
        info["lex_risk_bound"] = _safe_attr(model, "ObjBound")
        info["lex_risk_gap"] = _safe_attr(model, "MIPGap")
        info["lex_max_vio"] = _safe_attr(model, "MaxVio")
        info["lex_proven_optimal"] = status == GRB.OPTIMAL
        if model.SolCount > 0:
            info["lex_risk_objective"] = float(model.ObjVal)
            info["lex_model_budget_slack"] = _model_budget_slack()
            final_x = model.getAttr("X", all_vars)
    else:
        oa_ok = False
        info["lex_proven_optimal"] = False
        info["lex_oa_history"] = []
        while info["lex_oa_iterations"] < int(oa_max_iter):
            info["lex_oa_iterations"] += 1
            _warm_start()
            model.setObjective(risk_expr, GRB.MINIMIZE)
            model.optimize()
            status = int(model.Status)
            info["lex_stage2_runtime"] += float(model.Runtime)
            info["lex_stage2_nodes"] += _safe_attr(model, "NodeCount")
            info["lex_status"] = _sname(status)
            info["lex_solcount"] = int(model.SolCount)
            info["lex_risk_bound"] = _safe_attr(model, "ObjBound")
            info["lex_risk_gap"] = _safe_attr(model, "MIPGap")
            info["lex_max_vio"] = _safe_attr(model, "MaxVio")
            if status != GRB.OPTIMAL:
                break
            r_oa = float(model.ObjVal)
            info["lex_risk_objective"] = r_oa
            info["lex_model_budget_slack"] = _model_budget_slack()
            zk = {k: int(round(v.X)) for k, v in z.items()}
            swk = {k: int(round(v.X)) for k, v in switch.items()}
            yk = {k: float(y[k].X) for k in y.keys()}
            dk = {k: float(d[k].X) for k in d.keys()}
            pin = [
                k for k, v in LS.items()
                if abs(float(v.X) * Sbase) <= ls_pin_tol_mw
            ]
            x_milp = model.getAttr("X", all_vars)
            qp = _fixed_topology_qp(
                model, z, switch, LS, primary_expr, zk, swk, pin,
                disabled_constrs=[budget_constr],
            )
            true_cost = qp["cost"]
            info["lex_stage2_runtime"] += qp["runtime"]
            hist = {
                "iter": info["lex_oa_iterations"],
                "milp_risk": r_oa,
                "milp_bound": info["lex_risk_bound"],
                "qp_status": qp["status_name"],
                "true_cost": true_cost,
                "true_minus_budget": true_cost - budget,
            }
            if (
                qp["status"] == GRB.OPTIMAL
                and true_cost <= budget + check_tol_dollars
            ):
                hist["accepted"] = True
                info["lex_oa_history"].append(hist)
                final_x = x_milp
                oa_ok = True
                break
            # Is the exclusion provably valid? Re-check without LS pinning
            # (pinning can only raise the cost).
            ambiguous = False
            if pin:
                qp_free = _fixed_topology_qp(
                    model, z, switch, LS, primary_expr, zk, swk, [],
                    disabled_constrs=[budget_constr],
                )
                info["lex_stage2_runtime"] += qp_free["runtime"]
                hist["true_cost_unpinned"] = qp_free["cost"]
                if (
                    qp_free["status"] == GRB.OPTIMAL
                    and qp_free["cost"] <= budget + check_tol_dollars
                ):
                    ambiguous = True
                    info["lex_oa_ambiguous_exclusions"] += 1
            hist["accepted"] = False
            hist["ambiguous"] = ambiguous
            info["lex_oa_history"].append(hist)
            # no-good cut on the line-status pattern
            ones = [k for k, v in zk.items() if v == 1]
            zeros = [k for k, v in zk.items() if v == 0]
            added_constrs.append(
                model.addConstr(
                    gp.quicksum(1 - z[k] for k in ones)
                    + gp.quicksum(z[k] for k in zeros) >= 1,
                    name="lex_oa_nogood",
                )
            )
            info["lex_oa_nogoods"] += 1
            # tangents where the MILP under-estimated the true curve
            for key in y.keys():
                if a_coef[key] == 0.0:
                    continue
                if g_val(key, yk[key]) - dk[key] > 1e-7:
                    _add_tangent(key, yk[key])
                    info["lex_oa_tangents"] += 1
            if qp.get("_vals") is not None:
                idx = {v.index: i for i, v in enumerate(all_vars)}
                for key in y.keys():
                    if a_coef[key] == 0.0:
                        continue
                    yq = qp["_vals"][idx[Pg[key].index]] - P_star[key]
                    _add_tangent(key, yq)
                    info["lex_oa_tangents"] += 1
            model.update()
        info["lex_proven_optimal"] = bool(
            oa_ok and info["lex_oa_ambiguous_exclusions"] == 0
        )
        info["lex_oa_converged"] = oa_ok
        if not oa_ok:
            info["lex_status"] = (
                info.get("lex_status", "") + "|OA_NOT_CONVERGED"
            )

    if final_x is None:
        # No Stage-2 solution: keep the Stage-1 topology, flagged.
        info["lex_fallback"] = "stage1_topology"
        info["lex_proven_optimal"] = False
        info.setdefault("lex_risk_objective", float("nan"))
        final_x = x1

    # ---------- extract solution, then clean up ----------
    idx = {v.index: i for i, v in enumerate(all_vars)}
    info["z"] = {k: int(round(final_x[idx[v.index]])) for k, v in z.items()}
    info["switch"] = {
        k: int(round(final_x[idx[v.index]])) for k, v in switch.items()
    }
    info["ls_pin_keys"] = [
        k for k, v in LS.items()
        if abs(float(final_x[idx[v.index]]) * Sbase) <= ls_pin_tol_mw
    ]

    for c in added_constrs:
        model.remove(c)
    for c in added_qconstrs:
        model.remove(c)
    for v in added_vars:
        model.remove(v)
    for name, value in saved_params.items():
        setattr(model.Params, name, value)
    model.setObjective(primary_expr, GRB.MINIMIZE)
    model.update()
    info.pop("_vals", None)
    info["lex_wall_time"] = time.perf_counter() - t_wall
    return info
