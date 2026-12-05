"""Biq Mac Library Max-Cut graphs: download and load from ``data/biqmac``.

https://biqmac.aau.at/biqmaclib.html (Wiegele). A graph file is ``n m`` followed by ``m``
lines ``i j weight`` with vertices numbered from 1. It is turned into the edge-variable
model of ``generators.maxcut_model`` and written as MPS, like every other source.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from branchcut.core.problem import write_mps
from branchcut.core.types import Instance
from branchcut.scenarios.generators import maxcut_model
from branchcut.scenarios.miplib import _download

URL = "https://biqmac.aau.at/library/mac/{group}/{name}"
ISING = ("t2g", "t3g", "ising")       # name prefixes of the library's ising directory; the rest is rudy


def fetch(names, directory: str | Path, overwrite: bool = False, progress=print) -> list[Path]:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in names:
        path = directory / name
        if path.exists() and not overwrite:
            progress(f"{name}: already present")
        else:
            tmp = directory / f"{name}.part"
            _download(URL.format(group="ising" if name.startswith(ISING) else "rudy", name=name), tmp)
            tmp.replace(path)
            progress(f"{name}: downloaded ({path.stat().st_size / 1024:.0f} KiB)")
        paths.append(path)
    return paths


def read_graph(path: str | Path) -> tuple[int, list[tuple[int, int]], np.ndarray]:
    """``(n, edges, weights)`` with 0-based edges ``(u, v)``, ``u < v``, sorted."""
    tokens = Path(path).read_text(encoding="utf-8").split()
    n, m = int(tokens[0]), int(tokens[1])
    rows = sorted((min(int(i), int(j)) - 1, max(int(i), int(j)) - 1, float(w))
                  for i, j, w in zip(tokens[2::3], tokens[3::3], tokens[4::3]))
    edges = [(u, v) for u, v, _ in rows]
    if len(rows) != m or len(set(edges)) != m or any(not 0 <= u < v < n for u, v in edges):
        raise ValueError(f"{path}: not a simple graph with {m} edges on {n} vertices")
    return n, edges, np.array([w for _, _, w in rows])


def instance(name: str, directory: str | Path, family: str = "biqmac") -> Instance:
    directory = Path(directory)
    graph, path = directory / name, directory / f"{name}.mps"
    if not path.exists():
        if not graph.exists():
            raise FileNotFoundError(f"{graph} is missing; download it with: python run.py fetch-biqmac {name}")
        write_mps(maxcut_model(*read_graph(graph)), path, name)
    return Instance(name, family, "biqmac", str(path))
