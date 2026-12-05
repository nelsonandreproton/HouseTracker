import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from housetracker import db
from housetracker.present import format_price
from housetracker.site import build_site


def _seed(config, listings, now=None):
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, listings, now or datetime.now(UTC))
    db.set_status(conn, "eleiloes", True, None, 10, datetime.now(UTC))
    db.set_status(conn, "leilosoc", False, "boom", None, datetime.now(UTC))
    conn.close()


def _html(config, **kwargs) -> str:
    build_site(config, **kwargs)
    return (Path(config.site_dir) / "index.html").read_text(encoding="utf-8")


def test_format_price_groups_thousands_with_spaces():
    assert format_price(185000.0) == "185 000 €" and format_price(None) == "?"


def test_build_empty_database_renders_empty_message(config):
    html = _html(config)
    assert "Sem imóveis" in html and "Ainda sem dados." in html
    assert (Path(config.site_dir) / "_headers").read_text(encoding="utf-8").startswith("/*")


def test_build_lists_listing_fields_sorted_by_price(config, make_listing):
    _seed(config, [make_listing(external_id="1", price=185000.0, title="Cara"),
                   make_listing(external_id="2", price=90000.0, municipality="Almada",
                                district="Setúbal", url="https://example.test/cheap")])
    html = _html(config)
    assert html.index("90 000 €") < html.index("185 000 €")
    assert "valor mínimo" in html and "Ver anúncio" in html
    assert 'href="https://example.test/cheap" target="_blank" rel="noopener noreferrer"' in html
    assert "Algueirão" in html and "novo" in html
    assert 'data-district="Setúbal"' in html and 'data-district="Lisboa"' in html
    assert 'data-price="90000"' in html and 'data-price="185000"' in html


def test_build_title_html_is_escaped(config, make_listing):
    _seed(config, [make_listing(municipality="<script>alert(1)</script>",
                                sale_type='leilão"><img src=x>',
                                url='https://example.test/"><img src=x>')])
    html = _html(config)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert '"><img src=x>' not in html
    assert 'data-sale-type="leilão"><img' not in html


def test_build_hides_ended_and_old_listings_get_no_new_badge(config, make_listing):
    old = datetime.now(UTC) - timedelta(days=5)
    _seed(config, [make_listing(external_id="old", municipality="Velha")], now=old)
    conn = db.connect(config.db_path)
    db.upsert_listings(conn, [make_listing(external_id="gone", municipality="Terminada",
                                           end_date=datetime.now(UTC) - timedelta(hours=1))], old)
    conn.close()
    html = _html(config)
    assert "Velha" in html and "Terminada" not in html
    assert 'class="badge"' not in html


def test_build_shows_broken_source_warning(config, make_listing):
    _seed(config, [make_listing()])
    assert "com problemas" in _html(config)


def test_build_embeds_every_listing_for_client_side_filters(config, make_listing):
    _seed(config, [make_listing(external_id="1", municipality="Sintra"),
                   make_listing(external_id="2", municipality="Almada", district="Setúbal",
                                kind="moradia", sale_type="venda direta")])
    html = _html(config)
    assert "Sintra" in html and "Almada" in html
    assert 'data-district="Lisboa"' in html and 'data-kind="apartamento"' in html
    assert 'data-district="Setúbal"' in html and 'data-kind="moradia"' in html
    assert 'data-sale-type="venda direta"' in html
    assert 'id="district"' in html and 'id="kind"' in html and 'id="sale_type"' in html
    assert 'id="min_price"' in html and 'id="max_price"' in html
    assert 'placeholder="máx. €"' in html
    assert "td[data-label]::before" in html
    assert "function listingMatches" in html and "function bindFilters" in html
    assert "preventDefault" in html
    assert "URLSearchParams" in html


def test_build_lists_unscraped_sources_as_external_links(config):
    html = _html(config)
    for url in ("https://vendas.portaldasfinancas.gov.pt/vendasat", "https://www.caixaimobiliario.pt/",
                "https://www.imoveismontepio.pt/", "https://www.lcpremium.pt/pt/electronic-auctions"):
        assert f'href="{url}"' in html


def test_filter_script_matches_listings_and_ignores_unknown_values():
    node = shutil.which("node")
    if node is None:
        import pytest
        pytest.skip("node is not installed")
    script = Path(__file__).parent / "filter_check.js"
    subprocess.run([node, str(script)], check=True, timeout=30)


def test_build_logs_app_info_to_stderr(config):
    # Subprocess: pytest attaches its own root handlers, which would hide a missing setup.
    code = (
        "from housetracker.build import main\n"
        "main()\n"
        "import logging\n"
        "logging.getLogger('housetracker.scraper').info('scraper-line')\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True,
        env={**os.environ, "DB_PATH": config.db_path, "SITE_DIR": config.site_dir,
             "MAX_PRICE": "300000"},
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "scraper-line" in result.stderr, result.stderr
    assert (Path(config.site_dir) / "index.html").is_file()
