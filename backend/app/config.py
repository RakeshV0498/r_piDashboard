import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("PIDASH_DATA_DIR", "./data"))
DB_URL = os.environ.get("PIDASH_DB_URL", f"sqlite:///{DATA_DIR / 'pidash.db'}")
KEYS_DIR = Path(os.environ.get("PIDASH_KEYS_DIR", str(DATA_DIR / "keys")))
STATIC_DIR = Path(os.environ.get("PIDASH_STATIC_DIR", "./static"))

SSH_CONNECT_TIMEOUT = int(os.environ.get("PIDASH_SSH_CONNECT_TIMEOUT", "10"))
# apt upgrade can be slow on a Pi 3
SSH_COMMAND_TIMEOUT = int(os.environ.get("PIDASH_SSH_COMMAND_TIMEOUT", "1800"))
SESSION_MAX_AGE = 60 * 60 * 12


def password() -> str:
    value = os.environ.get("PIDASH_PASSWORD", "")
    if not value:
        raise RuntimeError("PIDASH_PASSWORD must be set (the dashboard can control your Pis).")
    return value


def secret() -> str:
    return os.environ.get("PIDASH_SECRET") or password()
