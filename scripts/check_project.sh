#!/usr/bin/env bash
set -euo pipefail

python3 -m pytest
PYTHONPYCACHEPREFIX=.pycache_compile python3 -m compileall analyzer llm app.py
