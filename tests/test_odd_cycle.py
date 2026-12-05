"""The odd-cycle approach (approaches/odd_cycle.py): structure recovery, exactness against a
brute-force oracle, the Case B example, cut validity on every partition, agreement of all arms.
Both model forms are covered: Max-Cut with all four linking rows, and the one-sided form with
parallel edges of MIPLIB's Balanced Subgraph instances."""

import inspect
import itertools
import random

import numpy as np
import pytest

from branchcut.core.cuts import SeparationContext
from branchcut.core.problem import MatrixProblem, write_mps
from branchcut.core.types import Instance
from branchcut.pipeline.config import load_config
from branchcut.pipeline.replay import load_replay, run_replay
from branchcut.pipeline.validation import enumerate_feasible
from branchcut.scenarios.generators import FAMILIES, generate, maxcut, maxcut_graph
from branchcut.solver import RunSpec

TOL = 1e-7          # min_violation used against the oracle
AGREE = 1e-9
ARMS = ("odd_cycle_classical", "odd_cycle_two_case")


@pytest.fixture()
def oc(registry):
    """The approach module, for the separation functions behind the two generators."""
    return inspect.getmodule(registry.generators["odd_cycle_two_case"])


# ---------------------------------------------------------------- independent oracle

def simple_cycles(n, edges):
    """Every simple cycle of the graph as a sorted list of edge ids (depth-first search).
    Two parallel edges are a cycle."""
    adj = [[] for _ in range(n)]
    for e, (u, v) in enumerate(edges):
        adj[u].append((v, e))
        adj[v].append((u, e))
    found = set()

    def extend(start, v, path, seen):
        for w, e in adj[v]:
            if w == start and path and e != path[0]:
                found.add(frozenset(path + [e]))
            elif w > start and w not in seen:
                seen.add(w)
                extend(start, w, path + [e], seen)
                seen.discard(w)

    for s in range(n):
        extend(s, s, [], {s})
    return [sorted(c) for c in found]


def oracle(n, edges, y, roles=None):
    """Largest violation over all simple cycles and all odd edge subsets (0 if none > TOL).
    ``roles[e]``: 1 = the edge may only be outside F, 2 = only inside, 3 = either."""
    best = 0.0
    for cycle in simple_cycles(n, edges):
        for k in range(1, len(cycle) + 1, 2):
            for F in itertools.combinations(cycle, k):
                if roles and not (all(roles[e] & 2 for e in F) and all(roles[e] & 1 for e in cycle if e not in F)):
                    continue
                inside = sum(y[e] for e in F)
                best = max(best, inside - (sum(y[e] for e in cycle) - inside) - (k - 1))
    return best if best > TOL else 0.0


def point(n, y, flipped=None):
    """Model point with edge values ``y`` (a flipped edge's variable holds ``1 - y``)."""
    y = np.asarray(y, float)
    return np.concatenate([np.zeros(n), y if flipped is None else np.where(flipped, 1.0 - y, y)])


def check_inequalities(result, n, edges, y, roles=None):
    """Each reported inequality is a simple cycle with odd F, violated by what it claims."""
    assert len({(F, N) for _, F, N in result.inequalities}) == len(result.inequalities)
    assert [v for v, _, _ in result.inequalities] == sorted((v for v, _, _ in result.inequalities), reverse=True)
    for violation, F, N in result.inequalities:
        assert len(F) % 2 == 1 and len(F) + len(N) >= 2 and not set(F) & set(N)
        assert not roles or (all(roles[e] & 2 for e in F) and all(roles[e] & 1 for e in N))
        degree = {}
        for e in F + N:
            for v in edges[e]:
                degree[v] = degree.get(v, 0) + 1
        assert set(degree.values()) == {2}
        assert sorted(F + N) in simple_cycles(n, edges)
        assert violation == pytest.approx(sum(y[e] for e in F) - sum(y[e] for e in N) - (len(F) - 1), abs=1e-12)
        assert violation > TOL


