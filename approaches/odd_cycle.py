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
dimensions. Besides the full form (all four XOR rows, ``y = XOR``) it accepts the
one-sided forms found in MIPLIB's Max-Cut instances (Balanced Subgraph: ``toll-like``,
``tanglegram4``, ``tanglegram6``): a variable tied only by ``y >= XOR`` may only be left
out of ``F``, one tied only by ``y <= XOR`` may only be put in it, and a variable tied
to ``1 - XOR`` is used as ``1 - y``. Such an edge has a single role, which is then its
preferred role whatever it costs, and it is never the Case B edge; on a model where
every edge is one-sided the two-case separator is Case A alone. On a model without
such rows both generators return no cuts.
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

OUT, IN, BOTH = 1, 2, 3     # roles an edge may take: outside F (y >= XOR), inside F (y <= XOR)


@dataclass
class MaxCutGraph:
    """Loopless graph whose edge ``e = (u, v)`` is the model variable ``edge_var[e]``.

    The edge value is ``y_e = x[edge_var[e]]``, or one minus that where ``flipped[e]``
    (the rows tie the variable to ``1 - XOR``). ``roles[e]`` is ``OUT``, ``IN`` or
    ``BOTH``: the sides on which the rows tie ``y_e`` to ``x_u XOR x_v``, hence the
    roles in which an inequality may use the edge. Parallel edges are allowed (several
    variables tied to one pair); two of them form a cycle of length two.

    Searches run on the 2-core (``core_vertices``, ``core_edges``, ``adj``): a vertex
    outside it lies on no cycle. The core depends on the graph only, not on the LP point.
    """

    vertex_var: np.ndarray                      # model variable of each graph vertex
    edges: list[tuple[int, int]]                # endpoints as graph vertex ids, u < v
    edge_var: np.ndarray                        # model variable of each edge
    roles: np.ndarray | None = None             # OUT, IN or BOTH per edge (default: BOTH)
    flipped: np.ndarray | None = None           # per edge: the variable is 1 - y (default: no)
    adj: list[list[tuple[int, int]]] = field(init=False)   # core adjacency: (neighbour, edge)
    core_vertices: list[int] = field(init=False)
    core_edges: list[int] = field(init=False)
    single: list[int] = field(init=False)                  # core edges with no parallel edge
    parallel: list[list[int]] = field(init=False)          # groups of parallel core edges

    def __post_init__(self) -> None:
        n = len(self.vertex_var)
        m = len(self.edges)
        self.roles = np.full(m, BOTH) if self.roles is None else np.asarray(self.roles, int)
        self.flipped = np.zeros(m, bool) if self.flipped is None else np.asarray(self.flipped, bool)
        incident: list[list[tuple[int, int]]] = [[] for _ in range(n)]
        for e, (u, v) in enumerate(self.edges):
            if not u < v:
                raise ValueError("MaxCutGraph needs edges (u, v) with u < v")
            incident[u].append((v, e))
            incident[v].append((u, e))
        alive = [True] * m
        degree = [len(inc) for inc in incident]
        stack = [v for v in range(n) if degree[v] <= 1]
        while stack:                            # peel vertices of degree <= 1
            v = stack.pop()
            for w, e in incident[v]:
                if alive[e]:
                    alive[e] = False
                    degree[w] -= 1
                    if degree[w] == 1:
                        stack.append(w)
        self.adj = [sorted((w, e) for w, e in inc if alive[e]) for inc in incident]
        self.core_vertices = [v for v in range(n) if self.adj[v]]
        self.core_edges = [e for e in range(m) if alive[e]]
        groups: dict[tuple[int, int], list[int]] = {}
        for e in self.core_edges:
            groups.setdefault(self.edges[e], []).append(e)
        self.single = [g[0] for g in groups.values() if len(g) == 1]
        self.parallel = [g for g in groups.values() if len(g) > 1]

    @property
    def num_vertices(self) -> int:
        return len(self.vertex_var)

    def point(self, x) -> tuple[list[float], list[float]]:
        """Edge values at ``x``: raw, and cleaned (clipped to [0, 1], snapped to 0, 1/2, 1)."""
        raw = np.asarray(x, float)[self.edge_var]
        raw = np.where(self.flipped, 1.0 - raw, raw)
        y = np.clip(raw, 0.0, 1.0)
        y[y < SNAP] = 0.0
        y[y > 1.0 - SNAP] = 1.0
        y[np.abs(y - 0.5) < SNAP] = 0.5
        return raw.tolist(), y.tolist()

    def active_edges(self, y: list[float]) -> list[int]:
        """Core edges to search at edge values ``y``: of parallel edges, a cheapest per role.

        A pattern never needs another parallel edge: swapping it for the cheapest one in
        the same role costs no more. (If one edge is the cheapest in both roles, no
        two-edge cycle on that pair costs less than 1.)
        """
        out = list(self.single)
        roles = self.roles
        for group in self.parallel:
            lo = min((e for e in group if roles[e] & OUT), key=y.__getitem__, default=None)
            hi = max((e for e in group if roles[e] & IN), key=y.__getitem__, default=None)
            if lo is not None:
                out.append(lo)
            if hi is not None and hi != lo:
                out.append(hi)
        return out


