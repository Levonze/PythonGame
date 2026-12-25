"""Core game rules for DratStrike.

The renderer and keyboard loop live outside this module so the rules can be
tested without a terminal or third-party packages.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import cos, sin
from random import Random


MAP_ROWS = (
    "####################",
    "#......#......#....#",
    "#......#......#....#",
    "#..##..#..##..#....#",
    "#..##.....##.......#",
    "#......#......#....#",
    "#......#......#....#",
    "####################",
)

WEAPONS = {
    "pistol": {"magazine": 12, "reserve": 60, "damage": 100, "range": 8.0},
    "rifle": {"magazine": 30, "reserve": 120, "damage": 25, "range": 12.0},
    "shotgun": {"magazine": 6, "reserve": 30, "damage": 75, "range": 5.0},
}


@dataclass
class Map:
    rows: tuple[str, ...] = MAP_ROWS

    def is_wall(self, x: float, y: float) -> bool:
        row = int(y)
        column = int(x)
        if row < 0 or row >= len(self.rows):
            return True
        if column < 0 or column >= len(self.rows[row]):
            return True
        return self.rows[row][column] == "#"


@dataclass
class Player:
    x: float = 2.5
    y: float = 2.5
    angle: float = 0.0
    health: int = 100
    magazines: dict[str, int] = field(default_factory=dict)
    reserves: dict[str, int] = field(default_factory=dict)
    weapon: str = "pistol"

    def __post_init__(self) -> None:
        if not self.magazines and not self.reserves:
            for name, stats in WEAPONS.items():
                self.magazines[name] = stats["magazine"]
                self.reserves[name] = stats["reserve"]


@dataclass
class Enemy:
    x: float
    y: float
    health: int = 100


class World:
    def __init__(self, mode: str, mission: int = 0, seed: int = 7) -> None:
        if mode not in {"campaign", "sandbox"}:
            raise ValueError("mode must be 'campaign' or 'sandbox'")
        self.mode = mode
        self.mission = mission
        self.map = Map()
        self.player = Player()
        self.enemies: list[Enemy] = []
        self.wave = 0
        self.score = 0
        self.status = "playing"
        self.subtitle = ""
        self.random = Random(seed)
        if mode == "campaign":
            self._setup_campaign()

    def _setup_campaign(self) -> None:
        if self.mission == 0:
            self.enemies = [Enemy(10.5, 2.5), Enemy(17.5, 5.5)]
            self.subtitle = "Command: Clear the compound. Watch your ammo."
        elif self.mission == 1:
            self.enemies = [Enemy(16.5, 2.5), Enemy(16.5, 5.5), Enemy(10.5, 5.5)]
            self.subtitle = "Command: Final wave. Hold the line."
        else:
            raise ValueError("campaign mission must be 0 or 1")

    def move_player(self, forward: float = 0.0, strafe: float = 0.0) -> None:
        if self.status != "playing":
            return
        dx = (cos(self.player.angle) * forward + cos(self.player.angle + 1.5708) * strafe)
        dy = (sin(self.player.angle) * forward + sin(self.player.angle + 1.5708) * strafe)
        # Try each axis separately so sliding along walls feels natural.
        if not self.map.is_wall(self.player.x + dx, self.player.y):
            self.player.x += dx
        if not self.map.is_wall(self.player.x, self.player.y + dy):
            self.player.y += dy

    def turn(self, amount: float) -> None:
        self.player.angle = (self.player.angle + amount) % (2 * 3.141592653589793)

    def switch_weapon(self, direction: int = 1) -> None:
        names = list(WEAPONS)
        index = (names.index(self.player.weapon) + direction) % len(names)
        self.player.weapon = names[index]
        self.subtitle = f"Equipped {self.player.weapon}."

    def fire(self) -> bool:
        if self.status != "playing":
            return False
        stats = WEAPONS[self.player.weapon]
        if self.player.magazines[self.player.weapon] <= 0:
            self.subtitle = "Empty magazine. Press R to reload."
            return False
        self.player.magazines[self.player.weapon] -= 1
        hit = self._find_target_in_view(stats["range"])
        if hit is not None:
            hit.health -= stats["damage"]
            if hit.health <= 0:
                self.enemies.remove(hit)
                self.score += 100
                self.subtitle = f"Target down. Score: {self.score}."
            else:
                self.subtitle = f"Hit! {hit.health} health remaining."
        else:
            self.subtitle = "Miss."
        if not self.enemies:
            self.status = "won"
            self.subtitle = "Mission complete! Press Enter for the next mission."
        return hit is not None

    def _find_target_in_view(self, max_range: float) -> Enemy | None:
        candidates = []
        for enemy in self.enemies:
            dx = enemy.x - self.player.x
            dy = enemy.y - self.player.y
            distance = (dx * dx + dy * dy) ** 0.5
            if distance > max_range or self.map.is_wall((self.player.x + enemy.x) / 2, (self.player.y + enemy.y) / 2):
                continue
            angle = (self.player.angle % (2 * 3.141592653589793))
            import math
            target_angle = math.atan2(dy, dx) % (2 * math.pi)
            difference = abs((target_angle - angle + math.pi) % (2 * math.pi) - math.pi)
            if difference < 0.35:
                candidates.append((difference, distance, enemy))
        if not candidates:
            return None
        return min(candidates)[2]

    def reload(self) -> bool:
        name = self.player.weapon
        stats = WEAPONS[name]
        needed = stats["magazine"] - self.player.magazines[name]
        if needed <= 0 or self.player.reserves[name] <= 0:
            self.subtitle = "Reload unavailable."
            return False
        moved = min(needed, self.player.reserves[name])
        self.player.magazines[name] += moved
        self.player.reserves[name] -= moved
        self.subtitle = f"Reloaded {name}."
        return True

    def spawn_wave(self) -> None:
        self.wave += 1
        count = min(2 + self.wave, 6)
        positions = [(16.5, 2.5), (16.5, 5.5), (10.5, 5.5), (17.5, 2.5), (12.5, 5.5), (16.5, 3.5)]
        self.enemies = [Enemy(x, y, health=50 + self.wave * 10) for x, y in positions[:count]]
        self.status = "playing"
        self.subtitle = f"Sandbox wave {self.wave}: {count} hostiles."

    def advance_mission(self) -> bool:
        if self.mode != "campaign" or self.status != "won":
            return False
        if self.mission == 1:
            self.status = "completed"
            return False
        self.mission += 1
        self.status = "playing"
        self._setup_campaign()
        return True


def create_world(mode: str, mission: int = 0) -> World:
    return World(mode, mission)
