# Exp4: toy-network validation of the lexicographic Stage 2

The container's Gurobi licence is size-limited and cannot load the 24-hour
RTS-24 model. The code paths were therefore checked on a 6-bus, 3-generator,
8-line, 3-hour toy network with the real model function and the real Gurobi
solver. The toy uses K = 2, a 25 % target, and costs scaled to about
1.2e6 $/day so that the magnitudes match RTS-24.

## 1. Correctness: independent brute force

Every topology sequence was enumerated: 37 hourly topologies give 37^3
sequences. Each hourly topology was solved by an independent cvxpy/Clarabel
DC-OPF.

For each case (switching cost in {0, 0.01, 1, 25}, delta in {0, 1, 10}),
J*, min R s.t. J <= J* + delta, the event count and the cost match the
model's results. This holds for all four formulations: qc_raw, qc_shifted,
epi_shifted and oa. Result: 12/12 match.

## 2. Default behaviour unchanged

The production path (`stage2_mode="epsilon"`) was compared with the HEAD
model. Switching costs were {0, 0.01, 1, 25}, with Stage 2 both ON and OFF.
z, the objective and run_summary are identical (8/8). The only change is
that the result dict gained a `stage2_mode` key.

## 3. Numerical findings (toy, about 1.2e6 $ cost)

| Observation | Formulation |
|---|---|
| The solver returns OPTIMAL while the raw constraint is violated by 9e-4 $ (MaxVio 9e-4, FeasibilityTol 1e-9) | qc_raw, reference = incumbent, delta = 0 |
| The solver returns "OPTIMAL", but R = 2.25 where 2.00 is reachable at the same cost | qc_raw (old), delta = 0 |
| Status 13 SUBOPTIMAL: "unable to solve some node relaxations" | epi_shifted, delta = 0 |
| delta = 0: variants that each claim proven optimality disagree (R 2.55 vs 2.64). The two solutions differ in cost by 4.7e-8 $, which is 4e-14 relative | all |
| delta >= 0.01: all variants agree, all are OPTIMAL, and the budget is satisfied in unscaled dollars | all |

Interpretation: with delta = 0 the feasible set {J1 <= J1*} is the optimal
face of Stage 1, so its interior is empty. Whether a cost-tied alternative
topology is admitted is then decided by rounding error at the 1e-8 $ level.
The node QP relaxations of the budget-constrained problem become
degenerate, and Gurobi cannot solve some of them, which produces status 13.

Strict lexicographic optimisation is therefore only meaningful up to the
Stage-1 certificate. Below about the Stage-1 gap plus the solver
resolution, roughly 1e-3 $ on RTS-24, the answer is not reproducible.
