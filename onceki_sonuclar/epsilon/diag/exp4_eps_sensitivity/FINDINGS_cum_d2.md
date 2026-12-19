# Exp4 (eps sensitivity): CUME day 2

This run used `--cases cum:2 --refine 3`, giving 58 new solves (all OPTIMAL,
Stage 2 proven). The delta = 10 and Stage-2-OFF rows are reused from Exp2.
Settings: K = 3, tau = 10 %, Stage 2 ON, eps = delta / 24.

## The two candidate topologies

Production cost is identical to within 2e-10 $ in every run, so both
candidates are economically equivalent.

| Topology | Events | R (share-h) | Avg risk reduction |
|---|---|---|---|
| l12, l21, l31 | 3 | 19.5518 | 18.53 % |
| l12, l21 | 2 | 20.8562 | 13.10 % |

dR = 1.30435 share-h for dN = 1, so theory gives c* = (delta/24) * 1.30435
= 0.054348 * delta.

## Thresholds versus delta

| delta $ | predicted c* | observed bracket (refined) | class |
|---|---|---|---|
| 0.01 | 0.00054 | 3 -> 2 in (0.00068, 0.00071] | unresolvable: eps*dR = 5.4e-4 $ < resolution 1.0e-3 $ |
| 0.1 | 0.005435 | (0.00514, 0.005435] | eps-driven (exact) |
| 1 | 0.05435 | (0.0514, 0.05435] | eps-driven (exact to 5 digits) |
| 10 | 0.5435 | (0.5, 1.0] (Exp2 grid) | eps-driven (exact) |
| 100 | 5.435 | (5.398, 5.609] | eps-driven (exact) |

The threshold scales linearly with delta over four orders of magnitude
(0.1 to 100) and matches c* to the refinement resolution. **The 3 -> 2 drop
is therefore set by the artificial weight, not by the power system.**

## Small delta: Stage 2 effectively off

- **delta = 0.01.** The tie-break resolution is 2.5 share-h, which is larger
  than dR = 1.30.
  - At c >= 0.0007 the model returns arbitrary 2-event topologies:
    l12+l38, l2+l12, l4+l13 and l12+l27, with R 21.11–21.56. These are worse
    than the 20.856 that is reachable at the same cost.
  - At 4e-5 <= c <= 7e-4 it returns 3 events (l2, l4, l6) with R = 21.51,
    which has both more events and more risk.
  - This behaviour is the same as Stage 2 OFF.
- **delta = 0.01 and 0.1 at c = 0.** Both return 7 events with R = 19.63,
  instead of 3 events with R = 19.55. The difference of 0.08 share-h is below
  the resolution, so this is a resolution or tie artefact.

## Cost and solver checks

- Primary cost deviation = c * (extra events), and it stays <= delta in
  every run.
- Production cost versus econ is 0 (at most 2e-10 $), even at delta = 100.
  For CUME day 2, a larger weight unlocks no costlier dispatch. It only
  buys extra switching events.
- Stage-2 gaps are <= 1e-9, bounds equal the objectives, and every solve
  is OPTIMAL.

## Physical versus model-dependent

| Type | Feature |
|---|---|
| Physical / economic | The minimum event count (2), which the risk constraint requires. |
| Physical / economic | The Stage-2-OFF collapse to that minimum at c ~ 0.001 $, which is about the solver resolution and independent of delta. |
| Model-dependent | Whether Stage 2 keeps l31 (3 events) is decided purely by c < 0.054348 * delta. |
| Model-dependent | The jump between $0 and $25 seen in the production runs (delta = 10) is this eps threshold. |
