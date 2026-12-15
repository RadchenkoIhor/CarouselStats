
from helpers import dependency
from skeletons.gui.shared import IItemsCache
from gui.shared.utils.requesters import REQ_CRITERIA

from .logger import log, log_exception


def collect():
    items_cache = dependency.instance(IItemsCache)

    vehicles = items_cache.items.getVehicles(
        REQ_CRITERIA.INVENTORY
    )

    if not vehicles:
        return None

    result = {}
    errors = 0

    for int_cd, vehicle in sorted(vehicles.items()):
        try:
            dossier = items_cache.items.getVehicleDossier(
                int_cd
            )

            stats = dossier.getRandomStats()

            result[int(int_cd)] = {
                "intCD": int(int_cd),
                "name": vehicle.name,
                "battles": stats.getBattlesCount(),
                "wins": stats.getWinsCount(),
                "damage": stats.getDamageDealt(),
                "frags": stats.getFragsCount(),
                "spot": stats.getSpottedEnemiesCount(),
                "def": stats.getDroppedCapturePoints()
            }

        except Exception:
            errors += 1

            log_exception(
                "Vehicle statistics unavailable: %s" % int_cd
            )

    log("Inventory vehicles: %d" % len(vehicles))
    log("Collected statistics: %d" % len(result))
    log("Collection errors: %d" % errors)

    if not result:
        return None

    return result
