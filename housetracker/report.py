"""Print listings per source and source health: python -m housetracker.report

Exits 0 when every source that ran is ok, and 1 when one is broken or none have run.
A broken source keeps its previous listings, but the publish script skips the deploy.
"""
import sys
from collections import Counter
from datetime import UTC, datetime

from . import db
from .config import load_config, setup_logging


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
    broken = False
    for status in statuses:
        count = counts.get(status.source, 0)
        if status.ok:
            lines.append(f"{status.source}: {count} active, ok")
        else:
            broken = True
            detail = status.last_error or "broken"
            lines.append(f"{status.source}: {count} active, BROKEN ({detail})")
    lines.append(f"total: {sum(counts.values())} active")
    return lines, 1 if broken else 0


def main() -> None:
    setup_logging()
    lines, code = summary_lines(load_config())
    print("\n".join(lines))
    sys.exit(code)


if __name__ == "__main__":
    main()