def random_case(rng):
    n = rng.randint(3, 8)
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    edges = sorted(rng.sample(pairs, rng.randint(2, min(len(pairs), 12))))
    kind = rng.random()
    if kind < 0.45:        # ties at 1/2, zero-cost edges, thirds
        y = [rng.choice([0.0, 0.0, 1.0, 1.0, 0.5, 0.5, 0.25, 0.75, 0.05, 0.95, 0.4, 0.6, 1 / 3, 2 / 3])
             for _ in edges]
    elif kind < 0.7:
        y = [round(rng.random(), 2) for _ in edges]
    elif kind < 0.85:      # mostly integral
        y = [rng.choice([0.0, 1.0, 0.0, 1.0, rng.random()]) for _ in edges]
    else:                  # a cut vector plus small noise: usually nothing is violated
        side = [rng.randint(0, 1) for _ in range(n)]
        y = [min(1.0, max(0.0, abs(side[u] - side[v]) + rng.choice([0.0, 0.0, 0.03, -0.03]))) for u, v in edges]
    return n, edges, y


# ---------------------------------------------------------------- exactness

@pytest.mark.parametrize("seed", range(6))
def test_both_separators_match_the_oracle(oc, seed):
    rng = random.Random(seed)
    violated = clean = 0
    for _ in range(400):
        n, edges, y = random_case(rng)
        want = oracle(n, edges, y)
        graph = oc.graph_from_edges(n, edges)
        results = [oc.separate_classical(graph, point(n, y), TOL),
                   oc.separate_two_case(graph, point(n, y), TOL),
                   oc.separate_two_case(graph, point(n, y), TOL, local_flips=False)]
        for result in results:
            assert result.best_violation == pytest.approx(want, abs=AGREE), (n, edges, y)
            check_inequalities(result, n, edges, y)
        violated += want > 0
        clean += want == 0
    assert violated > 50 and clean > 50        # both outcomes are exercised


@pytest.mark.parametrize("seed", range(4))
def test_both_separators_match_the_oracle_with_one_sided_and_parallel_edges(oc, seed):
    """Edges restricted to one role, variables holding 1 - y, and several edges on one pair."""
    rng = random.Random(100 + seed)
    violated = clean = two_cycles = 0
    for trial in range(400):
        n, edges, y = random_case(rng)
        for _ in range(rng.randint(0, 3)):                    # parallel edges with their own values
            edges.append(rng.choice(edges))
            y.append(rng.choice([0.0, 1.0, 0.5, 0.1, 0.9, y[edges.index(edges[-1])], round(rng.random(), 2)]))
        order = sorted(range(len(edges)), key=lambda e: edges[e])
        edges, y = [edges[e] for e in order], [y[e] for e in order]
        mix = trial % 3                                       # all one-sided, mixed, all two-sided
        roles = [rng.choice([1, 2]) if mix == 0 else rng.choice([1, 2, 3]) if mix == 1 else 3 for _ in edges]
        flipped = [rng.random() < 0.4 for _ in edges]
        want = oracle(n, edges, y, roles)
        graph = oc.graph_from_edges(n, edges, roles, flipped)
        x = point(n, y, flipped)
        results = [oc.separate_classical(graph, x, TOL), oc.separate_two_case(graph, x, TOL),
                   oc.separate_two_case(graph, x, TOL, local_flips=False)]
        for result in results:
            assert result.best_violation == pytest.approx(want, abs=AGREE), (n, edges, y, roles)
            check_inequalities(result, n, edges, y, roles)
            for (violation, F, N), cut in zip(result.inequalities, result.cuts(graph, "t")):
                assert float(cut.violation(x)) == pytest.approx(violation, abs=1e-12)    # on the model variables
        if mix == 0:                                          # no edge has a second role: Case A alone
            assert results[1].stats["candidates_b"] == 0
        two_cycles += any(len(F) + len(N) == 2 for _, F, N in results[0].inequalities)
        violated += want > 0
        clean += want == 0
    assert violated > 50 and clean > 50 and two_cycles > 10


