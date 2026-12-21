#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH:/opt/homebrew/bin:/usr/local/bin"
if ! command -v uv >/dev/null; then
  echo 'Install uv first. See https://docs.astral.sh/uv/getting-started/installation/' >&2
  exit 1
fi
exec uv run --locked camera.py "$@"
