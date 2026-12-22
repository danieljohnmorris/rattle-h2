#!/usr/bin/env bash
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Use a different crate root, never a configurable entropy source in the library.
cp crates/h2/src/ws.rt tests/tape.rt tests/test_entropy.rt "$work/"
python3 scripts/build.py "$work/test_entropy.rt" -o "$work/test_entropy"
"$work/test_entropy"
