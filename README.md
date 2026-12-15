
# CarouselStats

A standalone World of Tanks (EU) mod that displays color-coded per-vehicle Win Rate (WR) and WN8 directly in the garage carousel, with automatic statistics updates.

## Preview

### Single-row carousel

![Single-row carousel](assets/preview/carousel_single_preview.jpg)

### Double-row carousel

![Double-row carousel](assets/preview/carousel_double_preview.jpg)

## Features

- Per-vehicle Win Rate (WR).
- Per-vehicle WN8 rating.
- Independent six-color rating scales for WR and WN8.
- Automatic statistics updates after battles.
- Automatic retrieval of WN8 Expected Values.
- Persistent Expected Values cache with a 12-hour TTL.
- Offline fallback using previously cached Expected Values.
- Adaptive layout for single-row and double-row garage carousels.
- No XVM installation required.

## Compatibility

| Parameter | Value |
| --- | --- |
| Game | World of Tanks |
| Publisher | Wargaming |
| Region | EU |
| Game version | 2.4.2.1 |
| Mod version | 0.8.2 |
| Development status | MVP |

## Architecture

CarouselStats uses the game's local vehicle statistics to calculate WN8 and integrates the results directly into the native Gameface garage interface.

WN8 Expected Values are provided by the XVM project and updated automatically.

## Development

The project uses Python 2.7 for the in-game backend, JavaScript and CSS for the garage interface, and Python 3 for build tools.

Building the mod requires locally extracted resources from a compatible World of Tanks client. Original game resources are not included in this repository.

## Releases

Public builds will be available in the Releases section.

## Disclaimer

CarouselStats is an unofficial modification and is not affiliated with Wargaming or the XVM project.