@pytest.mark.parametrize("name, n, edges, y, want", [
    ("triangle at the first LP point (zero-cost edges)", 3, [(0, 1), (1, 2), (0, 2)], [1, 1, 1], 1.0),
    ("5-cycle of ties at 1/2: cost 5/2, nothing violated", 5, [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4)], [.5] * 5, 0.0),
    ("triangle with one tie", 3, [(0, 1), (1, 2), (0, 2)], [0.5, 1, 1], 0.5),
    ("ties in both roles", 4, [(0, 1), (1, 2), (2, 3), (0, 3)], [0.5, 0.5, 0, 0], 0.0),
    ("zero-cost detour around a tie", 4, [(0, 1), (1, 2), (2, 3), (0, 3)], [0.5, 0, 0, 0], 0.5),
    ("disconnected: violated triangle and a clean square", 7,
     [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (5, 6), (3, 6)], [0.9, 0.9, 0.8, 1, 1, 1, 1], 0.6),
    ("a cut vector: no violated inequality", 5, [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (0, 2)],
     [1, 1, 1, 0, 1, 0], 0.0),
    ("a forest: no cycle at all", 5, [(0, 1), (1, 2), (1, 3), (3, 4)], [1, 1, 1, 1], 0.0),
])
def test_named_points(oc, name, n, edges, y, want):
    assert oracle(n, edges, y) == pytest.approx(want, abs=AGREE)
    graph = oc.graph_from_edges(n, edges)
    for result in (oc.separate_classical(graph, point(n, y), TOL), oc.separate_two_case(graph, point(n, y), TOL)):
        assert result.best_violation == pytest.approx(want, abs=AGREE), name
        check_inequalities(result, n, edges, y)


def test_case_b_is_needed_on_the_four_cycle(oc):
    # y = (0.40, 0.05, 0.05, 0.05): every preferred role is "out of F", so no cycle is odd in
    # preferred roles. Only edge 0 in its other role gives 0.40 - 0.15 <= 0, violated by 0.25.
    edges, y = [(0, 1), (1, 2), (2, 3), (0, 3)], [0.40, 0.05, 0.05, 0.05]
    graph, x = oc.graph_from_edges(4, edges), point(4, y)
    want = [(pytest.approx(0.25), (0,), (1, 2, 3))]
    assert oc.separate_classical(graph, x, TOL).inequalities == want
    full = oc.separate_two_case(graph, x, TOL)
    assert full.inequalities == want
    assert full.stats["sources_a"] == 0 and full.stats["sources_b"] == 1
    assert oc.separate_two_case(graph, x, TOL, case_b=False).inequalities == []      # Case A alone misses it
    assert oc.separate_two_case(graph, x, TOL, case_a=False).inequalities == want


def test_case_b_falls_back_to_the_all_preferred_cycle(oc):
    # The cheapest detour around edge 0 has the parity that needs edge 0 in its *preferred*
    # role; that cycle (violation 0.5) beats every pattern using edge 0 in its other role.
    edges, y = [(0, 1), (1, 2), (0, 2)], [0.4, 0.95, 0.05]
    graph, x = oc.graph_from_edges(3, edges), point(3, y)
    assert oracle(3, edges, y) == pytest.approx(0.5)
    only_b = oc.separate_two_case(graph, x, TOL, case_a=False)
    assert only_b.inequalities == [(pytest.approx(0.5), (1,), (0, 2))]


