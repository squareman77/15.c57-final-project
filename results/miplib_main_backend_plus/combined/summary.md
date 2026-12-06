# miplib_main_backend_plus

aggregation_mir and conflict_clique added on top of Gurobi's own cuts and presolve, on the 30 shared MIPLIB instances, shared settings.

* results: `results/miplib_main_backend_plus/combined`
* runs: 450 on 30 instances, seeds [0, 1, 2], time limit 600 s
* baseline: `backend`, reference: `backend`
* solver: gurobi 13.0.3, commit 13b2bd13b1

## Overview

| strategy | runs | optimal | time limit | errors | wrong | sgm time (s) | time vs baseline | sgm nodes | nodes vs baseline | sgm work | root gap closed (%) | cuts added | sep share (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| backend | 90 | 63 | 27 | 0 | 0 | 106 | 1 | 32,203 | 1 | 140 | 35.5 | 0 | 0 |
| backend_precrush | 90 | 60 | 30 | 0 | 0 | 104 | 0.977 | 31,041 | 0.964 | 146 | 35.7 | 0 | 0 |
| backend+aggregation_mir | 90 | 65 | 25 | 0 | 0 | 99.9 | 0.941 | 30,537 | 0.948 | 140 | 35.6 | 10 | 0.156 |
| backend+conflict_clique | 90 | 61 | 29 | 0 | 0 | 124 | 1.17 | 30,337 | 0.942 | 144 | 36.1 | 27.7 | 6.36 |
| backend+aggregation_mir+conflict_clique | 90 | 61 | 29 | 0 | 0 | 130 | 1.23 | 30,809 | 0.957 | 150 | 36 | 37.8 | 6.2 |

## By family: sgm time (s)

| strategy | borderline | easy | unsolvable |
|---|---|---|---|
| backend | 101 | 20.6 | 559 |
| backend_precrush | 108 | 17.2 | 578 |
| backend+aggregation_mir | 94.9 | 18.4 | 553 |
| backend+conflict_clique | 131 | 24.1 | 587 |
| backend+aggregation_mir+conflict_clique | 132 | 28 | 586 |

## By family: mean root gap closed (%)

| strategy | borderline | easy | unsolvable |
|---|---|---|---|
| backend | 36 | 16.7 | 54 |
| backend_precrush | 36 | 16.7 | 54.2 |
| backend+aggregation_mir | 36.1 | 16.7 | 53.9 |
| backend+conflict_clique | 36 | 18 | 54.2 |
| backend+aggregation_mir+conflict_clique | 36 | 18 | 53.9 |

## Per instance: sgm time (s) over seeds

Flags: TL = time limit hit, ERR = error, WRONG = disagrees with the proven optimum.

| instance | best known | backend | backend_precrush | backend+aggregation_mir | backend+conflict_clique | backend+aggregation_mir+conflict_clique |
|---|---|---|---|---|---|---|
| binkar10_1 | 6,742 | 5.17 | 4.25 | 4.87 | 5.77 | 5.88 |
| bnatt400 | 1 | 142.12 | 600.00 TL | 133.69 | 580.09 TL | 583.96 TL |
| csched007 | 351 | 210.96 | 174.16 | 197.28 | 193.40 | 192.28 |
| gen-ip002 | -4,784 | 396.11 | 373.10 | 379.47 | 474.94 | 493.33 |
| icir97_tension | 6,375 | 147.27 | 123.40 | 135.23 | 149.45 | 132.68 |
| mas74 | 11,801 | 184.58 | 177.29 | 175.06 | 293.03 | 296.63 |
| neos5 | 15 | 74.71 | 89.68 | 70.73 | 97.67 | 97.86 |
| rocI-4-11 | -6,020,203 | 157.47 | 153.38 | 142.33 | 225.12 | 226.10 |
| rococoC10-001000 | 11,460 | 96.60 | 91.09 | 90.78 | 101.92 | 103.36 |
| timtab1 | 764,772 | 49.82 | 40.62 | 47.86 | 43.31 | 47.92 |
| air05 | 26,374 | 5.43 | 4.85 | 5.17 | 8.32 | 8.55 |
| eil33-2 | 934 | 7.30 | 6.32 | 7.05 | 29.78 | 31.22 |
| glass4 | 1,200,012,600 | 121.83 | 36.65 | 41.66 | 50.11 | 132.52 |
| graphdraw-domain | 19,686 | 155.10 | 133.01 | 145.66 | 153.26 | 152.13 |
| neos-5107597-kakapo | 3,645 | 43.68 | 45.89 | 39.23 | 53.30 | 52.86 |
| ns1208400 | 2 | 3.75 | 3.58 | 3.79 | 4.16 | 4.40 |
| pk1 | 11 | 21.97 | 23.51 | 25.31 | 30.26 | 32.83 |
| qap10 | 340 | 17.44 | 16.21 | 21.25 | 16.23 | 21.39 |
| rmatr100-p10 | 423 | 12.31 | 11.59 | 11.60 | 12.91 | 13.40 |
| sct2 | -231 | 16.95 | 14.80 | 15.87 | 19.69 | 20.24 |
| 50v-10 | 3,312 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| assign1-5-8 | 212 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| cost266-UUE | 25,151,917 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| ic97_potential | 3,942 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| lotsize | 1,480,195 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| neos-3627168-kasai | 988,586 | 355.13 TL | 520.64 TL | 330.26 TL | 575.38 TL | 575.12 TL |
| neos-4954672-berkel | 2,612,710 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| ran14x18-disj-8 | 3,712 | 502.47 TL | 477.46 TL | 482.53 TL | 499.91 TL | 492.90 TL |
| reblock115 | -36,800,603 | 600.00 TL | 600.00 TL | 594.84 TL | 600.00 TL | 600.00 TL |
| seymour | 423 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |

## Jointly solved runs

Every strategy proved optimality on **59 of 90** instance × seed pairs. Only those pairs are compared here.

| family | strategy | pairs | sgm time (s) | time vs baseline | sgm time without separation (s) | mean separation (s) | sgm nodes | nodes vs baseline | root gap closed (%) | cuts generated | user cuts applied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | backend | 59 | 46.6 | 1 | 46.6 | 0 | 18,102 | 1 | 28.2 | 0 | 0 |
| all | backend_precrush | 59 | 40.9 | 0.879 | 40.9 | 0 | 15,788 | 0.872 | 28.3 | 0 | 0 |
| all | backend+aggregation_mir | 59 | 42.7 | 0.916 | 42.6 | 0.0706 | 16,119 | 0.89 | 28.3 | 13.1 | 0 |
| all | backend+conflict_clique | 59 | 53.8 | 1.16 | 49.2 | 11 | 16,104 | 0.89 | 28.9 | 164 | 42.3 |
| all | backend+aggregation_mir+conflict_clique | 59 | 58.2 | 1.25 | 53.3 | 11.5 | 16,758 | 0.926 | 28.9 | 177 | 42.3 |
| borderline | backend | 27 | 97.2 | 1 | 97.2 | 0 | 88,058 | 1 | 40 | 0 | 0 |
| borderline | backend_precrush | 27 | 89.6 | 0.921 | 89.6 | 0 | 85,468 | 0.971 | 40 | 0 | 0 |
| borderline | backend+aggregation_mir | 27 | 91.4 | 0.94 | 91.3 | 0.0788 | 88,611 | 1.01 | 40.1 | 5.33 | 0 |
| borderline | backend+conflict_clique | 27 | 111 | 1.14 | 103 | 18.3 | 85,468 | 0.971 | 40 | 0 | 0 |
| borderline | backend+aggregation_mir+conflict_clique | 27 | 112 | 1.15 | 104 | 17.9 | 84,768 | 0.963 | 40 | 5.33 | 0 |
| easy | backend | 30 | 20.6 | 1 | 20.6 | 0 | 3,607 | 1 | 16.7 | 0 | 0 |
| easy | backend_precrush | 30 | 17.2 | 0.834 | 17.2 | 0 | 2,824 | 0.783 | 16.7 | 0 | 0 |
| easy | backend+aggregation_mir | 30 | 18.4 | 0.892 | 18.3 | 0.0669 | 2,853 | 0.791 | 16.7 | 21 | 0 |
| easy | backend+conflict_clique | 30 | 24.1 | 1.17 | 21.6 | 4.18 | 2,937 | 0.814 | 18 | 323 | 83.2 |
| easy | backend+aggregation_mir+conflict_clique | 30 | 28 | 1.36 | 25.2 | 5.47 | 3,200 | 0.887 | 18 | 344 | 83.2 |
| unsolvable | backend | 2 | 378 | 1 | 378 | 0 | 301,906 | 1 | 43.5 | 0 | 0 |
| unsolvable | backend_precrush | 2 | 362 | 0.957 | 362 | 0 | 310,858 | 1.03 | 43.5 | 0 | 0 |
| unsolvable | backend+aggregation_mir | 2 | 346 | 0.916 | 346 | 0.0154 | 301,906 | 1 | 43.5 | 0 | 0 |
| unsolvable | backend+conflict_clique | 2 | 429 | 1.14 | 416 | 14.3 | 310,858 | 1.03 | 43.5 | 0 | 0 |
| unsolvable | backend+aggregation_mir+conflict_clique | 2 | 430 | 1.14 | 418 | 14.1 | 310,858 | 1.03 | 43.5 | 0 | 0 |

Ratio of sgm times, row strategy over column strategy:

|  | backend | backend_precrush | backend+aggregation_mir | backend+conflict_clique | backend+aggregation_mir+conflict_clique |
|---|---|---|---|---|---|
| backend | 1 | 1.14 | 1.09 | 0.866 | 0.8 |
| backend_precrush | 0.879 | 1 | 0.959 | 0.761 | 0.703 |
| backend+aggregation_mir | 0.916 | 1.04 | 1 | 0.793 | 0.733 |
| backend+conflict_clique | 1.16 | 1.31 | 1.26 | 1 | 0.924 |
| backend+aggregation_mir+conflict_clique | 1.25 | 1.42 | 1.37 | 1.08 | 1 |

## Timeouts

| strategy | family | runs | mean final gap (%) | mean separation (s) |
|---|---|---|---|---|
| backend | unsolvable | 27 | 1.36 | 0 |
| backend_precrush | borderline | 3 | 100 | 0 |
| backend_precrush | unsolvable | 27 | 1.2 | 0 |
| backend+aggregation_mir | unsolvable | 25 | 1.42 | 0.0205 |
| backend+conflict_clique | borderline | 2 | – | 7.16 |
| backend+conflict_clique | unsolvable | 27 | 1.29 | 20.4 |
| backend+aggregation_mir+conflict_clique | borderline | 2 | – | 6.9 |
| backend+aggregation_mir+conflict_clique | unsolvable | 27 | 1.29 | 19.4 |

## Gurobi parameters that differ from the baseline

| strategy | difference |
|---|---|
| backend | none |
| backend_precrush | PreCrush: Gurobi default → 1 |
| backend+aggregation_mir | none |
| backend+conflict_clique | PreCrush: Gurobi default → 1 |
| backend+aggregation_mir+conflict_clique | PreCrush: Gurobi default → 1 |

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
