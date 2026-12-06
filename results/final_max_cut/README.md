# Final results: Max-Cut (Biq Mac Library and MIPLIB)

The odd-cycle experiment of `configs/odd_cycle_maxcut.toml`: four strategies on 13 Max-Cut
instances with seeds 0, 1 and 2 (39 runs per strategy, 156 in total). No run ended in an error.

Settings shared by every run: 600 s time limit, 1 thread, MIPGap 1e-4, Gurobi 13.0.3,
AMD EPYC 9474F. At most 50 cuts are kept per call of a separator.

## Files

* `final_table.csv`: one row per strategy and instance group (`all` and each of the three
  groups), with the settings of the strategy and its performance.
* `per_instance.csv`: one row per instance, with solved counts and average time per strategy.
* `all_runs.csv`: the 156 individual runs with every recorded field.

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

## Results, all 13 instances

| strategy | solved (of 39) | hit time limit | avg time (s) | time vs `backend` | time vs `backend_precrush` |
|---|---|---|---|---|---|
| `backend+odd_cycle_two_case` | 38 | 1 | 12.7 | 0.507 | 0.473 |
| `backend+odd_cycle_classical` | 37 | 2 | 20.0 | 0.799 | 0.746 |
| `backend` | 36 | 3 | 25.1 | 1 | 0.933 |
| `backend_precrush` | 36 | 3 | 26.9 | 1.07 | 1 |

## Results by instance group: avg time (s), solved runs in brackets

| group | instances | `backend` | `backend_precrush` | classical | two-case |
|---|---|---|---|---|---|
| `biqmac_sparse`: Biq Mac random graphs, 80-100 vertices, density 0.1 | 6 | 95.1 (17/18) | 110 (17/18) | 32.2 (18/18) | 24.8 (18/18) |
| `biqmac_ising`: Biq Mac toroidal-grid spin glasses, 20x20 and 6x6x6 | 4 | 4.69 (12/12) | 4.63 (12/12) | 8.51 (12/12) | 3.32 (12/12) |
| `miplib_maxcut`: toll-like, tanglegram6, tanglegram4 | 3 | 13.6 (7/9) | 13.8 (7/9) | 23.3 (7/9) | 17.0 (8/9) |

## Replay: the two separators on identical LP points

On 4,722 root LP points recorded from the 13 instances, both separators found the same
strongest violation on every point (largest difference 2.6e-13). The two-case separator took
28.0 ms per point, the classical one 64.9 ms.

## Findings

1. With the two-case odd-cycle cuts Gurobi is about twice as fast as without them (12.7 s vs
   25.1 s) and solves two more runs.
2. Two-case beats classical overall and in every group; the same cuts are found faster.
3. The gain is largest on the sparse random graphs (about 3.8x faster than `backend`). On the
   Ising grids two-case is about 30% faster and classical is slower than `backend`.
4. On the MIPLIB group `backend` is faster on average, because the two tanglegram instances are
   easy and separation is overhead there. On `toll-like` two-case solved 2 of 3 seeds, every
   other strategy 1 of 3.
5. PreCrush alone costs about 7% on these instances.

## Notes

* **avg time, avg nodes**: shifted geometric mean over runs (shift 1 s for time, 10 for
  nodes). Runs that hit the limit count as 600 s.
* **time spent finding cuts**: mean over runs of the share of run time inside our cut code.
* The `wrong` column of `all_runs.csv` flags 11 runs on `t2g20_6666`. They are not wrong: the
  reference value is taken from `backend` seed 0, which stopped at 29,288,384 inside the
  allowed 1e-4 gap, while the other 11 runs found the better value 29,290,570.
* The run was split over two Slurm jobs (the two cut-free strategies, the two odd-cycle
  strategies) on one node, and the run records were concatenated.
