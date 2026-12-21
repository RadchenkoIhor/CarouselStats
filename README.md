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
- No XVM installation required.

## Compatibility

| Parameter          | Value          |
| ------------------ | -------------- |
| Game               | World of Tanks |
| Publisher          | Wargaming      |
| Region             | EU             |
| Game version       | 2.4.2.2        |
| Mod version        | 0.8.3          |
| Development status | Pre-release    |

## Architecture

CarouselStats uses the game's local cumulative vehicle statistics to calculate WN8 and integrates the results directly into the native Gameface garage interface.

Statistics are updated automatically through game events without requiring a client restart.

WN8 Expected Values are provided by the XVM project and updated automatically. A persistent local cache, backup recovery, data validation, and network failure handling allow the mod to remain operational when Expected Values cannot be retrieved or saved.

Win Rate remains available even when no valid Expected Values are available.

## Development

The project uses Python 2.7 for the in-game backend, JavaScript and CSS for the garage interface, and Python 3 for build tools.

Building the mod requires locally extracted resources from a compatible World of Tanks client. Original game resources are not included in this repository.

## Releases

Public builds will be available in the Releases section.

## Disclaimer

CarouselStats is an unofficial modification and is not affiliated with Wargaming or the XVM project.