def test_cycle_extraction_keeps_a_strongest_witness(oc):
    """Cutting a closed walk into simple cycles never loses violation (shared by both separators)."""
    rng = random.Random(7)
    odd_walks = 0
    for _ in range(3000):
        n = rng.randint(3, 7)
        pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
        edges = sorted(rng.sample(pairs, rng.randint(3, len(pairs))))
        y = [rng.choice([0.0, 1.0, 0.0, 1.0, 0.02, 0.98, 0.1, 0.9, 0.5]) for _ in edges]
        role = lambda e: int(y[e] > 0.5) if rng.random() < 0.9 else rng.randint(0, 1)   # mostly the cheap role
        adj = {v: [(w, e) for e, (a, b) in enumerate(edges) for w in ((b,) if a == v else (a,) if b == v else ())]
               for v in range(n)}
        start = rng.choice([v for v in adj if adj[v]])
        verts, walk, roles = [start], [], []
        for _ in range(rng.randint(2, 12)):                 # random walk, then close it greedily
            w, e = rng.choice(adj[verts[-1]])
            verts.append(w), walk.append(e), roles.append(role(e))
        while verts[-1] != start:
            options = [(w, e) for w, e in adj[verts[-1]] if w == start] or adj[verts[-1]]
            w, e = rng.choice(options)
            verts.append(w), walk.append(e), roles.append(role(e))
            if len(walk) > 40:
                break
        if verts[-1] != start or sum(roles) % 2 == 0:
            continue
        cost = sum(1 - y[e] if r else y[e] for e, r in zip(walk, roles))
        pieces = oc.odd_simple_cycles(verts, walk, roles)
        for ce, cr in pieces:
            assert sum(cr) % 2 == 1 and sorted(ce) in simple_cycles(n, edges)
        if cost < 1 - 1e-9:
            odd_walks += 1
            best = min(sum(1 - y[e] if r else y[e] for e, r in zip(ce, cr)) for ce, cr in pieces)
            assert best <= cost + 1e-12
    assert odd_walks > 100


# ---------------------------------------------------------------- model structure

@pytest.mark.parametrize("params", [dict(n=12, degree=3), dict(n=14, degree=3, kind="gnm", negative=0.4),
                                    dict(n=16, kind="torus", max_weight=1, negative=0.5)])
def test_graph_is_recovered_from_the_model_rows(oc, solver, tmp_path, params):
    edges, weights = maxcut_graph(seed=4, **params)
    n = params["n"]
    for problem in (maxcut(seed=4, **params), solver.load_problem(generate("maxcut", 4, tmp_path, **params))):
        graph = oc.recover_maxcut_graph(problem)
        got = {(int(graph.vertex_var[u]), int(graph.vertex_var[v])): int(graph.edge_var[e])
               for e, (u, v) in enumerate(graph.edges)}
        assert got == {uv: n + e for e, uv in enumerate(edges)}
        np.testing.assert_array_equal(problem.objective[graph.edge_var], weights)


def test_unsupported_models_give_no_cuts(oc, registry):
    others = [FAMILIES["knapsack"](n=12, m=3, seed=1), FAMILIES["set_cover"](rows=10, cols=15, seed=1),
              FAMILIES["facility_location"](facilities=4, customers=6, strong_linking=True, seed=1)]
    # Same dimensions as a Max-Cut model (4 rows per "edge" on 2 binaries + 1 continuous), but the
    # right-hand sides are wrong: no pair of rows ties any variable to an XOR.
    base = maxcut(n=6, degree=3, seed=1)
    rhs = base.rhs.copy()
    rhs[:4 * 9] += np.tile([0.0, -1.0, 0.0, 1.0], 9)          # y >= x_v - x_u - 1 and y <= 3 - x_u - x_v
    wrong = MatrixProblem(base.objective, base.rows, base.senses, rhs, base.lb, base.ub, base.is_integer, True)
    for problem in (*others, wrong):
        assert oc.recover_maxcut_graph(problem) is None
        for arm in ARMS:
            gen = registry.generators[arm]()
            gen.prepare(problem, 0)
            assert gen.separate(SeparationContext(np.full(problem.num_vars, 0.5), problem, "node")) == []


