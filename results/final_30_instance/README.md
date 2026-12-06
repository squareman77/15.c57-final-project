# Final results: 30 MIPLIB instances

Eleven strategies, each run on the same 30 MIPLIB 2017 instances with seeds 0, 1 and 2 (90 runs
per strategy, 990 in total). No run ended in an error and no strategy returned a wrong optimum.

Settings shared by every run: 600 s time limit, 1 thread, MIPGap 1e-4, Gurobi 13.0.3,
AMD EPYC 9474F. Up to 10 rounds of cuts before the solve and at most 50 cuts per round.

## Group B: Gurobi's own cuts and presolve ON

Does a cut add anything to full Gurobi? Sorted by average time.

| strategy | Gurobi's own cuts | Gurobi presolve | PreCrush | when our cuts are added | fair comparison | solved (of 90) | hit time limit | avg time (s) | avg nodes | root gap closed (%) | our cuts added per run | time spent finding cuts (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `backend+aggregation_mir` | on | on | off | before the solve | `backend` | 65 | 25 | 99.9 | 30,537 | 35.6 | 10 | 0.156 |
| `backend_precrush` | on | on | on | no cuts of ours | `backend` | 60 | 30 | 104 | 31,041 | 35.7 | 0 | 0 |
| `backend` | on | on | off | no cuts of ours | - | 63 | 27 | 106 | 32,203 | 35.5 | 0 | 0 |
| `backend+conflict_clique` | on | on | on | during the solve | `backend_precrush` | 61 | 29 | 124 | 30,337 | 36.1 | 27.7 | 6.36 |
| `backend+aggregation_mir+conflict_clique` | on | on | on | before and during | `backend_precrush` | 61 | 29 | 130 | 30,809 | 36.0 | 37.8 | 6.2 |

## Group A: Gurobi's own cuts and presolve OFF

What does each cut do by itself? Sorted by average time.

| strategy | Gurobi's own cuts | Gurobi presolve | PreCrush | when our cuts are added | fair comparison | solved (of 90) | hit time limit | avg time (s) | avg nodes | root gap closed (%) | our cuts added per run | time spent finding cuts (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `none` | off | off | n/a | no cuts of ours | - | 53 | 37 | 166 | 150,300 | 0.858 | 0 | 0 |
| `aggregation_mir` | off | off | n/a | before the solve | `none` | 53 | 37 | 179 | 153,234 | 1.01 | 10 | 0.112 |
| `conflict_clique` | off | off | n/a | during the solve | `none` | 49 | 41 | 210 | 114,064 | 1.05 | 37.7 | 12.7 |
| `cover` | off | off | n/a | during the solve | `none` | 40 | 50 | 272 | 78,874 | 1.11 | 256 | 40.2 |
| `gmi` | off | off | n/a | before the solve | `none` | 39 | 51 | 304 | 56,361 | 12.6 | 388 | 2.03 |
| `gmi+cover` | off | off | n/a | before and during | `none` | 30 | 60 | 379 | 42,238 | 12.6 | 632 | 24.7 |

## How to read the columns

* **Gurobi's own cuts / Gurobi presolve**: the harness switches these on or off together. A
  strategy label containing `backend` has both on; any other label has both off.
* **PreCrush**: a Gurobi setting that stops presolve from using some of its reductions, so that
  cuts handed over during the solve can still be applied. It is needed only when Gurobi presolve
  is on and our cuts are added during the solve. `n/a` means presolve is off, so the setting has
  nothing to act on.
* **when our cuts are added**: "before the solve" means our code runs its own rounds on the LP
  relaxation and adds the cuts to the model before Gurobi starts. "during the solve" means Gurobi
  calls our code from inside its search.
* **fair comparison**: the cut-free strategy with the same Gurobi settings. Compare a row with
  this one to see the effect of the cuts alone.
* **solved**: runs that proved optimality within 600 s.
* **avg time, avg nodes**: shifted geometric mean over the 90 runs (shift 1 s for time, 10 for
  nodes). Runs that hit the limit count as 600 s.
* **root gap closed**: share of the gap between the LP relaxation and the best known solution
  closed at the root, averaged over runs.
* **time spent finding cuts**: share of the run time spent inside our cut code.

## Findings

1. Gurobi's own cuts and presolve are the largest effect: `backend` solves 63 of 90 runs in 106 s
   on average, `none` solves 53 in 166 s.
2. `aggregation_mir` is close to neutral: 8% slower than `none` in group A (same number solved),
   6% faster than `backend` in group B (two more solved). Both differences are small.
3. `conflict_clique` costs time in both groups: 27% slower than `none`, and 19% slower than
   `backend_precrush`.
4. The textbook cuts (`gmi`, `cover`, `gmi+cover`) are slower than no cuts at all.
5. PreCrush alone has almost no effect on average time on these instances (104 s vs 106 s) but
   loses three runs, all on `bnatt400`.

## Sources

The numbers are copied from these reports, which also have per-instance tables:

* `results/miplib_main/combined/summary.md` (`backend`, `none`, `gmi`, `cover`, `gmi+cover`)
* `results/miplib_main_approaches/combined/summary.md` (`aggregation_mir`, `conflict_clique`)
* `results/miplib_main_backend_plus/combined/summary.md` (the other four group B rows)

The `backend` and `none` rows are one set of 90 runs each, reused in all three reports.
`final_table.csv` holds the same table in one sheet.
