#!/usr/bin/env bash
# Convert splat files to Spark 2 streaming LoD (.rad header + .radc chunks) next to each input.
# usage: scripts/build-rad.sh public/scenes/floor1-505.ksplat [...]
#
# Uses Spark's offline `build-lod` tool, which must match the installed @sparkjsdev/spark version:
#   git clone --depth 1 --branch v2.4.0 https://github.com/sparkjsdev/spark.git /tmp/spark
#   (cd /tmp/spark/rust/build-lod && cargo build --release --locked)
#   BUILD_LOD=/tmp/spark/rust/target/release/build-lod scripts/build-rad.sh public/scenes/*.ksplat
set -euo pipefail
BUILD_LOD=${BUILD_LOD:?set BUILD_LOD to the build-lod binary (see the header of this script)}
for f in "$@"; do
  # --quality: bhatt-lod tree (the default); --max-sh=2: our exports carry SH degree <= 2.
  (cd "$(dirname "$f")" && "$BUILD_LOD" --quality --rad-chunked --max-sh=2 "$(basename "$f")" | grep '^Wrote')
done
