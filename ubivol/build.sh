#!/bin/bash
# Compile ubivol.img, the helper Firebreak gives the Echo's recovery to write and read back a UBI volume:
# ubivol.c, this repository's own code, as a static ARM32 executable with Android NDK r21e, stripped.
# Nothing of Amazon's is in it, and the same source and NDK give the same bytes (RELEASING.md, "The UBI helper").
#   NDK=/path/to/android-ndk-r21e bash ubivol/build.sh            -> work/ubivol/ubivol.img and its SHA-256
set -eo pipefail
ROOT=$(cd "$(dirname "$0")" && pwd)
: "${NDK:?set NDK to an Android NDK r21e}"
: "${OUT:=$ROOT/../work/ubivol}"
mkdir -p "$OUT"
COMPILER="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
"$COMPILER/armv7a-linux-androideabi24-clang" -Wall -Wextra -Werror -O2 -static \
  "$ROOT/ubivol.c" -o "$OUT/ubivol.img"
"$COMPILER/llvm-strip" "$OUT/ubivol.img"
printf 'ubivol.img  %s bytes  sha256 %s\n' "$(stat -c %s "$OUT/ubivol.img")" "$(sha256sum "$OUT/ubivol.img" | cut -d' ' -f1)"
