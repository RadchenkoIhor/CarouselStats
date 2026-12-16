from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import subprocess
import shutil

from src.python.scripts.client.gui.mods.carouselstats.config import (
    GAME_VERSION,
    MOD_NAME,
    MOD_VERSION
)


ROOT = Path(__file__).resolve().parent

PYTHON27 = Path(r"C:\Python27\python.exe")

SOURCE = ROOT / "src" / "python"

BUILD = ROOT / "build" / "python"

DIST = ROOT / "dist"

OUTPUT = DIST / f"{MOD_NAME}_{MOD_VERSION}.wotmod"

EXPECTED_MAGIC = bytes.fromhex("03 f3 0d 0a")


def compile_module(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            str(PYTHON27),
            "-c",
            "import py_compile; import sys; "
            "py_compile.compile(sys.argv[1], "
            "cfile=sys.argv[2], "
            "dfile=sys.argv[3], doraise=True)",
            str(source),
            str(target),
            source.relative_to(SOURCE).as_posix()
        ],
        check=True
    )

    data = target.read_bytes()

    if data[:4] != EXPECTED_MAGIC:
        raise RuntimeError(
            f"Invalid Python magic number: {target}"
        )

    print(f"Compiled: {target.relative_to(BUILD)}")


def main():
    print(f"{MOD_NAME} Python {MOD_VERSION}")
    print(f"World of Tanks {GAME_VERSION}\n")

    if not PYTHON27.is_file():
        raise FileNotFoundError(PYTHON27)

    if not SOURCE.is_dir():
        raise FileNotFoundError(SOURCE)

    if BUILD.exists():
        shutil.rmtree(BUILD)

    BUILD.mkdir(parents=True)
    DIST.mkdir(parents=True, exist_ok=True)

    sources = sorted(SOURCE.rglob("*.py"))

    if not sources:
        raise RuntimeError("No Python source files found.")

    for source in sources:
        relative = source.relative_to(SOURCE)

        target = BUILD / relative.with_suffix(".pyc")

        compile_module(source, target)

    with ZipFile(OUTPUT, "w", ZIP_STORED) as archive:
        for file in sorted(BUILD.rglob("*.pyc")):
            archive_path = (
                "res/" + file.relative_to(BUILD).as_posix()
            )

            archive.write(file, archive_path)

            print(f"Packed: {archive_path}")

    print(f"\nOutput: {OUTPUT}")
    print(f"Size: {OUTPUT.stat().st_size} bytes")
    print("Build completed.")


if __name__ == "__main__":
    main()