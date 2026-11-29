"""Exact odd-cycle separation for Max-Cut with edge variables: classical and two-case.

For a simple cycle ``C`` of the graph and ``F`` a subset of its edges with ``|F|`` odd,

    sum(y_e for e in F) - sum(y_e for e in C \\ F) <= |F| - 1

is valid whenever every ``y_uv`` equals ``x_u XOR x_v``. At an LP point, putting ``e``
in ``F`` (role 1) costs ``1 - y_e`` and leaving it out (role 0) costs ``y_e``; an odd
pattern of total cost ``c < 1`` is violated by ``1 - c``. Both generators below find a
most violated inequality whenever one is violated by more than ``min_violation``:

* ``odd_cycle_classical`` (Barahona-Mahjoub): shortest path from ``(v, 0)`` to
  ``(v, 1)`` in the doubled graph for every vertex ``v``, with distances cut off at 1.
* ``odd_cycle_two_case``: every edge has a preferred (cheaper) role of cost
  ``d_e = min(y_e, 1 - y_e) <= 1/2``; the other role costs ``1 - d_e >= 1/2``, so a
  violated pattern uses at most one non-preferred role. Case A (none) searches the
  doubled graph of preferred roles only, from a vertex cover of the edges that disagree
  with a vertex labelling. Case B (exactly one, on edge ``uv``) needs a ``u``-``v``
  detour of preferred cost below ``d_uv``; a union-find sweep in increasing ``d`` keeps
  only the edges whose endpoints are connected by strictly cheaper edges, and an
  ordinary shortest-path search of radius ``d_uv`` settles each survivor.

The graph comes from verified model rows (``recover_maxcut_graph``), never from
dimensions: an edge is a continuous variable tied to two binaries by all four XOR
rows. On a model without such rows both generators return no cuts.
"""

from __future__ import annotations

import heapq
import math
from abc import abstractmethod
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from branchcut.api import Cut, CutGenerator, MatrixProblem, SeparationContext

SNAP = 1e-9          # LP values this close to 0, 1/2 or 1 are treated as exactly that
COEF_TOL = 1e-9      # tolerance when matching the XOR rows of the model


# --------------------------------------------------------------------------------------
# graph recovery
# --------------------------------------------------------------------------------------

@dataclass
class MaxCutGraph:
    """Simple graph whose edge ``e = (u, v)`` is the model variable ``edge_var[e]``.

    Searches run on the 2-core (``core_vertices``, ``core_edges``, ``adj``): a vertex
    outside it lies on no cycle. The core depends on the graph only, not on the LP point.
    """

    vertex_var: np.ndarray                      # model variable of each graph vertex
    edges: list[tuple[int, int]]                # endpoints as graph vertex ids, u < v
    edge_var: np.ndarray                        # model variable of each edge
    adj: list[list[tuple[int, int]]] = field(init=False)   # core adjacency: (neighbour, edge)
    core_vertices: list[int] = field(init=False)
    core_edges: list[int] = field(init=False)

    def __post_init__(self) -> None:
        n = len(self.vertex_var)
        full: list[dict[int, int]] = [{} for _ in range(n)]
        for e, (u, v) in enumerate(self.edges):
            if u == v or v in full[u]:
                raise ValueError("MaxCutGraph needs a simple graph")
            full[u][v] = e
            full[v][u] = e
        stack = [v for v in range(n) if len(full[v]) <= 1]
        while stack:                            # peel vertices of degree <= 1
            v = stack.pop()
            for w in list(full[v]):
                del full[w][v]
                if len(full[w]) == 1:
                    stack.append(w)
            full[v].clear()
        self.adj = [sorted(nb.items()) for nb in full]
        self.core_vertices = [v for v in range(n) if self.adj[v]]
        self.core_edges = sorted({e for nb in self.adj for _, e in nb})

    @property
    def num_vertices(self) -> int:
        return len(self.vertex_var)

    def point(self, x) -> tuple[list[float], list[float]]:
        """Edge values at ``x``: raw, and cleaned (clipped to [0, 1], snapped to 0, 1/2, 1)."""
        raw = np.asarray(x, float)[self.edge_var]
        y = np.clip(raw, 0.0, 1.0)
        y[y < SNAP] = 0.0
        y[y > 1.0 - SNAP] = 1.0
        y[np.abs(y - 0.5) < SNAP] = 0.5
        return raw.tolist(), y.tolist()


