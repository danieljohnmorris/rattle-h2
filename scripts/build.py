#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""Build a runtime executable from source, without prebuilt dependency caches."""

import argparse
import os
import subprocess
import tomllib
from graphlib import TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STD = {
    "core": [], "os": ["core"], "global": ["core"], "access": ["core", "os"],
    "alloc": ["core", "global"], "heap": ["core", "os", "access", "alloc"],
    "std": ["core", "os", "access", "heap", "global", "alloc"],
}


def source_root(variable: str, sibling: str) -> Path:
    return Path(os.environ.get(variable, ROOT.parent / sibling)).resolve()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entry", type=Path)
    ap.add_argument("--target", default="arm64-macos", choices=["arm64-macos", "aarch64-linux", "x86_64-linux"])
    ap.add_argument("--with-tls", action="store_true")
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("-j", "--threads", type=int, default=8)
    args = ap.parse_args()
    compiler = source_root("RATTLE_ROOT", "rattle")
    roots = [ROOT, source_root("RATTLE_ASYNC_ROOT", "rattle-async")]
    libraries = ["rattle_async", "rattle_h2"]
    if args.with_tls:
        roots.append(source_root("RATTLE_TLS_ROOT", "rattle-tls"))
        libraries.append("rattle_tls")

    sources = {name: compiler / "rattle/library" / name / "src/lib.rt" for name in STD}
    graph = dict(STD)
    for root in roots:
        for path in (root / "crates").glob("*/Seed.toml"):
            seed = tomllib.loads(path.read_text())
            name = seed["seed"]["name"]
            sources[name] = path.parent / "src/lib.rt"
            graph[name] = ["core", "os", "std", *seed.get("dependencies", {})]

    # Include only the entry's dependency closure, not optional siblings such as uring.
    needed = TopologicalSorter()
    pending = list(libraries)
    seen = set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        if name not in graph:
            ap.error(f"missing {name}; check source roots: {roots}")
        seen.add(name)
        needed.add(name, *graph[name])
        pending.extend(graph[name])
    entry = args.entry.stem
    if entry in sources:
        ap.error(f"entry name collides with library: {entry}")
    sources[entry] = args.entry.resolve()
    graph[entry] = ["core", "os", "std", *sorted(seen.difference(STD))]
    needed.add(entry, *graph[entry])
    specs = [f"{name}={sources[name]}" + "".join(f",{dep}" for dep in graph[name])
             for name in needed.static_order()]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        compiler / "build/rattle", "build", "--unproved", "--target", args.target,
        "--crate-name", entry, "--output", args.output.resolve(), "--threads", str(args.threads),
        "--library-crates", ",".join(STD), *specs,
    ], cwd=compiler / "rattle", check=True)
    print(f"[runtime only] {args.target}: {args.output}")


if __name__ == "__main__":
    main()
