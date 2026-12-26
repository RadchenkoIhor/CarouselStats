from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from tempfile import TemporaryDirectory
from hashlib import sha256
import subprocess

from src.python.scripts.client.gui.mods.carouselstats.config import (
    GAME_VERSION,
    MOD_NAME,
    MOD_VERSION
)


ROOT = Path(__file__).resolve().parent

SOURCE = ROOT / "src"
PYTHON_SOURCE = SOURCE / "python"
RESEARCH = ROOT / "research" / GAME_VERSION
BUILD = ROOT / "build"
DIST = ROOT / "dist"

PYTHON27 = Path(r"C:\Python27\python.exe")

OUTPUT = DIST / f"{MOD_NAME}_{MOD_VERSION}.wotmod"

EXPECTED_MAGIC = bytes.fromhex("03 f3 0d 0a")

RESOURCE_PATH = (
    "gui/gameface/_dist/production/mono/hangar/main"
)

JS_ANCHOR = (
    'children:[(0,si.jsx)(h,{vehicle:o,'
    'validBP:Rn(m,p,l),dimmed:u,statistic:l,'
    'selected:t,doubleRow:a}),'
)

STATS_COMPONENT = "CarouselStats(l,a),"


def validate_environment():
    required_files = (
        PYTHON27,
        RESEARCH / "hangar_resources.zip",
        SOURCE / "carousel_stats.css",
        SOURCE / "carousel_stats.js"
    )

    for file in required_files:
        if not file.is_file():
            raise FileNotFoundError(file)

    if not PYTHON_SOURCE.is_dir():
        raise FileNotFoundError(PYTHON_SOURCE)

    BUILD.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(parents=True, exist_ok=True)

    print("[OK] Build environment validated")


def replace_once(content, anchor, replacement, label):
    matches = content.count(anchor)

    if matches != 1:
        raise RuntimeError(
            f"Unexpected {label} anchor count: {matches} (expected 1)"
        )

    return content.replace(anchor, replacement, 1)


def relocate_rental_counter(js):
    counter = (
        '(0,si.jsx)(ae.ShortCounter,{'
        'time:e.rent.leftTime,'
        'wins:e.rent.leftWins,'
        'battles:e.rent.leftBattles,'
        'classNames:{base:Pg,icon:Mg,text:Lg}})'
    )

    relocated = counter.replace(
        "base:Pg",
        'base:Es(Pg,"carousel-stats-rental",doubleRow&&Eg)'
    )

    js = replace_once(js, "," + counter, "", "rental counter")

    js = replace_once(
        js,
        "function $g({vehicle:e,className:t,classNames:a})",
        "function $g({vehicle:e,className:t,classNames:a,doubleRow})",
        "vehicle name component"
    )

    name = "(0,si.jsx)(Rg,{className:a?.name,premium:e.premium,"

    js = replace_once(
        js,
        "children:[" + name,
        "children:[" + relocated + "," + name,
        "vehicle name insertion"
    )

    return replace_once(
        js,
        "(0,si.jsx)($g,{vehicle:e})",
        "(0,si.jsx)($g,{vehicle:e,doubleRow:s})",
        "vehicle name call"
    )


def validate_rental_styles(css):
    required = (
        ".Information_dd628d50",
        ".Information_info_b2948982",
        ".Information_base__double_6e8d4f26",
        ".Information_identifier__rent_1fba5dce",
        ".Information_text_a2b2c19b"
    )

    for selector in required:
        if selector not in css:
            raise RuntimeError(f"Missing rental CSS selector: {selector}")


