#!/bin/bash
set -euo pipefail
cd /click
git apply /solution/patch.diff
