#!/usr/bin/env bash
set -euo pipefail

# Compile a direct probe with the checkout's DUB-resolved dependency paths.
# All remaining arguments (including -c/-i, optimization and output flags)
# are passed unchanged to the selected compiler, relative to the repo root.
if [[ $# -lt 2 ]]
then
    echo "usage: run-compiler-probe.sh <compiler> <compiler-arguments...>" >&2
    echo "Set DUB to select a controlled DUB executable (default: dub)." >&2
    exit 2
fi

compiler="$1"
shift
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

# Capture separately so a failed resolver stops the probe instead of being
# hidden by mapfile/process substitution and mistaken for a compiler result.
import_paths="$("${DUB:-dub}" describe --compiler="$compiler" --data=import-paths --data-list)"
if [[ -z "$import_paths" ]]
then
    echo "DUB returned no import paths for $compiler" >&2
    exit 1
fi

import_flags=()
while IFS= read -r path
do
    import_flags+=("-I$path")
done <<< "$import_paths"

exec "$compiler" "${import_flags[@]}" "$@"
