
import BigWorld

from helpers import dependency
from skeletons.gui.shared import IItemsCache

from .logger import log, log_exception


UPDATE_DELAY = 1.0

_active = False
_items_cache = None
_callback = None
_update_handler = None


def execute_update():
    global _callback

    _callback = None

    if not _active:
        return

    if _update_handler is None:
        return

    try:
        log("Executing scheduled statistics update")

        _update_handler()

    except Exception:
        log_exception("Scheduled statistics update failed")


def schedule_update():
    global _callback

    if not _active:
        return

    if _callback is not None:
        BigWorld.cancelCallback(_callback)

    _callback = BigWorld.callback(
        UPDATE_DELAY,
        execute_update
    )

    log("Statistics update scheduled")


def on_cache_sync_completed(*args, **kwargs):
    if not _active:
        return

    log("ItemsCache.onSyncCompleted received")

    log("Event arguments: %r" % (args,))
    log("Event keyword arguments: %r" % kwargs)

    schedule_update()


def start(update_handler):
    global _active
    global _items_cache
    global _update_handler

    if _active:
        return True

    try:
        _items_cache = dependency.instance(
            IItemsCache
        )

        _update_handler = update_handler

        _items_cache.onSyncCompleted += (
            on_cache_sync_completed
        )

        _active = True

        log("Statistics events module started")
        log("Subscribed to ItemsCache.onSyncCompleted")

        return True

    except Exception:
        _items_cache = None
        _update_handler = None

        log_exception(
            "Statistics events subscription failed"
        )

        return False


def stop():
    global _active
    global _callback
    global _items_cache
    global _update_handler

    _active = False

    if _callback is not None:
        BigWorld.cancelCallback(_callback)
        _callback = None

    if _items_cache is not None:
        try:
            _items_cache.onSyncCompleted -= (
                on_cache_sync_completed
            )

            log(
                "Unsubscribed from "
                "ItemsCache.onSyncCompleted"
            )

        except Exception:
            log_exception(
                "Statistics events unsubscription failed"
            )

    _items_cache = None
    _update_handler = None

    log("Statistics events module stopped")
