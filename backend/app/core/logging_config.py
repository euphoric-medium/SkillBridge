"""Log output for the application's own loggers (everything under "app.").

Uvicorn configures only its own loggers, so without this the app's INFO lines
(for example how long a matching run took) are dropped and its errors print
with no timestamp. Logs go to stderr; systemd or the container runtime keeps them.

Log messages must never contain resume text, personal data or secrets.
"""

import logging

from app.core.config import Settings, log_level_number

_HANDLER_NAME = "skillbridge"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(settings: Settings) -> None:
    """Send app.* logs to stderr at LOG_LEVEL. Safe to call more than once."""
    logger = logging.getLogger("app")
    logger.setLevel(log_level_number(settings))
    if any(handler.name == _HANDLER_NAME for handler in logger.handlers):
        return
    handler = logging.StreamHandler()
    handler.name = _HANDLER_NAME
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(handler)
