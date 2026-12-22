# `rattle_h2_hpack`

HPACK with static and dynamic tables. `HpackCodec::new(4096).decode(&[0x82, 0x86, 0x84])` decodes a GET request's method, scheme and path. Decoding supports Huffman strings; encoding uses static indexes and literal strings. Only `rattle_h2_core` is required. The standalone accounting model does not verify this codec.

Part of [`danieljohnmorris/rattle-h2`](https://github.com/danieljohnmorris/rattle-h2).
