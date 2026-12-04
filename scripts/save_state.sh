#!/usr/bin/env bash
# Commit $DB_PATH onto the dedicated state branch (created on first use).
# Does not push. Prints "updated" or "unchanged".
set -euo pipefail

STATE_BRANCH="${STATE_BRANCH:-state}"
DB_PATH="${DB_PATH:-data/housetracker.db}"

cd "$(git rev-parse --show-toplevel)"

if [ ! -f "$DB_PATH" ]; then
  echo "Database not found: $DB_PATH" >&2
  exit 1
fi

DB_ABS="$(cd "$(dirname "$DB_PATH")" && pwd)/$(basename "$DB_PATH")"
WT="$(mktemp -d -t ht-state-XXXXXX)"
rmdir "$WT"

cleanup() {
  git worktree remove --force "$WT" >/dev/null 2>&1 || true
  rm -rf "$WT"
}
trap cleanup EXIT

if git show-ref --verify --quiet "refs/heads/$STATE_BRANCH"; then
  git worktree add --quiet "$WT" "$STATE_BRANCH"
elif git show-ref --verify --quiet "refs/remotes/origin/$STATE_BRANCH"; then
  git branch --quiet "$STATE_BRANCH" "origin/$STATE_BRANCH"
  git worktree add --quiet "$WT" "$STATE_BRANCH"
else
  git worktree add --quiet --detach "$WT" HEAD
  git -C "$WT" checkout --quiet --orphan "$STATE_BRANCH"
  git -C "$WT" rm -r --quiet --cached . >/dev/null
fi

mkdir -p "$WT/data"
cp "$DB_ABS" "$WT/data/housetracker.db"
git -C "$WT" add -f -- data/housetracker.db

if git -C "$WT" diff --cached --quiet; then
  echo "unchanged"
  exit 0
fi

git -C "$WT" \
  -c user.name="${GIT_AUTHOR_NAME:-HouseTracker}" \
  -c user.email="${GIT_AUTHOR_EMAIL:-housetracker@localhost}" \
  -c commit.gpgsign=false \
  commit --quiet -m "Update HouseTracker scrape state"
echo "updated"
