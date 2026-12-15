
import traceback

from .config import MOD_NAME


def log(message):
    print("[%s] %s" % (MOD_NAME, message))


def log_exception(message):
    log(message)

    for line in traceback.format_exc().splitlines():
        log(line)
