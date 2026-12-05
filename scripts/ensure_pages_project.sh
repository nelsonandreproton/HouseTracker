#!/usr/bin/env bash
# Create the Cloudflare Pages project when it is missing.
# "Already exists" (API code 8000002) is success. Other errors are not.
set -euo pipefail

PROJECT="${PAGES_PROJECT:-housetracker}"

if [ -z "${CLOUDFLARE_API_TOKEN:-}" ] || [ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  echo "CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID are required" >&2
  exit 1
fi

set +e
output=$(npx --yes wrangler@4 pages project create "$PROJECT" --production-branch=main 2>&1)
status=$?
set -e
printf '%s\n' "$output"
if [ "$status" -eq 0 ]; then
  exit 0
fi
if printf '%s\n' "$output" | grep -Eqi 'already exists|8000002'; then
  echo "Pages project ${PROJECT} already exists"
  exit 0
fi
exit "$status"