def graph_from_edges(n: int, edges, roles=None, flipped=None) -> MaxCutGraph:
    """Graph on vertices ``0..n-1`` whose edge ``e`` is variable ``n + e`` (generator layout)."""
    edges = [(min(u, v), max(u, v)) for u, v in edges]
    return MaxCutGraph(np.arange(n), edges, n + np.arange(len(edges)), roles, flipped)


def _row_code(upper: bool, sp: bool, sq: bool, b: float) -> int | None:
    """Which of the eight linking rows ``+-t + (+-p) + (+-q) <= b`` is (``sp``: p has +1)."""
    if upper:                                   # an upper bound on t
        if not sp and not sq and abs(b) <= COEF_TOL:
            return 2                            # t <= p + q
        if sp and sq and abs(b - 2.0) <= COEF_TOL:
            return 3                            # t <= 2 - p - q
        if sp != sq and abs(b - 1.0) <= COEF_TOL:
            return 6 if sp else 7               # t <= 1 - p + q, t <= 1 + p - q
    elif sp != sq:
        if abs(b) <= COEF_TOL:
            return 0 if sp else 1               # t >= p - q, t >= q - p
    elif abs(b - (1.0 if sp else -1.0)) <= COEF_TOL:
        return 4 if sp else 5                   # t >= p + q - 1, t >= 1 - p - q
    return None


