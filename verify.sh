#!/bin/sh
# Run from a checkout with Python, Node, rattlec and Z3 on PATH.
set -eu
cd "$(dirname "$0")"
python3 -m unittest discover -s wire -p 'test_*.py'
node --test diff/test.js
if [ "${1:-}" = "--quick" ]; then exit 0; fi

build=$(mktemp -d)
root=$PWD
trap 'rm -rf "$build"' EXIT
(
    cd math
    rattlec build demo.rt --require-proofs -o "$build/demo.so" --idl "$build/demo.json"
    cmp demo.json "$build/demo.json"
    (cd "$build" && python3 "$root/math/test_vm.py")
)
(
    cd wire
    rattlec build examples/route.rt --strict -o "$build/route.so" --idl "$build/route.json"
    cmp examples/route.json "$build/route.json"
    (cd "$build" && python3 "$root/wire/verify_vm.py")
)
rattlec build gate/gate.rt --strict -o "$build/gate.so" --idl "$build/gate.json"
cmp gate/gate.json "$build/gate.json"
(cd "$build" && PYTHONPATH="$root/wire" python3 "$root/gate/test_gate.py")
rattlec build throttle/demo.rt --strict -o "$build/bucket.so" --idl "$build/bucket.json"
cmp throttle/demo.json "$build/bucket.json"
(cd "$build" && PYTHONPATH="$root/wire" python3 "$root/throttle/test_bucket.py")
for version in before after; do
    rattlec build "diff/examples/$version.rt" --strict -o "$build/$version.so" --idl "$build/$version.json"
    cmp "diff/examples/$version.json" "$build/$version.json"
done
echo "All checks passed."
