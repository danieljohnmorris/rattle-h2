# `rattle_h2`

Buffered HTTP/2 client and server over `rattle_async_core` traits. Use `H2ClientConn::connect` or `H2ServerConn::accept` on a connected stream. Bodies must fit available credit. WebSocket uses a separate HTTP/1.1 upgrade. See the [round trip](https://github.com/danieljohnmorris/rattle-h2/blob/main/examples/roundtrip.rt). Runtime behavior is tested, not proved by the standalone AnTT model.

Part of [`danieljohnmorris/rattle-h2`](https://github.com/danieljohnmorris/rattle-h2).
