#!/usr/bin/env bash
set -euo pipefail
umask 077

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
state_dir="$script_dir/../nba-paper-trial/slate"
mkdir -p "$state_dir"
exec flock -n "$state_dir/poll.lock" python3 "$script_dir/nba-slate.py" \
  --state "$state_dir" "$@"
