#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""AnTT proof driver + 6-mutation negative test suite for `rattle_h2_core`."""

import argparse
import contextlib
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RATTLE_REPO = Path(os.environ.get("RATTLE_REPO", os.environ.get("RATTLE_ROOT", ROOT.parent / "rattle"))).resolve()
PROVE_MACOS = RATTLE_REPO / "rattle/bootstrap/macos/prove_macos.py"
VERIFY_SRC = ROOT / "crates/core/tests/verify_h2_core.rt"
PROOFS_ANTT = ROOT / "crates/core/tests/proofs.antt"

MUTATIONS = [
    (
        "illegal-closed-to-open", "stream_step",
        "// MUTATION_TARGET_CLOSED_REOPEN\n        return StreamStep { next_state: S_CLOSED, ok: 0 };",
        "return StreamStep { next_state: S_OPEN, ok: 1 };",
    ),
    (
        "window-overflow-2p31", "window_credit",
        "// MUTATION_TARGET_WINDOW_OVERFLOW\n    if inc > MAX_WINDOW - win {",
        "if inc > MAX_WINDOW {",
    ),
    (
        "rapid-reset-uncapped", "rapid_reset_step",
        "// MUTATION_TARGET_RAPID_RESET\n    if resets >= max_resets {",
        "if resets > max_resets + 100 {",
    ),
    (
        "hpack-table-overflow", "hpack_table_account",
        "// MUTATION_TARGET_HPACK_OVERFLOW\n    if entry_size > max_size {",
        "if entry_size > max_size + 512 {",
    ),
    (
        "stream-id-regression", "validate_new_stream_id",
        "// MUTATION_TARGET_STREAM_REGRESSION\n    if new_id <= last_id {",
        "if new_id + 10 <= last_id {",
    ),
    (
        "ws-oversized-control-frame", "ws_validate_frame",
        "// MUTATION_TARGET_WS_CONTROL\n        if fin == 0 || payload_len > WS_MAX_CONTROL_PAYLOAD {",
        "if fin == 0 || payload_len > 1024 {",
    ),
]


def run_prove(src: Path, proofs: Path, out: Path, target: str, *, timeout: int = 600) -> subprocess.CompletedProcess:
    cmd = [
        sys.executable,
        str(PROVE_MACOS),
        "--target",
        target,
        "-j",
        "8",
        "--proof",
        f"Lib.antt={proofs.resolve()}",
        str(src),
        str(out),
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, start_new_session=True) as proc:
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except BaseException:
            # Also clean up on Ctrl-C and termination. Workers share the proof cache.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise
        return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)


def terminate(signum, _frame):
    raise SystemExit(128 + signum)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="all", choices=["all", "arm64-macos", "aarch64-linux", "x86_64-linux"])
    ap.add_argument("--negative", action="store_true")
    args = ap.parse_args()

    targets = ["arm64-macos", "aarch64-linux", "x86_64-linux"] if args.target == "all" else [args.target]
    (ROOT / "build").mkdir(parents=True, exist_ok=True)

    for tgt in targets:
        out = ROOT / "build" / f"rattle_h2_verify_core-{tgt}"
        if out.exists():
            out.unlink()
        print(f"[prove] verify_h2_core ({tgt})...", flush=True)
        res = run_prove(VERIFY_SRC, PROOFS_ANTT, out, tgt)
        if res.returncode != 0 or not out.exists():
            print(res.stdout)
            print(res.stderr)
            print(f"[prove] FAIL verify_h2_core ({tgt})")
            return 1
        print(f"[prove] PASS verify_h2_core ({tgt}) -> {out} ({out.stat().st_size:,} bytes, 0 axioms, 0 holes)", flush=True)
        if tgt == "arm64-macos":
            run = subprocess.run([str(out)])
            if run.returncode != 0:
                print(f"[prove] FAIL runtime exit={run.returncode}")
                return 1
            print(f"[prove] PASS native runtime execution exit=0 ({tgt})", flush=True)

        if args.negative:
            orig = VERIFY_SRC.read_text()
            for name, function, needle, repl in MUTATIONS:
                if orig.count(needle) != 1:
                    raise SystemExit(f"missing or ambiguous mutation anchor: {name}")
                with tempfile.TemporaryDirectory() as td:
                    msrc = Path(td) / "verify_h2_core.rt"
                    mout = Path(td) / "mutated_bin"
                    msrc.write_text(orig.replace(needle, repl, 1))
                    mres = run_prove(msrc, PROOFS_ANTT, mout, tgt)
                    diagnostic = mres.stdout + mres.stderr
                    errors = [s.strip() for s in diagnostic.splitlines() if s.lstrip().startswith("error:")]
                    expected = {
                        f"error: `{function}` has goals that proofs/ doesn't answer",
                        f"error: `{function}` has goals that its tactic doesn't prove",
                    }
                    if (mres.returncode != 1 or mout.exists() or len(errors) != 1
                            or errors[0] not in expected
                            or not diagnostic.rstrip().endswith("RuntimeError: rattle theorem failed with exit code 1")):
                        print(diagnostic)
                        print(f"[negative] FAIL: no confirmed proof rejection for `{name}` on {tgt}")
                        return 1
                    print(f"[negative] PASS: mutation `{name}` rejected by AnTT (0 binary emitted) [{tgt}]", flush=True)

    print("[prove] Requested standalone kernel checks passed.")
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    signal.signal(signal.SIGHUP, terminate)
    raise SystemExit(main())
