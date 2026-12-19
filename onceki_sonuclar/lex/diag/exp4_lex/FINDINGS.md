# Exp4 (lexicographic) — pilot findings: CUME day 1

**Run.** 40 solves on the real RTS-24 model, run locally. K = 3, tau = 10 %.
Switching cost c in {0, 0.1, 1, 25} $/event; delta in {0, 0.01, 1} $.
Variants: qcshift, oa and qcraw_old (the old formulation). The econ and eps
baselines are included. Not run: four qcraw_old cells (c = 1 / delta = 1 and
c = 25), plus the epi and qcraw_scaled variants.

## 1. Numerical reliability

| delta | qcshift | oa | qcraw_old |
|---|---|---|---|
| 0 | c = 0: **wrong but "OPTIMAL"**. Returned R = 21.351 (39 events) with bound 21.351, while R = 19.921 is feasible at the same cost | all OPTIMAL and correct, 1 OA iteration | c = 0: **TIME_LIMIT** after 1800 s; incumbent 19.931, bound 19.921, no proof |
| 0.01 | all OPTIMAL, Stage 2 takes 1–7 s | all OPTIMAL, about 1 s | OPTIMAL, but slow (324 s, 570 s); MaxVio 7e-6 |
| 1 | all OPTIMAL | all OPTIMAL | OPTIMAL (8–43 s) |

- For delta >= 0.01, all variants agree exactly in R, events and topology.
  The budget holds in unscaled dollars: violation <= 2.3e-9 $.
- delta = 0 has no interior. Its feasible set is the face of Stage-1-optimal
  solutions, so it cannot be certified.
  - qcshift returned a proven-looking bound that is false.
  - The old raw QC formulation stalled. This reproduces the earlier failure:
    a time limit or status 13 on the old formulation.
- oa was the most robust and fastest variant. Every MILP topology passed
  the fixed-topology QP check at the first iteration. It accepts within the
  explicit check tolerance of 1e-4 $.

## 2. Economics: lex versus eps (CUME day 1)

| c $/event | econ (Stage 2 OFF) | eps (delta_eps = 10) | lex delta = 0 / 0.01 | lex delta = 1 |
|---|---|---|---|---|
| 0 | 21 events, R 21.43 (arbitrary tie) | 9, R 19.92 | 9, R 19.92 | 9, R 19.92 |
| 0.1 | 2, R 21.36 | 3, R 20.29 (+0.10 $) | 2, R 21.36 | 9, R 19.92 (+0.70 $) |
| 1 | 2 | 2 | 2 | 3, R 20.29 (+1.00 $) |
| 25 | 2 | 2 | 2 | 2 |

- At c = 0, lex and eps give the same answer. Stage 2 only breaks ties
  among solutions of equal cost.
- For c > 0, the two methods use different acceptance rules.
  - eps accepts extra events when c * dN < (delta_eps / 24) * dR. This is a
    trade-off between dollars and risk.
  - lex accepts extra events when c * dN <= delta. This is a budget rule;
    the size of dR does not matter.
- The lex thresholds are therefore c* = delta / dN:
  - with delta = 1, c = 0.1 admits up to 10 events, and 7 were used;
  - with delta = 1, c = 1 admits exactly 1 event. That case sits on the
    budget boundary, with a cost increase of exactly +1.000 $.
- Strict lex (delta <= 0.01) gives the economic minimum event count for
  every c >= 0.1, but with the minimum-risk choice among the cost-optimal
  topologies.

## 3. Conclusion

- Lexicographic Stage 2 can be solved reliably. It needs a cost tolerance
  delta >= 0.01 $, which is about 10x the Stage-1 resolution of about
  1.2e-3 $. It also needs a formulation that avoids 1e6-sized constraints:
  oa, or qcshift.
- delta = 0 is not certifiable in floating point. Use delta = 0.01 as
  "strict lexicographic up to solver resolution".
- delta remains a modelling choice, but it has a direct economic meaning:
  the extra $/day the operator accepts for lower risk. eps, by contrast,
  needs a price in $ per share-hour.
- Next: expand the study (CUME day 2, MEAN day 4, MAX day 1) with oa and
  qcshift, delta in {0.01, 0.1, 1, 10}. Drop qcraw_old.
