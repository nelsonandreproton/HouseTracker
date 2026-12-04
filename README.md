# HouseTracker

Every 6 hours a GitHub Actions workflow scrapes Portuguese property auction and bank-sale sources, keeps apartments and moradias in the districts of Lisboa and Setúbal priced at or below `MAX_PRICE` (default 300 000 EUR), and publishes a one-page static list. There is no server: district, property type and sale type are filtered in the browser, and the page is hosted on Cloudflare Pages.

## Sources included

| Source | Type | Price used |
|---|---|---|
| e-leiloes.pt (JSON API, tipo=1 per district) | leilão / negociação particular | `valorMinimo` ("valor mínimo") |
| Leilosoc (`__NEXT_DATA__` of the imóveis category) | leilão / negociação particular | `valueOpen` ("valor de abertura"), else `valueBase` ("valor base") |
| Millennium bcp (janeladigital.com) | venda direta | listed price ("preço venda direta") |
| Santander (imoveis.santander.pt) | venda direta | listed price ("preço venda direta") |

Partial-ownership lots (fractions like 1/4, proporções, nua propriedade, usufruto, direito de superfície, meação, quotas, fração/parte ideal) are excluded by title.

## Sources excluded

- **Portal das Finanças**: requires an Autenticação.Gov login.
- **CGD**: WAF returns 403 to automated access.
- **Montepio**: no residential stock.
- **LC Premium**: lists whole auction events without per-lot price/type; currently 0 in Lisboa/Setúbal.

## Health

A source is "broken" if its fetch raised (HTTP/TLS errors, missing `__NEXT_DATA__`, missing JSON keys or HTML container) or, for e-leiloes and Leilosoc, returned 0 raw results (banks may legitimately return 0). The page shows each source's last run (Europe/Lisbon) and a warning when that source is broken. Listings of a broken source are never deactivated. A transition to broken or back to ok is written to the Actions log.

The **novo** badge marks a listing whose `first_seen` is within 48 hours of the moment the page was generated. The schedule is every 6 hours, so the badge can lag the clock by up to one interval.

## State

`first_seen`, `last_seen`, `active` and source status live in `data/housetracker.db`. Each successful run commits that file to the orphan branch `state` (created on the first run) and the next run restores it. The branch holds the database only; it is not merged into `main`. Deleting it makes the following run start from an empty database, and every listing then looks new for 48 hours. Nothing is imported from the old server.

## TLS note (e-leiloes)

e-leiloes.pt sends an incomplete certificate chain (leaf only). The missing intermediate "Sectigo Public Server Authentication CA DV R36" is committed in `certs/sectigo-dv-r36.pem` and appended to the certifi bundle (written to `<DB dir>/ca-bundle-eleiloes.pem`) for the e-leiloes session only. Verification is never disabled. The same path runs in GitHub Actions, because `certs/` is part of the checkout. The server's leaf certificate expires on 2026-12-20; if Sectigo changes the chain, update `certs/`.

## Secrets

Add these Actions secrets on the GitHub repository. Names only:

- `CLOUDFLARE_API_TOKEN`
- `CLOUDFLARE_ACCOUNT_ID`

The token needs the Cloudflare Pages Edit permission. No other secret is used.

## First run

1. Merge the workflow into the default branch (`main`). The 6-hour schedule runs only from that branch.
2. Confirm the two secrets above are set.
3. Open Actions → **Publish site** → **Run workflow**.

That run creates the Pages project `housetracker` if it does not exist yet, pushes `state`, and deploys the site. The site is [https://housetracker.pages.dev](https://housetracker.pages.dev).

Later runs follow the cron `0 */6 * * *` (UTC; GitHub may start them a few minutes late) or another manual **Run workflow**.

GitHub-hosted runners share addresses that some sites refuse. If a source fails only in Actions, the page shows it as broken and keeps the listings from the last successful fetch. A manual run uses the same runners.

## Run locally

```
cp .env.example .env          # optional; the defaults match the workflow
pip install -r requirements.txt
python -m housetracker.scrape # hits the sources; writes data/housetracker.db
python -m housetracker.build  # writes site/index.html from the database
python -m http.server -d site 8080
```

`python -m housetracker.build` on its own renders whatever is already in the database, including an empty page before the first scrape. Open `http://127.0.0.1:8080/?district=Lisboa` to check a filter. `MAX_PRICE`, `DB_PATH` and `SITE_DIR` are the only settings (env or `.env`).

## Test

```
pip install -r requirements-dev.txt
python -m pytest -q
```

Tests mock all HTTP (`responses`) and never touch the network.
