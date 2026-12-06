# odd_cycle_maxcut

Max-Cut instances of the Biq Mac Library and of MIPLIB: root-node odd-cycle separation, classical vs. two-case, with Gurobi's own cuts and presolve on.

* results: `results/odd_cycle_maxcut/combined`
* runs: 156 on 13 instances, seeds [0, 1, 2], time limit 600 s
* baseline: `backend`, reference: `backend`
* solver: gurobi 13.0.3, commit 001aff1aeb

## Overview

| strategy | runs | optimal | time limit | errors | wrong | sgm time (s) | time vs baseline | sgm nodes | nodes vs baseline | sgm work | root gap closed (%) | cuts added | sep share (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| backend | 39 | 36 | 3 | 0 | 2 | 25.1 | 1 | 1,676 | 1 | 33.6 | 24.3 | 0 | 0 |
| backend_precrush | 39 | 36 | 3 | 0 | 3 | 26.9 | 1.07 | 1,121 | 0.669 | 36.6 | 65.2 | 0 | 0 |
| backend+odd_cycle_classical | 39 | 37 | 2 | 0 | 3 | 20 | 0.799 | 185 | 0.11 | 17.3 | 96.7 | 377 | 36.6 |
| backend+odd_cycle_two_case | 39 | 38 | 1 | 0 | 3 | 12.7 | 0.507 | 144 | 0.0861 | 13.8 | 96.7 | 381 | 23.8 |

## By family: sgm time (s)

| strategy | biqmac_ising | biqmac_sparse | miplib_maxcut |
|---|---|---|---|
| backend | 4.69 | 95.1 | 13.6 |
| backend_precrush | 4.63 | 110 | 13.8 |
| backend+odd_cycle_classical | 8.51 | 32.2 | 23.3 |
| backend+odd_cycle_two_case | 3.32 | 24.8 | 17 |

## By family: mean root gap closed (%)

| strategy | biqmac_ising | biqmac_sparse | miplib_maxcut |
|---|---|---|---|
| backend | 11.9 | 1.3 | 86.7 |
| backend_precrush | 99 | 32.4 | 85.7 |
| backend+odd_cycle_classical | 99.3 | 94.7 | 97.1 |
| backend+odd_cycle_two_case | 99.7 | 94.7 | 96.8 |

## Per instance: sgm time (s) over seeds

Flags: TL = time limit hit, ERR = error, WRONG = disagrees with the proven optimum.

| instance | best known | backend | backend_precrush | backend+odd_cycle_classical | backend+odd_cycle_two_case |
|---|---|---|---|---|---|
| t2g20_5555 | 24,838,942 | 2.92 | 2.86 | 5.51 | 1.38 |
| t2g20_6666 | 29,288,384 | 2.96 WRONG | 3.91 WRONG | 5.52 WRONG | 2.63 WRONG |
| t3g6_5555 | 17,434,469 | 4.99 | 2.11 | 8.85 | 3.55 |
| t3g6_6666 | 20,217,380 | 10.27 | 16.06 | 18.60 | 7.90 |
| pm1s_100.0 | 127 | 494.95 TL | 525.95 TL | 301.74 | 144.03 |
| pm1s_80.0 | 79 | 13.23 | 11.55 | 4.07 | 1.52 |
| pm1s_80.1 | 85 | 13.47 | 15.05 | 5.65 | 5.28 |
| pw01_100.0 | 2,019 | 241.31 | 284.86 | 89.01 | 62.54 |
| w01_100.0 | 651 | 191.96 | 304.44 | 66.33 | 49.44 |
| w01_100.1 | 719 | 164.01 | 200.18 | 20.63 | 39.12 |
| tanglegram4 | 10,696 | 3.03 | 3.15 | 15.70 | 8.70 |
| tanglegram6 | 1,224 | 0.31 | 0.31 | 0.73 | 0.59 |
| toll-like | 610 | 585.11 TL | 594.83 TL | 496.79 TL | 376.55 TL |

## Jointly solved runs

Every strategy proved optimality on **35 of 39** instance × seed pairs. Only those pairs are compared here.

| family | strategy | pairs | sgm time (s) | time vs baseline | sgm time without separation (s) | mean separation (s) | sgm nodes | nodes vs baseline | root gap closed (%) | cuts generated | user cuts applied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | backend | 35 | 17.3 | 1 | 17.3 | 0 | 1,186 | 1 | 19.2 | 0 | 0 |
| all | backend_precrush | 35 | 18.6 | 1.08 | 18.6 | 0 | 793 | 0.669 | 63.9 | 0 | 0 |
| all | backend+odd_cycle_classical | 35 | 13.7 | 0.792 | 7.98 | 4.82 | 110 | 0.0925 | 97.3 | 2,175 | 385 |
| all | backend+odd_cycle_two_case | 35 | 8.61 | 0.499 | 6.61 | 1.62 | 85.6 | 0.0722 | 97.4 | 2,471 | 397 |
| biqmac_ising | backend | 12 | 4.69 | 1 | 4.69 | 0 | 715 | 1 | 11.9 | 0 | 0 |
| biqmac_ising | backend_precrush | 12 | 4.63 | 0.988 | 4.63 | 0 | 199 | 0.279 | 99 | 0 | 0 |
| biqmac_ising | backend+odd_cycle_classical | 12 | 8.51 | 1.81 | 3.6 | 5.36 | 72.6 | 0.102 | 99.3 | 905 | 171 |
| biqmac_ising | backend+odd_cycle_two_case | 12 | 3.32 | 0.708 | 1.91 | 1.62 | 20.1 | 0.0281 | 99.7 | 1,486 | 274 |
| biqmac_sparse | backend | 17 | 85.3 | 1 | 85.3 | 0 | 7,398 | 1 | 1.33 | 0 | 0 |
| biqmac_sparse | backend_precrush | 17 | 99.5 | 1.17 | 99.5 | 0 | 7,524 | 1.02 | 32.4 | 0 | 0 |
| biqmac_sparse | backend+odd_cycle_classical | 17 | 27.4 | 0.321 | 21.1 | 3.99 | 334 | 0.0451 | 95.1 | 3,477 | 566 |
| biqmac_sparse | backend+odd_cycle_two_case | 17 | 22.2 | 0.26 | 20.1 | 1.47 | 402 | 0.0544 | 95.1 | 3,881 | 568 |
| miplib_maxcut | backend | 6 | 1.3 | 1 | 1.3 | 0 | 8.54 | 1 | 84.3 | 0 | 0 |
| miplib_maxcut | backend_precrush | 6 | 1.33 | 1.02 | 1.33 | 0 | 10.8 | 1.26 | 82.7 | 0 | 0 |
| miplib_maxcut | backend+odd_cycle_classical | 6 | 4.38 | 3.36 | 1.67 | 6.12 | 2.61 | 0.306 | 99.8 | 1,024 | 303 |
| miplib_maxcut | backend+odd_cycle_two_case | 6 | 2.93 | 2.25 | 1.91 | 2.05 | 5.33 | 0.624 | 99.3 | 447 | 161 |

Ratio of sgm times, row strategy over column strategy:

|  | backend | backend_precrush | backend+odd_cycle_classical | backend+odd_cycle_two_case |
|---|---|---|---|---|
| backend | 1 | 0.926 | 1.26 | 2 |
| backend_precrush | 1.08 | 1 | 1.36 | 2.16 |
| backend+odd_cycle_classical | 0.792 | 0.734 | 1 | 1.59 |
| backend+odd_cycle_two_case | 0.499 | 0.462 | 0.63 | 1 |

## Timeouts

| strategy | family | runs | mean final gap (%) | mean separation (s) |
|---|---|---|---|---|
| backend | biqmac_sparse | 1 | 2.33 | 0 |
| backend | miplib_maxcut | 2 | 0.656 | 0 |
| backend_precrush | biqmac_sparse | 1 | 3.97 | 0 |
| backend_precrush | miplib_maxcut | 2 | 1.31 | 0 |
| backend+odd_cycle_classical | miplib_maxcut | 2 | 1.23 | 12.4 |
| backend+odd_cycle_two_case | miplib_maxcut | 1 | 1.64 | 3.26 |

## Gurobi parameters that differ from the baseline

| strategy | difference |
|---|---|
| backend | none |
| backend_precrush | PreCrush: Gurobi default → 1 |
| backend+odd_cycle_classical | PreCrush: Gurobi default → 1 |
| backend+odd_cycle_two_case | PreCrush: Gurobi default → 1 |

## Problems

* `t2g20_6666` / `backend_precrush` / `default` / seed 0: **wrong**
* `t2g20_6666` / `backend` / `default` / seed 1: **wrong**
* `t2g20_6666` / `backend_precrush` / `default` / seed 1: **wrong**
* `t2g20_6666` / `backend` / `default` / seed 2: **wrong**
* `t2g20_6666` / `backend_precrush` / `default` / seed 2: **wrong**
* `t2g20_6666` / `backend+odd_cycle_classical` / `default` / seed 0: **wrong**
* `t2g20_6666` / `backend+odd_cycle_two_case` / `default` / seed 0: **wrong**
* `t2g20_6666` / `backend+odd_cycle_classical` / `default` / seed 1: **wrong**
* `t2g20_6666` / `backend+odd_cycle_two_case` / `default` / seed 1: **wrong**
* `t2g20_6666` / `backend+odd_cycle_classical` / `default` / seed 2: **wrong**
* `t2g20_6666` / `backend+odd_cycle_two_case` / `default` / seed 2: **wrong**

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
