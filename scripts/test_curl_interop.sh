#!/usr/bin/env bash
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
# Live wire interoperability test:
#   1-2. curl --http2-prior-knowledge (h2c) <-> rattle-h2
#   3-4. curl --http2 -k https://... (TLS 1.3 + ALPN h2 over rattle-tls v0.2.0) <-> rattle-h2 v0.2.0
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN="${1:-$ROOT/build/h2_interop-arm64-macos}"
CURL_BIN="${CURL_BIN:-$(if [ -x /opt/homebrew/opt/curl/bin/curl ]; then echo /opt/homebrew/opt/curl/bin/curl; else echo curl; fi)}"
PORT_H2C=18082
PORT_TLS=18443
trap 'kill ${SRV_PID:-} 2>/dev/null || true' EXIT

echo "Using $("$CURL_BIN" --version | head -n 1)"
echo "=== [1/4] curl --http2-prior-knowledge GET <-> rattle-h2 (h2c) ==="
"$BIN" h2c "$PORT_H2C" 2 >/tmp/rattle_h2c_srv.log 2>&1 &
SRV_PID=$!
for _ in $(seq 1 40); do grep -q "READY:$PORT_H2C" /tmp/rattle_h2c_srv.log 2>/dev/null && break; sleep 0.05; done

OUT1="$("$CURL_BIN" -sS -i --http2-prior-knowledge "http://127.0.0.1:$PORT_H2C/hello-h2")"
echo "$OUT1"
echo "$OUT1" | grep -q "HTTP/2 200"
echo "$OUT1" | grep -q "RATTLE-H2-CURL-INTEROP-OK:GET:/hello-h2"

echo "=== [2/4] curl --http2-prior-knowledge POST <-> rattle-h2 (h2c) ==="
OUT2="$("$CURL_BIN" -sS -i --http2-prior-knowledge -X POST -d "pure-rattle-payload" "http://127.0.0.1:$PORT_H2C/submit")"
echo "$OUT2"
echo "$OUT2" | grep -q "HTTP/2 200"
echo "$OUT2" | grep -q "RATTLE-H2-CURL-INTEROP-OK:POST:/submit:pure-rattle-payload"
wait "$SRV_PID"; SRV_PID=""

echo "=== [3/4] curl --http2 -k https://... GET (TLS 1.3 + ALPN h2 over rattle-tls v0.2.0) ==="
"$BIN" h2tls "$PORT_TLS" 2 >/tmp/rattle_h2tls_srv.log 2>&1 &
SRV_PID=$!
for _ in $(seq 1 40); do grep -q "READY:$PORT_TLS" /tmp/rattle_h2tls_srv.log 2>/dev/null && break; sleep 0.05; done

OUT3="$("$CURL_BIN" -sS -i --http2 --tlsv1.3 -k "https://127.0.0.1:$PORT_TLS/verified-https2")"
echo "$OUT3"
echo "$OUT3" | grep -q "HTTP/2 200"
echo "$OUT3" | grep -q "RATTLE-HTTPS2-CURL-INTEROP-OK:GET:/verified-https2"

echo "=== [4/4] curl --http2 -k https://... POST (TLS 1.3 + ALPN h2 over rattle-tls v0.2.0) ==="
OUT4="$("$CURL_BIN" -sS -i --http2 --tlsv1.3 -k -X POST -d "zero-c-tls13-h2" "https://127.0.0.1:$PORT_TLS/echo")"
echo "$OUT4"
echo "$OUT4" | grep -q "HTTP/2 200"
echo "$OUT4" | grep -q "RATTLE-HTTPS2-CURL-INTEROP-OK:POST:/echo:zero-c-tls13-h2"
wait "$SRV_PID"; SRV_PID=""
cat /tmp/rattle_h2tls_srv.log

echo "PASS: live 4/4 curl h2c + HTTPS/2 (TLS 1.3 + ALPN h2 over rattle-tls + rattle-h2) wire interop verified!"
