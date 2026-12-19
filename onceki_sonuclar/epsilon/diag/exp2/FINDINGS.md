# Experiment 2: fine switching-cost grid, findings

Grid: c ∈ {0, 0.001, 0.01, 0.1, 0.5, 1, 2, 5, 10, 15, 25} $/event × Stage 2 {OFF, ON}.

| Metric | Days |
|---|---|
| CUME | 1, 2 |
| MAX | 1 |
| MEAN | 4 (the runner's earlier default; day 1 was not run) |

That is 88 solves, with K = 3, a 10 % target and production settings.

## Solver health

- All 88 solves are OPTIMAL. The largest gap in either stage is 9.5e-10.
- Switching events counted from z[l,t] match the model's switch variables in
  all runs.
- Production cost is the same at every c for a given metric and day.
- The absolute resolution, MIPGap·|obj| + MIPGapAbs, is 0.0010–0.0013 $.

## Stage 2 OFF: the transition happens immediately above zero

| Metric/day | c = 0 | c = 0.001 | c ≥ 0.01 |
|---|---|---|---|
| CUME 1 | 21 | 3 | 2 |
| CUME 2 | 3 | 2 | 2 |
| MAX 1 | 33 | 3 | 3 |
| MEAN 4 | 51 | 3 | 3 |

Three things are confirmed:

- Any c above the solver resolution gives the minimum-event (whole-day)
  topology.
- At c = 0.001, CUME day 1 still keeps one extra event: 3 lines instead of 2.
  The objective difference is 0.001 $, which is below the 0.00125 $ resolution,
  exactly as predicted.
- With Stage 2 OFF the chosen lines change arbitrarily with c, because they all
  cost the same. The risk reduction that is reported then moves around for no
  reason:
  - CUME day 2: 10.0–12.0 % (six different line pairs)
  - MAX day 1: 10.31 % or 10.47 %
  - MEAN day 4: 10.90 % or 11.11 %

  This is the reason Stage 2 is needed.

## Stage 2 ON: an exact staircase

With Stage 2 ON, the solver minimises c·N + ε·R over the solutions that reach
the minimum production cost C*:

- ε = 10/24 = 0.4167 $ per share-hour
- N is the number of switching events
- R is the remaining risk

Let R*(N) be the lowest remaining risk reachable with N events. The optimal N
then follows the lower convex envelope of R*(N). It drops at the breakpoints

    c_k = ε · (R*(N_{k+1}) − R*(N_k)) / (N_k − N_{k+1}).

The breakpoints below come from the solved R values. The observed event counts
change exactly at them.

| Case | N → R* (share-h) | Breakpoints ($/event) | Observed |
|---|---|---|---|
| CUME day 1 | 9 → 19.9212, 5 → 20.0136, 3 → 20.2906, 2 → 21.3611 | **0.0096, 0.058, 0.446** | 9 events at c ≤ 0.001, 5 at 0.01, 3 at 0.1, 2 at c ≥ 0.5 |
| CUME day 2 | 3 → 19.5518, 2 → 20.8562 | **0.543** | 3 events at c ≤ 0.5, 2 at c ≥ 1 |
| MAX day 1 | 13 → 21.4880, 3 → 21.4880 | **0** (exact tie) | 3 events from c = 0.001 |
| MEAN day 4 | 5 → 21.3345, 3 → 21.3330 | **< 0** (the 5-event solution is worse) | 3 events from c = 0.001 |

The CUME day 1 staircase, step by step:

| c | Topology | Events |
|---|---|---|
| 0 and 0.001 | l12 in hours 1–9 and 15–17, l2 in hours 10–14 and 18–24, plus l21 and l31 all day | 9 |
| 0.01 | l12 in hours 1–9, then l2 in hours 10–24, plus l21 and l31 | 5 |
| 0.1 | l2, l21 and l31 all day | 3 |
| ≥ 0.5 | l21 and l31 all day | 2 |

The breakpoint figure is `figures/exp2_cum_breakpoints.png`.

## The general bound

Each breakpoint is a Stage-2 risk reward divided by a number of events. The
largest possible reward is ε × (largest line share) × 24 h:

| Metric | Largest possible reward |
|---|---|
| CUME | 0.75 $ (l12) |
| MEAN | 0.40 $ |
| MAX | 0.40 $ |

So **for every c ≳ 0.75 $/event the solution is the minimum-event, whole-day
topology**. In that range Stage 2 only breaks ties among whole-day topologies.
This is why the production results do not change anywhere from 25 to
10,000 $/event.

## Answer to the supervisor's question

The number of switching events does not respond to the switching cost in any
economic sense:

- **At $0** the switching count is not determined by the problem. Many
  topology schedules have exactly the same production cost.
  - Stage 2 OFF: the solver returns an arbitrary one (21–51 events).
  - Stage 2 ON: Stage 2 selects among them by risk, and three sources remain:
    - CUME: a genuine network-driven hourly pattern, worth only the Stage-2 risk
      reward (cents).
    - MAX: the exact l12/l13 tie.
    - MEAN: an effect below the solver's resolution.
- **Any positive cost** removes the indeterminacy:
  - immediately above the solver resolution when Stage 2 is OFF;
  - at c = ε·ΔR/ΔN ≤ 0.75 $ when Stage 2 is ON.

  $25 lies far above every breakpoint.

## Side observation: solve time

Solve time grows once c > 0. At c = 0 every solve takes about 1 s. At c > 0:

| Metric/day | Stage-1 solve time |
|---|---|
| CUME 1–2 | 20–70 s |
| MAX 1 | 30–70 s |
| MEAN 4 | 450–2,500 s |

With a positive switching cost, the many equal-cost topologies differ only by
c·ΔN in the objective. Proving optimality to MIPGap 1e-9 then requires
separating them.
