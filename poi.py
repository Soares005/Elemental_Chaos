"""Points of interest scattered over the map: elemental shrines and treasure chests.

They give the player a reason to move around instead of only running away.
PointOfInterest is the abstract base class; each kind overrides update().
"""
import math
from abc import ABC, abstractmethod

from pygame.math import Vector2

from arena import BIOMES, START

SURGE_COLOR = (255, 215, 90)
RENEWAL_COLOR = (120, 255, 160)
INSIGHT_COLOR = (110, 200, 255)


class PointOfInterest(ABC):
    kind = "poi"
    radius = 80

    def __init__(self, pos):
        self._pos = Vector2(pos)
        self._age = 0.0

    @property
    def pos(self):
        return Vector2(self._pos)

    @property
    def age(self):
        return self._age

    @property
    def finished(self):
        """True when the world should forget this object."""
        return False

    @property
    @abstractmethod
    def active(self):
        """True while the player can still do something with it (shown on the minimap)."""

    @property
    def marker_color(self):
        return (255, 255, 255)

    def _player_inside(self, world, extra=0.0):
        reach = self.radius + world.player.radius + extra
        return (world.player.pos - self._pos).length_squared() < reach * reach

    def update(self, dt, world):
        self._age += dt
        self.tick(dt, world)

    @abstractmethod
    def tick(self, dt, world):
        ...


class Shrine(PointOfInterest):
    """Stand inside the circle for a few seconds to receive a blessing. It recharges."""
    kind = "shrine"
    radius = 85
    CHANNEL_TIME = 2.5
    COOLDOWN = 110.0

    def __init__(self, pos, color):
        super().__init__(pos)
        self._color = color
        self._progress = 0.0
        self._cooldown = 0.0

    @property
    def color(self):
        return self._color

    @property
    def marker_color(self):
        return self._color

    @property
    def progress(self):
        return self._progress

    @property
    def active(self):
        return self._cooldown <= 0

    @property
    def cooldown_ratio(self):
        return 0.0 if self._cooldown <= 0 else self._cooldown / self.COOLDOWN

    def tick(self, dt, world):
        if self._cooldown > 0:
            self._cooldown -= dt
            return
        if self._player_inside(world):
            self._progress += dt / self.CHANNEL_TIME
            if self._progress >= 1.0:
                self._bless(world)
        else:
            self._progress = max(0.0, self._progress - dt * 1.5)

    def _bless(self, world):
        player = world.player
        roll = world.rng.random()
        if roll < 0.4:
            player.add_buff("surge", 20.0, {"damage": 1.3, "attack_speed": 1.2}, SURGE_COLOR)
            title, color = "ELEMENTAL SURGE", SURGE_COLOR
        elif roll < 0.7:
            player.heal(player.stats.max_hp * 0.6)
            title, color = "RENEWAL", RENEWAL_COLOR
        else:
            world.give_xp(max(1, int(player.xp_to_next * 0.85)))
            title, color = "INSIGHT", INSIGHT_COLOR
        self._progress = 0.0
        self._cooldown = self.COOLDOWN
        world.events.push("shrine", self._pos, color=color, text=title, big=True)


class Chest(PointOfInterest):
    """A guarded treasure chest. Opening it grants a Rare-or-better upgrade choice."""
    kind = "chest"
    radius = 30
    REWARD_RANK = 1

    def __init__(self, pos):
        super().__init__(pos)
        self._opened_at = None

    @property
    def opened(self):
        return self._opened_at is not None

    @property
    def open_age(self):
        return 0.0 if self._opened_at is None else self._age - self._opened_at

    @property
    def active(self):
        return not self.opened

    @property
    def finished(self):
        return self.opened and self.open_age > 1.2

    @property
    def marker_color(self):
        return (255, 190, 70)

    def tick(self, dt, world):
        if not self.opened and self._player_inside(world):
            self._opened_at = self._age
            world.grant_reward_choice(self.REWARD_RANK)
            world.drop_xp(self._pos, 24, 8)
            world.chest_opened()
            world.events.push("chest_open", self._pos, color=(255, 200, 80), big=True)


def create_shrines(arena, rng):
    """Six shrines: two close to the start, then one in each outer biome."""
    shrines = []

    def add(point, biome_id):
        shrines.append(Shrine(point, BIOMES[biome_id].accent))

    # the first shrine is close enough to be found in the first minute
    angle = rng.random() * math.tau
    for i in range(2):
        a = angle + i * math.pi * 0.9
        for attempt in range(40):
            dist = 700 + attempt * 6 + i * 150
            point = START + Vector2(math.cos(a), math.sin(a)) * dist
            if arena.is_free(point, 110) and arena.terrain_at(point.x, point.y) is None:
                add(point, arena.biome_id_at(point.x, point.y))
                break
    for biome_id in ("frost", "ember", "mire", "stone"):
        for _ in range(300):
            point = arena.random_free_point(rng, margin=120)
            if arena.biome_id_at(point.x, point.y) != biome_id:
                continue
            if (point - START).length() < 900 or any((point - s.pos).length() < 800 for s in shrines):
                continue
            add(point, biome_id)
            break
    return shrines
