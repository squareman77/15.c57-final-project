"""Replay cut strategies on identical recorded root LP points.

An end-to-end benchmark cannot tell a cheaper separator from a luckier cut batch: two
generators return different cuts, so the solver visits different LP points afterwards.
A replay removes that confound. For the instances and settings of an experiment config it

1. records root LP points with each strategy attached in turn and keeps every distinct
   point: the points Gurobi passes to the root callback (``source = "callback"``, the
   strategy's own settings, node limit 1) and the points of the manual root rounds on the
   plain LP relaxation (``source = "lp_rounds"``, Gurobi's cuts off), which stop at the
   first point where the generators find nothing;
2. calls every strategy's generators on every recorded point and reports the time (best
   of ``repeats``), the strongest violation among the cuts returned, their number, and
   whatever counters a generator publishes in ``last_stats``.

Generators are called directly, so the per-round cut cap of a solve does not apply and
the strongest violation is the generator's own. Generators that need the tableau cannot
be replayed. Results go to ``results/<config name>/replay-<timestamp>/``: ``points.npz``,
``replay.jsonl`` (one row per point), ``replay.md`` and ``environment.json``.
"""

from __future__ import annotations

import gc
import json
import shutil
import time
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from branchcut.core.cuts import CutGenerator, SeparationContext
from branchcut.core.types import Instance
from branchcut.pipeline.benchmark import environment
from branchcut.pipeline.config import ExperimentConfig
from branchcut.pipeline.registry import Registry, Strategy, resolve_strategy
from branchcut.pipeline.report import _md
from branchcut.scenarios import build_instances
from branchcut.solver import GurobiSolver, RunSpec

SOURCES = ("callback", "lp_rounds")


class _Recorder(CutGenerator):
    """Passes every call through to ``inner``; keeps the root LP points when given a sink."""

    def __init__(self, inner: CutGenerator, sink: list[np.ndarray] | None):
        self.inner, self.sink = inner, sink
        self.name, self.placement, self.needs_tableau = inner.name, inner.placement, inner.needs_tableau

    def prepare(self, problem, seed):
        self.inner.prepare(problem, seed)

    def separate(self, ctx):
        if self.sink is not None and ctx.node_count == 0:
            self.sink.append(np.array(ctx.x, float))
        return self.inner.separate(ctx)


def replay_strategies(config: ExperimentConfig, registry: Registry, only=None) -> dict[str, Strategy]:
    """The strategies to replay: ``only``, or every config strategy that has generators."""
    labels = list(only) if only else [s for s in config.strategies
                                      if resolve_strategy(s, registry, config.variants).generators]
    strategies = {label: resolve_strategy(label, registry, config.variants) for label in labels}
    for label, strategy in strategies.items():
        if not strategy.generators:
            raise ValueError(f"strategy {label!r} has no cut generator to replay")
        tableau = [g for g in strategy.generators if registry.generators[g].needs_tableau]
        if tableau:
            raise ValueError(f"strategy {label!r}: {tableau} need the tableau and cannot be replayed")
    if not strategies:
        raise ValueError(f"{config.name}: no strategy with a cut generator to replay")
    return strategies


def record_points(config: ExperimentConfig, registry: Registry, solver: GurobiSolver,
                  instances: list[Instance], strategies: dict[str, Strategy], *, seed: int,
                  lp_rounds: int, progress: Callable[[str], None] = print) -> dict[str, list[list]]:
    """``{instance: [[source, recorded by, call number, point], ...]}``, distinct points only."""
    recorded = {}
    for inst in instances:
        seen: dict[bytes, int] = {}
        points: list[list] = []
        for source in SOURCES:
            if source == "lp_rounds" and lp_rounds <= 0:
                continue
            for label, strategy in strategies.items():
                options = {**config.cut_options, **strategy.cut_options}
                if source == "lp_rounds":
                    options.update(placement="root", root_rounds=lp_rounds)
                sink: list[np.ndarray] = []
                gens = [_Recorder(g, sink if i == 0 else None) for i, g in enumerate(strategy.build(registry))]
                solver.solve(RunSpec(
                    inst, gens, builtin_cuts=strategy.builtin_cuts and source == "callback", seed=seed,
                    time_limit=config.time_limit, cut_options=options,
                    solver_params={**config.solver, **strategy.solver_params, "NodeLimit": 1}))
                for call, x in enumerate(sink):
                    key = x.tobytes()
                    if key in seen:
                        if points[seen[key]][1] != label:
                            points[seen[key]][1] = "several"
                    else:
                        seen[key] = len(points)
                        points.append([source, label, call, x])
        recorded[inst.name] = points
        progress(f"recorded {len(points):>4} distinct root LP points on {inst.name}")
    return recorded


