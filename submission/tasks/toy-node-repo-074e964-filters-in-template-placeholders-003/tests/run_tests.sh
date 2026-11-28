#!/bin/sh
# Runs the hidden feature tests against a solver's working copy.
# Usage: REPO_DIR=/repo sh tests/run_tests.sh   (run from the package folder)
set -eu
PKG_DIR=$(cd "$(dirname "$0")/.." && pwd)
REPO_DIR=${REPO_DIR:-/repo}
cp -R "$PKG_DIR/tests/files/." "$REPO_DIR/"
cd "$REPO_DIR"
mkdir -p .factory
node --test --test-reporter=./.factory/node-junit.mjs --test-reporter-destination=.factory/report.xml test/template_filters.test.js
