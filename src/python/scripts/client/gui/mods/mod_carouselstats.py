
import BigWorld
import time

from gui.mods.carouselstats import expected_values
from gui.mods.carouselstats import vehicle_statistics
from gui.mods.carouselstats import ratings
from gui.mods.carouselstats import events
from gui.mods.carouselstats import bridge

from gui.mods.carouselstats.config import (
    MOD_NAME,
    MOD_VERSION,
    STATISTICS_RETRY_DELAY,
    STATISTICS_MAX_ATTEMPTS
)

from gui.mods.carouselstats.logger import (
    log,
    log_exception
)


_active = False
_callback = None
_attempts = 0

_actual = {}
_results = {}


def recalculate():
    global _results

    started = time.time()

    result = {}

    played = 0
    wr_count = 0
    wn8_count = 0
    missing_expected = 0
    errors = 0

    changed_ids = set()

    for int_cd, actual in sorted(_actual.items()):
        try:
            expected = expected_values.get(int_cd)

            rating = ratings.calculate(
                actual,
                expected
            )

            result[int_cd] = rating

            if actual["battles"] > 0:
                played += 1

                if expected is None:
                    missing_expected += 1

            if rating["wr"] is not None:
                wr_count += 1

            if rating["wn8"] is not None:
                wn8_count += 1

            previous = _results.get(int_cd)

            if previous != rating:
                changed_ids.add(int_cd)

        except Exception:
            errors += 1

            log_exception(
                "Rating calculation failed: %s" %
                int_cd
            )

    removed_ids = set(_results) - set(result)

    changed_ids.update(removed_ids)

    _results = result

    log(
        "Ratings calculated: vehicles=%d, "
        "played=%d, WR=%d, WN8=%d, "
        "missing_expected=%d, changed=%d, "
        "removed=%d, errors=%d, elapsed=%.3fs" %
        (
            len(_results),
            played,
            wr_count,
            wn8_count,
            missing_expected,
            len(changed_ids),
            len(removed_ids),
            errors,
            time.time() - started
        )
    )

    if changed_ids:
        bridge.refresh(changed_ids)


def on_expected_values_updated():
    if not _active:
        return

    log(
        "Expected Values ready: %d" %
        expected_values.count()
    )

    if _actual:
        recalculate()


def update_statistics():
    global _actual

    if not _active:
        return False

    started = time.time()

    try:
        actual = vehicle_statistics.collect()

        if actual is None:
            return False

        if actual == _actual:
            return True

        previous_ids = set(_actual)
        current_ids = set(actual)

        added = current_ids - previous_ids
        removed = previous_ids - current_ids

        changed = [
            int_cd
            for int_cd in previous_ids & current_ids
            if _actual[int_cd] != actual[int_cd]
        ]

        log(
            "Actual Values updated: "
            "added=%d, removed=%d, changed=%d, "
            "elapsed=%.3fs" %
            (
                len(added),
                len(removed),
                len(changed),
                time.time() - started
            )
        )

        _actual = actual

        recalculate()

        return True

    except Exception:
        log_exception("Statistics update failed")

        return False


def on_statistics_event():
    global _callback

    if not _active:
        return

    if update_statistics():
        if _callback is not None:
            BigWorld.cancelCallback(_callback)
            _callback = None


def collect_statistics():
    global _callback
    global _attempts

    _callback = None

    if not _active:
        return

    _attempts += 1

    if not update_statistics():
        schedule_retry()


def schedule_retry():
    global _callback

    if not _active:
        return

    if _attempts >= STATISTICS_MAX_ATTEMPTS:
        log("Maximum statistics attempts reached")

        return

    log(
        "Waiting for inventory: attempt %d/%d" %
        (_attempts, STATISTICS_MAX_ATTEMPTS)
    )

    _callback = BigWorld.callback(
        STATISTICS_RETRY_DELAY,
        collect_statistics
    )


def get_rating(vehicle_id):
    return _results.get(vehicle_id)


def get_all_ratings():
    return dict(_results)


def init():
    global _active
    global _callback
    global _attempts

    if _active:
        return

    _active = True
    _attempts = 0

    log(
        "%s %s initialized" %
        (MOD_NAME, MOD_VERSION)
    )

    bridge.start(get_rating)

    expected_values.start(
        on_expected_values_updated
    )

    events.start(
        on_statistics_event
    )

    _callback = BigWorld.callback(
        STATISTICS_RETRY_DELAY,
        collect_statistics
    )


def fini():
    global _active
    global _callback

    _active = False

    if _callback is not None:
        BigWorld.cancelCallback(_callback)
        _callback = None

    events.stop()
    expected_values.stop()
    bridge.stop()

    _actual.clear()
    _results.clear()

    log("Module finalized")


log("Module imported")
