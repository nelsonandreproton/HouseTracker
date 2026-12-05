from datetime import UTC, datetime

from housetracker import db
from housetracker.config import DEFAULT_MAX_PRICE, load_config
from housetracker.report import summary_lines


def test_unset_max_price_defaults_to_five_million(monkeypatch, tmp_path):
    monkeypatch.setattr("housetracker.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("MAX_PRICE", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("SITE_DIR", str(tmp_path / "site"))
    assert load_config().max_price == DEFAULT_MAX_PRICE == 5_000_000


def test_blank_max_price_uses_the_default(monkeypatch, tmp_path):
    monkeypatch.setattr("housetracker.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("MAX_PRICE", "  ")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("SITE_DIR", str(tmp_path / "site"))
    assert load_config().max_price == DEFAULT_MAX_PRICE


def test_max_price_override_is_honoured(monkeypatch, tmp_path):
    monkeypatch.setattr("housetracker.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("MAX_PRICE", "300000")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("SITE_DIR", str(tmp_path / "site"))
    assert load_config().max_price == 300_000


def test_summary_fails_when_nothing_has_been_scraped(config):
    lines, code = summary_lines(config)
    assert code == 1 and lines == ["no sources have been scraped"]


def test_summary_lists_active_counts_and_warns_when_an_optional_source_is_broken(config, make_listing):
    now = datetime.now(UTC)
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, [
        make_listing(),
        make_listing(external_id="2", source="santander", sale_type="venda direta"),
        make_listing(external_id="ended", end_date=now),
    ], now)
    db.set_status(conn, "eleiloes", True, None, 10, now)
    db.set_status(conn, "santander", False, "ConnectTimeout", None, now)
    conn.close()
    lines, code = summary_lines(config)
    text = "\n".join(lines)
    assert code == 0
    assert "eleiloes: 1 active, ok" in text
    assert "santander: 1 active, BROKEN (ConnectTimeout)" in text
    assert "WARN: optional source failed: santander" in text
    assert "total: 2 active" in text
    assert "ended" not in text


def test_summary_blocks_when_eleiloes_or_leilosoc_failed(config, make_listing):
    now = datetime.now(UTC)
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, [
        make_listing(),
        make_listing(external_id="L1", source="leilosoc"),
        make_listing(external_id="M1", source="millennium", sale_type="venda direta"),
    ], now)
    db.set_status(conn, "eleiloes", False, "source returned 0 listings", 0, now)
    db.set_status(conn, "leilosoc", True, None, 4, now)
    db.set_status(conn, "millennium", False, "HTTPError: 429 Too Many Requests", None, now)
    conn.close()
    lines, code = summary_lines(config)
    text = "\n".join(lines)
    assert code == 1
    assert "eleiloes: 1 active, BROKEN (source returned 0 listings)" in text
    assert "leilosoc: 1 active, ok" in text
    assert "WARN: optional source failed: millennium" in text
    assert "total: 3 active" in text


def test_summary_blocks_when_a_required_source_reports_zero_listings(config, make_listing):
    now = datetime.now(UTC)
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, [make_listing(source="leilosoc", external_id="L1")], now)
    db.set_status(conn, "eleiloes", True, None, 0, now)
    db.set_status(conn, "leilosoc", True, None, 1, now)
    conn.close()
    lines, code = summary_lines(config)
    text = "\n".join(lines)
    assert code == 1
    assert "eleiloes: 0 active, BROKEN (0 listings)" in text
    assert "WARN:" not in text


def test_summary_succeeds_when_only_banks_failed_and_keeps_their_counts(config, make_listing):
    now = datetime.now(UTC)
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, [
        make_listing(),
        make_listing(external_id="L1", source="leilosoc"),
        make_listing(external_id="M1", source="millennium", sale_type="venda direta"),
        make_listing(external_id="S1", source="santander", sale_type="venda direta"),
    ], now)
    db.set_status(conn, "eleiloes", True, None, 8, now)
    db.set_status(conn, "leilosoc", True, None, 3, now)
    db.set_status(conn, "millennium", False, "HTTPError: 429 Too Many Requests", None, now)
    db.set_status(conn, "santander", False, "HTTPError: 429 Too Many Requests", None, now)
    conn.close()
    lines, code = summary_lines(config)
    text = "\n".join(lines)
    assert code == 0
    assert "millennium: 1 active, BROKEN (HTTPError: 429 Too Many Requests)" in text
    assert "WARN: optional source failed: millennium" in text
    assert "WARN: optional source failed: santander" in text
    assert "total: 4 active" in text


def test_summary_is_ok_when_every_source_is_ok(config, make_listing):
    now = datetime.now(UTC)
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, [make_listing(), make_listing(external_id="2")], now)
    db.set_status(conn, "eleiloes", True, None, 2, now)
    conn.close()
    lines, code = summary_lines(config)
    assert code == 0
    assert lines == ["eleiloes: 2 active, ok", "total: 2 active"]
