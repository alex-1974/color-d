#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 2 || ( "$2" != default && "$2" != optimized ) ]]; then
    echo "usage: run-unit-tests.sh <compiler-executable> <default|optimized>" >&2
    exit 2
fi
compiler="$1"
mode="$2"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
build=unittest
flags=-unittest
if [[ "$mode" == optimized ]]; then
    build=release
    identity="$("$compiler" --version)"
    if [[ "$identity" == LDC* ]]; then
        flags='-O3 -release -unittest'
    else
        flags='-O -release -inline -unittest'
    fi
fi
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
DFLAGS="$flags" "${DUB:-dub}" test --compiler="$compiler" \
    --build="$build" --force -v 2>&1 | tee "$log"
# An explicit DUB debug/release build can succeed without any unittests.
# Require actual nonempty runtime discovery, not only a successful build.
grep -Eq '[1-9][0-9]* modules passed unittests' "$log"
