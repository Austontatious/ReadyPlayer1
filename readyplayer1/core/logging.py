"""Logging setup for runs."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional


LOGGER_NAME = "readyplayer1"


def init_logging(run_dir: Path, verbose: bool = False) -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    # Remove prior handlers to avoid duplicate logs.
    if logger.handlers:
        logger.handlers.clear()

    run_dir.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / "logs.txt"

    file_handler = logging.FileHandler(log_path.as_posix())
    file_handler.setLevel(logging.DEBUG)
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG if verbose else logging.INFO)

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    logger.propagate = False
    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)
