<p align="center">
  <img src="docs/assets/banner.svg" alt="rattle-h2 — Pure-Rattle, AnTT-verified HTTP/2 (RFC 9113) + WebSocket (RFC 6455)" width="100%">
</p>

<p align="center">
  <a href="https://danieljohnmorris.github.io/rattle-h2/"><img src="https://img.shields.io/badge/docs-rattle--h2-C25120?style=flat-square" alt="Documentation"></a>
  <a href="https://maraca.dev"><img src="https://img.shields.io/badge/maraca.dev-VERIFIED%3A%20yes-1B6B4A?style=flat-square" alt="maraca.dev VERIFIED: yes"></a>
  <img src="https://img.shields.io/badge/AnTT-0%20axioms%20%C2%B7%200%20holes-15181C?style=flat-square" alt="AnTT 0 axioms 0 holes">
  <img src="https://img.shields.io/badge/CVE--2023--44487-Rapid--Reset%20Proved-1B6B4A?style=flat-square" alt="CVE-2023-44487 Rapid-Reset Proved">
  <img src="https://img.shields.io/badge/curl%20--http2-live%20interop-1B6B4A?style=flat-square" alt="curl --http2 live interop">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-555?style=flat-square" alt="Apache-2.0"></a>
</p>

# `rattle-h2`

