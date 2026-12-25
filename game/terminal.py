"""Raycasted first-person renderer and terminal input loop for DratStrike."""

from __future__ import annotations

import math
import sys

try:
    import curses
except ModuleNotFoundError:
    curses = None

from .core import WEAPONS, World, create_world


WIDTH = 64
HEIGHT = 24
FOV = math.pi / 3

KEY_UP = getattr(curses, "KEY_UP", -1)
KEY_DOWN = getattr(curses, "KEY_DOWN", -1)
KEY_LEFT = getattr(curses, "KEY_LEFT", -1)
KEY_RIGHT = getattr(curses, "KEY_RIGHT", -1)
KEY_ENTER = getattr(curses, "KEY_ENTER", -1)
A_BOLD = getattr(curses, "A_BOLD", 0)
A_REVERSE = getattr(curses, "A_REVERSE", 0)
CURSES_ERROR = getattr(curses, "error", Exception)


def cast_ray(world: World, angle: float) -> tuple[float, str]:
    """Return distance and map cell for one ray, using a grid DDA walk."""
    distance = 0.0
    max_distance = 20.0
    step = 0.05
    while distance < max_distance:
        x = world.player.x + math.cos(angle) * distance
        y = world.player.y + math.sin(angle) * distance
        if world.map.is_wall(x, y):
            return distance, world.map.rows[int(y)][int(x)]
        distance += step
    return max_distance, " "


def render_frame(world: World) -> list[str]:
    """Render a text-mode 3D view without requiring a graphics library."""
    lines = []
    horizon = HEIGHT // 2
    for row in range(HEIGHT):
        line = ""
        for column in range(WIDTH):
            ray_angle = world.player.angle - FOV / 2 + FOV * column / (WIDTH - 1)
            distance, cell = cast_ray(world, ray_angle)
            # Higher screen rows see farther wall tops; lower rows see floor.
            wall_height = max(1, int(10 / max(distance, 0.2)))
            relative_row = row - horizon
            if abs(relative_row) <= wall_height // 2 and cell == "#":
                shade = " .:-=+*#%@"[min(9, int((20 - distance) / 2))]
                line += shade
            elif row > horizon and distance < 8:
                line += "."
            else:
                line += " "
        lines.append(line)
    return lines