def graph_from_edges(n: int, edges) -> MaxCutGraph:
    """Graph on vertices ``0..n-1`` whose edge ``e`` is variable ``n + e`` (generator layout)."""
    edges = [(min(u, v), max(u, v)) for u, v in edges]
    return MaxCutGraph(np.arange(n), edges, n + np.arange(len(edges)))


def recover_maxcut_graph(problem: MatrixProblem) -> MaxCutGraph | None:
    """Edges proven by the model rows, or None when there are none.

    A continuous variable ``y`` is an edge between binaries ``p`` and ``q`` only if all
    four rows ``y >= p - q``, ``y >= q - p``, ``y <= p + q`` and ``y <= 2 - p - q`` are
    present (up to positive scaling), which forces ``y = p XOR q`` at every integer
    point. Rows on three continuous variables (triangle inequalities) and everything
    else are ignored, so the odd-cycle inequalities of the recovered graph stay valid
    whatever else the model contains. A variable tied to two different pairs is skipped,
    and of several variables tied to one pair only the first is kept.
    """
    binary, integer = problem.is_binary, problem.is_integer
    seen: dict[tuple[int, int, int], int] = {}
    for idx, val, rhs in problem.less_equal_rows():
        if len(idx) != 3:
            continue
        cont = [k for k in range(3) if not integer[idx[k]]]
        if len(cont) != 1:
            continue
        k = cont[0]
        rest = [j for j in range(3) if j != k]
        if not (binary[idx[rest[0]]] and binary[idx[rest[1]]]) or val[k] == 0:
            continue
        a, b = val / abs(val[k]), rhs / abs(val[k])
        if np.any(np.abs(np.abs(a) - 1.0) > COEF_TOL):
            continue
        (p, sp), (q, sq) = sorted((int(idx[j]), bool(a[j] > 0)) for j in rest)
        if p == q:
            continue
        if a[k] > 0:                            # upper bounds on y
            if not sp and not sq and abs(b) <= COEF_TOL:
                code = 2                        # y <= p + q
            elif sp and sq and abs(b - 2.0) <= COEF_TOL:
                code = 3                        # y <= 2 - p - q
            else:
                continue
        elif sp != sq and abs(b) <= COEF_TOL:
            code = 0 if sp else 1               # y >= p - q, y >= q - p
        else:
            continue
        key = (int(idx[k]), p, q)
        seen[key] = seen.get(key, 0) | (1 << code)
    complete = sorted(key for key, mask in seen.items() if mask == 15)
    pairs_of = Counter(key[0] for key in complete)
    by_pair: dict[tuple[int, int], int] = {}
    for yvar, p, q in complete:
        if pairs_of[yvar] == 1:
            by_pair.setdefault((p, q), yvar)
    if not by_pair:
        return None
    vertex_var = np.array(sorted({v for pair in by_pair for v in pair}), int)
    local = {int(v): i for i, v in enumerate(vertex_var)}
    edges = sorted((local[p], local[q], yvar) for (p, q), yvar in by_pair.items())
    return MaxCutGraph(vertex_var, [(u, v) for u, v, _ in edges], np.array([e[2] for e in edges], int))


# --------------------------------------------------------------------------------------
# shared machinery: shortest paths, closed walks, candidate pool
# --------------------------------------------------------------------------------------

def _dijkstra(arcs, source: int, target: int | None, limit: float, stats: Counter):
    """Shortest paths from ``source`` over ``arcs[state] = [(next, cost, edge), ...]``.

    Only labels with distance below ``limit`` are created. Stops as soon as the label
    of ``target`` cannot improve (``None``: runs until no label is left), so on return
    every state in ``dist`` that matters to the caller has its final distance: ``target``
    if it is there at all, and every state when there was no target.
    Returns ``(dist, pred)``.
    """
    dist = {source: 0.0}
    pred: dict[int, tuple[int, int]] = {}
    done: set[int] = set()
    heap = [(0.0, source)]
    pop, push, get = heapq.heappop, heapq.heappush, dist.get
    while heap:
        dv, v = pop(heap)
        if v in done:
            continue
        if dv >= get(target, math.inf):         # also true when the target itself is popped
            break
        done.add(v)
        for w, c, e in arcs[v]:
            nd = dv + c
            if nd < get(w, limit):
                dist[w] = nd
                pred[w] = (v, e)
                push(heap, (nd, w))
    stats["sources"] += 1
    stats["settled"] += len(done)
    stats["scanned"] += sum(len(arcs[v]) for v in done)
    return dist, pred


