from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

PACKAGES_DIR = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common"
    r"\World of Tanks\ru\res\packages"
)

OUTPUT_DIR = Path("research/2.4.2.2")

PREFIX = "gui/gameface/_dist/production/mono/hangar/"

PACKAGES = [
    "gui-part1.pkg",
    "gui-part2.pkg",
    "gui-part3.pkg",
    "gui-part4.pkg"
]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    extracted = 0
    output = OUTPUT_DIR / "hangar_resources.zip"

    with ZipFile(output, "w", ZIP_DEFLATED) as result:
        for name in PACKAGES:
            package = PACKAGES_DIR / name

            with ZipFile(package, "r") as archive:
                for entry in archive.namelist():
                    if entry.startswith(PREFIX) and not entry.endswith("/"):
                        result.writestr(entry, archive.read(entry))
                        extracted += 1
                        print(f"[{name}] {entry}")

    with ZipFile(PACKAGES_DIR / "scripts.pkg", "r") as archive:
        files = sorted(archive.namelist())

        (OUTPUT_DIR / "scripts.txt").write_text(
            "\n".join(files),
            encoding="utf-8"
        )

        print(f"scripts.pkg: {len(files)} entries")

    print(f"\nExtracted files: {extracted}")
    print(f"Archive: {output}")
    print("Done.")


if __name__ == "__main__":
    main()