# `rattle_h2`

Pure-Rattle, zero-C, AnTT-verified multiplexed HTTP/2 (RFC 9113) + WebSocket (RFC 6455) over `rattle-async` (works over `AsyncTcpStream`, `SimTcpStream`, and `rattle_tls::TlsStream`). Verified live against `curl --http2-prior-knowledge` (`nghttp2`).

Part of [`danieljohnmorris/rattle-h2`](https://github.com/danieljohnmorris/rattle-h2).
