# Experiment 1: Stage-2 ablation, findings

Setup: K = 3, 10 % hourly risk-reduction target, representative days 1–5.
Configurations: switching cost {$0, $25} × Stage 2 {OFF, ON}, 60 solves.
Every other setting is the production default (MIPGap 1e-9, MIPGapAbs 1e-6,
seed 0, polish on, parallel-symmetry breaking on, legacy tap convention).
Stage-2 weight ε = 10 $ / (Σ risk shares × 24 h) = 0.4167 $ per share-hour,
so the whole Stage-2 term is worth at most 10 $/day.

## Solver health

- All 60 solves are OPTIMAL.
  - Largest Stage-1 gap: 5.4e-10. Largest Stage-2 gap: 9.9e-10.
  - All Stage-2 solves are proven optimal.
- Switching events counted from z[l,t] match the model's switch variables in
  all 60 runs.
- The solver's absolute resolution is MIPGap·|obj| + MIPGapAbs ≈ 0.0010–0.0013 $.

## Reproduction of the production results (Stage 2 ON vs results_switching/all_runs.csv)

- **Production cost is reproduced in all 30 cells.** The largest difference is
  1.1e-4 $.
- **The topology is reproduced in 24 of 30 cells.** The 6 cells that differ
  have exactly the same production cost:
  - MAX day 2 ($0, $25), MAX day 3 ($0, $25), MAX day 5 ($0): the solver
    picked l12 instead of l13, or the reverse.
  - MEAN day 1 ($0): an extra l22→l20 swap in hour 7.
- These cells are not errors. They are optima that are not unique. See points
  3 and 4 below.

## Production cost is identical across all four configurations

For every metric and day, the production cost of the four configurations
agrees to within **1e-6 $**. The extra switching at $0 therefore saves no
production cost in any case.

## Year-weighted switching events per day

| Metric | $0 / S2 OFF | $0 / S2 ON | $25 / S2 OFF | $25 / S2 ON |
|---|---|---|---|---|
| CUME | 14.7 | 6.9 | 2 | 2 |
| MEAN | 48.4 | 4.7 | 3 | 3 |
| MAX  | 28.4 | 8.8 | 3 | 3 |

**Stage 2 does not cause the switching at $0. It removes most of it.**

## Explanation

Let C(x) be production cost, N(x) the number of switching events and R(x) the
remaining risk in share-hours.

**1. At $0 the number of events is not determined by the problem.**

Stage 1 minimises C(x) only. Many feasible topology schedules, both static and
hourly-varying, reach the same C*. N does not appear in the objective, so the
solver returns any vertex of this optimal face. With Stage 2 OFF that gives
14–48 events. These counts are arbitrary: they depend on the solver path and
are not reproducible.

**2. Any positive switching cost selects the minimum-event optimum.**

For every day there is a whole-day topology that reaches C* with the minimum
number of events, N_min:
- CUME: 2 lines, 2 events.
- MEAN and MAX: 3 lines, 3 events.

For any c > 0, C(x) + c·N(x) ≥ C* + c·N_min, and that bound is attained. So
the optimum has N = N_min as soon as c·1 exceeds the solver resolution. The
same holds with Stage 2 ON once c exceeds the Stage-2 trade-offs listed below.
The drop from $0 to $25 is therefore not an economic response. It is the
change from an under-determined problem to a determined one.

**3. CUME with Stage 2 ON: genuine hourly variation, worth only cents.**

At $0, Stage 2 adds a third line in hours where taking it out costs nothing.
That raises the average risk reduction from about 11 % to 17–18.5 %. On days
1, 4 and 5 the third line alternates between l12 (7.54 % risk share) and
l2 (4.46 %).

An independent per-hour DC-OPF (`diag_hourly_swap_cost.py`) shows that taking
out l12 instead of l2 costs production exactly in the hours where Stage 2 uses
l2:

