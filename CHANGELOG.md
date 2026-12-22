# Changelog

All notable changes to `rattle-h2` are documented in this file.

## Unreleased

- Build from pinned public sources with async 0.8.0 and TLS 0.5.0. Add a client/server round trip and check ALPN and response trailers.
- Reject buffered sends beyond available credit before writing headers. Report incomplete frame reads and failed acknowledgements. Use OS randomness for WebSocket client keys and masks.
- Apply changes in peer stream credit to pending responses. Account for in-flight data after a reset without reopening the stream. Distinguish invalid window updates from overflow.
- Clarify that AnTT results apply to the standalone model, not the runtime.

## [0.2.0] - 2026-12-20

### Added
- End-to-end encrypted HTTPS/2 wire interop (`curl --http2 --tlsv1.3 -k https://...`) negotiating TLS 1.3 (`TLS_AES_128_GCM_SHA256`) + RFC 7301 ALPN `h2` over `rattle-tls v0.2.0` + `rattle-async v0.5.0` with zero C code.
- `H2ServerConn::send_response_with_trailers` for RFC 9113 trailing `HEADERS` frames (`END_HEADERS | END_STREAM`).
- `Shed.toml` and standard `@rattle//bazel:rules.bzl` `BUILD.bazel` targets across all 3 crates.

## [0.1.0] - 2026-12-20

### Added
- `rattle_h2_core`: HTTP/2 stream, window, reset, table and WebSocket helpers, plus a separate AnTT model.
- `rattle_h2_hpack`: RFC 7541 static and dynamic tables, literal encoding and Huffman decoding.
- `rattle_h2`: Multiplexed async `H2ServerConn<S>`, `H2ClientConn<S>`, and `WebSocketStream<S>` over `rattle-async` and `rattle-tls`, verified live against `curl --http2-prior-knowledge` (`nghttp2`) and `SimCluster` Rapid-Reset flood tests.
- GitHub Pages documentation site (`site/`), `maraca.dev` seeds, `rattlebell.json`, `snekpm.toml`, `Rattle.toml`, and Bazel skeletons.
