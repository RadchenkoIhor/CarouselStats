
from pathlib import Path
from zipfile import ZipFile

from src.python.scripts.client.gui.mods.carouselstats.config import (
    GAME_VERSION,
    MOD_NAME,
    MOD_VERSION
)


ROOT = Path(__file__).resolve().parent

RESEARCH = ROOT / "research" / GAME_VERSION
SOURCE = ROOT / "src"
BUILD = ROOT / "build"

RESOURCE_PATH = (
    "gui/gameface/_dist/production/mono/hangar/main"
)

JS_ANCHOR = (
    'children:[(0,si.jsx)(h,{vehicle:o,'
    'validBP:Rn(m,p,l),dimmed:u,statistic:l,'
    'selected:t,doubleRow:a}),'
)

STATS_COMPONENT = "CarouselStats(l,a),"


def main():
    print(f"{MOD_NAME} GUI {MOD_VERSION}")
    print(f"World of Tanks {GAME_VERSION}")
    print("WN8 mode: Event-driven bridge\n")

    archive_path = RESEARCH / "hangar_resources.zip"

    with ZipFile(archive_path, "r") as archive:
        original_css = archive.read(
            f"{RESOURCE_PATH}/main.css"
        ).decode("utf-8")

        original_js = archive.read(
            f"{RESOURCE_PATH}/bundle.js"
        ).decode("utf-8")

    custom_css = (
        SOURCE / "carousel_stats.css"
    ).read_text(encoding="utf-8")

    custom_js = (
        SOURCE / "carousel_stats.js"
    ).read_text(encoding="utf-8")

    matches = original_js.count(JS_ANCHOR)

    if matches != 1:
        raise RuntimeError(
            f"Unexpected JS anchor count: {matches}"
        )

    modified_js = original_js.replace(
        JS_ANCHOR,
        JS_ANCHOR + STATS_COMPONENT,
        1
    )

    modified_js += "\n\n" + custom_js + "\n"

    modified_css = original_css + "\n\n" + custom_css

    output = (
        BUILD /
        "res_mods" /
        GAME_VERSION /
        RESOURCE_PATH
    )

    output.mkdir(parents=True, exist_ok=True)

    (output / "main.css").write_text(
        modified_css,
        encoding="utf-8"
    )

    (output / "bundle.js").write_text(
        modified_js,
        encoding="utf-8"
    )

    print("[OK] CSS patched")
    print("[OK] JavaScript patched")
    print("[OK] CarouselStats component inserted")
    print(f"[OK] Output: {output}")

    print("\nBuild completed successfully.")


if __name__ == "__main__":
    main()
