
import BigWorld
import os
import json
import gzip
import time
import math

from StringIO import StringIO

from .config import (
    EXPECTED_VALUES_URL,
    CACHE_TTL,
    RETRY_INTERVAL,
    CACHE_CHECK_INTERVAL,
    REQUEST_TIMEOUT,
    CACHE_DIR,
    DATA_FILE,
    META_FILE,
    EXPECTED_FIELDS
)

from .logger import log, log_exception


_active = False
_pending = False
_callback = None
_update_handler = None

_expected = {}
_metadata = {}


def ensure_directory():
    if not os.path.isdir(CACHE_DIR):
        os.makedirs(CACHE_DIR)


def read_json(path):
    for candidate in (path, path + ".bak"):
        if not os.path.isfile(candidate):
            continue

        try:
            with open(candidate, "rb") as stream:
                return json.load(stream)

        except Exception:
            log_exception(
                "Unable to read: %s" % candidate
            )

    return None


def write_json(path, data):
    ensure_directory()

    temporary = path + ".tmp"
    backup = path + ".bak"

    with open(temporary, "wb") as stream:
        json.dump(
            data,
            stream,
            ensure_ascii=True,
            separators=(",", ":")
        )

        stream.flush()
        os.fsync(stream.fileno())

    if os.path.isfile(path):
        if os.path.isfile(backup):
            os.remove(backup)

        os.rename(path, backup)

    try:
        os.rename(temporary, path)

    except Exception:
        if (
            not os.path.isfile(path)
            and os.path.isfile(backup)
        ):
            os.rename(backup, path)

        raise

    if os.path.isfile(backup):
        os.remove(backup)


def validate_expected_values(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid JSON root")

    header = data.get("header")
    vehicles = data.get("data")

    if not isinstance(header, dict):
        raise ValueError("Invalid header")

    if not header.get("version"):
        raise ValueError("Missing data version")

    if not isinstance(vehicles, list) or not vehicles:
        raise ValueError("Invalid vehicle list")

    result = {}

    for vehicle in vehicles:
        if not isinstance(vehicle, dict):
            raise ValueError("Invalid vehicle entry")

        vehicle_id = vehicle.get("IDNum")

        if (
            isinstance(vehicle_id, bool)
            or not isinstance(vehicle_id, (int, long))
            or vehicle_id <= 0
        ):
            raise ValueError("Invalid vehicle ID")

        if vehicle_id in result:
            raise ValueError("Duplicate vehicle ID")

        values = {}

        for field in EXPECTED_FIELDS:
            value = vehicle.get(field)

            if (
                isinstance(value, bool)
                or not isinstance(
                    value, (int, long, float)
                )
            ):
                raise ValueError(
                    "Invalid field: %s" % field
                )

            value = float(value)

            if (
                math.isnan(value)
                or math.isinf(value)
                or value <= 0
            ):
                raise ValueError(
                    "Invalid expected value: %s" % field
                )

            values[field] = value

        result[vehicle_id] = values

    return result


def elapsed_since(timestamp):
    try:
        timestamp = float(timestamp)
        elapsed = time.time() - timestamp

        if (
            timestamp <= 0
            or elapsed < 0
            or math.isnan(elapsed)
            or math.isinf(elapsed)
        ):
            return float("inf")

        return elapsed

    except (TypeError, ValueError, OverflowError):
        return float("inf")


def save_metadata():
    write_json(META_FILE, _metadata)


def load_cache():
    global _expected
    global _metadata

    _expected = {}

    metadata = read_json(META_FILE)

    _metadata = (
        metadata
        if isinstance(metadata, dict)
        else {}
    )

    data = read_json(DATA_FILE)

    if data is None:
        log("Local cache not found")
        return

    try:
        _expected = validate_expected_values(data)

        version = data["header"]["version"]

        if _metadata.get("source_version") != version:
            _metadata["last_checked_at"] = 0

        log("Local cache loaded")
        log("Expected Values version: %s" % version)
        log("Expected Values entries: %d" % len(_expected))

    except Exception:
        _expected = {}
        log_exception("Local cache validation failed")


def notify_update():
    if _update_handler is not None:
        try:
            _update_handler()

        except Exception:
            log_exception(
                "Expected Values update handler failed"
            )


def on_response(response):
    global _pending
    global _expected

    _pending = False

    if not _active:
        return

    try:
        status = response.responseCode

        log("HTTP status: %s" % status)

        if status != 200:
            raise ValueError(
                "Unexpected HTTP status: %s" % status
            )

        body = response.body

        if not body:
            raise ValueError("Empty HTTP response")

        log("Downloaded bytes: %d" % len(body))

        if body.startswith("\x1f\x8b"):
            with gzip.GzipFile(
                fileobj=StringIO(body)
            ) as archive:
                body = archive.read()

        data = json.loads(body)
        validated = validate_expected_values(data)

        headers = {
            str(key).lower(): value
            for key, value in response.headers().items()
        }

        write_json(DATA_FILE, data)

        now = time.time()

        _metadata.update({
            "last_checked_at": now,
            "last_download_at": now,
            "source_version": data["header"]["version"],
            "etag": headers.get("etag"),
            "last_modified": headers.get("last-modified")
        })

        save_metadata()

        _expected = validated

        log("Expected Values cache updated")
        log("Expected Values version: %s" % (
            data["header"]["version"]
        ))
        log("Expected Values entries: %d" % len(_expected))

        notify_update()

    except Exception:
        log_exception("Expected Values update failed")

        if _expected:
            log("Using previous Expected Values cache")
        else:
            log("Expected Values unavailable")


def refresh():
    global _pending

    if not _active or _pending:
        return

    age = elapsed_since(
        _metadata.get("last_checked_at", 0)
    )

    if _expected and age < CACHE_TTL:
        return

    retry_age = elapsed_since(
        _metadata.get("last_attempt_at", 0)
    )

    if retry_age < RETRY_INTERVAL:
        return

    _metadata["last_attempt_at"] = time.time()

    try:
        save_metadata()

    except Exception:
        log_exception("Unable to save request metadata")

    _pending = True

    log("Expected Values download started")

    try:
        BigWorld.fetchURL(
            EXPECTED_VALUES_URL,
            on_response,
            timeout=REQUEST_TIMEOUT
        )

        log("HTTP request submitted")

    except Exception:
        _pending = False
        log_exception("HTTP request submission failed")


def check_cache():
    global _callback

    _callback = None

    if not _active:
        return

    try:
        refresh()

    except Exception:
        log_exception("Cache check failed")

    finally:
        if _active:
            _callback = BigWorld.callback(
                CACHE_CHECK_INTERVAL,
                check_cache
            )


def get(vehicle_id):
    return _expected.get(vehicle_id)


def count():
    return len(_expected)


def is_ready():
    return bool(_expected)


def start(update_handler=None):
    global _active
    global _callback
    global _update_handler

    if _active:
        return

    _active = True
    _update_handler = update_handler

    log("Expected Values module started")
    log("Cache directory: %s" % CACHE_DIR)

    load_cache()

    if _expected:
        age = elapsed_since(
            _metadata.get("last_checked_at", 0)
        )

        log("Cache age: %.2f hours" % (age / 3600.0))

        if age < CACHE_TTL:
            log("Cache is fresh. HTTP request skipped")
        else:
            log("Cache expired. Refresh required")

        notify_update()

    _callback = BigWorld.callback(
        5.0,
        check_cache
    )


def stop():
    global _active
    global _callback
    global _update_handler

    _active = False
    _update_handler = None

    if _callback is not None:
        BigWorld.cancelCallback(_callback)
        _callback = None

    log("Expected Values module stopped")
