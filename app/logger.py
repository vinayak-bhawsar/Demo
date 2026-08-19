import logging
import sys


# -------------------------------------------------------------------
# Logger Configuration
# -------------------------------------------------------------------
# Creates a centralized application logger.
#
# All modules in the application can import this logger instead of
# creating their own logging configuration.
logger = logging.getLogger("app")

logger.setLevel(logging.INFO)


# -------------------------------------------------------------------
# Console Handler
# -------------------------------------------------------------------
# Sends log messages to the application console/stdout.
console_handler = logging.StreamHandler(sys.stdout)

console_handler.setLevel(logging.INFO)


# -------------------------------------------------------------------
# Log Format
# -------------------------------------------------------------------
# Defines the format used for every log message.
formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

console_handler.setFormatter(formatter)


# -------------------------------------------------------------------
# Attach Handler
# -------------------------------------------------------------------
# Prevents duplicate log messages if this module is imported
# multiple times.
if not logger.handlers:
    logger.addHandler(console_handler)

logger.propagate = False