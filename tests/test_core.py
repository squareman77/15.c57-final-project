"""Problem representation, MPS round trip, cuts, configs and report math."""

import itertools

import numpy as np
import pytest

from branchcut.core.cuts import Cut
from branchcut.pipeline.config import load_config
from branchcut.pipeline.registry import parse_cuts, resolve_strategy
from branchcut.pipeline.report import gap_closed, sgm
from branchcut.scenarios import biqmac, build_instances
from branchcut.scenarios.generators import FAMILIES, generate, maxcut, maxcut_graph, maxcut_model
from branchcut.solver import RunSpec


@pytest.mark.parametrize("family, params", [
    ("knapsack", dict(n=12, m=3)),
    ("set_cover", dict(rows=10, cols=15)),
    ("facility_location", dict(facilities=4, customers=6, strong_linking=True)),
    ("maxcut", dict(n=12, degree=3.5, kind="gnm", negative=0.4)),
])
def test_mps_roundtrip(solver, tmp_path, family, params):
    direct = FAMILIES[family](seed=3, **params)
    loaded = solver.load_problem(generate(family, 3, tmp_path, **params))
    assert loaded.maximize == direct.maximize
    assert loaded.senses == direct.senses
    for attr in ("objective", "rhs", "lb", "ub", "is_integer"):
        np.testing.assert_array_equal(getattr(loaded, attr), getattr(direct, attr))
    np.testing.assert_array_equal(loaded.dense_rows(), direct.dense_rows())


def test_knapsack_generator_is_stable(solver, tmp_path):
    # regression: the instance used throughout development has optimum 1609
    r = solver.solve(RunSpec(generate("knapsack", 7, tmp_path, n=60, m=8), builtin_cuts=True))
    assert r.objective == 1609


@pytest.mark.parametrize("params, edges", [(dict(n=10, degree=3), 15), (dict(n=9, kind="torus"), 18),
                                           (dict(n=8, degree=5, kind="gnm"), 20)])
def test_maxcut_model_rows(params, edges):
    graph, weights = maxcut_graph(seed=0, **params)
    problem = maxcut(seed=0, **params)
    n = params["n"]
    triangles = sum(1 for a, b, c in itertools.combinations(range(n), 3)
                    if {(a, b), (b, c), (a, c)} <= set(graph))
    assert len(graph) == len(set(graph)) == edges and all(u < v for u, v in graph)
    assert problem.maximize and problem.num_vars == n + edges
    assert problem.num_rows == 4 * edges + 4 * triangles           # linking rows, then triangle inequalities
    assert problem.is_binary[:n].all() and not problem.is_integer[n:].any()
    np.testing.assert_array_equal(problem.objective, np.concatenate([np.zeros(n), weights]))
    with pytest.raises(ValueError):
        maxcut_graph(n=10, kind="torus", seed=0)                   # not a perfect square


def test_biqmac_graph_file_becomes_a_maxcut_model(solver, tmp_path):
    (tmp_path / "tiny").write_text("4 5\n1 2 3\n2 3 -1\n4 3 2\n1 4 5\n3 1 7\n", encoding="utf-8")
    n, edges, weights = biqmac.read_graph(tmp_path / "tiny")
    assert (n, edges, weights.tolist()) == (4, [(0, 1), (0, 2), (0, 3), (1, 2), (2, 3)], [3, 7, 5, -1, 2])
    (inst,) = build_instances([dict(family="biqmac", names=["tiny"], directory=tmp_path, label="rudy")], tmp_path)
    assert (inst.name, inst.family, inst.source) == ("tiny", "rudy", "biqmac")
    np.testing.assert_array_equal(solver.load_problem(inst).dense_rows(), maxcut_model(n, edges, weights).dense_rows())
    r = solver.solve(RunSpec(inst, builtin_cuts=True, solver_params={"MIPGap": 0}))
    assert r.objective == 15                               # vertex 1 against the rest: 3 + 7 + 5
    with pytest.raises(FileNotFoundError, match="fetch-biqmac"):
        build_instances([dict(family="biqmac", names=["absent"], directory=tmp_path)], tmp_path)


def test_cut_from_dense_and_violation():
    cut = Cut.from_dense(np.array([1.0, 0.0, 2.0]), 3.0, ">=")
    assert cut.coefficients == {0: -1.0, 2: -2.0} and cut.rhs == -3.0
    assert cut.violation(np.array([1.0, 0.0, 0.0])) > 0
    np.testing.assert_allclose(cut.violation(np.array([[0, 0, 2], [1, 0, 1]], float)), [-1.0, 0.0])
    with pytest.raises(ValueError):
        Cut.from_dense([1.0], 1.0, "==")


def test_strategy_parsing(registry):
    assert parse_cuts("gmi+cover", registry) == (("gmi", "cover"), False)
    assert parse_cuts("backend+cmir", registry) == (("cmir",), True)
    assert parse_cuts("none", registry) == ((), False)
    with pytest.raises(ValueError):
        parse_cuts("none+gmi", registry)
    with pytest.raises(KeyError):
        parse_cuts("not_a_cut", registry)
    variant = resolve_strategy("deep", registry, {"deep": {"cuts": "gmi", "cut_options": {"root_rounds": 30},
                                                            "generator_args": {"gmi": {"min_fractionality": 0.1}}}})
    assert variant.cuts == "gmi" and variant.cut_options["root_rounds"] == 30
    assert variant.build(registry)[0].min_fractionality == 0.1
    with pytest.raises(ValueError):
        resolve_strategy("bad", registry, {"bad": {"cuts": "gmi", "generator_args": {"cover": {}}}})


def test_config_validation(tmp_path):
    good = tmp_path / "good.toml"
    good.write_text('name = "x"\nstrategies = ["backend", "none"]\n[[scenarios]]\nfamily = "knapsack"\n')
    cfg = load_config(good)
    assert cfg.baseline == "none" and cfg.time_limit == 60
    bad = tmp_path / "bad.toml"
    bad.write_text('name = "x"\nstrategies = ["none"]\nstrategy = []\n[[scenarios]]\nfamily = "knapsack"\n')
    with pytest.raises(ValueError, match="unknown keys"):
        load_config(bad)
    with pytest.raises(ValueError, match="unknown keys"):
        build_instances([{"family": "knapsack", "parms": {}}], tmp_path)
    (inst,) = build_instances([{"family": "knapsack", "label": "tight", "params": {"n": 10, "m": 2}}], tmp_path)
    assert inst.family == "tight" and inst.name.startswith("mkp_")      # label: family name in reports


def test_report_math():
    assert sgm([1.0, 1.0], 1.0) == pytest.approx(1.0)
    assert sgm([0.0, 3.0], 1.0) == pytest.approx(1.0)        # exp(mean(log 1, log 4)) - 1
    assert gap_closed(10.0, 8.0, 6.0) == pytest.approx(0.5)  # maximization
    assert gap_closed(4.0, 5.0, 6.0) == pytest.approx(0.5)   # minimization
    assert gap_closed(5.0, 5.0, 5.0) is None
