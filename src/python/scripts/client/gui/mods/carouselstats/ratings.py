import math

from .config import RATING_SCALE
from .logger import log, log_exception


def round_rating(value):
    return int(math.floor(value + 0.5))


def calculate_wr(actual):
    battles = actual["battles"]
    wins = actual["wins"]

    if battles <= 0 or wins < 0 or wins > battles:
        return None

    return float(wins) / battles * 100.0


def calculate_wn8(actual, expected):
    battles = actual["battles"]

    if battles <= 0 or expected is None:
        return None

    win_rate = calculate_wr(actual)

    if win_rate is None:
        return None

    for field in ("damage", "frags", "spot", "def"):
        value = actual[field]

        if (
            value < 0
            or math.isnan(value)
            or math.isinf(value)
        ):
            log(
                "Invalid Actual Values: vehicle=%s, field=%s" %
                (actual["intCD"], field)
            )

            return None

    r_damage = (
        float(actual["damage"]) / battles
    ) / expected["expDamage"]

    r_frag = (
        float(actual["frags"]) / battles
    ) / expected["expFrag"]

    r_spot = (
        float(actual["spot"]) / battles
    ) / expected["expSpot"]

    r_def = (
        float(actual["def"]) / battles
    ) / expected["expDef"]

    r_win = win_rate / expected["expWinRate"]

    r_damage_c = max(
        0.0,
        (r_damage - 0.22) / 0.78
    )

    r_win_c = max(
        0.0,
        (r_win - 0.71) / 0.29
    )

    r_frag_c = max(
        0.0,
        min(
            r_damage_c + 0.2,
            (r_frag - 0.12) / 0.88
        )
    )

    r_spot_c = max(
        0.0,
        min(
            r_damage_c + 0.1,
            (r_spot - 0.38) / 0.62
        )
    )

    r_def_c = max(
        0.0,
        min(
            r_damage_c + 0.1,
            (r_def - 0.10) / 0.90
        )
    )

    wn8 = (
        980.0 * r_damage_c
        + 210.0 * r_damage_c * r_frag_c
        + 155.0 * r_frag_c * r_spot_c
        + 75.0 * r_def_c * r_frag_c
        + 145.0 * min(1.8, r_win_c)
    )

    if math.isnan(wn8) or math.isinf(wn8) or wn8 < 0:
        log(
            "Invalid WN8 result: vehicle=%s" %
            actual["intCD"]
        )

        return None

    return wn8


def get_wr_color(value):
    if value is None:
        return None

    value = round_rating(value)

    for color, wr_limit, wn8_limit in RATING_SCALE:
        if value <= wr_limit:
            return color

    return RATING_SCALE[-1][0]


def get_wn8_color(value):
    if value is None:
        return None

    value = round_rating(value)

    for color, wr_limit, wn8_limit in RATING_SCALE:
        if value <= wn8_limit:
            return color

    return RATING_SCALE[-1][0]


def calculate(actual, expected):
    wr = calculate_wr(actual)

    try:
        wn8 = calculate_wn8(actual, expected)

    except Exception:
        wn8 = None

        log_exception(
            "WN8 calculation failed: vehicle=%s" %
            actual["intCD"]
        )

    return {
        "intCD": actual["intCD"],
        "name": actual["name"],
        "battles": actual["battles"],
        "wr": wr,
        "wn8": wn8,
        "wrDisplay": (
            round_rating(wr)
            if wr is not None
            else None
        ),
        "wn8Display": (
            round_rating(wn8)
            if wn8 is not None
            else None
        ),
        "wrColor": get_wr_color(wr),
        "wn8Color": get_wn8_color(wn8)
    }