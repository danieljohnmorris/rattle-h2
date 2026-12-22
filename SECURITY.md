# Security Policy

## AnTT Formal Verification Boundary

The [standalone model](crates/core/tests/verify_h2_core.rt) checks selected stream transitions, stream IDs, flow-control arithmetic, reset budgets, table accounting and WebSocket predicates. It is not the production implementation. For example, signalling a reset limit in this model does not prove that a peer receives GOAWAY or guarantee service availability.

The runtime buffers messages. It has no general resource budget or full protocol conformance guarantee. Keep test certificates and keys confined to loopback; check peer identity and ALPN for real TLS connections. The Maraca 0.1.0 client uses a fixed WebSocket nonce and deterministic masks. Do not use that client on untrusted networks.

Report security issues via [GitHub Security Advisories](https://github.com/danieljohnmorris/rattle-h2/security/advisories/new).
