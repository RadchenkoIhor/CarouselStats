import os
import json
import gzip
import time
import math
import hashlib

import BigWorld

from StringIO import StringIO

from .config import (
    EXPECTED_VALUES_URL,
    CACHE_TTL,
    RETRY_INTERVAL,
    CACHE_CHECK_INTERVAL,
    REQUEST_TIMEOUT,
    REQUEST_WATCHDOG_TIMEOUT,
    MAX_RESPONSE_SIZE,
    MAX_JSON_SIZE,
    CACHE_DIR,
    DATA_FILE,
    META_FILE,
    EXPECTED_FIELDS
)

from .logger import log, log_exception


_active = False
_pending = False
_callback = None
_watchdog = None
_update_handler = None

_request_id = 0

_expected = {}
_metadata = {}


def ensure_directory():
    if not os.path.isdir(CACHE_DIR):
        os.makedirs(CACHE_DIR)


def serialize_json(data):
    return json.dumps(
        data,
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    )


def data_digest(data):
    return hashlib.sha256(
        serialize_json(data)
    ).hexdigest()


def reject_json_constant(value):
    raise ValueError(
        "Invalid JSON numeric constant: %s" % value
    )


def parse_json(body):
    data = json.loads(
        body,
        parse_constant=reject_json_constant
    )

    serialize_json(data)

    return data


def read_json(path):
    with open(path, "rb") as stream:
        body = stream.read(MAX_JSON_SIZE + 1)

    if len(body) > MAX_JSON_SIZE:
        raise ValueError("JSON file size limit exceeded")

    return parse_json(body)


def read_valid_json(path, validator):
    for candidate in (path, path + ".bak"):
        if not os.path.isfile(candidate):
            continue

        try:
            data = read_json(candidate)
            validated = validator(data)

            if candidate != path:
                log("Backup loaded: %s" % candidate)

            return data, validated, candidate

        except Exception:
            log_exception(
                "Invalid cache file: %s" % candidate
            )

    return None, None, None


def write_json(path, data, validator):
    ensure_directory()

    temporary = path + ".tmp"
    backup = path + ".bak"

    payload = serialize_json(data)

    if len(payload) > MAX_JSON_SIZE:
        raise ValueError("JSON size limit exceeded")

    try:
        with open(temporary, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())

        validator(read_json(temporary))

        primary_valid = False

        if os.path.isfile(path):
            try:
                validator(read_json(path))
                primary_valid = True

            except Exception:
                log(
                    "Invalid primary file: %s" % path
                )

        if primary_valid:
            if os.path.isfile(backup):
                os.remove(backup)

            os.rename(path, backup)

        elif os.path.isfile(path):
            os.remove(path)

        try:
            os.rename(temporary, path)

        except Exception:
            if (
                not os.path.isfile(path)
                and os.path.isfile(backup)
            ):
                try:
                    with open(backup, "rb") as source:
                        with open(path, "wb") as target:
                            target.write(source.read())
                            target.flush()
                            os.fsync(target.fileno())

                except Exception:
                    log_exception(
                        "Cache rollback failed: %s" % path
                    )

            raise

    finally:
        if os.path.isfile(temporary):
            try:
                os.remove(temporary)

            except Exception:
                log_exception(
                    "Temporary file cleanup failed"
                )