def build_gui(resource_root):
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

    validate_rental_styles(original_css)

    modified_js = replace_once(
        original_js,
        JS_ANCHOR,
        JS_ANCHOR + STATS_COMPONENT,
        "JS"
    )

    modified_js = relocate_rental_counter(modified_js)
    modified_js += "\n\n" + custom_js + "\n"

    modified_css = original_css + "\n\n" + custom_css

    output = resource_root / RESOURCE_PATH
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
    print("[OK] Native rental counter relocated")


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
            source.relative_to(PYTHON_SOURCE).as_posix()
        ],
        check=True
    )

    if target.read_bytes()[:4] != EXPECTED_MAGIC:
        raise RuntimeError(
            f"Invalid Python magic number: {target}"
        )

    print(f"Compiled: {source.relative_to(PYTHON_SOURCE)}")


def build_python(resource_root):
    sources = sorted(PYTHON_SOURCE.rglob("*.py"))

    if not sources:
        raise RuntimeError("No Python source files found.")

    for source in sources:
        relative = source.relative_to(PYTHON_SOURCE)
        target = resource_root / relative.with_suffix(".pyc")

        compile_module(source, target)

    print(f"[OK] Python modules compiled: {len(sources)}")


def pack_resources(resource_root, package):
    files = sorted(
        file for file in resource_root.rglob("*")
        if file.is_file()
    )

    if not files:
        raise RuntimeError("No build resources found.")

    members = {
        "res/" + file.relative_to(resource_root).as_posix(): file
        for file in files
    }

    with ZipFile(package, "x", ZIP_STORED) as archive:
        for archive_path, file in members.items():
            archive.write(file, archive_path)

            print(f"Packed: {archive_path}")

    return members


def validate_package(package, members):
    required_entries = {
        "res/scripts/client/gui/mods/mod_carouselstats.pyc",
        f"res/{RESOURCE_PATH}/bundle.js",
        f"res/{RESOURCE_PATH}/main.css"
    }

    with ZipFile(package, "r") as archive:
        entries = archive.infolist()
        names = archive.namelist()

        if len(names) != len(set(names)):
            raise RuntimeError("Duplicate archive entries.")

        if set(names) != set(members):
            raise RuntimeError("Archive contents mismatch.")

        if not required_entries.issubset(names):
            raise RuntimeError("Required resources missing.")

        if any(entry.compress_type != ZIP_STORED for entry in entries):
            raise RuntimeError("Invalid compression method.")

        invalid = archive.testzip()

        if invalid is not None:
            raise RuntimeError(f"CRC validation failed: {invalid}")

        for name, file in members.items():
            if archive.read(name) != file.read_bytes():
                raise RuntimeError(f"Resource mismatch: {name}")

    print(f"[OK] Package entries: {len(members)}")
    print("[OK] Required resources present")
    print("[OK] No duplicate entries")
    print("[OK] ZIP_STORED verified")
    print("[OK] CRC integrity verified")
    print("[OK] Resource integrity verified")


def main():
    print(f"{MOD_NAME} {MOD_VERSION}")
    print(f"World of Tanks {GAME_VERSION}")
    print("Build mode: Unified Package")
    print("WN8 mode: Event-driven bridge\n")

    print("=== Environment Validation ===")
    validate_environment()

    with TemporaryDirectory(
        prefix="carouselstats_",
        dir=BUILD
    ) as staging:

        resource_root = Path(staging) / "res"
        resource_root.mkdir()

        print("\n=== Gameface Build ===")
        build_gui(resource_root)

        print("\n=== Python Build ===")
        build_python(resource_root)

        with TemporaryDirectory(
            prefix="carouselstats_",
            dir=DIST
        ) as temporary:

            package = Path(temporary) / OUTPUT.name

            print("\n=== Unified Packaging ===")
            members = pack_resources(resource_root, package)

            print("\n=== Package Validation ===")
            validate_package(package, members)

            package.replace(OUTPUT)

    digest = sha256(OUTPUT.read_bytes()).hexdigest()

    print("\n=== Build Summary ===")
    print(f"Output: {OUTPUT}")
    print(f"Size: {OUTPUT.stat().st_size} bytes")
    print(f"SHA-256: {digest}")

    print("\nBuild completed successfully.")


if __name__ == "__main__":
    main()