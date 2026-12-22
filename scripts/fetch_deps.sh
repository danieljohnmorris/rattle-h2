#!/usr/bin/env bash
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
# Prepare a fresh Apple Silicon build tree. Never merge into an existing checkout.
set -euo pipefail
mkdir "${1:?Usage: bash scripts/fetch_deps.sh NEW_DIRECTORY}"
cd "$1"
fetch() {
    curl -q -fsSL --max-time 180 "$1" -o download.tgz
    printf '%s  download.tgz\n' "$2" | shasum -a 256 -c -
}
fetch https://codeload.github.com/xymoxy/rattle/tar.gz/25449b748cabe8d687e29faa0b4a30f8eef438ad \
    9ab73a96755a953e55acdd9e296680c674820e09d03f25d061d2ebe857c3b310
mkdir rattle
tar xzf download.tgz -C rattle --strip-components=1
fetch https://github.com/xymoxy/rattle/releases/download/v0.1.4-arm64-macos/rattle-v0.1.4-arm64-macos.tar.gz \
    9a5509aff0d32562e3c45ddf3293a9a030670eb198faaffacbdf5c41589b61a4
mkdir -p rattle/build
tar xzf download.tgz -C rattle/build
fetch https://codeload.github.com/danieljohnmorris/rattle-async/tar.gz/refs/tags/v0.8.0 \
    e5c3820cb545bd69108c6a46d6cbff69465b24591e8a478fe194eb7f0bfd8cd2
mkdir rattle-async
tar xzf download.tgz -C rattle-async --strip-components=1 rattle-async-0.8.0/crates
fetch https://codeload.github.com/danieljohnmorris/rattle-tls/tar.gz/refs/tags/v0.5.0 \
    81006653b34a70a4459fed10aa2cccb7d5f7d0bce730424092e086be1823583d
mkdir rattle-tls
tar xzf download.tgz -C rattle-tls --strip-components=1 rattle-tls-0.5.0/crates
rm download.tgz
