# CarouselStats

CarouselStats displays color-coded Win Rate (WR) and WN8 for each vehicle in the World of Tanks (EU) garage carousel. Statistics update automatically after battles. No XVM installation is required.

## Releases

**[Download the latest release](https://github.com/RadchenkoIhor/CarouselStats/releases/latest)** · [All releases and release notes](https://github.com/RadchenkoIhor/CarouselStats/releases)

Under **Assets**, download the `.wotmod` file for your game version. The source code archives are for developers.

## Preview

### Single-row carousel

![Single-row carousel showing WR and WN8 on vehicle cards](assets/preview/carousel_single_preview.jpg)

### Double-row carousel

![Double-row carousel showing WR and WN8 on vehicle cards](assets/preview/carousel_double_preview.jpg)

## Compatibility

| Parameter    | Value          |
| ------------ | -------------- |
| Game         | World of Tanks |
| Publisher    | Wargaming      |
| Region       | EU             |
| Game version | 2.4.2.2        |
| Mod version  | 0.8.5          |

## Installation

1. Close the game client.
2. Remove any older CarouselStats package. If you previously installed separate interface files in `res_mods`, remove only the files installed by CarouselStats.
3. Copy `CarouselStats_0.8.5.wotmod` into `mods/2.4.2.2/` in your World of Tanks installation directory.
4. Launch the game.

The package includes both the Python backend and the garage interface. No additional files are required in `res_mods`.

## Uninstallation

Close the game and remove the CarouselStats `.wotmod` file from the corresponding `mods` directory.

You can keep the Expected Values cache for future installations or delete it from `mods/configs/CarouselStats/cache/`.

## Features

- Per-vehicle Win Rate and cumulative WN8 with independent six-color rating scales.
- Automatic updates after battles without restarting the client.
- Separate layouts for single-row and double-row carousels.
- The native rental indicator stays beside the vehicle name, clear of the statistics. Long names use the game's built-in text truncation.
- Automatic downloads and local caching of WN8 Expected Values.

## How it works

CarouselStats uses the game's local cumulative vehicle statistics to calculate WR and WN8. Game events trigger updates to the native Gameface garage interface.

The XVM project provides the WN8 Expected Values. CarouselStats caches them locally for 12 hours and checks the cache using SHA-256, JSON structure validation, and value checks.

If the cache is missing or invalid, the mod attempts to restore a backup. Network requests use timeouts, a watchdog, and retries. If a refresh fails, the mod can use previously cached values. If it cannot save the cache, it can keep the downloaded values in memory for the current session.

When valid Expected Values are unavailable, Win Rate remains available for vehicles with recorded battles.

## Development

The in-game backend uses Python 2.7. The garage interface uses JavaScript and CSS. The build tools run on Python 3.

### Build requirements

- Python 3 for the build tools.
- Python 2.7 for compiling the in-game modules. The default executable path in `build.py` is `C:\Python27\python.exe`.
- A compatible World of Tanks client for extracting Gameface resources.

### Build process

Run all commands from the repository root.

Verify the game installation path in `tools/extract_resources.py`, then extract the required Gameface resources once per game version:

```powershell
python tools/extract_resources.py
```

To build the mod, run:

```powershell
python build.py
```

Subsequent builds can be performed without repeating resource extraction, provided the extracted resources are still available and up to date.

The build script validates the environment, checks the JavaScript anchors and rental UI CSS selectors, patches the Gameface resources, and compiles the Python modules. It then packs the resources into a single uncompressed WOTMOD archive.

Before replacing the output file, the script checks the archive structure, required entries, compression method, CRCs, and resource contents. It then prints the SHA-256 digest of the finished package.

The resulting `.wotmod` file is written to `dist/`. Original game resources are not included in this repository.

## Disclaimer

CarouselStats is an unofficial modification and is not affiliated with Wargaming or the XVM project.