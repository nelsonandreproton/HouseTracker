import logging
import os
from dataclasses import dataclass

from dotenv import load_dotenv

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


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
    return Config(
        max_price=float(os.environ.get("MAX_PRICE", "300000")),
        db_path=os.environ.get("DB_PATH", "data/housetracker.db"),
        site_dir=os.environ.get("SITE_DIR", "site"),
    )
