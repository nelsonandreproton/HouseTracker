import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import db
from .config import Config
from .present import format_price, price_attr

log = logging.getLogger(__name__)

LISBON = ZoneInfo("Europe/Lisbon")
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
DISTRICTS = ("Lisboa", "Setúbal")
KINDS = ("apartamento", "moradia")
SALE_TYPES = ("leilão", "negociação particular", "venda direta")
NEW_BADGE_HOURS = 48
HEADERS = "/*\n  Cache-Control: public, max-age=0, must-revalidate\n"


def _local(value: datetime | None, fmt: str = "%d/%m/%Y %H:%M") -> str:
    return value.astimezone(LISBON).strftime(fmt) if value else ""


def _environment() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    env.filters["price"] = format_price
    env.filters["price_attr"] = price_attr
    env.filters["local"] = _local
    return env


def render_index(config: Config, now: datetime | None = None) -> str:
    """Render the listing page. Filters are applied in the browser."""
    now = now or datetime.now(UTC)
    conn = db.connect(config.db_path)
    try:
        listings = db.list_active(conn, now)
        statuses = db.all_statuses(conn)
    finally:
        conn.close()
    script = (TEMPLATES_DIR / "filter.js").read_text(encoding="utf-8")
    return _environment().get_template("index.html").render(
        listings=listings,
        statuses=statuses,
        now=now,
        new_since=now - timedelta(hours=NEW_BADGE_HOURS),
        districts=DISTRICTS,
        kinds=KINDS,
        sale_types=SALE_TYPES,
        filter_js=script,
    )


def build_site(config: Config, now: datetime | None = None) -> Path:
    """Write site/index.html and the Cloudflare Pages cache headers."""
    db.init_db(config.db_path)
    out = Path(config.site_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render_index(config, now), encoding="utf-8")
    (out / "_headers").write_text(HEADERS, encoding="utf-8")
    log.info("Wrote %s", out / "index.html")
    return out