def _closed_walk(pred, source: int, target: int):
    """Vertices, edges and roles of the doubled-graph path ``source -> target`` (reversed)."""
    verts, edges, roles = [target >> 1], [], []
    state = target
    while state != source:
        prev, e = pred[state]
        edges.append(e)
        roles.append((prev ^ state) & 1)        # role 1 = the transition changes parity
        verts.append(prev >> 1)
        state = prev
    return verts, edges, roles


def odd_simple_cycles(verts, edges, roles) -> list[tuple[list[int], list[int]]]:
    """Odd simple cycles of a closed walk; ``edges[i]`` joins ``verts[i]`` and ``verts[i+1]``.

    The walk is cut at every repeated vertex into simple cycles and two-edge pieces
    that use one edge back and forth. An odd walk has an odd piece; an odd two-edge
    piece uses its edge in both roles and costs exactly 1, so if the walk costs less
    than 1 an odd *cycle* of at most the walk's cost is among the pieces returned.
    """
    out = []
    path, pos = [verts[0]], {verts[0]: 0}
    se: list[int] = []
    sr: list[int] = []
    for i, e in enumerate(edges):
        se.append(e)
        sr.append(roles[i])
        v = verts[i + 1]
        j = pos.get(v)
        if j is None:
            pos[v] = len(path)
            path.append(v)
            continue
        ce, cr = se[j:], sr[j:]
        del se[j:], sr[j:]
        for w in path[j + 1:]:
            del pos[w]
        del path[j + 1:]
        if len(ce) >= 3 and sum(cr) & 1:
            out.append((ce, cr))
    return out


@dataclass
class SeparationResult:
    """Violated inequalities ``(violation, F, C \\ F)`` as edge-id tuples, strongest first."""

    inequalities: list[tuple[float, tuple[int, ...], tuple[int, ...]]]
    stats: dict[str, int]

    @property
    def best_violation(self) -> float:
        """Strongest violation found, whatever cap is applied to the cuts later."""
        return self.inequalities[0][0] if self.inequalities else 0.0

    def cuts(self, graph: MaxCutGraph, family: str) -> list[Cut]:
        ev = graph.edge_var
        return [Cut({**{int(ev[e]): 1.0 for e in F}, **{int(ev[e]): -1.0 for e in N}},
                    float(len(F) - 1), family) for _, F, N in self.inequalities]


class _Pool:
    """Candidate inequalities, deduplicated by (F, C \\ F)."""

    def __init__(self) -> None:
        self.items: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()

    def add(self, edges, roles) -> None:
        self.items.add((tuple(sorted(e for e, r in zip(edges, roles) if r)),
                        tuple(sorted(e for e, r in zip(edges, roles) if not r))))

    def finish(self, raw: list[float], min_violation: float, stats: Counter) -> SeparationResult:
        """Recompute each violation at the original LP point; rank by it (ties: shorter cycle)."""
        ranked = []
        for F, N in self.items:
            violation = math.fsum(raw[e] for e in F) - math.fsum(raw[e] for e in N) - (len(F) - 1)
            if violation > min_violation:
                ranked.append((violation, F, N))
        ranked.sort(key=lambda t: (-t[0], len(t[1]) + len(t[2]), t[1], t[2]))
        stats["found"] = len(ranked)
        return SeparationResult(ranked, dict(stats))


def _greedy_cover(items, edges) -> dict[int, list[int]]:
    """Greedy vertex cover of the edges ``items``: ``{chosen vertex: edges it covers}``."""
    incident: dict[int, list[int]] = {}
    for e in items:
        for v in edges[e]:
            incident.setdefault(v, []).append(e)
    degree = {v: len(es) for v, es in incident.items()}
    heap = [(-k, v) for v, k in degree.items()]
    heapq.heapify(heap)
    covered: set[int] = set()
    cover: dict[int, list[int]] = {}
    while heap:
        k, v = heapq.heappop(heap)
        if degree[v] == 0:
            continue
        if -k != degree[v]:                     # stale entry
            heapq.heappush(heap, (-degree[v], v))
            continue
        mine = [e for e in incident[v] if e not in covered]
        for e in mine:
            covered.add(e)
            a, b = edges[e]
            degree[b if a == v else a] -= 1
        degree[v] = 0
        cover[v] = mine
    return cover


# --------------------------------------------------------------------------------------
# classical separation
# --------------------------------------------------------------------------------------

