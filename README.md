# CarouselStats

A standalone World of Tanks (EU) mod that displays color-coded per-vehicle Win Rate (WR) and WN8 directly in the garage carousel, with automatic statistics updates.

## Preview

### Single-row carousel

![Single-row carousel](assets/preview/carousel_single_preview.jpg)

### Double-row carousel

![Double-row carousel](assets/preview/carousel_double_preview.jpg)

## Features

- Per-vehicle Win Rate (WR).
- Cumulative per-vehicle WN8 rating.
- Independent six-color rating scales for WR and WN8.
- Automatic statistics updates after battles.
- Event-driven garage carousel updates.
- Automatic retrieval of WN8 Expected Values.
- Persistent Expected Values cache with a 12-hour TTL.
- SHA-256 cache consistency checks.
- JSON structure and value validation.
- Automatic backup recovery for missing or invalid Expected Values cache files.
- Offline fallback using previously cached Expected Values.
- In-memory fallback when cache persistence fails.
- Network request timeout, watchdog, and retry handling.
- Adaptive layout for single-row and double-row garage carousels.
- Unified single-file WOTMOD package.
- No XVM installation required.

## Compatibility

| Parameter          | Value          |
| ------------------ | -------------- |
| Game               | World of Tanks |
| Publisher          | Wargaming      |
| Region             | EU             |
| Game version       | 2.4.2.2        |
| Mod version        | 0.8.4          |
| Development status | Pre-release    |

## Architecture

CarouselStats uses the game's local cumulative vehicle statistics to calculate WN8 and integrates the results directly into the native Gameface garage interface.

Statistics are updated automatically through game events without requiring a client restart.

WN8 Expected Values are provided by the XVM project and updated automatically. A persistent local cache, backup recovery, data validation, and network failure handling allow the mod to remain operational when Expected Values cannot be retrieved or saved.

Win Rate remains available even when no valid Expected Values are available.

The Python backend and Gameface interface resources are combined into a single WOTMOD package. No separate installation of interface resources into `res_mods` is required.

## Installation

1. Close the game client.
2. Remove any previously installed version of CarouselStats, including its separately installed interface files if present.
3. Place `CarouselStats_0.8.4.wotmod` into `mods/2.4.2.2/`.
4. Launch the game.

## Uninstallation

Close the game and remove the CarouselStats WOTMOD package from the corresponding `mods` directory.

The persistent Expected Values cache may be retained for future installations or optionally removed from `mods/configs/CarouselStats/cache/`.

## Development

The project uses Python 2.7 for the in-game backend, JavaScript and CSS for the garage interface, and Python 3 for build tools.

### Build requirements

- Python 3.
- Python 2.7.
- A compatible World of Tanks client.
- Locally extracted Gameface resources.

### Build process

Extract the resources from the compatible game client using `tools/extract_resources.py`, then run `python build.py`.

The unified build system performs:

- Build environment validation.
- Gameface JavaScript and CSS patching.
- Python bytecode compilation and validation.
- Unified WOTMOD packaging.
- Package structure and resource integrity validation.
- CRC and SHA-256 integrity checks.
- Atomic replacement of the output package after successful validation.

The resulting WOTMOD package is generated in the `dist` directory.

Original game resources are not included in this repository.

## Releases

Version history and release notes are available in the Releases section.

## Disclaimer

CarouselStats is an unofficial modification and is not affiliated with Wargaming or the XVM project.