"""Print listings per source and source health: python -m housetracker.report

Exits 0 when e-leiloes and Leilosoc are ok. Exits 1 when either of those failed
(error, or 0 raw listings) or when nothing has been scraped. Millennium and
Santander are optional: a failure keeps the previous listings (the scraper
does not deactivate a broken source) and prints
`WARN: optional source failed: <source>` without changing the exit code.
"""
import sys
from collections import Counter
from datetime import UTC, datetime

from . import db
from .config import load_config, setup_logging
from .scraper import OPTIONAL_SOURCES, REQUIRED_SOURCES


def _failed(status) -> bool:
    """True on an error, and on 0 raw listings from a required source."""
    if not status.ok:
        return True
    return status.source in REQUIRED_SOURCES and status.last_raw_total == 0


def summary_lines(config) -> tuple[list[str], int]:
    conn = db.connect(config.db_path)
    try:
        counts = Counter(item.source for item in db.list_active(conn, datetime.now(UTC)))
        statuses = db.all_statuses(conn)
    finally:
        conn.close()
    if not statuses:
        return ["no sources have been scraped"], 1
    lines = []
    blocked = False
    for status in statuses:
        count = counts.get(status.source, 0)
        if not _failed(status):
            lines.append(f"{status.source}: {count} active, ok")
            continue
        detail = status.last_error or ("0 listings" if status.last_raw_total == 0 else "broken")
        lines.append(f"{status.source}: {count} active, BROKEN ({detail})")
        if status.source in OPTIONAL_SOURCES:
            lines.append(f"WARN: optional source failed: {status.source}")
        else:
            blocked = True
    lines.append(f"total: {sum(counts.values())} active")
    return lines, 1 if blocked else 0


def main() -> None:
    setup_logging()
    lines, code = summary_lines(load_config())
    print("\n".join(lines))
    sys.exit(code)


if __name__ == "__main__":
    main()