def test_partly_linked_edges_keep_only_the_proven_role(oc):
    base = maxcut(n=6, degree=3, seed=1)
    edges, _ = maxcut_graph(n=6, degree=3, seed=1)
    drop = {4 * 2 + 3,                 # edge 2 loses y <= 2 - x_u - x_v: only y >= XOR is left
            4 * 5 + 0,                 # edge 5 loses y >= x_u - x_v: only y <= XOR is left
            4 * 7 + 1, 4 * 7 + 2}      # edge 7 loses one row of each pair: nothing is proven
    keep = [i for i in range(base.num_rows) if i not in drop]
    partial = MatrixProblem(base.objective, tuple(base.rows[i] for i in keep), tuple(base.senses[i] for i in keep),
                            base.rhs[keep], base.lb, base.ub, base.is_integer, True)
    graph = oc.recover_maxcut_graph(partial)
    got = {(int(graph.vertex_var[u]), int(graph.vertex_var[v])): int(r) for (u, v), r in zip(graph.edges, graph.roles)}
    assert got == {uv: {2: oc.OUT, 5: oc.IN}.get(e, oc.BOTH) for e, uv in enumerate(edges) if e != 7}
    assert not graph.flipped.any()
    # The one-sided edges are used in their own role only, so every cut stays valid for the weaker model.
    feasible = enumerate_feasible(MatrixProblem(partial.objective, partial.rows, partial.senses, partial.rhs,
                                                partial.lb, partial.ub, np.ones(partial.num_vars, bool), True))
    rng = np.random.default_rng(3)
    checked = 0
    for _ in range(40):
        x = point(6, rng.choice([0.0, 1.0, 0.5, 0.25, 0.75], size=len(edges)))
        for separate in (oc.separate_classical, oc.separate_two_case):
            for cut in separate(graph, x, 1e-6).cuts(graph, "t"):
                assert np.all(cut.violation(feasible) <= 1e-9) and cut.violation(x) > 1e-6
                checked += 1
    assert checked > 20


def balanced_subgraph(n, signed_edges):
    """MIPLIB's Balanced Subgraph form (toll-like, tanglegram*): binary ``z`` per edge, then
    binary ``x`` per vertex; minimise the number of violated edges. An edge that asks for equal
    sides has ``z >= x_u - x_v`` and ``z >= x_v - x_u``; one that asks for different sides has
    ``z + x_u + x_v >= 1`` and ``x_u + x_v - z <= 1``. Parallel edges are allowed."""
    m = len(signed_edges)
    rows, senses, rhs = [], [], []
    for e, (u, v, different) in enumerate(signed_edges):
        for coef, sense, b in ((([1, 1, 1], ">", 1.0), ([-1, 1, 1], "<", 1.0)) if different else
                               (([1, 1, -1], ">", 0.0), ([1, -1, 1], ">", 0.0))):
            rows.append((np.array([e, m + u, m + v]), np.array(coef, float)))
            senses.append(sense)
            rhs.append(b)
    return MatrixProblem(np.concatenate([np.ones(m), np.zeros(n)]), tuple(rows), tuple(senses), np.array(rhs),
                         np.zeros(m + n), np.ones(m + n), np.ones(m + n, bool))


def random_signed_edges(n, m, seed):
    rng = random.Random(seed)
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    return sorted((*rng.choice(pairs), rng.random() < 0.5) for _ in range(m))


def test_balanced_subgraph_rows_are_recovered_with_their_side_and_sign(oc):
    signed = random_signed_edges(6, 12, seed=2)
    assert len({e[:2] for e in signed}) < len(signed)                   # some edges are parallel
    problem = balanced_subgraph(6, signed)
    graph = oc.recover_maxcut_graph(problem)
    got = sorted((int(graph.vertex_var[u]) - 12, int(graph.vertex_var[v]) - 12, int(var), int(r), bool(f))
                 for (u, v), var, r, f in zip(graph.edges, graph.edge_var, graph.roles, graph.flipped))
    # z >= XOR: only outside F. z >= 1 - XOR: the edge value is 1 - z, only inside F.
    assert got == sorted((u, v, e, oc.IN if different else oc.OUT, different) for e, (u, v, different) in enumerate(signed))


@pytest.mark.parametrize("seed", range(3))
def test_balanced_subgraph_cuts_are_cycle_covers_valid_for_every_feasible_point(oc, seed):
    n, m = 5, 11
    signed = random_signed_edges(n, m, seed=10 + seed)
    problem = balanced_subgraph(n, signed)
    graph = oc.recover_maxcut_graph(problem)
    feasible = enumerate_feasible(problem)                              # z may exceed what x forces
    assert len(feasible) > 2 ** n
    rng = np.random.default_rng(seed)
    checked = 0
    for trial in range(40):
        x = np.concatenate([rng.choice([0.0, 0.0, 0.5, 0.25, 1.0], size=m) if trial else np.zeros(m), np.full(n, 0.5)])
        for separate in (oc.separate_classical, oc.separate_two_case):
            for cut in separate(graph, x, 1e-6).cuts(graph, "t"):
                assert set(cut.coefficients.values()) == {-1.0} and cut.rhs == -1.0   # sum of z over the cycle >= 1
                assert sum(signed[e][2] for e in cut.coefficients) % 2 == 1           # an unbalanced cycle
                assert np.all(cut.violation(feasible) <= 1e-9) and cut.violation(x) > 1e-6
                checked += 1
    assert checked > 50