def save_points(recorded: dict[str, list[list]], path: Path) -> None:
    np.savez_compressed(path, **{f"{name}|{source}|{by}|{call}": x
                                 for name, pts in recorded.items() for source, by, call, x in pts})


def load_points(path: Path) -> dict[str, list[list]]:
    recorded = defaultdict(list)
    with np.load(path) as data:
        for key in data.files:
            name, source, by, call = key.split("|")
            recorded[name].append([source, by, int(call), data[key]])
    return recorded


def replay_points(recorded: dict[str, list[list]], registry: Registry, solver: GurobiSolver,
                  instances: list[Instance], strategies: dict[str, Strategy], *, seed: int,
                  repeats: int, progress: Callable[[str], None] = print) -> list[dict[str, Any]]:
    """One row per recorded point with, per strategy, time, strongest violation and counters."""
    rows = []
    labels = list(strategies)
    for inst in instances:
        problem = solver.load_problem(inst)
        gens = {label: s.build(registry) for label, s in strategies.items()}
        for built in gens.values():
            for gen in built:
                gen.prepare(problem, seed)
        for source, by, call, x in recorded.get(inst.name, []):
            ctx = SeparationContext(x, problem, "node")
            row: dict[str, Any] = dict(instance=inst.name, family=inst.family, source=source,
                                       recorded_by=by, call=call)
            best = {label: np.inf for label in labels}
            gc.collect()
            for rep in range(repeats):
                for label in labels[rep % len(labels):] + labels[:rep % len(labels)]:   # rotate the order
                    t = time.perf_counter()
                    cuts = [cut for gen in gens[label] for cut in gen.separate(ctx)]
                    best[label] = min(best[label], time.perf_counter() - t)
                    if rep == 0:
                        stats: dict[str, float] = defaultdict(float)
                        for gen in gens[label]:
                            for key, value in (getattr(gen, "last_stats", None) or {}).items():
                                stats[key] += value
                        row[label] = dict(violation=max((float(c.violation(x)) for c in cuts), default=0.0),
                                          cuts=len(cuts), stats=dict(stats))
            for label in labels:
                row[label]["seconds"] = best[label]
            row["spread"] = (max(row[label]["violation"] for label in labels)
                             - min(row[label]["violation"] for label in labels))
            rows.append(row)
        progress(f"replayed {len(recorded.get(inst.name, [])):>4} points on {inst.name}")
    return rows


