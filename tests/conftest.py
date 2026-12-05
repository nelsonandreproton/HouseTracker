import json
from pathlib import Path

import pytest
import requests

from housetracker import db
from housetracker.config import Config
from housetracker.models import Listing

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _no_network_no_sleep(monkeypatch):
    """Tests never touch the network (`responses` re-patches this when active) or sleep."""
    def blocked(*args, **kwargs):
        raise AssertionError("network access attempted in a test")
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", blocked)
    monkeypatch.setattr("tenacity.nap.time.sleep", lambda seconds: None)


@pytest.fixture
def config(tmp_path):
    db_path = tmp_path / "housetracker.db"
    site_dir = tmp_path / "site"
    db.init_db(str(db_path))
    return Config(max_price=300000.0, db_path=str(db_path), site_dir=str(site_dir))


@pytest.fixture
def make_listing():
    def factory(**overrides) -> Listing:
        values = dict(
            source="eleiloes", external_id="A1", title="Apartamento T2 em Sintra",
            district="Lisboa", municipality="Sintra", parish="Algueirão", typology="T2",
            kind="apartamento", price=150000.0, price_label="valor mínimo",
            sale_type="leilão", url="https://example.test/A1", end_date=None,
        )
        values.update(overrides)
        return Listing(**values)
    return factory


def load_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def read_fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()
