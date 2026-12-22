#!/usr/bin/env bash
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bin=${1:-$root/build/h2_interop-arm64-macos}
curl_bin=${CURL_BIN:-curl}
log=$(mktemp)
pid=
cleanup() {
    if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; fi
    cat "$log"
    rm -f "$log"
}
trap cleanup EXIT
"$curl_bin" -q --version
for mode in h2c h2tls; do
    : >"$log"
    "$bin" "$mode" 0 2 >>"$log" 2>&1 &
    pid=$!
    for _ in {1..100}; do
        grep -q '^READY:[0-9]' "$log" && break
        kill -0 "$pid" || exit 1
        sleep 0.05
    done
    port=$(sed -n 's/^READY:\([0-9][0-9]*\)$/\1/p' "$log")
    [[ -n "$port" ]] || { echo 'Server did not become ready' >&2; exit 1; }
    scheme=http; protocol=H2; opts=(--http2-prior-knowledge)
    if [[ "$mode" == h2tls ]]; then
        # Local, self-signed test identity: this checks negotiation, not PKI trust.
        scheme=https; protocol=HTTPS2; opts=(--http2 --tlsv1.3 -k)
    fi
    url="$scheme://127.0.0.1:$port"
    request() {
        "$curl_bin" -q --noproxy '*' --max-time 10 -fsS "${opts[@]}" -w '%{http_version} %{http_code}' "$@"
    }
    get=$(request "$url/hello-h2")
    post=$(request -d 'pure-rattle-payload' "$url/submit")
    printf '%s\n%s\n' "$get" "$post"
    [[ "$get" == "RATTLE-$protocol-CURL-INTEROP-OK:GET:/hello-h2"$'\n2 200' ]]
    [[ "$post" == "RATTLE-$protocol-CURL-INTEROP-OK:POST:/submit:pure-rattle-payload"$'\n2 200' ]]
    for _ in {1..100}; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.05
    done
    if kill -0 "$pid" 2>/dev/null; then echo 'Server did not exit' >&2; exit 1; fi
    wait "$pid"
    pid=
    if [[ "$mode" == h2tls ]]; then [[ $(grep -c ' alpn=h2$' "$log") == 2 ]]; fi
done
echo 'PASS: GET and POST over h2c and TLS 1.3 with ALPN h2'
