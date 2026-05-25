"""
logging_config.py
-----------------
Central logging configuration for the FastBox Delivery System.

Sets up two handlers:
  1. Console handler  – shows INFO and above in a clean, readable format.
  2. File handler     – writes DEBUG and above to 'fastbox.log' for diagnostics.

Call setup_logging() once at application startup (in main.py) before any
other module is imported that uses logging.
"""

import logging
import logging.handlers
import os


def setup_logging(log_file: str = "fastbox.log", console_level: int = logging.INFO):
    """
    Configure the root logger with a console handler and a rotating file handler.

    Args:
        log_file     : Path to the log file (created automatically).
        console_level: Minimum log level to display on the console (default INFO).
    """
    # ── Root logger ──────────────────────────────────────────────────────────
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)   # capture everything at root level

    # Avoid adding duplicate handlers if called more than once
    if root_logger.handlers:
        return

    # ── Shared formatter ─────────────────────────────────────────────────────
    fmt = logging.Formatter(
        fmt="%(asctime)s  [%(levelname)-8s]  %(name)s : %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # ── Console handler (INFO+) ───────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(fmt)

    # ── Rotating file handler (DEBUG+, max 1 MB, keep 3 backups) ─────────────
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_file,
        maxBytes=1 * 1024 * 1024,   # 1 MB per file
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    logging.getLogger("fastbox_parser").info("Logging initialised. Log file → %s", os.path.abspath(log_file))
