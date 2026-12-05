import logging
import os
from dataclasses import dataclass

from dotenv import load_dotenv

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
# Storage ceiling when MAX_PRICE is unset. The page filters inside this set.
# Bank search forms need a number; auction sources are filtered locally to the same ceiling.
DEFAULT_MAX_PRICE = 5_000_000.0


def setup_logging() -> None:
    """Configure the root logger so application logs reach stderr."""
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)


@dataclass(frozen=True)
class Config:
    max_price: float
    db_path: str
    site_dir: str


def load_config() -> Config:
    load_dotenv()
    raw_max = os.environ.get("MAX_PRICE", "").strip()
    return Config(
        max_price=float(raw_max) if raw_max else DEFAULT_MAX_PRICE,
        db_path=os.environ.get("DB_PATH", "data/housetracker.db"),
        site_dir=os.environ.get("SITE_DIR", "site"),
    )