def separate_classical(graph: MaxCutGraph, x, min_violation: float = 1e-6) -> SeparationResult:
    """Doubled-graph separation from every (core) vertex, distances cut off at 1."""
    raw, y = graph.point(x)
    limit = 1.0 - min_violation
    stats: Counter = Counter()
    arcs: list[list[tuple[int, float, int]]] = [[] for _ in range(2 * graph.num_vertices)]
    for e in graph.core_edges:
        u, v = graph.edges[e]
        even, odd = y[e], 1.0 - y[e]
        if even < limit:                        # e outside F: parity kept
            arcs[2 * u].append((2 * v, even, e))
            arcs[2 * u + 1].append((2 * v + 1, even, e))
            arcs[2 * v].append((2 * u, even, e))
            arcs[2 * v + 1].append((2 * u + 1, even, e))
        if odd < limit:                         # e in F: parity flipped
            arcs[2 * u].append((2 * v + 1, odd, e))
            arcs[2 * u + 1].append((2 * v, odd, e))
            arcs[2 * v].append((2 * u + 1, odd, e))
            arcs[2 * v + 1].append((2 * u, odd, e))
    pool = _Pool()
    for s in graph.core_vertices:
        _, pred = _dijkstra(arcs, 2 * s, 2 * s + 1, limit, stats)
        if 2 * s + 1 in pred:
            for cycle in odd_simple_cycles(*_closed_walk(pred, 2 * s, 2 * s + 1)):
                pool.add(*cycle)
    return pool.finish(raw, min_violation, stats)


# --------------------------------------------------------------------------------------
# two-case separation
# --------------------------------------------------------------------------------------

def separate_two_case(graph: MaxCutGraph, x, min_violation: float = 1e-6, *, case_a: bool = True,
                      case_b: bool = True, local_flips: bool = True) -> SeparationResult:
    """Two-case exact separation (module docstring). The keyword switches exist for tests
    and ablations: ``case_a`` / ``case_b`` turn a case off (the result is then no longer
    exact), and ``local_flips=False`` keeps the spanning-forest labels as they are instead
    of flipping vertex labels while that lowers the number of disagreement edges (fewer
    Case A roots; exactness holds for any labelling).
    """
    raw, y = graph.point(x)
    limit = 1.0 - min_violation
    stats: Counter = Counter()
    edges, adj, n = graph.edges, graph.adj, graph.num_vertices
    d = [min(v, 1.0 - v) for v in y]                 # cost of the preferred role
    pi = [1 if v > 0.5 else 0 for v in y]            # preferred role (a tie at 1/2 takes role 0)
    pool = _Pool()

    # Sweep the edges in increasing d with union-find. An edge whose endpoints are not yet
    # connected by strictly cheaper edges has no detour cheaper than itself (Case B), and
    # the edges that merge two components form a minimum-d spanning forest (Case A labels).
    order = sorted(graph.core_edges, key=d.__getitem__)
    parent = list(range(n))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    candidates: list[int] = []                       # Case B survivors of the sweep
    forest: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    i = 0
    while i < len(order):
        j, group_d = i, d[order[i]]
        while j < len(order) and d[order[j]] == group_d:
            j += 1
        if case_b and group_d > min_violation:
            for e in order[i:j]:                     # query the whole group before merging it
                u, v = edges[e]
                if find(u) == find(v):
                    candidates.append(e)
        for e in order[i:j]:
            u, v = edges[e]
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[ru] = rv
                forest[u].append((v, e))
                forest[v].append((u, e))
        i = j

    if case_a:
        # Any 0/1 vertex labelling works: a cycle is odd in its preferred roles exactly
        # when it has an odd number of edges whose role disagrees with the labels.
        label = [-1] * n
        for root in graph.core_vertices:
            if label[root] >= 0:
                continue
            label[root] = 0
            queue = [root]
            for u in queue:
                for v, e in forest[u]:
                    if label[v] < 0:
                        label[v] = label[u] ^ pi[e]
                        queue.append(v)
        if local_flips:
            bad = [0] * n
            deg = [0] * n
            for e in graph.core_edges:
                u, v = edges[e]
                deg[u] += 1
                deg[v] += 1
                if label[u] ^ label[v] != pi[e]:
                    bad[u] += 1
                    bad[v] += 1
            work = [v for v in graph.core_vertices if 2 * bad[v] > deg[v]]
            while work:
                v = work.pop()
                if 2 * bad[v] <= deg[v]:
                    continue
                label[v] ^= 1                        # strictly fewer disagreements in total
                bad[v] = deg[v] - bad[v]
                for w, e in adj[v]:
                    if label[v] ^ label[w] != pi[e]:
                        bad[w] += 1
                        if 2 * bad[w] > deg[w]:
                            work.append(w)
                    else:
                        bad[w] -= 1
        disagree = [e for e in graph.core_edges
                    if label[edges[e][0]] ^ label[edges[e][1]] != pi[e]]
        stats["disagreements"] = len(disagree)
        if disagree:
            arcs: list[list[tuple[int, float, int]]] = [[] for _ in range(2 * n)]
            for e in graph.core_edges:
                u, v = edges[e]
                c, r = d[e], pi[e]
                arcs[2 * u].append((2 * v + r, c, e))
                arcs[2 * u + 1].append((2 * v + 1 - r, c, e))
                arcs[2 * v].append((2 * u + r, c, e))
                arcs[2 * v + 1].append((2 * u + 1 - r, c, e))
            for s in sorted(_greedy_cover(disagree, edges)):
                _, pred = _dijkstra(arcs, 2 * s, 2 * s + 1, limit, stats)
                if 2 * s + 1 in pred:
                    for cycle in odd_simple_cycles(*_closed_walk(pred, 2 * s, 2 * s + 1)):
                        pool.add(*cycle)
        stats["sources_a"], stats["settled_a"] = stats["sources"], stats["settled"]

    if candidates:
        radius = max(d[e] for e in candidates) - min_violation
        plain: list[list[tuple[int, float, int]]] = [[] for _ in range(n)]
        for e in graph.core_edges:
            if d[e] < radius:
                u, v = edges[e]
                plain[u].append((v, d[e], e))
                plain[v].append((u, d[e], e))
        for s, mine in sorted(_greedy_cover(candidates, edges).items()):
            dist, pred = _dijkstra(plain, s, None, max(d[e] for e in mine) - min_violation, stats)
            for e in mine:
                u, v = edges[e]
                t = v if u == s else u
                if dist.get(t, math.inf) >= d[e] - min_violation:
                    continue
                path = []
                while t != s:                        # shortest detour; it cannot contain e
                    t, f = pred[t]
                    path.append(f)
                roles = [pi[f] for f in path]
                # e takes whichever role makes the pattern odd. If that is its preferred
                # role, the all-preferred cycle is at least as violated as any pattern
                # that uses e in its other role.
                roles.append(1 - (sum(roles) & 1))
                pool.add(path + [e], roles)
    stats["candidates_b"] = len(candidates)
    stats["sources_b"] = stats["sources"] - stats["sources_a"]
    stats["settled_b"] = stats["settled"] - stats["settled_a"]
    return pool.finish(raw, min_violation, stats)


