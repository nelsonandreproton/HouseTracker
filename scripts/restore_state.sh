#!/usr/bin/env bash
# Copy the SQLite database off the dedicated state branch into $DB_PATH.
# Prints "restored" or "no state yet". Does not create an empty database.
set -euo pipefail

STATE_BRANCH="${STATE_BRANCH:-state}"
DB_PATH="${DB_PATH:-data/housetracker.db}"

cd "$(git rev-parse --show-toplevel)"
mkdir -p "$(dirname "$DB_PATH")"

REF=""
if git show-ref --verify --quiet "refs/remotes/origin/$STATE_BRANCH"; then
  REF="origin/$STATE_BRANCH"
elif git show-ref --verify --quiet "refs/heads/$STATE_BRANCH"; then
  REF="$STATE_BRANCH"
fi

if [ -n "$REF" ] && git cat-file -e "$REF:data/housetracker.db" 2>/dev/null; then
  git cat-file blob "$REF:data/housetracker.db" > "$DB_PATH"
  echo "restored"
else
  echo "no state yet"
fi