def test_all_arms_reach_the_brute_force_optimum_on_balanced_subgraph(oc, registry, solver, tmp_path):
    n, m = 7, 13
    problem = balanced_subgraph(n, random_signed_edges(n, m, seed=5))
    optimum = float((enumerate_feasible(problem) @ problem.objective).min())
    assert optimum >= 2
    write_mps(problem, tmp_path / "bsg.mps", "bsg")
    inst = Instance("bsg", "balanced_subgraph", "generated", str(tmp_path / "bsg.mps"))
    for builtin in (True, False):
        for arm in (None, *ARMS):
            gens = [registry.generators[arm]()] if arm else []
            r = solver.solve(RunSpec(inst, gens, builtin, solver_params={"MIPGap": 0, "Threads": 1},
                                     cut_options={"node_cuts_until": 0, "max_cuts_per_round": 5}))
            assert r.status == "optimal" and r.objective == pytest.approx(optimum, abs=1e-6), (builtin, arm)
            if arm and not builtin:            # presolve off: the LP bound is 0, the root needs cycle covers
                assert gens[0].calls > 0 and r.cuts_generated.get(arm, 0) > 0


# ---------------------------------------------------------------- validity and the solver arms

def partitions(n, edges):
    """All 2^n partitions as model points (x, y = x_u XOR x_v), by hand."""
    x = np.array(list(itertools.product([0.0, 1.0], repeat=n)))
    y = np.stack([np.abs(x[:, u] - x[:, v]) for u, v in edges], axis=1)
    return np.hstack([x, y])


@pytest.mark.parametrize("params", [dict(n=10, degree=3), dict(n=12, degree=3.5, kind="gnm", negative=0.3),
                                    dict(n=9, kind="torus", max_weight=1, negative=0.5)])
def test_cuts_hold_for_every_partition(oc, params):
    edges, _ = maxcut_graph(seed=11, **params)
    n = params["n"]
    graph = oc.recover_maxcut_graph(maxcut(seed=11, **params))
    feasible = partitions(n, edges)
    rng = np.random.default_rng(0)
    checked = 0
    for trial in range(60):
        y = rng.choice([0.0, 1.0, 0.5, 0.25, 0.75, 1 / 3, 2 / 3], size=len(edges)) if trial % 2 else rng.random(len(edges))
        x = point(n, y)
        for arm, separate in (("c", oc.separate_classical), ("t", oc.separate_two_case)):
            for cut in separate(graph, x, 1e-6).cuts(graph, arm):
                assert np.all(cut.violation(feasible) <= 1e-9)          # valid for every partition
                assert cut.violation(x) > 1e-6                          # and violated at its point
                checked += 1
    assert checked > 100


@pytest.mark.parametrize("params", [dict(n=14, degree=4), dict(n=14, degree=4, kind="gnm", negative=0.3),
                                    dict(n=16, kind="torus", max_weight=1, negative=0.5)])
def test_all_arms_reach_the_brute_force_optimum(oc, registry, solver, tmp_path, params):
    inst = generate("maxcut", 22, tmp_path, **params)
    edges, weights = maxcut_graph(seed=22, **params)
    feasible = partitions(params["n"], edges)
    optimum = float((feasible[:, params["n"]:] @ weights).max())
    options = {"node_cuts_until": 0, "max_cuts_per_round": 5}
    generated = 0
    for builtin in (True, False):
        for arm in (None, *ARMS):
            gens = [registry.generators[arm]()] if arm else []
            r = solver.solve(RunSpec(inst, gens, builtin, solver_params={"MIPGap": 0, "Threads": 1},
                                     cut_options=options, record_cuts=True))
            assert r.status == "optimal" and r.objective == pytest.approx(optimum, abs=1e-6), (builtin, arm)
            assert r.best_bound == pytest.approx(optimum, abs=1e-6)
            for entry in r.cut_log:
                assert np.all(entry["cut"].violation(feasible) <= 1e-9)
                assert entry["where"] == "node"
            if arm:
                generated += r.cuts_generated.get(arm, 0)
                if not builtin:                # presolve off: these instances need cuts at the root
                    assert gens[0].calls > 0 and r.cuts_generated.get(arm, 0) > 0
    assert generated > 0


