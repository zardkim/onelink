import os
from pathlib import Path

VERSION = os.environ.get("APP_VERSION", "dev")
DATA_DIR = Path(os.environ.get("DATA_DIR", "./data")).resolve()
EXTENSION_DIR = Path(os.environ.get("EXTENSION_DIR", "../extension")).resolve()
STATIC_DIR = Path(os.environ.get("STATIC_DIR", "./static")).resolve()
LICENSE_FILE = Path(os.environ.get("LICENSE_FILE", "../LICENSE")).resolve()

DB_PATH = DATA_DIR / "onelink.db"
FAVICON_DIR = DATA_DIR / "favicons"
WALLPAPER_DIR = DATA_DIR / "wallpapers"
BACKUP_DIR = DATA_DIR / "backups"

SESSION_COOKIE = "onelink_session"
SESSION_DAYS = 30
MAX_BODY = 20 * 1024 * 1024
MAX_BACKUP = 2 * 1024 * 1024 * 1024
