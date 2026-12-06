# Final results: Max-Cut (Biq Mac Library)

Four strategies on ten Max-Cut instances of the Biq Mac Library with seeds 0, 1 and 2 (30 runs
per strategy, 120 in total). No run ended in an error.

Settings shared by every run: 600 s time limit, 1 thread, MIPGap 1e-4, Gurobi 13.0.3,
AMD EPYC 9474F. At most 50 cuts are kept per call of a separator.

## Files

* `final_table.csv`: one row per strategy and instance group (all ten instances, then each of
  the two groups), with the settings of the strategy and its performance.
* `per_instance.csv`: one row per instance, with solved counts and average time per strategy.
* `all_runs.csv`: the 120 individual runs with every recorded field.
* `supplementary_miplib/`: the same three files for the three MIPLIB Max-Cut instances that
  were run alongside. They are not part of the numbers below.

## Strategies and their settings

| strategy | Gurobi's own cuts | Gurobi presolve | PreCrush | our cuts | fair comparison |
|---|---|---|---|---|---|
| `backend` | on | on | off | none | – |
| `backend_precrush` | on | on | on | none | `backend` |
| `backend+odd_cycle_classical` | on | on | on | odd-cycle, classical separator | `backend_precrush` |
| `backend+odd_cycle_two_case` | on | on | on | odd-cycle, two-case separator | `backend_precrush` |

Both odd-cycle strategies hand their cuts to Gurobi during the solve (callback), at the root
node only. Gurobi accepts that only with PreCrush on, which stops presolve from using some of
its reductions. `backend_precrush` is Gurobi with that setting and no cuts of ours, so it
isolates the effect of the cuts; `backend` is Gurobi with default settings.

## Results, all ten instances

| strategy | solved (of 30) | hit time limit | avg time (s) | time vs `backend` | time vs `backend_precrush` |
|---|---|---|---|---|---|
| `backend+odd_cycle_two_case` | 30 | 0 | 11.6 | 0.387 | 0.356 |
| `backend+odd_cycle_classical` | 30 | 0 | 19.1 | 0.637 | 0.586 |
| `backend` | 29 | 1 | 30.0 | 1 | 0.919 |
| `backend_precrush` | 29 | 1 | 32.7 | 1.09 | 1 |

## Results by instance group: avg time (s), solved runs in brackets

| group | instances | `backend` | `backend_precrush` | classical | two-case |
|---|---|---|---|---|---|
| `biqmac_sparse`: random graphs, 80-100 vertices, density 0.1 | 6 | 95.1 (17/18) | 110 (17/18) | 32.2 (18/18) | 24.8 (18/18) |
| `biqmac_ising`: toroidal-grid spin glasses, 20x20 and 6x6x6 | 4 | 4.69 (12/12) | 4.63 (12/12) | 8.51 (12/12) | 3.32 (12/12) |

## Replay: the two separators on identical LP points

On 3,810 root LP points recorded from the ten instances, both separators found the same
strongest violation on every point (largest difference 2.6e-13). The two-case separator took
23.5 ms per point, the classical one 41.9 ms.

## Findings

1. With the two-case odd-cycle cuts Gurobi is about 2.6 times as fast as without them (11.6 s
   vs 30.0 s), and every run is solved.
2. Two-case beats classical overall and in both groups; the same cuts are found faster.
3. The gain is largest on the sparse random graphs (about 3.8x faster than `backend`). On the
   Ising grids two-case is about 30% faster and classical is slower than `backend`.
4. PreCrush alone costs about 9% on these instances.

## Notes

* **avg time, avg nodes**: shifted geometric mean over runs (shift 1 s for time, 10 for
  nodes). Runs that hit the limit count as 600 s.
* **time spent finding cuts**: mean over runs of the share of run time inside our cut code.
* The `wrong` column of `all_runs.csv` flags 11 runs on `t2g20_6666`. They are not wrong: the
  reference value is taken from `backend` seed 0, which stopped at 29,288,384 inside the
  allowed 1e-4 gap, while the other 11 runs found the better value 29,290,570.
* The runs come from `configs/odd_cycle_maxcut.toml`, split over two Slurm jobs (the two
  cut-free strategies, the two odd-cycle strategies) on one node. The full report including
  the MIPLIB instances is `results/odd_cycle_maxcut/combined/summary.md`.
