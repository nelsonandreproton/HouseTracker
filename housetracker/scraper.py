import logging
from datetime import UTC, datetime

from . import db, filters
from .config import Config
from .sources import eleiloes, leilosoc, millennium, santander

log = logging.getLogger(__name__)

SOURCES = {
    "eleiloes": eleiloes.fetch,
    "leilosoc": leilosoc.fetch,
    "millennium": millennium.fetch,
    "santander": santander.fetch,
}
# Auction aggregators always have stock; 0 raw results means the source is broken.
# Banks may legitimately have nothing in the two districts, and a bank outage
# (for example HTTP 429) must not block a publish.
REQUIRED_SOURCES = frozenset({"eleiloes", "leilosoc"})
OPTIONAL_SOURCES = frozenset({"millennium", "santander"})
ZERO_IS_BROKEN = REQUIRED_SOURCES


def _fetch_source(name: str, fetch, config: Config) -> tuple[int | None, list, str | None]:
    """Run one source; never raises. Returns (raw_total, listings, error)."""
    try:
        raw_total, listings = fetch(config)
    except Exception as exc:
        log.exception("Source %s failed", name)
        return None, [], f"{type(exc).__name__}: {exc}"[:300]
    if name in ZERO_IS_BROKEN and raw_total == 0:
        return 0, [], "source returned 0 listings"
    return raw_total, listings, None


def run_scrape(config: Config, sources: dict | None = None) -> dict[str, bool]:
    """One full scrape across all sources. Returns {source: ok}.

    A broken source is recorded and its existing listings are left untouched.
    Status changes are logged for the Actions run; nothing is sent anywhere.
    """
    sources = SOURCES if sources is None else sources
    now = datetime.now(UTC)
    results: dict[str, bool] = {}
    conn = db.connect(config.db_path)
    try:
        for name, fetch in sources.items():
            raw_total, listings, error = _fetch_source(name, fetch, config)
            ok = error is None
            results[name] = ok
            previous = db.get_status(conn, name)
            db.set_status(conn, name, ok, error, raw_total, now)
            if not ok and (previous is None or previous.ok):
                log.error("Source %s is broken: %s", name, error)
            elif ok and previous is not None and not previous.ok:
                log.info("Source %s recovered", name)
            if not ok:
                continue  # never touch listings of a broken source
            db.upsert_listings(conn, filters.filter_listings(listings, config.max_price), now)
            db.deactivate_unseen(conn, name, now)
    finally:
        conn.close()
    return results
