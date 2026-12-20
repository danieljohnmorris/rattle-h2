#!/usr/bin/env bash
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
# Live wire interoperability test: curl --http2-prior-knowledge <-> pure-Rattle rattle-h2 server!
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$ROOT/build/h2_interop-arm64-macos"
PORT=18082

echo "=== [1/2] curl --http2-prior-knowledge GET + POST (multiplexed) <-> rattle-h2 ==="
"$BIN" h2c "$PORT" 2 >/tmp/rattle_h2_srv.log 2>&1 &
SRV_PID=$!
trap 'kill "$SRV_PID" 2>/dev/null || true' EXIT

for _ in $(seq 1 40); do
  if grep -q "READY:$PORT" /tmp/rattle_h2_srv.log 2>/dev/null; then break; fi
  sleep 0.05
done

OUT1="$(curl -sS -i --http2-prior-knowledge "http://127.0.0.1:$PORT/hello-h2")"
echo "$OUT1"
echo "$OUT1" | grep -q "HTTP/2 200"
echo "$OUT1" | grep -q "RATTLE-H2-CURL-INTEROP-OK:GET:/hello-h2"

echo "=== [2/2] curl --http2-prior-knowledge POST with body <-> rattle-h2 ==="
OUT2="$(curl -sS -i --http2-prior-knowledge -X POST -d "pure-rattle-payload" "http://127.0.0.1:$PORT/submit")"
echo "$OUT2"
echo "$OUT2" | grep -q "HTTP/2 200"
echo "$OUT2" | grep -q "RATTLE-H2-CURL-INTEROP-OK:POST:/submit:pure-rattle-payload"

wait "$SRV_PID"
echo "PASS: live curl --http2-prior-knowledge (nghttp2) <-> rattle-h2 wire interoperability verified!"
