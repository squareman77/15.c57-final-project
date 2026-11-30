# maxcut_odd_cycle: replay on recorded root LP points

* 3592 distinct root LP points from 12 instances; times are the best of 2 runs per point
* strongest violation: all strategies agree within 1e-09 on **3592 of 3592** points (largest difference 6.57e-14). Strategies that separate one inequality family exactly must agree everywhere.

## All points

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | backend+odd_cycle_classical | 3592 | 3574 | 213 | 1 | 1 | 16.8 | 322 | 202,431 | – | – | – | – |
| all | backend+odd_cycle_two_case | 3592 | 3574 | 75 | 0.352 | 0.446 | 119 | 149 | 77,077 | 82.3 | 66.5 | 54,704 | 22,373 |
| all | two_case_no_flips | 3592 | 3574 | 77 | 0.362 | 0.458 | 120 | 152 | 79,309 | 85.5 | 66.5 | 56,936 | 22,373 |

## By family

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gnm_d5_signed | backend+odd_cycle_classical | 798 | 792 | 23.5 | 1 | 1 | 15.3 | 116 | 16,063 | – | – | – | – |
| gnm_d5_signed | backend+odd_cycle_two_case | 798 | 792 | 11.5 | 0.491 | 0.49 | 117 | 78.4 | 9,311 | 32.6 | 45.7 | 4,461 | 4,850 |
| gnm_d5_signed | two_case_no_flips | 798 | 792 | 12 | 0.508 | 0.507 | 118 | 81.1 | 9,664 | 35.4 | 45.7 | 4,814 | 4,850 |
| regular_d4 | backend+odd_cycle_classical | 874 | 868 | 70.7 | 1 | 1 | 18.2 | 200 | 48,939 | – | – | – | – |
| regular_d4 | backend+odd_cycle_two_case | 874 | 868 | 29.7 | 0.42 | 0.414 | 128 | 126 | 25,866 | 50.2 | 76.2 | 12,243 | 13,623 |
| regular_d4 | two_case_no_flips | 874 | 868 | 30.4 | 0.429 | 0.422 | 129 | 129 | 26,394 | 52.5 | 76.2 | 12,771 | 13,623 |
| regular_d6 | backend+odd_cycle_classical | 1048 | 1042 | 21.9 | 1 | 1 | 19.5 | 100 | 13,367 | – | – | – | – |
| regular_d6 | backend+odd_cycle_two_case | 1048 | 1042 | 12.4 | 0.565 | 0.574 | 116 | 90.3 | 9,357 | 36 | 54.3 | 4,777 | 4,580 |
| regular_d6 | two_case_no_flips | 1048 | 1042 | 12.6 | 0.578 | 0.586 | 117 | 92.5 | 9,626 | 38.2 | 54.3 | 5,046 | 4,580 |
| torus_30x30 | backend+odd_cycle_classical | 872 | 872 | 758 | 1 | 1 | 13.7 | 900 | 754,052 | – | – | – | – |
| torus_30x30 | backend+odd_cycle_two_case | 872 | 872 | 254 | 0.335 | 0.326 | 117 | 306 | 271,809 | 216 | 90.4 | 203,245 | 68,564 |
| torus_30x30 | two_case_no_flips | 872 | 872 | 261 | 0.344 | 0.335 | 117 | 312 | 279,827 | 221 | 90.4 | 211,263 | 68,564 |

## By point source

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| callback | backend+odd_cycle_classical | 1934 | 1934 | 251 | 1 | 1 | 18.5 | 326 | 216,642 | – | – | – | – |
| callback | backend+odd_cycle_two_case | 1934 | 1934 | 87.6 | 0.349 | 0.441 | 150 | 162 | 87,119 | 72.1 | 90.3 | 50,126 | 36,993 |
| callback | two_case_no_flips | 1934 | 1934 | 90.4 | 0.36 | 0.454 | 150 | 166 | 90,090 | 75.8 | 90.3 | 53,097 | 36,993 |
| lp_rounds | backend+odd_cycle_classical | 1658 | 1640 | 169 | 1 | 1 | 14.9 | 318 | 185,855 | – | – | – | – |
| lp_rounds | backend+odd_cycle_two_case | 1658 | 1640 | 60.3 | 0.357 | 0.451 | 84.1 | 133 | 65,364 | 94.3 | 38.7 | 60,044 | 5,320 |
| lp_rounds | two_case_no_flips | 1658 | 1640 | 61.5 | 0.364 | 0.462 | 84.6 | 136 | 66,734 | 96.9 | 38.7 | 61,414 | 5,320 |

## By outcome

| points | strategy | n | with a violated cut | ms per point | time vs backend+odd_cycle_classical | geo-mean ratio | cuts per point | sources per point | settled per point | sources_a per point | sources_b per point | settled_a per point | settled_b per point |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| some strategy finds a violated cut | backend+odd_cycle_classical | 3574 | 3574 | 214 | 1 | 1 | 16.9 | 323 | 203,326 | – | – | – | – |
| some strategy finds a violated cut | backend+odd_cycle_two_case | 3574 | 3574 | 75.3 | 0.352 | 0.451 | 120 | 149 | 77,449 | 82.7 | 66.7 | 54,968 | 22,481 |
| some strategy finds a violated cut | two_case_no_flips | 3574 | 3574 | 77.4 | 0.362 | 0.463 | 120 | 153 | 79,692 | 85.9 | 66.7 | 57,211 | 22,481 |
| none does | backend+odd_cycle_classical | 18 | 0 | 24.3 | 1 | 1 | 0 | 138 | 24,786 | – | – | – | – |
| none does | backend+odd_cycle_two_case | 18 | 0 | 3.55 | 0.146 | 0.0411 | 0 | 30.9 | 3,206 | 10.8 | 20.1 | 2,243 | 964 |
| none does | two_case_no_flips | 18 | 0 | 3.57 | 0.147 | 0.0377 | 0 | 31.2 | 3,267 | 11.1 | 20.1 | 2,303 | 964 |

*time vs backend+odd_cycle_classical*: ratio of total times; *geo-mean ratio*: geometric mean of the per-point ratios. *callback*: points from Gurobi's root node; *lp_rounds*: points from manual rounds on the plain LP relaxation. Other columns are counters published by the generators (`last_stats`).
