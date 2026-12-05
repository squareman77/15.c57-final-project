"""Instance sources: generated families, MIPLIB, Biq Mac, files and manifests."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from branchcut.core.types import Instance
from branchcut.scenarios import biqmac, miplib, sources
from branchcut.scenarios.generators import FAMILIES, generate

SOURCES = (*FAMILIES, "miplib", "biqmac", "files", "manifest")


def build_instances(specs: Iterable[Mapping[str, Any]], data_dir: str | Path = "data") -> list[Instance]:
    """Resolve the ``[[scenarios]]`` entries of a config into instances."""
    data_dir = Path(data_dir)
    instances: list[Instance] = []
    for spec in specs:
        spec = dict(spec)
        family = spec.pop("family", None)
        if family in FAMILIES:
            count, seed, params = spec.pop("count", 1), spec.pop("seed", 0), spec.pop("params", {})
            label = spec.pop("label", family)           # family name in reports
            instances += [replace(generate(family, s, data_dir / "generated" / family, **params), family=label)
                          for s in range(seed, seed + count)]
        elif family == "miplib":
            names = list(spec.pop("names", []))
            if "list" in spec:
                names += miplib.benchmark_names(spec.pop("list"))
            limit = spec.pop("limit", None)
            directory = spec.pop("directory", data_dir / "miplib")
            label = spec.pop("label", "miplib")
            instances += [miplib.instance(n, directory, label) for n in names[:limit]]
        elif family == "biqmac":
            directory = spec.pop("directory", data_dir / "biqmac")
            label = spec.pop("label", "biqmac")
            instances += [biqmac.instance(n, directory, label) for n in spec.pop("names")]
        elif family == "files":
            instances += sources.from_files(spec.pop("paths"), spec.pop("label", "files"))
        elif family == "manifest":
            instances += sources.load_manifest(spec.pop("path"))
        else:
            raise ValueError(f"unknown scenario family {family!r}; choose from {list(SOURCES)}")
        if spec:
            raise ValueError(f"unknown keys {sorted(spec)} in scenario {family!r}")
    seen: set[str] = set()
    for inst in instances:
        if inst.name in seen:
            raise ValueError(f"duplicate instance name {inst.name!r}")
        seen.add(inst.name)
    return instances