def test_strongest_violation_does_not_depend_on_the_cut_cap(oc, registry, solver, tmp_path):
    inst = generate("maxcut", 5, tmp_path, n=30, degree=4)
    graph = oc.recover_maxcut_graph(solver.load_problem(inst))
    for arm in ARMS:
        gen = registry.generators[arm]()
        r = solver.solve(RunSpec(inst, [gen], False, solver_params={"Threads": 1},
                                 cut_options={"node_cuts_until": 0, "max_cuts_per_round": 1}, record_cuts=True))
        assert r.cut_log and len(r.cut_log) == gen.calls == r.cuts_generated[arm]    # one cut per call
        for entry in r.cut_log:                # the single cut kept is a most violated one, by either method
            x = entry["point"]
            strongest = oc.separate_classical(graph, x, gen.min_violation).best_violation
            assert oc.separate_two_case(graph, x, gen.min_violation).best_violation == pytest.approx(strongest, abs=AGREE)
            assert float(entry["cut"].violation(x)) == pytest.approx(strongest, abs=AGREE)


def test_generators_separate_at_the_root_only(registry, solver, tmp_path):
    inst = generate("maxcut", 3, tmp_path, n=40, degree=4)
    for arm in ARMS:
        r = solver.solve(RunSpec(inst, [registry.generators[arm]()], False, solver_params={"Threads": 1},
                                 record_cuts=True))                     # no node_cuts_until: called at every node
        assert r.nodes > 1 and r.cut_log
        gen = registry.generators[arm]()
        gen.prepare(solver.load_problem(inst), 0)
        deep = SeparationContext(r.cut_log[0]["point"], solver.load_problem(inst), "node", node_count=5)
        assert gen.separate(deep) == [] and gen.calls == 0


def test_replay_agrees_on_recorded_points(registry, solver, tmp_path):
    path = tmp_path / "tiny.toml"
    path.write_text('name = "tiny"\ntime_limit = 20\n'
                    'strategies = ["backend", "backend+odd_cycle_classical", "backend+odd_cycle_two_case"]\n'
                    '[solver]\nThreads = 1\n[cut_options]\nnode_cuts_until = 0\nmax_cuts_per_round = 10\n'
                    '[variants.no_flips]\ncuts = "backend+odd_cycle_two_case"\n'
                    'generator_args = { odd_cycle_two_case = { local_flips = false } }\n'
                    '[[scenarios]]\nfamily = "maxcut"\ncount = 2\nseed = 31\nparams = { n = 30, degree = 4 }\n')
    labels = ["backend+odd_cycle_classical", "backend+odd_cycle_two_case", "no_flips"]
    run_dir = run_replay(load_config(path), registry, solver, results_dir=tmp_path / "results",
                         data_dir=tmp_path / "data", only=labels, lp_rounds=20, repeats=1,
                         progress=lambda s: None)
    rows = load_replay(run_dir)
    assert len(rows) > 5 and {r["source"] for r in rows} == {"callback", "lp_rounds"}
    assert max(r["spread"] for r in rows) <= AGREE                   # all three are exact
    assert any(r[labels[0]]["violation"] > 0 for r in rows) and any(r[labels[0]]["violation"] == 0 for r in rows)
    for r in rows:                       # the published counters: classical searches every core vertex
        assert r[labels[0]]["stats"]["sources"] == 30
        two = r[labels[1]]["stats"]
        assert two["sources"] == two["sources_a"] + two["sources_b"]
    assert "agree within 1e-09 on **" in (run_dir / "replay.md").read_text()
