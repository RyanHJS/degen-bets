#!/usr/bin/env bash
set -euo pipefail
umask 077

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
state_dir="$script_dir/../nba-paper-trial"
mkdir -p "$state_dir"
exec flock -n "$state_dir/poll.lock" python3 "$script_dir/nba-paper-monitor.py" \
  --quiet --log "$state_dir/observations.jsonl" "$@"
