"""General mixed-integer rounding cuts from aggregated model rows."""

from __future__ import annotations

import math

import numpy as np

from branchcut.api import Cut, CutGenerator, MatrixProblem, SeparationContext


class AggregationMIRCuts(CutGenerator):
    """Generate MIR cuts from active rows and nonnegative two-row aggregations.

    Variables are shifted or complemented at finite bounds before applying the
    MIR function. Rows containing nonzero coefficients on free variables are
    skipped because this separator does not split free variables.
    """

    name = "aggregation_mir"
    placement = "root"

    def __init__(self, max_rows: int = 32, max_pairs: int = 128,
                 max_row_terms: int = 500, max_scales: int = 8,
                 min_fractionality: float = 0.01, min_violation: float = 1e-5,
                 max_cuts: int = 20):
        self.max_rows = max_rows
        self.max_pairs = max_pairs
        self.max_row_terms = max_row_terms
        self.max_scales = max_scales
        self.min_fractionality = min_fractionality
        self.min_violation = min_violation
        self.max_cuts = max_cuts

    @staticmethod
    def validation_example():
        problem = MatrixProblem.from_dense(
            objective=[1, 0],
            A=[[0.5, 1.0], [0.5, -1.0]],
            senses=["<", "<"],
            rhs=[1.0, -0.5],
            lb=[0, 0],
            ub=[1, 1],
            is_integer=[True, True],
            maximize=True,
        )
        return problem, np.array([0.5, 0.75])

    def prepare(self, problem: MatrixProblem, seed: int) -> None:
        del seed
        self.problem = problem
        self.rows = []
        for idx, coef, rhs in problem.less_equal_rows():
            if (not len(idx) or len(idx) > self.max_row_terms
                    or not np.isfinite(coef).all() or not np.isfinite(rhs)):
                continue
            self.rows.append((idx.copy(), coef.copy(), float(rhs)))

    def _active_rows(self, x: np.ndarray):
        ranked = []
        for row in self.rows:
            idx, coef, rhs = row
            lhs = float(coef @ x[idx])
            slack = rhs - lhs
            if slack < -1e-6:
                continue
            score = max(0.0, slack) / max(1.0, float(np.abs(coef).sum()))
            ranked.append((score, row))
        ranked.sort(key=lambda item: item[0])
        return [row for _, row in ranked[:self.max_rows]]

    def _aggregations(self, rows, x: np.ndarray):
        for idx, coef, rhs in rows:
            yield {int(j): float(a) for j, a in zip(idx, coef) if a != 0.0}, rhs

        pair_count = 0
        for p, (idx_a, coef_a, rhs_a) in enumerate(rows):
            map_a = {int(j): float(a) for j, a in zip(idx_a, coef_a)}
            for idx_b, coef_b, rhs_b in rows[p + 1:]:
                if pair_count >= self.max_pairs:
                    return
                pair_count += 1
                map_b = {int(j): float(a) for j, a in zip(idx_b, coef_b)}
                yield self._combine(map_a, map_b, 1.0, 1.0), rhs_a + rhs_b

                shared_continuous = [j for j in map_a.keys() & map_b.keys()
                                     if not self.problem.is_integer[j]
                                     and map_a[j] * map_b[j] < 0.0]
                if shared_continuous:
                    j = max(shared_continuous,
                            key=lambda k: min(abs(map_a[k]), abs(map_b[k])))
                    wa, wb = abs(map_b[j]), abs(map_a[j])
                    norm = max(wa, wb)
                    wa, wb = wa / norm, wb / norm
                    yield self._combine(map_a, map_b, wa, wb), wa * rhs_a + wb * rhs_b

    @staticmethod
    def _combine(a, b, wa: float, wb: float) -> dict[int, float]:
        out = {j: wa * value for j, value in a.items()}
        for j, value in b.items():
            out[j] = out.get(j, 0.0) + wb * value
        return {j: value for j, value in out.items() if value != 0.0}

    @staticmethod
    def _finite_bound(value: float) -> bool:
        return math.isfinite(value) and abs(value) < 1e20

    def _transforms(self, x: np.ndarray):
        n = self.problem.num_vars
        shift = np.zeros(n)
        sign = np.ones(n)
        supported = np.ones(n, dtype=bool)
        for j in range(n):
            lo, up = float(self.problem.lb[j]), float(self.problem.ub[j])
            has_lo, has_up = self._finite_bound(lo), self._finite_bound(up)
            if self.problem.is_integer[j]:
                if has_lo:
                    lo = float(np.ceil(lo - 1e-9))
                if has_up:
                    up = float(np.floor(up + 1e-9))
            if has_lo and has_up:
                if lo > up:
                    supported[j] = False
                elif lo == up:
                    shift[j], sign[j] = lo, 0.0
                elif x[j] - lo <= up - x[j]:
                    shift[j], sign[j] = lo, 1.0
                else:
                    shift[j], sign[j] = up, -1.0
            elif has_lo:
                shift[j], sign[j] = lo, 1.0
            elif has_up:
                shift[j], sign[j] = up, -1.0
            else:
                supported[j] = False
        return shift, sign, supported

    def _scales(self, coef: dict[int, float], x: np.ndarray) -> list[float]:
        fractional = []
        for j, a in coef.items():
            if not self.problem.is_integer[j] or a == 0.0:
                continue
            f = x[j] - np.floor(x[j])
            distance = min(f, 1.0 - f)
            if distance > self.min_fractionality:
                fractional.append((distance, abs(a)))
        fractional.sort(reverse=True)
        candidates = [1.0]
        candidates.extend(value for _, value in fractional[:self.max_scales - 1])
        scales = []
        for value in candidates:
            if not math.isfinite(value) or value <= 1e-12 or value > 1e12:
                continue
            if not any(abs(value - old) <= 1e-10 * max(1.0, value, old) for old in scales):
                scales.append(value)
        return scales

    def _mir_cut(self, coef: dict[int, float], rhs: float, scale: float,
                 shift: np.ndarray, sign: np.ndarray,
                 supported: np.ndarray) -> Cut | None:
        transformed = {}
        rhs_y = rhs
        for j, a in coef.items():
            if a == 0.0:
                continue
            if not supported[j]:
                return None
            rhs_y -= a * shift[j]
            a_y = a * sign[j]
            if sign[j] != 0.0 and a_y != 0.0:
                transformed[j] = a_y / scale
        rhs_y /= scale
        if not transformed or not math.isfinite(rhs_y):
            return None

        f0 = rhs_y - np.floor(rhs_y)
        if not self.min_fractionality < f0 < 1.0 - self.min_fractionality:
            return None
        floor_a = {j: float(np.floor(a)) for j, a in transformed.items()}
        frac_a = {j: a - floor_a[j] for j, a in transformed.items()}

        alpha_y = {}
        for j, a in transformed.items():
            if self.problem.is_integer[j]:
                alpha_y[j] = floor_a[j] + max(0.0, frac_a[j] - f0) / (1.0 - f0)
            elif a < 0.0:
                alpha_y[j] = a / (1.0 - f0)
        rhs_cut = float(np.floor(rhs_y))

        alpha_x = {}
        rhs_x = rhs_cut
        for j, a_y in alpha_y.items():
            a_x = a_y * sign[j]
            rhs_x += a_x * shift[j]
            if a_x != 0.0:
                alpha_x[j] = a_x
        if not alpha_x or not math.isfinite(rhs_x):
            return None

        norm_inf = max(abs(value) for value in alpha_x.values())
        if not math.isfinite(norm_inf) or norm_inf == 0.0:
            return None
        alpha_x = {j: value / norm_inf for j, value in alpha_x.items()}
        rhs_x /= norm_inf
        cut = Cut(alpha_x, rhs_x, family=self.name)
        return cut

    def separate(self, ctx: SeparationContext) -> list[Cut]:
        if not self.rows or not len(ctx.fractional()):
            return []
        shift, sign, supported = self._transforms(ctx.x)
        candidates = []
        seen = set()

        for coef, rhs in self._aggregations(self._active_rows(ctx.x), ctx.x):
            if not coef:
                continue
            for scale in self._scales(coef, ctx.x):
                cut = self._mir_cut(coef, rhs, scale, shift, sign, supported)
                if cut is None:
                    continue
                signature = (tuple((j, round(a, 9)) for j, a in sorted(cut.coefficients.items())),
                             round(cut.rhs, 9))
                if signature in seen:
                    continue
                seen.add(signature)
                violation = float(cut.violation(ctx.x))
                if violation <= self.min_violation:
                    continue
                efficacy = violation / math.sqrt(sum(a * a for a in cut.coefficients.values()))
                candidates.append((efficacy, cut))

        candidates.sort(key=lambda item: item[0], reverse=True)
        return [cut for _, cut in candidates[:self.max_cuts]]