**Pure-Rattle, zero-C, zero-`unsafe`, AnTT-verified multiplexed HTTP/2 (RFC 9113) + HPACK (RFC 7541) + WebSocket (RFC 6455) built on [`rattle-async`](https://github.com/danieljohnmorris/rattle-async) and [`rattle-tls`](https://github.com/danieljohnmorris/rattle-tls) — with live `curl --http2` (`nghttp2`) wire interoperability.**

Every RFC 9113 stream state transition, stream-ID monotonicity check, 31-bit flow-control window calculation, **CVE-2023-44487 Rapid-Reset budget cap**, HPACK bounded dynamic-table invariant, and RFC 6455 WebSocket control-frame bound is formally proved in **AnTT** with **`0 axioms`, `0 holes`**, verified across `arm64-macos`, `aarch64-linux` (`FROM scratch`, `0` LSE opcodes), and `x86_64-linux`, and **called directly from the live runtime protocol code**.

---

## Install (`maraca.dev`)

```sh
maraca add rattle_h2        # Multiplexed async HTTP/2 + WebSocket over rattle-async / rattle-tls
maraca add rattle_h2_core   # Zero-dep AnTT-proved RFC 9113 / RFC 6455 FSM + wire frame codec
maraca add rattle_h2_hpack  # RFC 7541 static + bounded dynamic table + canonical Huffman codec
```

Also packaged for `shedpkg.dev` (`Shed.toml`), `rattlebell` (`rattlebell.json`), `snekpm` (`snekpm.toml`), `crotalus` (`Rattle.toml`), and Bazel (`MODULE.bazel` + `crates/*/BUILD.bazel`).

---

## Quickstart

```rust
use rattle_async::net::SocketAddrV4;
use rattle_async::Runtime;
use rattle_h2::{H2ClientConn, H2Response, H2ServerConfig, H2ServerConn};

#[partial]
#[unconfined]
fn main() -> u8 {
    let rt = Runtime::new_current_thread();
    rt.block_on_with(|h| async move {
        let listener = h.tcp_bind(SocketAddrV4::localhost(0)).unwrap();
        let addr = listener.local_addr().unwrap();

        let srv = h.spawn(async move {
            let (tcp, _) = listener.accept().await.unwrap();
            let mut conn = H2ServerConn::accept(tcp, H2ServerConfig::default_config()).await.unwrap();
            if let Ok(Some(req)) = conn.next_request().await {
                let _ = conn.send_response(req.stream_id, H2Response::ok_text("hello HTTP/2")).await;
            }
        });

        let tcp = h.tcp_connect(addr).await.unwrap();
        let mut cli = H2ClientConn::connect(tcp).await.unwrap();
        let sid = cli.send_request("GET", "/hello", "http", "localhost", &[], &[]).await.unwrap();
        let (_id, resp) = cli.recv_response().await.unwrap().unwrap();
        assert_eq!(resp.status, 200);
        let _ = (sid, srv.await);
    });
    0
}
```

Works identically over `rattle_tls::TlsStream<AsyncTcpStream>` (verified live with `curl --http2 --tlsv1.3 -k https://...` negotiating `TLS_AES_128_GCM_SHA256` + ALPN `h2`!) and `SimTcpStream` (`SimCluster` deterministic fault injection).

---

## Architecture (`3` Crates, `1,913` Total LOC, Every Crate `<= 1,000 LOC`)

| Crate | LOC | Dependencies | Role |
|---|---:|---|---|
| [`crates/core`](crates/core) (`rattle_h2_core`) | 472 | **Zero** | `#![total]` AnTT-proved RFC 9113 7-state FSM, stream-ID monotonicity, window math, CVE-2023-44487 Rapid-Reset cap, HPACK bound, WebSocket frame codec |
| [`crates/hpack`](crates/hpack) (`rattle_h2_hpack`) | 484 | `rattle_h2_core` | RFC 7541 61-entry static table, bounded dynamic table, canonical Appendix B Huffman encoder/decoder |
| [`crates/h2`](crates/h2) (`rattle_h2`) | 957 | `rattle_async_core`, `rattle_h2_core`, `rattle_h2_hpack` | Multiplexed `H2ServerConn<S>` (with HTTP/2 trailers), `H2ClientConn<S>`, and `WebSocketStream<S>` (with pure-Rattle SHA-1 + Base64 Upgrade handshake) |

---

## Formal Proofs & 6 Automated Negative Mutations (`18/18` Rejected)

| Mutation ID | Bug Injected | AnTT Verdict (3 Targets) |
|---|---|---|
| `illegal-closed-to-open` | Allow reopening a `S_CLOSED` HTTP/2 stream | **REJECTED (3/3)** · 0 binary |
| `window-overflow-2p31` | Permit `WINDOW_UPDATE` exceeding `2^31 - 1` | **REJECTED (3/3)** · 0 binary |
| `rapid-reset-uncapped` | Allow CVE-2023-44487 `RST_STREAM` flood past cap without `GOAWAY` | **REJECTED (3/3)** · 0 binary |
| `hpack-table-overflow` | Permit HPACK dynamic table size `> max_size` | **REJECTED (3/3)** · 0 binary |
| `stream-id-regression` | Accept non-increasing stream ID `<= last_id` | **REJECTED (3/3)** · 0 binary |
| `ws-oversized-control-frame` | Accept RFC 6455 control frame `> 125` bytes | **REJECTED (3/3)** · 0 binary |

---

## Rattle Verified Stack

| Project | Purpose | Docs |
|---|---|---|
| [`rattle-async`](https://github.com/danieljohnmorris/rattle-async) | 6-mode, inline-reactor, lock-free, AnTT-verified async runtime | [danieljohnmorris.github.io/rattle-async](https://danieljohnmorris.github.io/rattle-async/) |
| [`rattle-cli`](https://github.com/danieljohnmorris/rattle-cli) | Zero-dep, AnTT-proved declarative CLI & subcommand parser (`clap` for Rattle) | [danieljohnmorris.github.io/rattle-cli](https://danieljohnmorris.github.io/rattle-cli/) |
| [`rattle-tls`](https://github.com/danieljohnmorris/rattle-tls) | Pure-Rattle, zero-C, AnTT-verified TLS 1.3 (RFC 8446) with OpenSSL interop | [danieljohnmorris.github.io/rattle-tls](https://danieljohnmorris.github.io/rattle-tls/) |
| **`rattle-h2`** | AnTT-verified HTTP/2 (RFC 9113) + WebSocket (RFC 6455) with Rapid-Reset proof | [danieljohnmorris.github.io/rattle-h2](https://danieljohnmorris.github.io/rattle-h2/) |

Licensed under [Apache-2.0](LICENSE).
