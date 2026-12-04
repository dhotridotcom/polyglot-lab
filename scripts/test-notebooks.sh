#!/usr/bin/env bash
# Execute every sample notebook headlessly with its own kernel; fail on the first error.
set -uo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
fail=0
for nb in notebooks/*.ipynb; do
  printf '%-40s ' "$nb"
  if papermill --log-level ERROR --execution-timeout 600 "$nb" "$out/$(basename "$nb")" >"$out/$(basename "$nb").log" 2>&1; then
    echo PASS
  else
    echo FAIL; tail -25 "$out/$(basename "$nb").log"; fail=1
  fi
done
echo "executed copies: $out"
exit $fail
