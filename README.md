# DratStrike

A small first-person shooter inspired by the idea in the original `main.py`.
It uses **pure Python standard library**: no packages, assets, or setup required.

## Play

```bash
python -m game.terminal campaign
# or free-play sandbox waves
python -m game.terminal sandbox
```

Run it in a normal terminal (not inside an IDE output pane). Press **Esc** or **x** to quit.

On Windows, the game automatically uses the standard-library `msvcrt` keyboard input when `curses` is unavailable. Run the same commands in Windows Terminal, Command Prompt, or PowerShell; no extra packages are needed.

For a headless rules playtest (no interactive terminal required):

```bash
python -m game.terminal campaign --playtest
python -m game.terminal sandbox --playtest
```

| Key | Action |
| --- | --- |
| W/A/S/D or arrow keys | Move |
| Q / E | Turn |
| 1 / 2 / 3 | Pistol / rifle / shotgun |
| F or Space | Fire |
| R | Reload |
| N | Start another sandbox wave |
| H | Take a hit (demo health system) |
| Enter | Next mission, next wave, or retry |

The campaign has two missions. The sandbox starts with wave 1 and increases enemy count and health each wave. The renderer is a raycasted ASCII view with enemy markers, weapon/ammo status, mission subtitles, and menus.

## Test and demo

```bash
python -m unittest discover -s tests -v
python -m game.terminal --demo
```

## Project layout

- `game/core.py`: map, player, weapons, enemies, campaign, and sandbox rules
- `game/terminal.py`: raycast renderer and keyboard interface
- `tests/test_core.py`: standard-library unit tests
- `main.py`: original idea prompt, preserved for reference