| Day | Hours where l2 is used | Extra cost of l12 in those hours | Extra cost in the other hours |
|---|---|---|---|
| 1 | 10–14, 18–24 | +95 to +959 $/h, 7,820 $ in total | 0 |
| 4 | 11–12, 18–19 | 43 to 137 $/h, 370 $ in total | 0 |
| 5 | 20 | 11.2 $ | 0 |

So the hourly pattern follows the network. Its value is only the Stage-2 risk
reward, ε·Δr = 0.0128 $ per hour of l12 instead of l2. The economic benefit is
zero.

**4. MAX: an exact l12 / l13 tie.**

- Under MAX, l12 and l13 have identical risk shares (4.012 %).
- They are electrically identical: both start at bus 8, x = 0.1651,
  limit 175 MW. They are not parallel circuits (they end at buses 9 and 10),
  so the parallel-symmetry breaking does not cover them.
- The per-hour DC-OPF gives the same cost for {l12, l18, l20} and
  {l13, l18, l20} in every hour of day 1.
- With ΔC = ΔR = 0, any alternation between them is optimal at $0 with
  Stage 2 ON as well: 5–13 events.

**5. MEAN: a solver-resolution artefact.**

- The ON solutions at $0 switch l22 → l20 for one hour:
  - day 1: hour 7
  - days 4 and 5: hour 24
- The cost of l20 and l22 is identical in every hour. l22 has the higher MEAN
  share, so Stage 2 should never prefer l20.
- The risk loss is ΔR = 0.00265 share-h, so ε·ΔR = 0.0011 $, which is below
  the solver resolution of 0.00125 $. MIPGap 1e-9 cannot see this difference.
  This is also why MEAN day 1 at $0 differs from the earlier production run.

**6. $25 with Stage 2 OFF vs ON.**

- The event counts are identical (2 or 3).
- On some days the chosen lines differ while the cost stays the same:
  - CUME day 2: l12,l27 vs l12,l21
  - CUME day 3: l2,l12 vs l12,l21
  - MEAN day 2: l2,l12,l22 vs l12,l18,l22
  - MAX day 1: l13,l18,l22 vs l13,l18,l20
- In these cases Stage 2 does its job: it picks the lower-risk solution among
  whole-day solutions of equal cost.

## Status of the hypotheses

| Hypothesis | Result |
|---|---|
| Alternative / near-optimal topologies when switching is free | **Confirmed. Main cause.** Large degenerate optimal face at $0 (Stage 2 OFF: 14–48 events, with no cost difference). |
| Stage-2 secondary risk minimisation | **Partly.** It removes most of the arbitrary switching. It creates switching only in CUME, by collecting a risk reward of a few cents. |
| l12 / l13 symmetry | **Confirmed for MAX.** Exact tie in both risk and cost; not covered by the parallel-symmetry breaking. Under CUME and MEAN the shares differ, so it is not a tie there. |
| Solver tolerances | **Confirmed for MEAN.** The hour-7 / hour-24 swaps lie below the absolute resolution. |
| Genuine economic benefit of hourly switching | **Rejected.** Production cost is identical to within 1e-6 $. Hourly patterns exist only where Stage 2 rewards risk (CUME). |

## Predictions for Experiment 2

**Stage 2 OFF (all metrics).** Events should fall to N_min as soon as c is
above the absolute resolution. c = 0.001 $ is at the resolution and may still
show extra events. From c = 0.01 $ the event count should be N_min.

**Stage 2 ON.** The thresholds follow from ε × the risk shares:

| Case | Prediction |
|---|---|
| CUME day 2 | One whole-day extra line, l31: ε·24·0.0544 = 0.54 $ for 1 event. So 3 events for c < 0.54 and 2 events for c > 0.54. The grid points 0.5 and 1 bracket this. |
| CUME day 1 | A ladder: hourly l2/l12 (9 events) → mixed or static l2 (3–5 events) → {l21, l31} (2 events). The last step is at ε·24·0.0446 = 0.45 $. The earlier steps should lie at about 0.01–0.06 $. |
| MAX day 1 | Tie only (ΔR = 0), so 3 events for any c above the resolution. |
| MEAN day 1 | Artefact only, so 3 events for c ≥ 0.01. |
