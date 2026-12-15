
import weakref

from gui.impl.gen.view_models.views.lobby.hangar.sub_views.vehicle_statistic_model import VehicleStatisticModel

from .logger import log, log_exception


FIELD_NAME = "carouselWn8"
FIELD_INDEX = 24
NO_RATING = -1

_active = False
_rating_provider = None

_original_initialize = None
_original_set_int_cd = None

_models = {}
_weakref_warning = False


def get_wn8(vehicle_id):
    if _rating_provider is None:
        return NO_RATING

    rating = _rating_provider(vehicle_id)

    if rating is None:
        return NO_RATING

    value = rating.get("wn8Display")

    if value is None:
        return NO_RATING

    return int(value)


def verify_model():
    model = VehicleStatisticModel()

    model._addNumberProperty(
        FIELD_NAME,
        NO_RATING
    )

    if model._getNumber(FIELD_INDEX) != NO_RATING:
        raise RuntimeError(
            "Unexpected bridge property index"
        )

    model._setNumber(FIELD_INDEX, 4321)

    if model._getNumber(FIELD_INDEX) != 4321:
        raise RuntimeError(
            "Bridge property verification failed"
        )

    model._setNumber(FIELD_INDEX, NO_RATING)

    log("Bridge property index verified: %d" %
        FIELD_INDEX)


def patched_initialize(self, *args, **kwargs):
    result = _original_initialize(
        self,
        *args,
        **kwargs
    )

    self._addNumberProperty(
        FIELD_NAME,
        NO_RATING
    )

    return result


def remove_reference(model_id, reference):
    if _models.get(model_id) is reference:
        _models.pop(model_id, None)


def register_model(model):
    global _weakref_warning

    model_id = id(model)

    try:
        reference = weakref.ref(
            model,
            lambda ref: remove_reference(
                model_id,
                ref
            )
        )

        _models[model_id] = reference

    except TypeError:
        if not _weakref_warning:
            log(
                "Weak references unavailable; "
                "using strong-reference fallback"
            )

            _weakref_warning = True

        _models[model_id] = model


def resolve_model(reference):
    if isinstance(reference, weakref.ReferenceType):
        return reference()

    return reference


def update_model(model, vehicle_id):
    value = get_wn8(vehicle_id)

    if model._getNumber(FIELD_INDEX) == value:
        return False

    model._setNumber(
        FIELD_INDEX,
        value
    )

    return True


def patched_set_int_cd(self, value):
    result = _original_set_int_cd(self, value)

    if not _active:
        return result

    try:
        register_model(self)
        update_model(self, value)

    except Exception:
        log_exception(
            "Bridge property update failed"
        )

    return result


def refresh(changed_ids=None):
    if not _active:
        return 0

    updated = 0
    removed = 0

    for model_id, reference in list(_models.items()):
        try:
            model = resolve_model(reference)

            if model is None:
                _models.pop(model_id, None)
                removed += 1
                continue

            vehicle_id = model.getIntCD()

            if (
                changed_ids is not None and
                vehicle_id not in changed_ids
            ):
                continue

            if update_model(model, vehicle_id):
                updated += 1

        except Exception:
            _models.pop(model_id, None)
            removed += 1

            log_exception(
                "Bridge model refresh failed"
            )

    log(
        "Bridge refresh: updated=%d, "
        "removed=%d, registered=%d" %
        (updated, removed, len(_models))
    )

    return updated


def start(rating_provider):
    global _active
    global _rating_provider
    global _original_initialize
    global _original_set_int_cd
    global _weakref_warning

    if _active:
        return True

    try:
        verify_model()

        _rating_provider = rating_provider
        _weakref_warning = False

        _original_initialize = (
            VehicleStatisticModel._initialize
        )

        _original_set_int_cd = (
            VehicleStatisticModel.setIntCD
        )

        VehicleStatisticModel._initialize = (
            patched_initialize
        )

        VehicleStatisticModel.setIntCD = (
            patched_set_int_cd
        )

        _active = True

        log("Bridge initialized: event-driven mode")

        return True

    except Exception:
        log_exception("Bridge initialization failed")

        stop()

        return False


def stop():
    global _active
    global _rating_provider
    global _original_initialize
    global _original_set_int_cd

    _active = False

    if _original_initialize is not None:
        if (
            VehicleStatisticModel._initialize ==
            patched_initialize
        ):
            VehicleStatisticModel._initialize = (
                _original_initialize
            )

        _original_initialize = None

    if _original_set_int_cd is not None:
        if (
            VehicleStatisticModel.setIntCD ==
            patched_set_int_cd
        ):
            VehicleStatisticModel.setIntCD = (
                _original_set_int_cd
            )

        _original_set_int_cd = None

    _models.clear()

    _rating_provider = None

    log("Bridge module stopped")
