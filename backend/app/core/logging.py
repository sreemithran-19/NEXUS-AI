"""Centralized logging configuration."""

import logging


def configure_logging(level: str = "INFO") -> None:
    """Configure concise, consistent application logs."""
    normalized_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=normalized_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )
