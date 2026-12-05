# HouseTracker

A static page of apartments and moradias in Lisboa and Setúbal, scraped from Portuguese auction and bank-sale sites and hosted on Cloudflare Pages. There is no server. District, property type, sale type and price are filtered in the browser.

Listings are stored up to `MAX_PRICE` (default 5 000 000 EUR). The page starts with every stored listing; min and max price fields narrow it, and the choice is kept in the URL (`min_price`, `max_price`), together with `district`, `kind` and `sale_type`.

## Sources included

| Source | Type | Price used |
|---|---|---|
| e-leiloes.pt (JSON API, tipo=1 per district) | leilão / negociação particular | `valorMinimo` ("valor mínimo") |
| Leilosoc (`__NEXT_DATA__` of the imóveis category) | leilão / negociação particular | `valueOpen` ("valor de abertura"), else `valueBase` ("valor base") |
| Millennium bcp (janeladigital.com) | venda direta | listed price ("preço venda direta") |
| Santander (imoveis.santander.pt) | venda direta | listed price ("preço venda direta") |

Partial-ownership lots (fractions like 1/4, proporções, nua propriedade, usufruto, direito de superfície, meação, quotas, fração/parte ideal) are excluded by title.

Bank search forms require a maximum price, so an unset `MAX_PRICE` asks them for 5 000 000 EUR. Auction sources are filtered to the same ceiling locally. Set `MAX_PRICE` to store a different ceiling.

The whole kept set is embedded in one HTML file. Filters hide rows; they do not fetch again. A few thousand rows is a normal page for this stock.

## Sources excluded

- **Portal das Finanças**: requires an Autenticação.Gov login.
- **CGD**: WAF returns 403 to automated access.
- **Montepio**: no residential stock.
- **LC Premium**: lists whole auction events without per-lot price/type; currently 0 in Lisboa/Setúbal.

## Health

A source is "broken" if its fetch raised (HTTP/TLS errors, missing `__NEXT_DATA__`, missing JSON keys or HTML container) or, for e-leiloes and Leilosoc, returned 0 raw results (banks may legitimately return 0). The page shows each source's last run (Europe/Lisbon) and a warning when that source is broken. Listings of a broken source are never deactivated.

`scripts/publish.sh` prints one line per source (`<source>: <n> active, ok` or `BROKEN`) plus a total. e-leiloes and Leilosoc are required: an error or 0 listings exits non-zero and does not deploy, so the previous page stays up. Millennium and Santander are optional. If one of them fails (for example HTTP 429), its previous listings stay in the database, the summary includes `WARN: optional source failed: millennium` (or `santander`), and the script still builds and deploys with exit code 0.

The **novo** badge marks a listing whose `first_seen` is within 48 hours of the moment the page was generated.

## State

`first_seen`, `last_seen`, `active` and source status live in the SQLite file at `DB_PATH` (default `data/housetracker.db`). That path is gitignored. On the machine that runs `scripts/publish.sh` the file simply stays on disk between runs. The first run there starts empty.

## TLS note (e-leiloes)

e-leiloes.pt sends an incomplete certificate chain (leaf only). The missing intermediate "Sectigo Public Server Authentication CA DV R36" is committed in `certs/sectigo-dv-r36.pem` and appended to the certifi bundle (written to `<DB dir>/ca-bundle-eleiloes.pem`) for the e-leiloes session only. Verification is never disabled. The server's leaf certificate expires on 2026-12-20; if Sectigo changes the chain, update `certs/`.

## Publish every 6 hours

GitHub-hosted runners time out connecting to e-leiloes (ConnectTimeout from Azure), so a run from Actions publishes a page missing that source. The schedule runs on a Linux machine that can reach the sites, for example one in Portugal.

The machine needs Python 3.11+ and Node (for `npx wrangler`). Clone the repo, then put these in the environment or in `.env` (names only):

- `CLOUDFLARE_API_TOKEN`
- `CLOUDFLARE_ACCOUNT_ID`

The token needs the Cloudflare Pages Edit permission. `DB_PATH` and `SITE_DIR` are optional.

```
./scripts/publish.sh
```

The script creates `.venv` if needed, installs `requirements.txt`, scrapes, builds `site/`, prints the summary, and deploys `site/` to the Cloudflare Pages project `housetracker`. It exits non-zero if e-leiloes or Leilosoc failed, the build fails, or the deploy fails. A Millennium or Santander failure is a warning and does not block the deploy.

Cron, every 6 hours:

```
0 */6 * * * cd /path/to/HouseTracker && ./scripts/publish.sh >> /var/log/housetracker.log 2>&1
```

The site is [https://housetracker.pages.dev](https://housetracker.pages.dev).

Actions → **Publish site** → **Run workflow** still exists for a manual run from GitHub. It keeps its database on the orphan branch `state` because the runner's disk is ephemeral, and it refuses to deploy when e-leiloes or Leilosoc failed. A bank failure does not. It is not the schedule. e-leiloes will usually time out there.

## Run locally without deploying

```
cp .env.example .env          # optional
pip install -r requirements.txt
python -m housetracker.scrape # hits the sources; writes data/housetracker.db
python -m housetracker.build  # writes site/index.html from the database
python -m housetracker.report # listings per source, and source health
python -m http.server -d site 8080
```

Open `http://127.0.0.1:8080/?district=Lisboa&max_price=300000` to check a filter. `python -m housetracker.build` on its own renders whatever is already in the database.

## Test

```
pip install -r requirements-dev.txt
python -m pytest -q
```

Tests mock all HTTP (`responses`) and never touch the network.
