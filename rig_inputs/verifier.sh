#!/usr/bin/env bash
# The verifier hook. Returns exit 0 if the artifact passes; nonzero otherwise.
# Stdout/stderr capture surface to the core as the error trace on failure.

set -e
cd "$(dirname "$0")/../demo_project"
python -m pytest test_converter.py -v
