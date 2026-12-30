# rattle-h2

[![CI](https://github.com/danieljohnmorris/rattle-h2/actions/workflows/ci.yml/badge.svg)](https://github.com/danieljohnmorris/rattle-h2/actions/workflows/ci.yml)
[![rattle_h2_core proof](https://maraca.dev/badge/rattle_h2_core.svg)](https://maraca.dev/#/seeds/rattle_h2_core)
[![rattle_h2_core score](https://maraca.dev/badge/rattle_h2_core.svg?metric=score)](https://maraca.dev/#/seeds/rattle_h2_core)
[![rattle_h2 proof](https://maraca.dev/badge/rattle_h2.svg)](https://maraca.dev/#/seeds/rattle_h2)
[![rattle_h2 score](https://maraca.dev/badge/rattle_h2.svg?metric=score)](https://maraca.dev/#/seeds/rattle_h2)
[![Docs](https://img.shields.io/badge/docs-rattle--h2-0f766e)](https://danieljohnmorris.github.io/rattle-h2/)
[![License](https://img.shields.io/badge/license-Apache--2.0-555)](LICENSE)

- **Documentation:** [danieljohnmorris.github.io/rattle-h2](https://danieljohnmorris.github.io/rattle-h2/)
- **Registry (`v0.2.0`):** `maraca add rattle_h2` (also `rattle_h2_core`, `rattle_h2_hpack`)

Use an existing asynchronous byte stream to send or serve HTTP/2 requests in Rattle. You supply the transport and executor. This library handles framing, stream IDs, HPACK and buffered messages, not routing, middleware or connection pooling. It is a community project, not an official Rattle distribution.

`H2ClientConn<S>` and `H2ServerConn<S>` require `S: AsyncRead + AsyncWrite + Drop` from [rattle_async_core](https://github.com/danieljohnmorris/rattle-async/tree/v0.8.0/crates/core). TCP, deterministic simulated streams and [rattle-tls](https://github.com/danieljohnmorris/rattle-tls) are examples. No dependency on a specific executor or on TLS in the protocol crate. These are Rattle traits, not Rust's Tokio traits.

Choose this library for small multiplexed exchanges, especially when you want the same code on simulated and real streams. Choose a framework for routing or a streaming implementation for large transfers. This is not a complete RFC 9113 implementation.

## Run a client and server

From the source checkout on Apple Silicon macOS, with Python 3.11+, Bash, curl and tar:

```sh
# Use a new directory outside this checkout. The script checks pinned SHA-256 digests.
bash scripts/fetch_deps.sh ../h2-deps
export RATTLE_ROOT="$PWD/../h2-deps/rattle"
export RATTLE_ASYNC_ROOT="$PWD/../h2-deps/rattle-async"
export RATTLE_TLS_ROOT="$PWD/../h2-deps/rattle-tls"
python3 scripts/build.py examples/roundtrip.rt -o build/roundtrip
./build/roundtrip
```

Expected: `GET /hello -> 200 hello`. [The full example](examples/roundtrip.rt) binds an ephemeral loopback listener, spawns the server, checks the stream ID and response bytes, and sends GOAWAY. To build your own program, substitute its `.rt` path. Use `--with-tls` only if importing TLS. This route builds from source without registry caches or precompiled sibling crates. It uses the [xymoxy community compiler v0.1.4](https://github.com/xymoxy/rattle/releases/tag/v0.1.4-arm64-macos), async 0.8.0 and TLS 0.5.0. The build uses `--unproved` for runtime tests, not as proof evidence.

**Server:** call `H2ServerConn::accept(stream, H2ServerConfig::default_config()).await`, then `next_request().await`. For `Ok(Some(req))`, call `send_response(req.stream_id, H2Response::ok_text("hello")).await`. `Ok(None)` ends the loop; propagate errors. [The interop server](examples/h2_interop/src/main.rt) shows both prior-knowledge h2c and TLS 1.3. Negotiate and check ALPN `h2` before handing over a TLS stream.

**Client:** call `H2ClientConn::connect(stream).await`, then `send_request("GET", "/hello", "http", "localhost", &[], &[]).await`. Save the returned ID. `recv_response().await` delivers `Ok(Some((id, response)))` for the next completed stream, not necessarily the last request sent. Use the ID to match responses. A single owner drives each connection.

## Published packages

Maraca publishes [rattle_h2](https://maraca.dev/api/v1/seeds/rattle_h2), [rattle_h2_hpack](https://maraca.dev/api/v1/seeds/rattle_h2_hpack) and [rattle_h2_core](https://maraca.dev/api/v1/seeds/rattle_h2_core) separately. **0.1.0 is older than this source.** It predates response trailers, the updated async dependency and fresh WebSocket client nonces and masks. Do not use its WebSocket client on untrusted networks. Use the source route above for the networking examples. Do not substitute a repository tag for a registry checksum.

For HPACK alone, install [Maraca](https://maraca.dev) v0.1.1 with its Apple Silicon toolchain 0.1.0, then `maraca new headers`, `cd headers`, `maraca add rattle_h2_hpack@0.1.0`. Replace `src/main.rt` with:

```rust
use rattle_h2_hpack::HpackCodec;
#[partial] #[unconfined]
fn main() -> u8 {
    let mut codec = HpackCodec::new(4096);
    let Some(fields) = codec.decode(&[0x82, 0x86, 0x84]) else { return 1; };
    if fields.len() != 3 || fields[0].value != "GET" { return 1; }
    println!("GET"); 0
}
```

Run `maraca run --frozen`. HPACK needs only core; core has no seed dependencies. Add `rattle_h2` for HTTP/2, which also brings in `rattle_async_core`. The registry does not supply the native source-build compiler above. If `used_functional` refuses a call such as `rattle_h2_core::window_credit`, the published function lacks a functional contract. Inspect `maraca audit`; do not relax policy to claim a pass. A successful audit of method calls is not proof of their behavior. Use each `crates/*/Seed.toml` as its distribution root, not this repository root. Other package-manager manifests are metadata, not supported installers.

## Limits

- On Apple Silicon the Maraca 0.1.0 toolchain can compile the published loopback example's dependencies but fail at TCP bind, before any HTTP/2 traffic. Use the pinned source build for networking. With async 0.8.0 on Darwin, an immediate first write after connect has intermittently failed in the WebSocket fixture. The test now pairs sockets before Upgrade; it does not establish transport readiness under arbitrary scheduling.

- Complete messages are buffered in memory. No streaming backpressure, automatic connection driver, body budget or full gRPC support. Limit input upstream. Buffered sends must fit available credit and each header block must fit one frame. A `FlowControlError` is not an automatic retry. Drop a connection after I/O or protocol failure.
- After a stream-window overflow, the server remembers the last 128 locally reset IDs to discard in-flight DATA and return connection credit. Later DATA for an older, forgotten stream ends the connection with a protocol error.
- Server response trailers are supported. The client exposes them in the same header list. No distinct trailer API, request trailers, server push, HTTP/1.1 h2c upgrade or automatic graceful drain. GOAWAY is a signal; coordinate outstanding requests before shutdown.
- HPACK decodes Huffman strings; the encoder uses static indexes and literal strings. WebSocket is a separate HTTP/1.1 Upgrade path, not extended CONNECT. No fragmented message reassembly. Only use the example's fixed test identity on loopback.

## Reproduce the checks

```sh
python3 scripts/ci_check.py
python3 scripts/prove.py --negative
python3 scripts/build.py tests/test_h2_async.rt --with-tls -o build/test_h2_async-arm64-macos
./build/test_h2_async-arm64-macos
bash scripts/test_entropy.sh
python3 scripts/test_prove.py
python3 scripts/build.py examples/h2_interop/src/main.rt --with-tls -o build/h2_interop-arm64-macos
# Use an HTTP/2 + TLS 1.3 build, for example Homebrew curl:
CURL_BIN="$(brew --prefix curl)/bin/curl" bash scripts/test_curl_interop.sh
```

Use `--target aarch64-linux` or `--target x86_64-linux` with `build.py` and a distinct output path for Linux. Run the resulting binaries on the corresponding Linux host. The proof driver emits three executables and runs only the macOS one. Cross-compiling is not runtime verification.

The [standalone AnTT model](crates/core/tests/verify_h2_core.rt) checks selected state transitions, stream IDs, window arithmetic, reset budgets, table accounting and WebSocket control-frame bounds. Its definitions are separate from [production helpers](crates/core/src/fsm.rt). It does **not** prove the runtime, wire codec, TLS, compiler backend or RFC conformance. [Runtime tests](tests/test_h2_async.rt) cover RFC vectors, 16 pipelined streams, trailers, window refusal, GOAWAY, certificate pinning, ALPN, WebSocket and seeded simulation. The curl test requires HTTP/2 support (`curl -V`); `-k` disables trust checks only for this self-signed loopback test.

The HPACK tables and test vector come from [RFC 7541, Appendices A, B and C](https://www.rfc-editor.org/rfc/rfc7541). Retain this notice with distributions that include them:

Copyright (c) 2015 IETF Trust and the persons identified as authors of the code. All rights reserved.

Redistribution and use in source and binary forms, with or without modification, is permitted pursuant to, and subject to the license terms contained in, the Revised BSD License set forth in Section 4.c of the IETF Trust’s Legal Provisions Relating to IETF Documents (https://trustee.ietf.org/license-info).

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache-2.0](LICENSE)
