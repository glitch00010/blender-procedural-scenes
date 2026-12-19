#!/usr/bin/env bash
# Run a Blender Python script headless and fail loudly if the script fails.
#
#   run_blender.sh scene.py [--base file.blend] [-- script args...]
#
# Why: `blender --background --python x.py` exits 0 even when the script raises,
# and prints thousands of progress lines. This wrapper sets --python-exit-code,
# keeps a full log next to the script, and prints only what matters.
set -uo pipefail

script="${1:?usage: run_blender.sh scene.py [--base file.blend] [-- args]}"; shift
base=()
if [[ "${1:-}" == "--base" ]]; then base=("$2"); shift 2; fi
[[ "${1:-}" == "--" ]] && shift

BLENDER="${BLENDER:-blender}"
command -v "$BLENDER" >/dev/null || { echo "Blender not found. Install it or set BLENDER=/path/to/blender"; exit 127; }

log="${script%.py}.log"
start=$(date +%s)
"$BLENDER" --background "${base[@]}" --python-exit-code 1 --python "$script" -- "$@" >"$log" 2>&1
code=$?
grep -E "Traceback|Error|error:|\[bpyk\]|^Saved:|Warning: .*(missing|failed)" "$log" | grep -v "^Fra:" | tail -40
echo "--- exit $code in $(( $(date +%s) - start ))s (full log: $log)"
if [[ $code -ne 0 ]]; then
  echo "--- last 25 log lines:"; tail -25 "$log"
fi
exit $code
