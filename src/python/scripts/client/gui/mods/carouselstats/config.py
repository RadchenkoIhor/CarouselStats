
import os

GAME_VERSION = "2.4.2.1"
MOD_NAME = "CarouselStats"
MOD_VERSION = "0.8.3"

EXPECTED_VALUES_URL = (
    "https://static.modxvm.com/"
    "wn8-data-exp/json/wg/wn8exp.json.gz"
)


CACHE_TTL = 43200
RETRY_INTERVAL = 1800
CACHE_CHECK_INTERVAL = 60
REQUEST_TIMEOUT = 10.0
REQUEST_WATCHDOG_TIMEOUT = 15.0

MAX_RESPONSE_SIZE = 2 * 1024 * 1024
MAX_JSON_SIZE = 8 * 1024 * 1024

STATISTICS_RETRY_DELAY = 5.0
STATISTICS_MAX_ATTEMPTS = 30

CACHE_DIR = os.path.abspath(
    os.path.join(
        "mods", "configs", MOD_NAME, "cache"
    )
)

DATA_FILE = os.path.join(CACHE_DIR, "wn8exp.json")
META_FILE = os.path.join(CACHE_DIR, "metadata.json")

EXPECTED_FIELDS = (
    "expDamage",
    "expFrag",
    "expSpot",
    "expDef",
    "expWinRate"
)

RATING_SCALE = (
    ("#FE0E00", 46, 314),
    ("#FE7903", 48, 754),
    ("#F8F400", 51, 1314),
    ("#60FF00", 56, 1964),
    ("#02C9B3", 63, 2524),
    ("#D042F3", 100, float("inf"))
)
