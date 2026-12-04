#!/bin/bash
set -euo pipefail
# The vendored repository has no .git, so setuptools-scm cannot read the tag.
export SETUPTOOLS_SCM_PRETEND_VERSION=0.7.0
pip install -q --no-deps -e /solution/repo
python3 /solution/solve.py
