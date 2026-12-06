# odd_cycle_maxcut: replay on recorded root LP points

* 4722 distinct root LP points from 13 instances; times are the best of 2 runs per point
* strongest violation: all strategies agree within 1e-09 on **4722 of 4722** points (largest difference 2.63e-13). Strategies that separate one inequality family exactly must agree everywhere.

## All points

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | backend+odd_cycle_classical | 4722 | 4711 | 64.9 | 1 | 1 | 25.2 | 206 | 44,023 | – | – | – | – |
| all | backend+odd_cycle_two_case | 4722 | 4711 | 28 | 0.432 | 0.547 | 158 | 105 | 18,071 | 57.3 | 47.4 | 12,648 | 5,423 |
| all | two_case_no_flips | 4722 | 4711 | 29.2 | 0.45 | 0.567 | 159 | 109 | 18,996 | 61.5 | 47.4 | 13,572 | 5,423 |

## By family

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| biqmac_ising | backend+odd_cycle_classical | 940 | 940 | 91.7 | 1 | 1 | 14 | 266 | 71,947 | – | – | – | – |
| biqmac_ising | backend+odd_cycle_two_case | 940 | 940 | 40.9 | 0.446 | 0.463 | 163 | 139 | 34,294 | 78.1 | 61 | 21,255 | 13,039 |
| biqmac_ising | two_case_no_flips | 940 | 940 | 42.3 | 0.461 | 0.48 | 163 | 143 | 35,452 | 82.3 | 61 | 22,414 | 13,039 |
| biqmac_sparse | backend+odd_cycle_classical | 2870 | 2859 | 25.6 | 1 | 1 | 24.8 | 94.6 | 12,036 | – | – | – | – |
| biqmac_sparse | backend+odd_cycle_two_case | 2870 | 2859 | 17.8 | 0.696 | 0.705 | 203 | 100 | 10,123 | 42.5 | 58 | 5,471 | 4,652 |
| biqmac_sparse | two_case_no_flips | 2870 | 2859 | 18.4 | 0.718 | 0.725 | 204 | 104 | 10,506 | 45.8 | 58 | 5,854 | 4,652 |
| miplib_maxcut | backend+odd_cycle_classical | 912 | 912 | 161 | 1 | 1 | 37.7 | 495 | 115,901 | – | – | – | – |
| miplib_maxcut | backend+odd_cycle_two_case | 912 | 912 | 46.8 | 0.291 | 0.293 | 12.6 | 82.4 | 26,361 | 82.4 | 0 | 26,361 | 0 |
| miplib_maxcut | two_case_no_flips | 912 | 912 | 49.9 | 0.31 | 0.31 | 13.2 | 89.7 | 28,748 | 89.7 | 0 | 28,748 | 0 |

## By point source

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| callback | backend+odd_cycle_classical | 2750 | 2750 | 65.4 | 1 | 1 | 25.6 | 180 | 40,834 | – | – | – | – |
| callback | backend+odd_cycle_two_case | 2750 | 2750 | 28.2 | 0.432 | 0.561 | 188 | 107 | 17,544 | 48.4 | 59 | 10,625 | 6,918 |
| callback | two_case_no_flips | 2750 | 2750 | 29.1 | 0.445 | 0.578 | 188 | 111 | 18,157 | 51.8 | 59 | 11,239 | 6,918 |
| lp_rounds | backend+odd_cycle_classical | 1972 | 1961 | 64.1 | 1 | 1 | 24.5 | 242 | 48,469 | – | – | – | – |
| lp_rounds | backend+odd_cycle_two_case | 1972 | 1961 | 27.7 | 0.432 | 0.528 | 117 | 101 | 18,807 | 69.7 | 31.1 | 15,469 | 3,338 |
| lp_rounds | two_case_no_flips | 1972 | 1961 | 29.4 | 0.459 | 0.553 | 117 | 106 | 20,164 | 75.1 | 31.1 | 16,827 | 3,338 |

## By outcome

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| some strategy finds a violated cut | backend+odd_cycle_classical | 4711 | 4711 | 64.9 | 1 | 1 | 25.2 | 206 | 44,088 | – | – | – | – |
| some strategy finds a violated cut | backend+odd_cycle_two_case | 4711 | 4711 | 28 | 0.432 | 0.548 | 158 | 105 | 18,092 | 57.3 | 47.4 | 12,661 | 5,431 |
| some strategy finds a violated cut | two_case_no_flips | 4711 | 4711 | 29.2 | 0.45 | 0.568 | 159 | 109 | 19,018 | 61.6 | 47.4 | 13,587 | 5,431 |
| none does | backend+odd_cycle_classical | 11 | 0 | 28.4 | 1 | 1 | 0 | 92.7 | 16,137 | – | – | – | – |
| none does | backend+odd_cycle_two_case | 11 | 0 | 11.7 | 0.411 | 0.272 | 0 | 88.3 | 8,973 | 36.5 | 51.7 | 7,024 | 1,949 |
| none does | two_case_no_flips | 11 | 0 | 11.9 | 0.418 | 0.269 | 0 | 89.6 | 9,222 | 37.9 | 51.7 | 7,274 | 1,949 |

*time vs backend+odd_cycle_classical*: ratio of total times; *geo-mean ratio*: geometric mean of the per-point ratios. *callback*: points from Gurobi's root node; *lp_rounds*: points from manual rounds on the plain LP relaxation. Other columns are counters published by the generators (`last_stats`).
