# Changelog

All notable changes to `rattle-h2` are documented in this file.

## [0.2.0] - 2026-12-20

### Added
- End-to-end encrypted HTTPS/2 wire interop (`curl --http2 --tlsv1.3 -k https://...`) negotiating TLS 1.3 (`TLS_AES_128_GCM_SHA256`) + RFC 7301 ALPN `h2` over `rattle-tls v0.2.0` + `rattle-async v0.5.0` with zero C code.
- `H2ServerConn::send_response_with_trailers` for RFC 9113 trailing `HEADERS` frames (`END_HEADERS | END_STREAM`).
- `Shed.toml` and standard `@rattle//bazel:rules.bzl` `BUILD.bazel` targets across all 3 crates.

## [0.1.0] - 2026-12-20

### Added
- `rattle_h2_core` (`456 LOC`): `#![total]` AnTT-proved RFC 9113 7-state HTTP/2 stream FSM, stream-ID monotonicity, 31-bit flow-control window math, **CVE-2023-44487 Rapid-Reset mitigation cap**, HPACK dynamic table bound, RFC 6455 WebSocket control-frame bounds, and zero-`unsafe` frame codec (`0 axioms`, `0 holes`, `18/18` negative mutations rejected across 3 targets).
- `rattle_h2_hpack` (`468 LOC`): RFC 7541 61-entry static table, bounded dynamic table, and canonical Appendix B Huffman encoder/decoder verified against RFC 7541 C.4.1 and `nghttp2`.
- `rattle_h2`: Multiplexed async `H2ServerConn<S>`, `H2ClientConn<S>`, and `WebSocketStream<S>` over `rattle-async` and `rattle-tls`, verified live against `curl --http2-prior-knowledge` (`nghttp2`) and `SimCluster` Rapid-Reset flood tests.
- GitHub Pages documentation site (`site/`), `maraca.dev` seeds, `rattlebell.json`, `snekpm.toml`, `Rattle.toml`, and Bazel skeletons.
