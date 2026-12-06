#!/bin/sh
# Builds the bugsink:tracelink image from the branch of bugsink/bugsink#649, which adds TRACE_URL_TEMPLATE.
set -e

repo=${BUGSINK_REPO:-https://github.com/sdOps/bugsink.git}
branch=${BUGSINK_BRANCH:-trace-url-template}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

git clone --quiet --depth 1 --branch "$branch" "$repo" "$tmp/bugsink"
docker build -t bugsink:tracelink "$tmp/bugsink"
