import requests

from housetracker import db, scraper


def _source(listings, raw=None):
    return lambda config: (len(listings) if raw is None else raw, listings)


def _failing(exc):
    def fetch(config):
        raise exc
    return fetch


def _run(config, sources):
    return scraper.run_scrape(config, sources)


def _active_ids(config, source):
    conn = db.connect(config.db_path)
    try:
        rows = conn.execute("SELECT external_id FROM listings WHERE source=? AND active=1", (source,))
        return sorted(r[0] for r in rows)
    finally:
        conn.close()


def _status(config, source):
    conn = db.connect(config.db_path)
    try:
        return db.get_status(conn, source)
    finally:
        conn.close()


def test_run_scrape_first_run_stores_listings(config, make_listing):
    items = [make_listing(external_id=str(i)) for i in range(3)]
    results = _run(config, {"eleiloes": _source(items)})
    assert results == {"eleiloes": True}
    assert _status(config, "eleiloes").ok
    assert _active_ids(config, "eleiloes") == ["0", "1", "2"]


def test_run_scrape_new_listings_are_stored(config, make_listing):
    first = [make_listing(external_id="1")]
    _run(config, {"eleiloes": _source(first)})
    many = first + [make_listing(external_id=str(i)) for i in range(2, 14)]
    _run(config, {"eleiloes": _source(many)})
    assert len(_active_ids(config, "eleiloes")) == 13


def test_run_scrape_listing_above_max_price_is_not_stored(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing(price=999999.0)])})
    assert _active_ids(config, "eleiloes") == []


def test_run_scrape_stores_prices_above_the_old_300k_cap(config, make_listing):
    from dataclasses import replace
    wide = replace(config, max_price=5_000_000)
    _run(wide, {"eleiloes": _source([
        make_listing(price=900_000),
        make_listing(external_id="too-high", price=6_000_000),
        make_listing(external_id="part", title="1/4 do prédio", price=200_000),
    ])})
    assert _active_ids(wide, "eleiloes") == ["A1"]


def test_run_scrape_source_ok_to_broken_records_status_and_keeps_listings(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing()])})
    broken = {"eleiloes": _failing(RuntimeError("site changed"))}
    results = _run(config, broken)
    status = _status(config, "eleiloes")
    assert results == {"eleiloes": False}
    assert not status.ok and "site changed" in status.last_error
    assert _active_ids(config, "eleiloes") == ["A1"]
    _run(config, broken)
    assert not _status(config, "eleiloes").ok
    assert _active_ids(config, "eleiloes") == ["A1"]


def test_run_scrape_source_broken_to_ok_records_recovery(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing()])})
    _run(config, {"eleiloes": _failing(RuntimeError("x"))})
    results = _run(config, {"eleiloes": _source([make_listing()])})
    assert results == {"eleiloes": True} and _status(config, "eleiloes").ok


def test_run_scrape_healthy_runs_stay_ok(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing()])})
    _run(config, {"eleiloes": _source([make_listing()])})
    assert _status(config, "eleiloes").ok


def test_run_scrape_broken_source_does_not_deactivate_its_listings(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing(external_id="1"), make_listing(external_id="2")])})
    _run(config, {"eleiloes": _failing(RuntimeError("x"))})
    assert _active_ids(config, "eleiloes") == ["1", "2"]


def test_run_scrape_zero_raw_total_on_eleiloes_is_broken_and_keeps_listings(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing()])})
    results = _run(config, {"eleiloes": _source([], raw=0)})
    assert results == {"eleiloes": False}
    assert "0 listings" in _status(config, "eleiloes").last_error
    assert _active_ids(config, "eleiloes") == ["A1"]


def test_run_scrape_zero_raw_total_on_leilosoc_is_broken(config):
    results = _run(config, {"leilosoc": _source([], raw=0)})
    assert results == {"leilosoc": False}


def test_run_scrape_bank_http_error_keeps_previous_listings(config, make_listing):
    bank = make_listing(source="millennium", external_id="M1", sale_type="venda direta")
    _run(config, {"millennium": _source([bank])})
    err = requests.HTTPError("429 Too Many Requests")
    results = _run(config, {"millennium": _failing(err)})
    assert results == {"millennium": False}
    status = _status(config, "millennium")
    assert not status.ok and "429" in status.last_error
    assert _active_ids(config, "millennium") == ["M1"]


def test_run_scrape_zero_raw_total_on_bank_is_ok_and_deactivates(config, make_listing):
    bank = make_listing(source="santander", external_id="S1", sale_type="venda direta")
    _run(config, {"santander": _source([bank])})
    results = _run(config, {"santander": _source([], raw=0)})
    assert results == {"santander": True} and _status(config, "santander").ok
    assert _active_ids(config, "santander") == []


def test_run_scrape_successful_source_deactivates_unseen_listings(config, make_listing):
    _run(config, {"eleiloes": _source([make_listing(external_id="1"), make_listing(external_id="2")])})
    _run(config, {"eleiloes": _source([make_listing(external_id="1")])})
    assert _active_ids(config, "eleiloes") == ["1"]


def test_run_scrape_ssl_error_is_treated_as_broken_not_crash(config, make_listing):
    sources = {
        "eleiloes": _failing(requests.exceptions.SSLError("unable to get local issuer certificate")),
        "santander": _source([make_listing(source="santander", external_id="S")]),
    }
    results = _run(config, sources)
    assert results == {"eleiloes": False, "santander": True}
    assert "SSLError" in _status(config, "eleiloes").last_error
    assert _active_ids(config, "santander") == ["S"]


def test_run_scrape_failing_source_does_not_stop_other_sources(config, make_listing):
    sources = {"eleiloes": _failing(ValueError("boom")),
               "santander": _source([make_listing(source="santander", external_id="S")])}
    _run(config, sources)
    conn = db.connect(config.db_path)
    statuses = {s.source: s.ok for s in db.all_statuses(conn)}
    conn.close()
    assert statuses == {"eleiloes": False, "santander": True}


def test_manual_scrape_cli_stores_listings(config, monkeypatch, make_listing):
    from housetracker import scrape
    monkeypatch.setattr(scraper, "SOURCES", {"eleiloes": _source([make_listing()])})
    monkeypatch.setattr(scrape, "load_config", lambda: config)
    scrape.main()
    assert _active_ids(config, "eleiloes") == ["A1"]
    assert _status(config, "eleiloes").ok
