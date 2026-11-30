# miplib_main_approaches

Team approaches (aggregation_mir, conflict_clique) against the baselines on the 30 shared MIPLIB instances, shared settings.

* results: `results/miplib_main_approaches/combined`
* runs: 630 on 30 instances, seeds [0, 1, 2], time limit 600 s
* baseline: `none`, reference: `backend`
* solver: gurobi 13.0.3, commit d36525b17e

## Overview

| strategy | runs | optimal | time limit | errors | wrong | sgm time (s) | time vs baseline | sgm nodes | nodes vs baseline | sgm work | root gap closed (%) | cuts added | sep share (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| backend | 90 | 63 | 27 | 0 | 0 | 106 | 0.641 | 32,203 | 0.214 | 140 | 35.5 | 0 | 0 |
| none | 90 | 53 | 37 | 0 | 0 | 166 | 1 | 150,300 | 1 | 220 | 0.858 | 0 | 0 |
| gmi | 90 | 39 | 51 | 0 | 0 | 304 | 1.84 | 56,361 | 0.375 | 505 | 12.6 | 388 | 2.03 |
| cover | 90 | 40 | 50 | 0 | 0 | 272 | 1.64 | 78,874 | 0.525 | 129 | 1.11 | 256 | 40.2 |
| gmi+cover | 90 | 30 | 60 | 0 | 0 | 379 | 2.29 | 42,238 | 0.281 | 405 | 12.6 | 632 | 24.7 |
| aggregation_mir | 90 | 53 | 37 | 0 | 0 | 179 | 1.08 | 153,234 | 1.02 | 229 | 1.01 | 10 | 0.112 |
| conflict_clique | 90 | 49 | 41 | 0 | 0 | 210 | 1.27 | 114,064 | 0.759 | 171 | 1.05 | 37.7 | 12.7 |

## By family: sgm time (s)

| strategy | borderline | easy | unsolvable |
|---|---|---|---|
| backend | 101 | 20.6 | 559 |
| none | 298 | 24.7 | 600 |
| gmi | 421 | 111 | 600 |
| cover | 451 | 74.1 | 600 |
| gmi+cover | 558 | 163 | 600 |
| aggregation_mir | 334 | 27.9 | 600 |
| conflict_clique | 401 | 37.9 | 600 |

## By family: mean root gap closed (%)

| strategy | borderline | easy | unsolvable |
|---|---|---|---|
| backend | 36 | 16.7 | 54 |
| none | 0.297 | 0 | 2.28 |
| gmi | 11.6 | 8.73 | 17.6 |
| cover | 1.07 | 0 | 2.28 |
| gmi+cover | 11.6 | 8.73 | 17.6 |
| aggregation_mir | 0.766 | 3.57e-06 | 2.28 |
| conflict_clique | 0.297 | 0.576 | 2.28 |

## Per instance: sgm time (s) over seeds

Flags: TL = time limit hit, ERR = error, WRONG = disagrees with the proven optimum.

| instance | best known | backend | none | gmi | cover | gmi+cover | aggregation_mir | conflict_clique |
|---|---|---|---|---|---|---|---|---|
| binkar10_1 | 6,742 | 5.17 | 318.34 | 600.01 TL | 309.01 | 600.01 TL | 320.70 | 520.07 TL |
| bnatt400 | 1 | 142.12 | 261.00 | 272.85 | 600.03 TL | 600.05 TL | 266.32 | 334.67 |
| csched007 | 351 | 210.96 | 600.00 TL | 600.02 TL | 600.00 TL | 600.02 TL | 600.00 TL | 600.00 TL |
| gen-ip002 | -4,784 | 396.11 | 358.38 | 600.00 TL | 403.70 | 600.00 TL | 366.17 | 475.38 |
| icir97_tension | 6,375 | 147.27 | 137.85 | 252.64 | 211.05 | 317.26 TL | 347.34 | 246.15 |
| mas74 | 11,801 | 184.58 | 178.02 | 600.00 TL | 310.37 | 600.00 TL | 182.62 | 285.68 |
| neos5 | 15 | 74.71 | 411.44 | 600.00 TL | 600.01 TL | 600.00 TL | 420.57 | 536.97 TL |
| rocI-4-11 | -6,020,203 | 157.47 | 88.54 | 90.97 | 546.87 TL | 551.07 TL | 96.75 | 159.66 |
| rococoC10-001000 | 11,460 | 96.60 | 580.30 TL | 600.02 TL | 600.00 TL | 600.03 TL | 587.18 TL | 600.00 TL |
| timtab1 | 764,772 | 49.82 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| air05 | 26,374 | 5.43 | 13.76 | 135.54 | 51.87 | 187.49 | 14.46 | 12.47 |
| eil33-2 | 934 | 7.30 | 6.53 | 176.89 | 117.98 | 287.98 | 6.71 | 39.44 |
| glass4 | 1,200,012,600 | 121.83 | 56.68 | 82.43 | 234.11 | 213.43 | 97.79 | 123.93 |
| graphdraw-domain | 19,686 | 155.10 | 101.04 | 249.86 | 600.00 TL | 600.00 TL | 102.62 | 169.40 |
| neos-5107597-kakapo | 3,645 | 43.68 | 51.51 | 50.89 | 60.22 | 57.03 | 55.00 | 71.02 |
| ns1208400 | 2 | 3.75 | 23.83 | 151.42 | 69.89 | 295.12 | 24.78 | 26.66 |
| pk1 | 11 | 21.97 | 22.18 | 67.17 | 25.85 | 70.83 | 22.63 | 29.80 |
| qap10 | 340 | 17.44 | 11.10 | 222.15 | 11.63 | 229.29 | 16.29 | 11.56 |
| rmatr100-p10 | 423 | 12.31 | 17.92 | 18.03 | 20.75 | 20.46 | 18.96 | 21.25 |
| sct2 | -231 | 16.95 | 26.96 | 259.78 | 199.55 | 319.19 | 27.75 | 38.65 |
| 50v-10 | 3,312 | 600.00 TL | 600.00 TL | 600.01 TL | 600.00 TL | 600.01 TL | 600.00 TL | 600.00 TL |
| assign1-5-8 | 212 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| cost266-UUE | 25,162,226 | 600.00 TL | 600.00 TL | 600.01 TL | 600.00 TL | 600.04 TL | 600.00 TL | 600.00 TL |
| ic97_potential | 3,942 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| lotsize | 1,480,195 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| neos-3627168-kasai | 988,586 | 355.13 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| neos-4954672-berkel | 2,612,710 | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL | 600.00 TL |
| ran14x18-disj-8 | 3,712 | 502.47 TL | 600.00 TL | 600.00 TL | 600.01 TL | 600.01 TL | 600.00 TL | 600.00 TL |
| reblock115 | -36,800,603 | 600.00 TL | 600.00 TL | 600.01 TL | 600.02 TL | 600.03 TL | 600.00 TL | 600.00 TL |
| seymour | 423 | 600.00 TL | 600.00 TL | 600.01 TL | 600.02 TL | 600.08 TL | 600.00 TL | 600.00 TL |

## Jointly solved runs

Every strategy proved optimality on **30 of 90** instance × seed pairs. Only those pairs are compared here.

| family | strategy | pairs | sgm time (s) | time vs baseline | sgm time without separation (s) | mean separation (s) | sgm nodes | nodes vs baseline | root gap closed (%) | cuts generated | user cuts applied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | backend | 30 | 20.4 | 0.814 | 20.4 | 0 | 3,275 | 0.503 | 21.1 | 0 | 0 |
| all | none | 30 | 25 | 1 | 25 | 0 | 6,507 | 1 | 0.02 | 0 | 0 |
| all | gmi | 30 | 103 | 4.11 | 97.3 | 9.35 | 6,116 | 0.94 | 8.75 | 328 | 0 |
| all | cover | 30 | 69.1 | 2.76 | 33.7 | 65.8 | 6,517 | 1 | 0.02 | 1,572 | 420 |
| all | gmi+cover | 30 | 151 | 6.04 | 111 | 66.3 | 5,585 | 0.858 | 8.75 | 1,148 | 154 |
| all | aggregation_mir | 30 | 30.4 | 1.22 | 30.3 | 0.0698 | 6,958 | 1.07 | 0.02 | 21.5 | 0 |
| all | conflict_clique | 30 | 38.5 | 1.54 | 33.3 | 10.7 | 6,157 | 0.946 | 0.596 | 431 | 113 |
| borderline | backend | 3 | 140 | 1.23 | 140 | 0 | 37,251 | 0.495 | 49.4 | 0 | 0 |
| borderline | none | 3 | 114 | 1 | 114 | 0 | 75,293 | 1 | 0.2 | 0 | 0 |
| borderline | gmi | 3 | 120 | 1.05 | 118 | 2.72 | 64,959 | 0.863 | 0.2 | 333 | 0 |
| borderline | cover | 3 | 303 | 2.66 | 164 | 128 | 75,293 | 1 | 0.2 | 0 | 0 |
| borderline | gmi+cover | 3 | 291 | 2.56 | 154 | 134 | 64,959 | 0.863 | 0.2 | 333 | 0 |
| borderline | aggregation_mir | 3 | 235 | 2.07 | 235 | 0.0283 | 132,399 | 1.76 | 0.2 | 5.33 | 0 |
| borderline | conflict_clique | 3 | 198 | 1.74 | 173 | 20.6 | 75,293 | 1 | 0.2 | 0 | 0 |
| easy | backend | 27 | 16.3 | 0.775 | 16.3 | 0 | 2,498 | 0.504 | 18 | 0 | 0 |
| easy | none | 27 | 21.1 | 1 | 21.1 | 0 | 4,955 | 1 | 0 | 0 | 0 |
| easy | gmi | 27 | 101 | 4.8 | 95.3 | 10.1 | 4,703 | 0.949 | 9.69 | 327 | 0 |
| easy | cover | 27 | 58.6 | 2.78 | 28.2 | 58.9 | 4,964 | 1 | 0 | 1,747 | 467 |
| easy | gmi+cover | 27 | 141 | 6.67 | 107 | 58.7 | 4,251 | 0.858 | 9.69 | 1,239 | 171 |
| easy | aggregation_mir | 27 | 24.1 | 1.15 | 24 | 0.0744 | 5,014 | 1.01 | 3.97e-06 | 23.3 | 0 |
| easy | conflict_clique | 27 | 32 | 1.52 | 27.6 | 9.59 | 4,660 | 0.94 | 0.64 | 478 | 126 |

Ratio of sgm times, row strategy over column strategy:

|  | backend | none | gmi | cover | gmi+cover | aggregation_mir | conflict_clique |
|---|---|---|---|---|---|---|---|
| backend | 1 | 0.814 | 0.198 | 0.295 | 0.135 | 0.669 | 0.529 |
| none | 1.23 | 1 | 0.243 | 0.362 | 0.165 | 0.822 | 0.65 |
| gmi | 5.05 | 4.11 | 1 | 1.49 | 0.68 | 3.38 | 2.67 |
| cover | 3.39 | 2.76 | 0.672 | 1 | 0.457 | 2.27 | 1.8 |
| gmi+cover | 7.42 | 6.04 | 1.47 | 2.19 | 1 | 4.97 | 3.93 |
| aggregation_mir | 1.49 | 1.22 | 0.296 | 0.44 | 0.201 | 1 | 0.791 |
| conflict_clique | 1.89 | 1.54 | 0.374 | 0.557 | 0.255 | 1.26 | 1 |

## Timeouts

| strategy | family | runs | mean final gap (%) | mean separation (s) |
|---|---|---|---|---|
| backend | unsolvable | 27 | 1.36 | 0 |
| none | borderline | 7 | 15 | 0 |
| none | unsolvable | 30 | 13.9 | 0 |
| gmi | borderline | 21 | 7.29 | 1.3 |
| gmi | unsolvable | 30 | 13.5 | 5.37 |
| cover | borderline | 17 | 14.9 | 305 |
| cover | easy | 3 | 11.1 | 535 |
| cover | unsolvable | 30 | 14.5 | 255 |
| gmi+cover | borderline | 27 | 9.63 | 120 |
| gmi+cover | easy | 3 | 14.1 | 499 |
| gmi+cover | unsolvable | 30 | 13.7 | 154 |
| aggregation_mir | borderline | 7 | 14 | 0.0138 |
| aggregation_mir | unsolvable | 30 | 13.9 | 0.0196 |
| conflict_clique | borderline | 11 | 11.6 | 75.6 |
| conflict_clique | unsolvable | 30 | 14.3 | 81.4 |

## Gurobi parameters that differ from the baseline

| strategy | difference |
|---|---|
| backend | Cuts: 0 → Gurobi default, PreCrush: 1 → Gurobi default, Presolve: 0 → Gurobi default |
| none | none |
| gmi | none |
| cover | none |
| gmi+cover | none |
| aggregation_mir | none |
| conflict_clique | none |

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
