#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""CI guardrail checker for `rattle-h2`."""

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANNED = ["Pin::new_unchecked", "get_unchecked_mut", "Waker::from_raw", "RawWaker", "admit", "sorry", "postulate"]
CRATES = ["core", "hpack", "h2"]


def main() -> int:
    if list(ROOT.rglob("*.rs")):
        print("FAIL: .rs files found!")
        return 1

    seed = tomllib.loads((ROOT / "Seed.toml").read_text(encoding="utf-8"))
    ver = seed["seed"]["version"]
    for rel in ["Seed.toml", "Shed.toml", "Rattle.toml", "snekpm.toml",
                "crates/core/Seed.toml", "crates/hpack/Seed.toml", "crates/h2/Seed.toml"]:
        p = ROOT / rel
        if not p.exists():
            print(f"FAIL: missing manifest {rel}")
            return 1
        d = tomllib.loads(p.read_text(encoding="utf-8"))
        mv = d.get("seed", d.get("package", {})).get("version")
        if mv != ver:
            raise SystemExit(f"{rel} version {mv} != {ver}")
        if rel == "crates/h2/Seed.toml" and d != seed:
            raise SystemExit("Root and library Seed.toml disagree")
        if rel == "snekpm.toml" and d["proof"]["proved"] is not False:
            raise SystemExit("Runtime crates are not formally proved")
    rb = json.loads((ROOT / "rattlebell.json").read_text(encoding="utf-8"))
    if rb["proof"]["proved"] is not False or rb["proof"]["axioms"] or rb["version"] != ver:
        raise SystemExit("Incorrect rattlebell version or runtime proof declaration")

    total = 0
    for c in CRATES:
        src_dir = ROOT / "crates" / c / "src"
        loc = sum(len(f.read_text(encoding="utf-8").splitlines()) for f in src_dir.rglob("*.rt"))
        total += loc
        print(f"[ci] crates/{c:<6} {loc:>4} / 1000 LOC")
        if loc > 1000:
            print(f"FAIL: crates/{c} exceeds 1000 LOC ({loc})")
            return 1
        for f in src_dir.rglob("*.rt"):
            txt = f.read_text(encoding="utf-8")
            for b in BANNED:
                if b in txt:
                    print(f"FAIL: banned token `{b}` in {f}")
                    return 1
            if "async fn" in txt and "pub trait " in txt:
                print(f"FAIL: check trait async fn in {f}")
                return 1
            for line in txt.splitlines():
                code = line.split("//")[0]
                if "unsafe " in code or "unsafe{" in code:
                    print(f"FAIL: unsafe code found in {f}: {line}")
                    return 1

    print(f"[ci] PASS: rattle-h2 v{ver} ({total} total LOC, 3 crates <= 1000, all manifests valid, 0 banned tokens)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