# --------------------------------------------------------------------------------------
# cut generators
# --------------------------------------------------------------------------------------

class _OddCycleCuts(CutGenerator):
    """Shared wrapper: recover the graph once, separate at the root, publish counters."""

    placement = "node"
    validation_fixtures = "maxcut"
    reported: tuple[str, ...] = ("sources", "settled")     # counters published in last_stats

    def __init__(self, min_violation: float = 1e-4, root_only: bool = True):
        self.min_violation = min_violation
        self.root_only = root_only
        self.graph: MaxCutGraph | None = None

    def prepare(self, problem: MatrixProblem, seed: int) -> None:
        self.graph = recover_maxcut_graph(problem)     # None: unsupported model, no cuts
        self.calls = 0
        self.last: SeparationResult | None = None      # full result of the latest call, before any cap

    @abstractmethod
    def search(self, x) -> SeparationResult:
        """All violated inequalities found at ``x``, strongest first."""

    def separate(self, ctx: SeparationContext) -> list[Cut]:
        if self.graph is None or (self.root_only and ctx.node_count > 0):
            return []
        self.last = result = self.search(ctx.x)
        self.calls += 1
        self.last_stats = {key: result.stats.get(key, 0) for key in self.reported}
        return result.cuts(self.graph, self.name)      # the harness keeps the first max_cuts_per_round


class ClassicalOddCycleCuts(_OddCycleCuts):
    """Odd-cycle cuts for Max-Cut, classical doubled-graph separation from every vertex."""

    name = "odd_cycle_classical"

    def search(self, x) -> SeparationResult:
        return separate_classical(self.graph, x, self.min_violation)


class TwoCaseOddCycleCuts(_OddCycleCuts):
    """Odd-cycle cuts for Max-Cut, two-case separation (preferred roles + one exception)."""

    name = "odd_cycle_two_case"
    reported = ("sources", "sources_a", "sources_b", "settled", "settled_a", "settled_b")

    def __init__(self, min_violation: float = 1e-4, root_only: bool = True, local_flips: bool = True):
        super().__init__(min_violation, root_only)
        self.local_flips = local_flips

    def search(self, x) -> SeparationResult:
        return separate_two_case(self.graph, x, self.min_violation, local_flips=self.local_flips)