def recover_maxcut_graph(problem: MatrixProblem) -> MaxCutGraph | None:
    """Edges proven by the model rows, or None when there are none.

    A variable ``t`` is an edge between two binaries ``p`` and ``q`` when rows on exactly
    these three variables (coefficients equal up to sign) tie it to ``XOR = p XOR q``:

    * ``t >= p - q`` and ``t >= q - p`` give ``t >= XOR`` (role ``OUT``);
    * ``t <= p + q`` and ``t <= 2 - p - q`` give ``t <= XOR`` (role ``IN``); all four
      rows force ``t = XOR`` at every integer point (``BOTH``);
    * ``t >= p + q - 1`` and ``t >= 1 - p - q`` give ``1 - t <= XOR`` (flipped, ``IN``),
      ``t <= 1 - p + q`` and ``t <= 1 + p - q`` give ``1 - t >= XOR`` (flipped, ``OUT``).

    If one of the three variables is not binary it is ``t``; if all are binary, each is
    tried. Everything else in the model is ignored (triangle rows, single rows of a
    pair), so the odd-cycle inequalities of the recovered graph, used in the recovered
    roles, stay valid whatever else the model contains. A variable tied to two different
    pairs or in both the plain and the flipped way is skipped; several variables tied to
    one pair are parallel edges.
    """
    binary = problem.is_binary
    seen: dict[tuple[int, int, int], int] = {}
    for idx, val, rhs in problem.less_equal_rows():
        if len(idx) != 3:
            continue
        scale = abs(val[0])
        if scale == 0 or np.any(np.abs(np.abs(val) / scale - 1.0) > COEF_TOL):
            continue
        other = [k for k in range(3) if not binary[idx[k]]]
        if len(other) > 1:
            continue
        a, b = val / scale, rhs / scale
        for k in other or range(3):
            (p, sp), (q, sq) = sorted((int(idx[j]), bool(a[j] > 0)) for j in range(3) if j != k)
            code = None if p == q else _row_code(a[k] > 0, sp, sq, b)
            if code is not None:
                key = (int(idx[k]), p, q)
                seen[key] = seen.get(key, 0) | (1 << code)
    complete = []
    for (var, p, q), mask in sorted(seen.items()):
        plain = (OUT if mask & 3 == 3 else 0) | (IN if mask & 12 == 12 else 0)
        flip = (IN if mask & 48 == 48 else 0) | (OUT if mask & 192 == 192 else 0)
        if bool(plain) != bool(flip):
            complete.append((var, p, q, plain or flip, bool(flip)))
    pairs_of = Counter(c[0] for c in complete)
    complete = [c for c in complete if pairs_of[c[0]] == 1]
    if not complete:
        return None
    vertex_var = np.array(sorted({v for c in complete for v in c[1:3]}), int)
    local = {int(v): i for i, v in enumerate(vertex_var)}
    edges = sorted((local[p], local[q], var, roles, flipped) for var, p, q, roles, flipped in complete)
    return MaxCutGraph(vertex_var, [(u, v) for u, v, *_ in edges], np.array([e[2] for e in edges], int),
                       np.array([e[3] for e in edges], int), np.array([e[4] for e in edges], bool))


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

    The walk is cut at every repeated vertex into simple cycles (two parallel edges
    count as one) and two-edge pieces that use one edge back and forth. An odd walk has
    an odd piece; an odd back-and-forth piece uses its edge in both roles and costs
    exactly 1, so if the walk costs less than 1 an odd *cycle* of at most the walk's
    cost is among the pieces returned.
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
        if sum(cr) & 1 and (len(ce) >= 3 or ce[0] != ce[1]):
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
        """The inequalities on the model variables (``y_e`` is ``1 - variable`` on a flipped edge)."""
        ev, flipped = graph.edge_var, graph.flipped
        out = []
        for _, F, N in self.inequalities:
            coefs = {int(ev[e]): -1.0 if flipped[e] else 1.0 for e in F}
            coefs.update((int(ev[e]), 1.0 if flipped[e] else -1.0) for e in N)
            rhs = len(F) - 1 - int(flipped[list(F)].sum()) + int(flipped[list(N)].sum())
            out.append(Cut(coefs, float(rhs), family))
        return out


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
    allowed = graph.roles.tolist()
    arcs: list[list[tuple[int, float, int]]] = [[] for _ in range(2 * graph.num_vertices)]
    for e in graph.active_edges(y):
        u, v = graph.edges[e]
        even = y[e] if allowed[e] & OUT else limit
        odd = 1.0 - y[e] if allowed[e] & IN else limit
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
    allowed = graph.roles.tolist()
    # Preferred role (a tie at 1/2 takes role 0; an edge with one role has no choice) and its
    # cost. Edges that are not searched cost infinity.
    pi = [int(v > 0.5) if r == BOTH else int(r == IN) for v, r in zip(y, allowed)]
    d = [math.inf] * len(edges)
    for e in graph.active_edges(y):
        d[e] = 1.0 - y[e] if pi[e] else y[e]
    # A one-role edge can cost up to 1; from `limit` on it is in no violated pattern.
    live = [e for e in graph.core_edges if d[e] < limit]
    pool = _Pool()

    # Sweep the edges in increasing d with union-find. An edge whose endpoints are not yet
    # connected by strictly cheaper edges has no detour cheaper than itself (Case B), and
    # the edges that merge two components form a minimum-d spanning forest (Case A labels).
    order = sorted(live, key=d.__getitem__)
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
                if allowed[e] == BOTH and find(u) == find(v):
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
            for e in live:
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
                    if d[e] >= limit:
                        continue
                    if label[v] ^ label[w] != pi[e]:
                        bad[w] += 1
                        if 2 * bad[w] > deg[w]:
                            work.append(w)
                    else:
                        bad[w] -= 1
        disagree = [e for e in live if label[edges[e][0]] ^ label[edges[e][1]] != pi[e]]
        stats["disagreements"] = len(disagree)
        if disagree:
            arcs: list[list[tuple[int, float, int]]] = [[] for _ in range(2 * n)]
            for e in live:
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
        for e in live:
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
    reported: tuple[str, ...] = ("sources", "settled")     # counters published in last_stats

    @staticmethod
    def validation_example():
        """A 5-cycle and a 4-cycle in the full form, a one-sided triangle, and a point
        violated on all three.

        All five edges of the odd cycle at 1 violate ``sum y <= 4`` by 1 (all roles
        preferred); the 4-cycle at (0.40, 0.05, 0.05, 0.05) violates the inequality
        with only its first edge in ``F`` by 0.25 (one non-preferred role). The triangle
        is in MIPLIB's Balanced Subgraph form: binary ``z`` with ``z >= 1 - XOR`` on its
        first edge and ``z >= XOR`` on the other two, so one ``z`` must be 1; all three
        at 0 violate ``z_1 + z_2 + z_3 >= 1`` by 1.
        """
        edges = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (5, 6), (6, 7), (7, 8), (5, 8)]
        triangle = [(9, 10), (10, 11), (9, 11)]
        n, m = 12, len(edges)
        rows, senses, rhs = [], [], []
        for e, (u, v) in enumerate(edges):
            for coef, sense, b in (([1, -1, 1], ">", 0.0), ([1, 1, -1], ">", 0.0),
                                   ([1, -1, -1], "<", 0.0), ([1, 1, 1], "<", 2.0)):
                rows.append((np.array([n + e, u, v]), np.array(coef, float)))
                senses.append(sense)
                rhs.append(b)
        for e, (u, v) in enumerate(triangle):
            for coef, sense, b in ((([1, 1, 1], ">", 1.0), ([-1, 1, 1], "<", 1.0)) if e == 0 else
                                   (([1, -1, 1], ">", 0.0), ([1, 1, -1], ">", 0.0))):
                rows.append((np.array([n + m + e, u, v]), np.array(coef, float)))
                senses.append(sense)
                rhs.append(b)
        size = n + m + 3
        is_integer = np.ones(size, bool)
        is_integer[n:n + m] = False
        problem = MatrixProblem(np.concatenate([np.zeros(n), np.ones(m), -np.ones(3)]), tuple(rows),
                                tuple(senses), np.array(rhs), np.zeros(size), np.ones(size), is_integer,
                                maximize=True)
        return problem, np.concatenate([np.full(n, 0.5), np.ones(5), [0.40, 0.05, 0.05, 0.05], np.zeros(3)])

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
