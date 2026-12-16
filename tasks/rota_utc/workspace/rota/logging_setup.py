"""Logging for the API and the jobs."""
from __future__ import annotations

import logging

FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
DATEFMT = "%Y-%m-%d %H:%M:%S"


def make_formatter() -> logging.Formatter:
    return logging.Formatter(FORMAT, datefmt=DATEFMT)


def configure(level: str = "INFO") -> logging.Logger:
    handler = logging.StreamHandler()
    handler.setFormatter(make_formatter())
    root = logging.getLogger("rota")
    root.handlers[:] = [handler]
    root.setLevel(level)
    return root
