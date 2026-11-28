"""Conflict-clique cuts from nonnegative packing rows over binary variables."""

from __future__ import annotations

import numpy as np

from branchcut.api import Cut, CutGenerator, MatrixProblem, SeparationContext


class ConflictCliqueCuts(CutGenerator):
    """Separate clique inequalities implied by pairwise conflicts in packing rows."""

    name = "conflict_clique"

    @staticmethod
    def validation_example():
        problem = MatrixProblem.from_dense(
            objective=[1, 1, 1],
            A=[[1, 1, 0], [0, 1, 1], [1, 0, 1]],
            senses=["<", "<", "<"],
            rhs=[1, 1, 1],
            lb=[0, 0, 0],
            ub=[1, 1, 1],
            is_integer=[True, True, True],
            maximize=True,
        )
        return problem, np.array([0.5, 0.5, 0.5])

    def __init__(self, min_violation: float = 1e-4, max_row_terms: int = 1000,
                 max_seeds: int = 32):
        self.min_violation = min_violation
        self.max_row_terms = max_row_terms
        self.max_seeds = max_seeds

    def prepare(self, problem: MatrixProblem, seed: int) -> None:
        del seed
        binary = problem.is_binary.copy()
        lower = problem.lb
        for idx, coef, rhs in problem.less_equal_rows():
            if not len(idx) or np.any(coef < 0) or not np.isfinite(lower[idx]).all():
                continue
            row_at_lower = float(coef @ lower[idx])
            for j, a in zip(idx, coef):
                if binary[j] or not problem.is_integer[j] or lower[j] < 0 or a <= 0:
                    continue
                implied_ub = (rhs - row_at_lower + a * lower[j]) / a
                if np.floor(implied_ub + 1e-9) <= 1:
                    binary[j] = True

        adjacency = [set() for _ in range(problem.num_vars)]
        for idx, coef, rhs in problem.less_equal_rows():
            if not len(idx) or len(idx) > self.max_row_terms:
                continue
            if not binary[idx].all() or np.any(coef < 0):
                continue

            order = np.argsort(coef)
            sorted_idx = idx[order]
            sorted_coef = coef[order]
            for p in range(len(sorted_idx) - 1):
                first_coef = sorted_coef[p]
                if first_coef + sorted_coef[-1] <= rhs + 1e-9:
                    continue
                q0 = max(p + 1, int(np.searchsorted(
                    sorted_coef, rhs - first_coef + 1e-9, side="right")))
                first = int(sorted_idx[p])
                for q in range(q0, len(sorted_idx)):
                    second = int(sorted_idx[q])
                    adjacency[first].add(second)
                    adjacency[second].add(first)

        self.adjacency = adjacency
        self.binary = binary

    def separate(self, ctx: SeparationContext) -> list[Cut]:
        active = np.flatnonzero(self.binary & (ctx.x > 1e-9)
                                & np.fromiter((bool(row) for row in self.adjacency),
                                              bool, len(self.adjacency)))
        order = active[np.argsort(-ctx.x[active])]
        seen = set()
        violated = []

        for seed in order[:self.max_seeds]:
            seed = int(seed)
            clique = [seed]
            candidates = set(self.adjacency[seed])
            for var in order:
                var = int(var)
                if var not in candidates:
                    continue
                clique.append(var)
                candidates.intersection_update(self.adjacency[var])

            if len(clique) < 2:
                continue
            key = tuple(sorted(clique))
            if key in seen:
                continue
            seen.add(key)
            violation = float(ctx.x[list(clique)].sum() - 1.0)
            if violation > self.min_violation:
                violated.append((violation, clique))

        violated.sort(key=lambda item: item[0], reverse=True)
        return [Cut({j: 1.0 for j in clique}, 1.0, family=self.name)
                for _, clique in violated]
