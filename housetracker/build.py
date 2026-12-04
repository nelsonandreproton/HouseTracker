"""Render the static site from the database: python -m housetracker.build"""
import logging

from .config import load_config, setup_logging
from .site import build_site


def main() -> None:
    setup_logging()
    build_site(load_config())


if __name__ == "__main__":
    main()
