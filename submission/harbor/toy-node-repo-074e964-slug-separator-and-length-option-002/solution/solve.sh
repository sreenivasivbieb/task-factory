#!/bin/bash
# Oracle solution: apply the reference patch.
set -euo pipefail
cd /repo
git config --global --add safe.directory /repo 2>/dev/null || true
git apply --whitespace=nowarn /solution/solution.diff
