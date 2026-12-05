#!/usr/bin/env bash
# Scrape, build, and deploy from a machine that can reach the sources.
# GitHub-hosted runners time out on e-leiloes, so this is the scheduled path.
#
# Requires CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID (environment or .env).
# State stays in DB_PATH (default data/housetracker.db), which is gitignored.
# Exits 0 after a deploy. Exits non-zero, without deploying, only when
# e-leiloes or Leilosoc failed (error or 0 listings). Millennium and Santander
# are optional: a failure keeps their previous SQLite listings, the report
# prints "WARN: optional source failed: <source>", and the site still deploys.
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

export DB_PATH="${DB_PATH:-data/housetracker.db}"
export SITE_DIR="${SITE_DIR:-site}"

if [ -z "${CLOUDFLARE_API_TOKEN:-}" ] || [ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  echo "CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID are required" >&2
  exit 1
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
python="$PWD/.venv/bin/python"
"$python" -m pip install -q -r requirements.txt

"$python" -m housetracker.scrape
"$python" -m housetracker.build

set +e
"$python" -m housetracker.report
code=$?
set -e
if [ "$code" -ne 0 ]; then
  echo "Not deploying: e-leiloes or Leilosoc failed" >&2
  exit "$code"
fi

bash scripts/ensure_pages_project.sh
npx --yes wrangler@4 pages deploy "$SITE_DIR" \
  --project-name=housetracker \
  --branch=main \
  --commit-dirty=true
echo "Deployed site/ to Cloudflare Pages project housetracker"
