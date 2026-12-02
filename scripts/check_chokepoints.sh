#!/usr/bin/env bash
# Choke-point lint: the only requests.* calls in terra/ live in net.py / tools_server.py,
# and endpoint URLs live in sources.yaml (warn when one appears elsewhere).
set -euo pipefail
cd "$(dirname "$0")/.."
fail=0
out=$(grep -Rn "requests\." terra/ --exclude-dir=__pycache__ | grep -v "net.py" | grep -v "tools_server.py" || true)
if [ -n "$out" ]; then echo "FAIL: requests.* outside net.py/tools_server.py:"; echo "$out"; fail=1; fi
out=$(grep -RnE "https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/" terra/*.py app.py --exclude-dir=__pycache__ | grep -vE "w3\.org|example\.com|schema|href=|purl\.org|link_button|f'https://en\.wikipedia|news\.ycombinator|search=" || true)
if [ -n "$out" ]; then echo "WARN: endpoint-looking URLs outside sources.yaml (check these):"; echo "$out"; fi
[ $fail -eq 0 ] && echo "choke points OK"
exit $fail
