"""The odd-cycle experiments of ``configs/odd_cycle_maxcut.toml`` (Max-Cut instances of the
Biq Mac Library and of MIPLIB) as tests, for running them with one command:
``python -m pytest -m benchmark``. They are deselected by default because they take hours
at the shared 600 s limit, and they download the instances into ``data/`` when missing.

* experiment 1 replays both separators on identical recorded root LP points
  (``python run.py replay``);
* experiment 2 is the end-to-end benchmark (``python run.py bench``).

Each writes its results directory under ``results/odd_cycle_maxcut/`` and its report is
printed at the end of the pytest run. The tests fail on a correctness problem (separators
disagreeing, an arm with a different optimum, an error, unmatched settings), never on
which arm is faster. For the numbers in the report, run the two commands above on
Engaging the way the baselines are run (one Slurm array task per strategy with ``--only``
and ``--resume``).
"""

import pytest

from branchcut.pipeline.benchmark import run_benchmark
from branchcut.pipeline.config import load_config
from branchcut.pipeline.replay import load_replay, run_replay
from branchcut.pipeline.report import load_runs
from branchcut.scenarios import biqmac, miplib

from conftest import REPORTS, ROOT

CONFIG = ROOT / "configs" / "odd_cycle_maxcut.toml"
STOCK, CLASSICAL, TWO_CASE = "backend", "backend+odd_cycle_classical", "backend+odd_cycle_two_case"

pytestmark = pytest.mark.benchmark


@pytest.fixture(autouse=True, scope="module")
def instances():
    for source in (biqmac, miplib):
        names = [name for scenario in load_config(CONFIG).scenarios if scenario["family"] == source.__name__.split(".")[-1]
                 for name in scenario["names"]]
        source.fetch(names, ROOT / "data" / source.__name__.split(".")[-1], progress=lambda line: None)


def test_experiment_1_replay_on_identical_root_lp_points(registry, solver, capsys):
    with capsys.disabled():                                    # show progress while it runs
        print()
        run_dir = run_replay(load_config(CONFIG), registry, solver, results_dir=ROOT / "results",
                             data_dir=ROOT / "data", only=[CLASSICAL, TWO_CASE, "two_case_no_flips"], repeats=2)
    REPORTS.append((f"experiment 1: replay ({run_dir})", (run_dir / "replay.md").read_text(encoding="utf-8")))
    rows = load_replay(run_dir)
    assert rows and {r["source"] for r in rows} == {"callback", "lp_rounds"}
    assert max(r["spread"] for r in rows) <= 1e-9, "the separators disagree on a strongest violation"


def test_experiment_2_end_to_end(registry, solver, capsys):
    config = load_config(CONFIG)
    with capsys.disabled():
        print()
        run_dir = run_benchmark(config, registry, solver, results_dir=ROOT / "results", data_dir=ROOT / "data")
    REPORTS.append((f"experiment 2: end to end ({run_dir})", (run_dir / "summary.md").read_text(encoding="utf-8")))

    runs = load_runs(run_dir)
    assert runs and not [r for r in runs if r["status"] == "error"], "a run failed; see runs.jsonl"
    optima = {}
    for r in runs:
        assert r["status"] in ("optimal", "time_limit")
        if r["status"] == "optimal":                           # every arm that finishes agrees, within MIPGap
            assert optima.setdefault(r["instance"], r["objective"]) == pytest.approx(r["objective"], rel=2e-4, abs=1e-6)
    params = {arm: next(r["parameters"] for r in runs if r["strategy"] == arm) for arm in config.strategies}
    strip = lambda p: {k: v for k, v in p.items() if k != "TimeLimit"}
    assert strip(params[CLASSICAL]) == strip(params[TWO_CASE])                 # matched settings
    assert {k for k in strip(params[CLASSICAL]) if params[STOCK].get(k) != params[CLASSICAL][k]} == {"PreCrush"}
    for arm in (CLASSICAL, TWO_CASE):                          # the separators were actually exercised
        assert sum(sum(r["cuts_generated"].values()) for r in runs if r["strategy"] == arm) > 0