def load_replay(run_dir: str | Path) -> list[dict[str, Any]]:
    path = Path(run_dir) / "replay.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def summarize_replay(rows: list[dict[str, Any]], labels: list[str], title: str, repeats: int,
                     tol: float = 1e-9) -> str:
    """Markdown report: one table per slicing of the points, one line per (slice, strategy)."""
    stat_keys = list(dict.fromkeys(k for r in rows for label in labels for k in r[label]["stats"]))
    first = labels[0]

    def table(slices) -> str:
        body = []
        for name, rs in slices:
            if not rs:
                continue
            base = sum(r[first]["seconds"] for r in rs)
            for label in labels:
                seconds = [r[label]["seconds"] for r in rs]
                ratios = [r[label]["seconds"] / r[first]["seconds"] for r in rs if r[first]["seconds"] > 0]
                stats = [np.mean([r[label]["stats"][k] for r in rs]) if all(k in r[label]["stats"] for r in rs)
                         else None for k in stat_keys]
                body.append([name, label, len(rs), sum(r[label]["violation"] > 0 for r in rs),
                             1e3 * float(np.mean(seconds)), sum(seconds) / base if base else None,
                             float(np.exp(np.mean(np.log(ratios)))) if ratios else None,
                             float(np.mean([r[label]["cuts"] for r in rs])),
                             *[None if s is None else float(s) for s in stats]])
        return _md(["points", "strategy", "n", "with a violated cut", "ms per point", f"time vs {first}",
                    "geo-mean ratio", "cuts per point", *[f"{k} per point" for k in stat_keys]], body)

    by = lambda key: [(value, [r for r in rows if r[key] == value]) for value in sorted({r[key] for r in rows})]
    violated = [r for r in rows if max(r[label]["violation"] for label in labels) > 0]
    clean = [r for r in rows if max(r[label]["violation"] for label in labels) <= 0]
    agree = sum(r["spread"] <= tol for r in rows)
    return "\n".join([
        f"# {title}", "",
        f"* {len(rows)} distinct root LP points from {len({r['instance'] for r in rows})} instances; "
        f"times are the best of {repeats} runs per point",
        f"* strongest violation: all strategies agree within {tol:g} on **{agree} of {len(rows)}** points "
        f"(largest difference {max((r['spread'] for r in rows), default=0.0):.2e}). Strategies that "
        "separate one inequality family exactly must agree everywhere.",
        "", "## All points", "", table([("all", rows)]),
        "", "## By family", "", table(by("family")),
        "", "## By point source", "", table(by("source")),
        "", "## By outcome", "", table([("some strategy finds a violated cut", violated), ("none does", clean)]),
        "",
        f"*time vs {first}*: ratio of total times; *geo-mean ratio*: geometric mean of the per-point "
        "ratios. *callback*: points from Gurobi's root node; *lp_rounds*: points from manual rounds on "
        "the plain LP relaxation. Other columns are counters published by the generators (`last_stats`).",
        ""])


def run_replay(config: ExperimentConfig, registry: Registry, solver: GurobiSolver, *,
               results_dir: str | Path = "results", data_dir: str | Path = "data", only=None,
               seed: int | None = None, lp_rounds: int = 60, repeats: int = 3,
               points: str | Path | None = None, progress: Callable[[str], None] = print) -> Path:
    """Record (or reload from ``points``) and replay; return the results directory."""
    strategies = replay_strategies(config, registry, only)
    instances = build_instances(config.scenarios, data_dir)
    seed = config.seeds[0] if seed is None else seed
    run_dir = Path(results_dir) / config.name / f"replay-{time.strftime('%Y%m%d-%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)
    if config.path:
        shutil.copyfile(config.path, run_dir / "config.toml")
    env = dict(environment(config, registry, solver, strategies), recording_seed=seed, lp_rounds=lp_rounds,
               repeats=repeats, points_from=str(points) if points else None)
    (run_dir / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
    progress(f"{config.name}: replay of {', '.join(strategies)} on {len(instances)} instances -> {run_dir}")
    if points:
        recorded = load_points(Path(points) / "points.npz")
    else:
        recorded = record_points(config, registry, solver, instances, strategies, seed=seed,
                                 lp_rounds=lp_rounds, progress=progress)
    save_points(recorded, run_dir / "points.npz")
    rows = replay_points(recorded, registry, solver, instances, strategies, seed=seed, repeats=repeats,
                         progress=progress)
    with (run_dir / "replay.jsonl").open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, default=float) + "\n")
    text = summarize_replay(rows, list(strategies), f"{config.name}: replay on recorded root LP points", repeats)
    (run_dir / "replay.md").write_text(text, encoding="utf-8")
    return run_dir
