import os
from pathlib import Path

VERSION = os.environ.get("APP_VERSION", "dev")
DATA_DIR = Path(os.environ.get("DATA_DIR", "./data")).resolve()
STATIC_DIR = Path(os.environ.get("STATIC_DIR", "./static")).resolve()

DB_PATH = DATA_DIR / "onelink.db"
FAVICON_DIR = DATA_DIR / "favicons"
BACKUP_DIR = DATA_DIR / "backups"

SESSION_COOKIE = "onelink_session"
SESSION_DAYS = 30