def validate_expected_values(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid JSON root")

    header = data.get("header")
    vehicles = data.get("data")

    if not isinstance(header, dict):
        raise ValueError("Invalid header")

    version = header.get("version")

    if (
        not isinstance(version, basestring)
        or not version.strip()
    ):
        raise ValueError("Invalid data version")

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

            if field == "expWinRate" and value > 100:
                raise ValueError(
                    "Invalid expected win rate"
                )

            values[field] = value

        result[vehicle_id] = values

    return result


def validate_metadata(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid metadata root")

    result = {}

    for field in (
        "last_attempt_at",
        "last_checked_at",
        "last_download_at"
    ):
        if field not in data:
            raise ValueError(
                "Missing metadata field: %s" % field
            )

        value = data[field]

        if (
            isinstance(value, bool)
            or not isinstance(
                value, (int, long, float)
            )
        ):
            raise ValueError(
                "Invalid metadata field: %s" % field
            )

        value = float(value)

        if (
            math.isnan(value)
            or math.isinf(value)
            or value < 0
        ):
            raise ValueError(
                "Invalid metadata timestamp: %s" % field
            )

        result[field] = value

    for field in (
        "source_version",
        "etag",
        "last_modified",
        "data_sha256"
    ):
        value = data.get(field)

        if (
            value is not None
            and not isinstance(value, basestring)
        ):
            raise ValueError(
                "Invalid metadata field: %s" % field
            )

        result[field] = value

    digest = result.get("data_sha256")

    if digest is not None:
        if (
            len(digest) != 64
            or any(
                char not in "0123456789abcdef"
                for char in digest
            )
        ):
            raise ValueError("Invalid cache digest")

    return result


def default_metadata():
    return {
        "last_attempt_at": 0.0,
        "last_checked_at": 0.0,
        "last_download_at": 0.0,
        "source_version": None,
        "etag": None,
        "last_modified": None,
        "data_sha256": None
    }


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
    try:
        write_json(
            META_FILE,
            _metadata,
            validate_metadata
        )

        return True

    except Exception:
        log_exception("Unable to save metadata")
        return False


def load_cache():
    global _expected
    global _metadata

    _expected = {}
    _metadata = default_metadata()

    _, metadata, metadata_source = read_valid_json(
        META_FILE,
        validate_metadata
    )

    if metadata is not None:
        _metadata = metadata
    else:
        log("Valid metadata not found")

    metadata_dirty = metadata_source != META_FILE

    data, validated, source = read_valid_json(
        DATA_FILE,
        validate_expected_values
    )

    if validated is None:
        _metadata["last_checked_at"] = 0.0

        log("Valid local cache not found")

        if metadata is not None and metadata_dirty:
            if save_metadata():
                log("Primary metadata restored from backup")

        return

    version = data["header"]["version"]
    digest = data_digest(data)

    _expected = validated

    if (
        _metadata.get("source_version") != version
        or _metadata.get("data_sha256") != digest
        or source != DATA_FILE
    ):
        _metadata["last_checked_at"] = 0.0
        _metadata["etag"] = None
        _metadata["last_modified"] = None

        metadata_dirty = True

        log("Cache metadata mismatch. Refresh required")

    _metadata["source_version"] = version
    _metadata["data_sha256"] = digest

    log("Local cache loaded")
    log("Expected Values version: %s" % version)
    log("Expected Values entries: %d" % len(_expected))

    if source != DATA_FILE:
        try:
            write_json(
                DATA_FILE,
                data,
                validate_expected_values
            )

            metadata_dirty = True

            log("Primary cache restored from backup")

        except Exception:
            log_exception("Primary cache recovery failed")
            log("Using Expected Values in memory")
            return

    if metadata_dirty:
        if save_metadata():
            if metadata_source == META_FILE + ".bak":
                log("Primary metadata restored from backup")

            elif metadata_source is None:
                log("Primary metadata reconstructed")

            else:
                log("Cache metadata synchronized")

        else:
            log("Cache metadata recovery failed")


def notify_update():
    if _update_handler is not None:
        try:
            _update_handler()

        except Exception:
            log_exception(
                "Expected Values update handler failed"
            )


def log_fallback():
    if _expected:
        log("Using previous Expected Values cache")
    else:
        log("Expected Values unavailable")


def cancel_watchdog():
    global _watchdog

    if _watchdog is not None:
        callback = _watchdog
        _watchdog = None

        try:
            BigWorld.cancelCallback(callback)

        except Exception:
            log_exception(
                "Watchdog cancellation failed"
            )


def on_timeout(request_id):
    global _pending
    global _watchdog

    if (
        not _active
        or not _pending
        or request_id != _request_id
    ):
        return

    _watchdog = None
    _pending = False

    log("Expected Values request watchdog timeout")
    log_fallback()


def on_response(request_id, response):
    global _pending
    global _expected

    if (
        not _active
        or not _pending
        or request_id != _request_id
    ):
        return

    _pending = False
    cancel_watchdog()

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

        if len(body) > MAX_RESPONSE_SIZE:
            raise ValueError(
                "HTTP response size limit exceeded"
            )

        log("Downloaded bytes: %d" % len(body))

        if body.startswith("\x1f\x8b"):
            with gzip.GzipFile(
                fileobj=StringIO(body)
            ) as archive:
                body = archive.read(MAX_JSON_SIZE + 1)

        if len(body) > MAX_JSON_SIZE:
            raise ValueError("JSON size limit exceeded")

        data = parse_json(body)
        validated = validate_expected_values(data)
        digest = data_digest(data)

        headers = {}

        try:
            headers = {
                str(key).lower(): value
                for key, value in response.headers().items()
            }

        except Exception:
            log_exception("Unable to read HTTP headers")

        now = time.time()
        changed = _expected != validated

        _expected = validated

        _metadata.update({
            "last_checked_at": now,
            "last_download_at": now,
            "source_version": data["header"]["version"],
            "data_sha256": digest,
            "etag": headers.get("etag"),
            "last_modified": headers.get("last-modified")
        })

        log("Expected Values version: %s" % (
            data["header"]["version"]
        ))

        log("Expected Values entries: %d" % len(_expected))

        if changed:
            notify_update()
        else:
            log("Expected Values unchanged")

        try:
            write_json(
                DATA_FILE,
                data,
                validate_expected_values
            )

        except Exception:
            log_exception("Unable to save Expected Values")
            log("Using Expected Values in memory")
            return

        if save_metadata():
            log("Expected Values cache updated")
        else:
            log("Expected Values metadata not saved")

    except Exception:
        log_exception("Expected Values update failed")
        log_fallback()


def refresh():
    global _pending
    global _request_id
    global _watchdog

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

    save_metadata()

    _request_id += 1
    request_id = _request_id

    _pending = True

    log("Expected Values download started")

    try:
        _watchdog = BigWorld.callback(
            REQUEST_WATCHDOG_TIMEOUT,
            lambda: on_timeout(request_id)
        )

        BigWorld.fetchURL(
            EXPECTED_VALUES_URL,
            lambda response: on_response(
                request_id,
                response
            ),
            timeout=REQUEST_TIMEOUT
        )

        log("HTTP request submitted")

    except Exception:
        _pending = False
        cancel_watchdog()

        log_exception("HTTP request submission failed")
        log_fallback()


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
    global _pending
    global _callback
    global _update_handler

    if _active:
        return

    _active = True
    _pending = False
    _update_handler = update_handler

    log("Expected Values module started")
    log("Cache directory: %s" % CACHE_DIR)

    try:
        load_cache()

    except Exception:
        _metadata["last_checked_at"] = 0.0

        log_exception("Local cache initialization failed")
        log_fallback()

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
    global _pending
    global _callback
    global _update_handler
    global _request_id

    _active = False
    _pending = False
    _update_handler = None

    _request_id += 1

    cancel_watchdog()

    if _callback is not None:
        callback = _callback
        _callback = None

        try:
            BigWorld.cancelCallback(callback)

        except Exception:
            log_exception(
                "Cache callback cancellation failed"
            )

    _expected.clear()
    _metadata.clear()

    log("Expected Values module stopped")