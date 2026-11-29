#!/bin/bash
set -euo pipefail
# Restore the original tests so the evaluated solution can't change them.
cd /click
git checkout -q cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 -- tests
git clean -fdqx tests
# Apply approved updates to existing tests, if this task has any.
if [ -f /tests/test_updates.patch ]; then
  git apply /tests/test_updates.patch
fi
python /tests/grade.py
