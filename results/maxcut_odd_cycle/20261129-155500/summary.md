# maxcut_odd_cycle

Sparse weighted Max-Cut, root-node odd-cycle separation: classical vs. two-case, with Gurobi's own cuts and presolve on.

* results: `results/maxcut_odd_cycle/20261129-155500`
* runs: 144 on 12 instances, seeds [0, 1, 2], time limit 60 s
* baseline: `backend`, reference: `backend`
* solver: gurobi 13.0.3, commit d36525b17e

## Overview

| strategy | runs | optimal | time limit | errors | wrong | sgm time (s) | time vs baseline | sgm nodes | nodes vs baseline | sgm work | root gap closed (%) | cuts added | sep share (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| backend | 36 | 36 | 0 | 0 | 0 | 10.6 | 1 | 957 | 1 | 14.9 | 14.2 | 0 | 0 |
| backend_precrush | 36 | 34 | 2 | 0 | 0 | 12.3 | 1.17 | 639 | 0.668 | 18.9 | 77.5 | 0 | 0 |
| backend+odd_cycle_classical | 36 | 27 | 9 | 0 | 0 | 9.19 | 0.869 | 7.31 | 0.00764 | 3.16 | 94.7 | 302 | 73.7 |
| backend+odd_cycle_two_case | 36 | 34 | 2 | 0 | 0 | 4.27 | 0.404 | 37.9 | 0.0396 | 3.92 | 99.2 | 348 | 40 |

## By family: sgm time (s)

| strategy | gnm_d5_signed | regular_d4 | regular_d6 | torus_30x30 |
|---|---|---|---|---|
| backend | 8.23 | 8.5 | 17.1 | 10.3 |
| backend_precrush | 5.19 | 5 | 17 | 46.5 |
| backend+odd_cycle_classical | 3 | 7.55 | 4.11 | 60.6 |
| backend+odd_cycle_two_case | 0.991 | 2.11 | 2 | 40.7 |

## By family: mean root gap closed (%)

| strategy | gnm_d5_signed | regular_d4 | regular_d6 | torus_30x30 |
|---|---|---|---|---|
| backend | 6.11 | 29.9 | 3.23 | 17.7 |
| backend_precrush | 73.9 | 97 | 72.3 | 66.7 |
| backend+odd_cycle_classical | 99.4 | 99.9 | 99.1 | 80.4 |
| backend+odd_cycle_two_case | 99.3 | 99.9 | 99.1 | 98.3 |

## Per instance: sgm time (s) over seeds

Flags: TL = time limit hit, ERR = error, WRONG = disagrees with the proven optimum.

| instance | best known | backend | backend_precrush | backend+odd_cycle_classical | backend+odd_cycle_two_case |
|---|---|---|---|---|---|
| mxc_n120_d5_gnm_neg0.5_s1000 | 567 | 3.64 | 4.70 | 2.84 | 0.78 |
| mxc_n120_d5_gnm_neg0.5_s1001 | 533 | 8.99 | 3.71 | 2.33 | 0.67 |
| mxc_n120_d5_gnm_neg0.5_s1002 | 450 | 15.98 | 7.82 | 4.02 | 1.65 |
| mxc_n200_d4_s1000 | 2,039 | 9.33 | 5.13 | 8.95 | 2.52 |
| mxc_n200_d4_s1001 | 1,989 | 10.02 | 6.25 | 7.29 | 2.05 |
| mxc_n200_d4_s1002 | 1,947 | 6.54 | 3.87 | 6.58 | 1.81 |
| mxc_n100_d6_s1000 | 1,390 | 12.14 | 13.60 | 3.76 | 1.93 |
| mxc_n100_d6_s1001 | 1,341 | 14.45 | 14.44 | 3.69 | 1.42 |
| mxc_n100_d6_s1002 | 1,332 | 28.41 | 24.73 | 4.98 | 2.80 |
| mxc_n900_torus_w1_neg0.5_s1000 | 604 | 18.23 | 58.45 TL | 60.56 TL | 48.54 TL |
| mxc_n900_torus_w1_neg0.5_s1001 | 590 | 7.87 | 43.98 | 60.84 TL | 49.24 TL |
| mxc_n900_torus_w1_neg0.5_s1002 | 608 | 7.48 | 39.20 | 60.50 TL | 28.08 |

## Jointly solved runs

Every strategy proved optimality on **27 of 36** instance × seed pairs. Only those pairs are compared here.

| family | strategy | pairs | sgm time (s) | time vs baseline | sgm time without separation (s) | mean separation (s) | sgm nodes | nodes vs baseline | root gap closed (%) | cuts generated | user cuts applied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | backend | 27 | 10.7 | 1 | 10.7 | 0 | 1,031 | 1 | 13.1 | 0 | 0 |
| all | backend_precrush | 27 | 7.74 | 0.725 | 7.74 | 0 | 626 | 0.607 | 81.1 | 0 | 0 |
| all | backend+odd_cycle_classical | 27 | 4.59 | 0.43 | 1.42 | 3.47 | 10.1 | 0.00983 | 99.5 | 1,442 | 291 |
| all | backend+odd_cycle_two_case | 27 | 1.65 | 0.154 | 0.963 | 0.719 | 9.94 | 0.00964 | 99.4 | 1,890 | 320 |
| gnm_d5_signed | backend | 9 | 8.23 | 1 | 8.23 | 0 | 978 | 1 | 6.11 | 0 | 0 |
| gnm_d5_signed | backend_precrush | 9 | 5.19 | 0.63 | 5.19 | 0 | 506 | 0.518 | 73.9 | 0 | 0 |
| gnm_d5_signed | backend+odd_cycle_classical | 9 | 3 | 0.365 | 0.988 | 2.04 | 9.73 | 0.00994 | 99.4 | 1,151 | 270 |
| gnm_d5_signed | backend+odd_cycle_two_case | 9 | 0.991 | 0.12 | 0.598 | 0.411 | 7.99 | 0.00817 | 99.3 | 1,558 | 266 |
| regular_d4 | backend | 9 | 8.5 | 1 | 8.5 | 0 | 599 | 1 | 29.9 | 0 | 0 |
| regular_d4 | backend_precrush | 9 | 5 | 0.588 | 5 | 0 | 302 | 0.505 | 97 | 0 | 0 |
| regular_d4 | backend+odd_cycle_classical | 9 | 7.55 | 0.888 | 1.57 | 6.05 | 1 | 0.00167 | 99.9 | 1,313 | 277 |
| regular_d4 | backend+odd_cycle_two_case | 9 | 2.11 | 0.248 | 1.03 | 1.1 | 1 | 0.00167 | 99.9 | 1,706 | 308 |
| regular_d6 | backend | 9 | 17.1 | 1 | 17.1 | 0 | 1,867 | 1 | 3.23 | 0 | 0 |
| regular_d6 | backend_precrush | 9 | 17 | 0.99 | 17 | 0 | 1,589 | 0.851 | 72.3 | 0 | 0 |
| regular_d6 | backend+odd_cycle_classical | 9 | 4.11 | 0.24 | 1.77 | 2.31 | 27.6 | 0.0148 | 99.1 | 1,861 | 326 |
| regular_d6 | backend+odd_cycle_two_case | 9 | 2 | 0.116 | 1.34 | 0.65 | 30 | 0.0161 | 99.1 | 2,407 | 385 |

Ratio of sgm times, row strategy over column strategy:

|  | backend | backend_precrush | backend+odd_cycle_classical | backend+odd_cycle_two_case |
|---|---|---|---|---|
| backend | 1 | 1.38 | 2.32 | 6.48 |
| backend_precrush | 0.725 | 1 | 1.68 | 4.7 |
| backend+odd_cycle_classical | 0.43 | 0.594 | 1 | 2.79 |
| backend+odd_cycle_two_case | 0.154 | 0.213 | 0.359 | 1 |

## Timeouts

| strategy | family | runs | mean final gap (%) | mean separation (s) |
|---|---|---|---|---|
| backend_precrush | torus_30x30 | 2 | 2.49 | 0 |
| backend+odd_cycle_classical | torus_30x30 | 9 | 17.8 | 55.3 |
| backend+odd_cycle_two_case | torus_30x30 | 2 | 0.422 | 14.9 |

## Gurobi parameters that differ from the baseline

| strategy | difference |
|---|---|
| backend | none |
| backend_precrush | PreCrush: Gurobi default → 1 |
| backend+odd_cycle_classical | PreCrush: Gurobi default → 1 |
| backend+odd_cycle_two_case | PreCrush: Gurobi default → 1 |

## Problems

none

## Definitions

* **sgm**: shifted geometric mean, with a shift of 1 s for time, 10 for nodes and 1 for Gurobi work units.
  Time is wall clock, including root cut rounds and Python separation; work is Gurobi's deterministic measure of solver effort only.
* **vs baseline**: ratio of sgm values over the instance × seed runs that both strategies completed, under the same branching rule. Below 1 means faster or smaller than the baseline.
* **time vs `<rule>`** (only with several branching rules): the same ratio, against the same cut strategy under the first branching rule in the config.
* **root gap closed**: (LP bound − root bound) / (LP bound − best known). The root bound is the root LP objective after the last round of cuts (Gurobi's, ours, or both), before branching; it measures cut strength alone, without root strong branching or integer rounding of the bound.
* **wrong**: the solver reported optimal but the objective differs from the reference, or a dual bound passed the proven optimum. A non-zero count means an invalid cut.
* **sep share**: share of the run's time spent inside cut generators.
* **jointly solved**: instance × seed pairs on which every strategy proved optimality. Those tables leave time-limited runs out entirely (they are listed under Timeouts), so their ratios compare like with like.
* **time without separation**: wall time minus the time inside cut generators. A difference that remains there comes from the cuts themselves, and the solver's reaction to them, not from the speed of the separation code.