def draw_enemies(screen, world: World) -> None:
    """Place enemies in the view when they are roughly in front of the player."""
    for enemy in world.enemies:
        dx = enemy.x - world.player.x
        dy = enemy.y - world.player.y
        distance = math.hypot(dx, dy)
        if distance > 15:
            continue
        target_angle = math.atan2(dy, dx) % (2 * math.pi)
        difference = abs((target_angle - world.player.angle + math.pi) % (2 * math.pi) - math.pi)
        if difference < FOV / 2:
            column = int(WIDTH * (0.5 + (target_angle - world.player.angle) / FOV))
            column = max(0, min(WIDTH - 1, column))
            row = max(2, min(HEIGHT - 3, HEIGHT // 2 - int(8 / max(distance, 1))))
            try:
                screen.addstr(row, column, "D", A_BOLD | A_REVERSE)
            except CURSES_ERROR:
                pass


def draw(screen, world: World) -> None:
    screen.erase()
    try:
        for row, line in enumerate(render_frame(world)):
            screen.addstr(row, 0, line)
        draw_enemies(screen, world)
        stats = WEAPONS[world.player.weapon]
        status = f" HP {world.player.health:3d}  {world.player.weapon:7s} {world.player.magazines[world.player.weapon]:2d}/{world.player.reserves[world.player.weapon]:3d}  Score {world.score:4d}"
        if world.mode == "campaign":
            status += f"  Mission {world.mission + 1}/2"
        else:
            status += f"  Wave {world.wave}"
        screen.addstr(0, 0, status, A_BOLD)
        screen.addstr(HEIGHT - 2, 0, world.subtitle[:screen.getmaxyx()[1] - 1])
        screen.addstr(HEIGHT - 1, 0, "WASD move  Q/E turn  1/2/3 weapon  F fire  R reload  Enter next  Esc quit")
        screen.refresh()
    except CURSES_ERROR:
        pass


def run(screen, world: World) -> None:
    curses.curs_set(0)
    screen.timeout(100)
    while True:
        draw(screen, world)
        key = screen.getch()
        if key in (27, ord("x")):
            return
        if world.status in {"won", "completed"}:
            if key in (10, 13, KEY_ENTER):
                if world.mode == "campaign":
                    world.advance_mission()
                else:
                    world.spawn_wave()
            continue
        if key in (ord("w"), KEY_UP):
            world.move_player(forward=0.25)
        elif key in (ord("s"), KEY_DOWN):
            world.move_player(forward=-0.25)
        elif key in (ord("a"), KEY_LEFT):
            world.move_player(strafe=-0.25)
        elif key in (ord("d"), KEY_RIGHT):
            world.move_player(strafe=0.25)
        elif key in (ord("q"),):
            world.turn(-0.12)
        elif key in (ord("e"),):
            world.turn(0.12)
        elif key in (ord("1"), ord("2"), ord("3")):
            world.player.weapon = {"1": "pistol", "2": "rifle", "3": "shotgun"}[chr(key)]
            world.subtitle = f"Equipped {world.player.weapon}."
        elif key in (ord("f"), ord(" ")):
            world.fire()
        elif key in (ord("r"),):
            world.reload()
        elif key in (ord("n"),):
            if world.mode == "sandbox":
                world.spawn_wave()
        elif key in (ord("h"),):
            world.player.health = max(0, world.player.health - 10)
            if world.player.health == 0:
                world.status = "lost"
                world.subtitle = "Mission failed. Press Enter to retry."
        elif key in (10, 13, KEY_ENTER) and world.status == "lost":
            world = create_world(world.mode, world.mission)


def read_windows_key() -> str:
    """Read one Windows console key and normalize extended arrow keys."""
    import msvcrt

    key = msvcrt.getch()
    if key in (b"\x00", b"\xe0"):
        key = msvcrt.getch()
        return {b"H": "up", b"P": "down", b"K": "left", b"M": "right"}.get(key, "")
    if key == b"\x1b":
        return "escape"
    if key in (b"\r", b"\n"):
        return "enter"
    return key.decode("ascii", errors="ignore")


def apply_windows_key(world: World, key: str) -> bool:
    """Apply one normalized key and return whether the game should quit."""
    if key in {"escape", "x"}:
        return True
    if world.status in {"won", "completed"}:
        if key == "enter":
            if world.mode == "campaign":
                world.advance_mission()
            else:
                world.spawn_wave()
        return False
    movements = {
        "w": (0.25, 0.0),
        "up": (0.25, 0.0),
        "s": (-0.25, 0.0),
        "down": (-0.25, 0.0),
        "a": (0.0, -0.25),
        "left": (0.0, -0.25),
        "d": (0.0, 0.25),
        "right": (0.0, 0.25),
    }
    if key in movements:
        forward, strafe = movements[key]
        world.move_player(forward=forward, strafe=strafe)
    elif key == "q":
        world.turn(-0.12)
    elif key == "e":
        world.turn(0.12)
    elif key in {"1", "2", "3"}:
        world.player.weapon = {"1": "pistol", "2": "rifle", "3": "shotgun"}[key]
        world.subtitle = f"Equipped {world.player.weapon}."
    elif key in {"f", " "}:
        world.fire()
    elif key == "r":
        world.reload()
    elif key == "n" and world.mode == "sandbox":
        world.spawn_wave()
    elif key == "h":
        world.player.health = max(0, world.player.health - 10)
        if world.player.health == 0:
            world.status = "lost"
            world.subtitle = "Mission failed. Press Enter to retry."
    elif key == "enter" and world.status == "lost":
        fresh_world = create_world(world.mode, world.mission)
        world.player = fresh_world.player
        world.enemies = fresh_world.enemies
        world.status = "playing"
    return False


def run_windows(world: World) -> None:
    """Run the game in Windows Command Prompt or PowerShell without curses."""
    while True:
        print("\033[2J\033[H", end="")
        lines = render_frame(world)
        status = (
            f" HP {world.player.health:3d}  {world.player.weapon:7s} "
            f"{world.player.magazines[world.player.weapon]:2d}/"
            f"{world.player.reserves[world.player.weapon]:3d}  Score {world.score:4d}"
        )
        if world.mode == "campaign":
            status += f"  Mission {world.mission + 1}/2"
        else:
            status += f"  Wave {world.wave}"
        print("\033[H" + status + "\n" + "\n".join(lines))
        for enemy in world.enemies:
            distance = math.hypot(enemy.x - world.player.x, enemy.y - world.player.y)
            angle = math.atan2(enemy.y - world.player.y, enemy.x - world.player.x)
            difference = abs((angle - world.player.angle + math.pi) % (2 * math.pi) - math.pi)
            if distance <= 15 and difference < FOV / 2:
                print(f"Enemy at distance {distance:.1f}: D")
        print(world.subtitle)
        print("WASD/arrows move  Q/E turn  1/2/3 weapon  F fire  R reload  N wave  H hit  Enter next  Esc/x quit")
        if apply_windows_key(world, read_windows_key()):
            return


def playtest(world: World) -> None:
    """Exercise real game rules without requiring an interactive TTY."""
    print(f"DratStrike playtest: {world.mode}")
    print(f"Start: {len(world.enemies)} enemies, {world.player.weapon} equipped")
    if world.mode == "campaign":
        target = world.enemies[0]
        world.player.x = target.x - 1.0
        world.player.y = target.y
        world.player.angle = 0.0
        world.enemies = [target]
        world.fire()
        print(f"After shot: {world.subtitle}")
        world.advance_mission()
        print(f"Next mission: {world.mission + 1}/2, {len(world.enemies)} enemies")
    else:
        world.spawn_wave()
        print(f"Next wave: {world.wave}, {len(world.enemies)} enemies")


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        world = create_world("campaign")
        print("DratStrike demo — campaign mission 1")
        print("Enemies:", len(world.enemies), "Weapon:", world.player.weapon)
        print("Fire:", world.fire(), "Subtitle:", world.subtitle)
        return 0
    mode = "campaign"
    if len(sys.argv) > 1 and sys.argv[1] in {"campaign", "sandbox"}:
        mode = sys.argv[1]
    world = create_world(mode)
    if mode == "sandbox":
        world.spawn_wave()
    if "--playtest" in sys.argv:
        playtest(world)
        return 0
    if curses is None:
        try:
            run_windows(world)
        except ModuleNotFoundError as error:
            print(f"Interactive terminal unavailable: {error}")
            print("Use --playtest in a headless environment, or run in a normal terminal.")
            return 1
        return 0
    try:
        curses.wrapper(run, world)
    except CURSES_ERROR as error:
        print(f"Interactive terminal unavailable: {error}")
        print("Use --playtest in a headless environment, or run in a normal terminal.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
