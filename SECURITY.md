# Security Policy

## AnTT Formal Verification Boundary

`rattle-h2` formally proves protocol safety laws in AnTT (`0 axioms`, `0 holes`, `18/18` negative mutations rejected across 3 targets):

- **RFC 9113 Stream FSM:** Closed streams (`S_CLOSED`) are strictly absorbing; half-closed send/recv directions cannot be violated.
- **Stream-ID Monotonicity:** New stream IDs strictly increase, obey parity, and never exceed `2^31 - 1`.
- **Flow-Control Windows:** `DATA` consumption cannot underflow; `WINDOW_UPDATE` rejects `0` and cannot overflow `2^31 - 1`.
- **CVE-2023-44487 Rapid-Reset Defense:** Per-connection `RST_STREAM` budget cannot exceed `rapid_reset_limit` and forces `GOAWAY(ENHANCE_YOUR_CALM = 0x0b)`.
- **HPACK Dynamic Table Bound:** Post-insert size never exceeds `max_size`.
- **RFC 6455 WebSocket Bounds:** Control frames (`opcode >= 8`) are strictly `<= 125` bytes and non-fragmented (`FIN=1`), and unmasked client->server frames are rejected.

Report security issues via [GitHub Security Advisories](https://github.com/danieljohnmorris/rattle-h2/security/advisories/new).
