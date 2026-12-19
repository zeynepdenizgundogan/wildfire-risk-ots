# Full-mode lex vs eps (production grid)

**Grid.** 3 metrics x 5 days x tau {0, 2.5, 5, 7.5, 10 %}, K = 3,
switching cost 2000 $/event, plus 15 all-on baselines.

**Methods compared.**
- Lex: oa formulation with delta = 0.01 $, which minimises R subject to
  J1 <= J_ref + 0.01.
- Eps: `results_full`, with eps = 10 $ / 24.

## Reliability

- All 90 lex runs are OPTIMAL and all 1185 post-run checks pass.
- Every run needed one OA iteration.
- Stage 2 took a median of 0.77 s and at most 5.1 s.
- Budget: final cost is at most J_ref + 0.0051 $ (the maximum budget use);
  the solver MaxVio is at most 1.6e-9.

## Lex vs eps (75 sweep scenarios)

- Selected lines are identical in 71/75 scenarios, and the event count is
  identical in all 75.
- The 4 line differences are all l12 <-> l13 swaps. Three are under MAX
  (days 1, 3 and 4), where the risk shares are exactly equal, so dR = 0. One
  is MAX day 2 at tau 7.5 %, where both methods have the same R.
- Final cost differs by at most 0.0055 $/day.
- The largest operational cost lex gave up for risk was 0.0051 $ (MAX day 5,
  tau 7.5 %). Eps, which may give up as much as 10 $, chose the same
  topologies. On this grid the eps tolerance of 10 $ is therefore never used
  for a real production-cost trade-off.

## Role of Stage 2 itself

- The Stage-1 topology is arbitrary among cost-tied solutions. It often
  takes the line that just meets the target, for example l25, l34 or l36.
- Stage 2 changes the topology in 40 of 75 scenarios (eps: 38 of 75). It
  lowers remaining risk by up to 3.6 % (CUME days 2-3 at tau 2.5 %) at no
  cost.
- Lex and eps reach the same final topologies. The Stage-1 picks differ
  between the two runs only because Stage 1 is arbitrary.

## Conclusion

At the production switching cost of 2000 $/event, the main results do not
depend on the Stage-2 method. The topologies, costs, event counts and risk
reductions in the paper hold under genuine lexicographic optimisation with a
0.01 $ tolerance. The two methods differ only at low switching cost
(c < about 1 $/event), as shown by the Exp4 pilot and the eps-sensitivity
study.
