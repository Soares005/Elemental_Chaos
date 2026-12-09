"""The map: biomes, rocks and terrain hazards.

This is logic only (see renderer.py for how it looks). The arena is generated
once per run from a seed. It is split into five biomes, each one tied to an
element and with its own terrain:

    Arcane Plaza   (start)  safe, a few ruined pillars
    Ember Wastes   (fire)   lava pools: hurt you, but set enemies on fire
    Frozen Tundra  (ice)    frost patches: slow enemies down
    Mirewood Swamp (water)  swamp pools: slow everybody, enemies get Wet
    Thunder Mesa   (earth)  lots of rocks and crystals to hide behind

Rocks (Obstacle) block the player and walking enemies. Terrain (TerrainPatch)
changes the status of whoever stands on it, which feeds the elemental reactions.
"""
import math
import random
from dataclasses import dataclass

from pygame.math import Vector2

from settings import ARENA_SIZE

CELL = 100                      # biome cell size (pixels)
GRID = ARENA_SIZE // CELL
LOOKUP_CELL = 160               # spatial hash for obstacles and patches
START = Vector2(ARENA_SIZE / 2, ARENA_SIZE / 2)
START_SAFE_RADIUS = 380         # nothing blocks the first seconds of the run
LAVA_DPS = 6.0                  # damage per second to the player standing in lava


@dataclass(frozen=True)
class Biome:
    biome_id: str
    name: str
    subtitle: str
    floor: tuple
    accent: tuple
    ambient: str


BIOMES = {
    "plaza": Biome("plaza", "Arcane Plaza", "Where every journey begins", (30, 26, 54), (160, 120, 255), "mote"),
    "ember": Biome("ember", "Ember Wastes", "Lava burns you... and your enemies", (44, 22, 24), (255, 110, 50), "ember"),
    "frost": Biome("frost", "Frozen Tundra", "Frost patches slow enemies down", (34, 50, 70), (150, 232, 255), "snow"),
    "mire": Biome("mire", "Mirewood Swamp", "Swamp water makes enemies Wet", (18, 42, 38), (110, 230, 160), "spore"),
    "stone": Biome("stone", "Thunder Mesa", "Rocks and crystals: use them as cover", (48, 40, 38), (255, 225, 110), "dust"),
}

OUTER_CENTERS = {"frost": (950, 950), "ember": (3050, 950), "mire": (950, 3050), "stone": (3050, 3050)}

OBSTACLE_KINDS = {
    "plaza": ("pillar",),
    "frost": ("ice_spire", "snow_rock"),
    "ember": ("basalt", "obsidian"),
    "mire": ("dead_tree", "giant_mushroom"),
    "stone": ("rock", "crystal", "pillar"),
}
OBSTACLE_RADIUS = {
    "pillar": (30, 38), "ice_spire": (26, 44), "snow_rock": (30, 52), "basalt": (30, 50),
    "obsidian": (24, 40), "dead_tree": (22, 34), "giant_mushroom": (30, 46), "rock": (32, 60),
    "crystal": (24, 40),
}
TERRAIN_BY_BIOME = {"ember": "lava", "mire": "swamp", "frost": "frost"}

PROP_KINDS = {
    "plaza": ("glow_stone", "pebbles"),
    "ember": ("ash", "ember_crack", "bones", "ash"),
    "frost": ("ice_shard", "snow_tuft", "snow_tuft", "pebbles"),
    "mire": ("reeds", "reeds", "mushroom", "bones"),
    "stone": ("pebbles", "dry_grass", "dry_grass", "bones"),
}


@dataclass(frozen=True)
class Obstacle:
    pos: Vector2
    radius: float
    kind: str
    seed: int


@dataclass(frozen=True)
class TerrainPatch:
    pos: Vector2
    radius: float
    kind: str                    # "lava", "swamp" or "frost"
    blobs: tuple                 # (dx, dy, r) circles that make the organic shape
    seed: int


class Arena:
    def __init__(self, seed=7):
        rng = random.Random(seed)
        self._seed = seed
        self._centers = {name: (x + rng.uniform(-220, 220), y + rng.uniform(-220, 220))
                         for name, (x, y) in OUTER_CENTERS.items()}
        self._cells = [[self._classify((cx + 0.5) * CELL, (cy + 0.5) * CELL)
                        for cy in range(GRID)] for cx in range(GRID)]
        self._patches = []
        self._obstacles = []
        self._patch_grid = {}
        self._obstacle_grid = {}
        self._props = {}
        self._build_terrain(rng)
        self._build_obstacles(rng)
        self._build_props(rng)

    # ------------------------------------------------------------------
    # Biomes
    # ------------------------------------------------------------------
    def _classify(self, x, y):
        wobble = 70 * math.sin(math.atan2(y - START.y, x - START.x) * 5 + 1.0)
        if math.hypot(x - START.x, y - START.y) < 560 + wobble:
            return "plaza"
        best, best_dist = "stone", 1e9
        for index, (name, (bx, by)) in enumerate(self._centers.items()):
            dist = (math.hypot(x - bx, y - by)
                    + 110 * math.sin(x * 0.0045 + index) + 110 * math.cos(y * 0.0041 + index * 1.7))
            if dist < best_dist:
                best, best_dist = name, dist
        return best

    def biome_id_at(self, x, y):
        cx = min(max(int(x // CELL), 0), GRID - 1)
        cy = min(max(int(y // CELL), 0), GRID - 1)
        return self._cells[cx][cy]

    def biome_at(self, pos):
        return BIOMES[self.biome_id_at(pos[0], pos[1])]

    def cell_biome(self, cx, cy):
        return BIOMES[self._cells[min(max(cx, 0), GRID - 1)][min(max(cy, 0), GRID - 1)]]

    # ------------------------------------------------------------------
    # Read-only data for the renderer
    # ------------------------------------------------------------------
    @property
    def obstacles(self):
        return tuple(self._obstacles)

    @property
    def patches(self):
        return tuple(self._patches)

    @property
    def seed(self):
        return self._seed

    def props_in_rect(self, rect, only=None, exclude=None):
        """Decorative props (no collision) whose lookup cell touches the rect.

        `only` / `exclude` are optional sets of prop kinds to keep or skip.
        """
        found = []
        for cx in range(int(rect.left // LOOKUP_CELL) - 1, int(rect.right // LOOKUP_CELL) + 2):
            for cy in range(int(rect.top // LOOKUP_CELL) - 1, int(rect.bottom // LOOKUP_CELL) + 2):
                for prop in self._props.get((cx, cy), ()):
                    if only is not None and prop[2] not in only:
                        continue
                    if exclude is not None and prop[2] in exclude:
                        continue
                    found.append(prop)
        return found

    def obstacles_in_rect(self, rect):
        seen = {}
        for cx in range(int(rect.left // LOOKUP_CELL) - 1, int(rect.right // LOOKUP_CELL) + 2):
            for cy in range(int(rect.top // LOOKUP_CELL) - 1, int(rect.bottom // LOOKUP_CELL) + 2):
                for obstacle in self._obstacle_grid.get((cx, cy), ()):
                    seen[id(obstacle)] = obstacle
        return list(seen.values())

    def patches_in_rect(self, rect):
        seen = {}
        for cx in range(int(rect.left // LOOKUP_CELL) - 1, int(rect.right // LOOKUP_CELL) + 2):
            for cy in range(int(rect.top // LOOKUP_CELL) - 1, int(rect.bottom // LOOKUP_CELL) + 2):
                for patch in self._patch_grid.get((cx, cy), ()):
                    seen[id(patch)] = patch
        return list(seen.values())

    # ------------------------------------------------------------------
    # Collision and terrain queries (used every frame, so plain floats)
    # ------------------------------------------------------------------
    def resolve(self, x, y, radius):
        """Push a circle out of any rock. Returns (x, y, touched)."""
        touched = False
        cx, cy = int(x // LOOKUP_CELL), int(y // LOOKUP_CELL)
        for obstacle in self._obstacle_grid.get((cx, cy), ()):
            ox, oy = obstacle.pos.x, obstacle.pos.y
            dx, dy = x - ox, y - oy
            min_dist = obstacle.radius + radius
            dist_sq = dx * dx + dy * dy
            if dist_sq < min_dist * min_dist:
                if dist_sq < 0.0001:
                    dx, dy, dist_sq = 1.0, 0.0, 1.0
                dist = math.sqrt(dist_sq)
                x = ox + dx / dist * min_dist
                y = oy + dy / dist * min_dist
                touched = True
        return x, y, touched

    def terrain_at(self, x, y):
        """Terrain kind under a point ('lava', 'swamp', 'frost') or None."""
        for patch in self._patch_grid.get((int(x // LOOKUP_CELL), int(y // LOOKUP_CELL)), ()):
            pos = patch.pos
            dx, dy = x - pos.x, y - pos.y
            if dx * dx + dy * dy < patch.radius * patch.radius:
                return patch.kind
            if any((x - pos.x - bx) ** 2 + (y - pos.y - by) ** 2 < radius * radius
                   for bx, by, radius in patch.blobs):
                return patch.kind
        return None

    def is_free(self, pos, margin=0.0):
        """True if nothing solid or deadly (rock, lava) is at this point."""
        x, y = pos[0], pos[1]
        if not 0 <= x <= ARENA_SIZE or not 0 <= y <= ARENA_SIZE:
            return False
        for obstacle in self._obstacle_grid.get((int(x // LOOKUP_CELL), int(y // LOOKUP_CELL)), ()):
            reach = obstacle.radius + margin
            if (x - obstacle.pos.x) ** 2 + (y - obstacle.pos.y) ** 2 < reach * reach:
                return False
        return self.terrain_at(x, y) != "lava"

    def random_free_point(self, rng, around=None, min_dist=0.0, max_dist=None, margin=40.0, tries=60):
        for _ in range(tries):
            if around is None:
                point = Vector2(rng.uniform(150, ARENA_SIZE - 150), rng.uniform(150, ARENA_SIZE - 150))
            else:
                angle = rng.random() * math.tau
                dist = rng.uniform(min_dist, max_dist if max_dist is not None else min_dist + 400)
                point = Vector2(around) + Vector2(math.cos(angle), math.sin(angle)) * dist
                point.x = min(max(point.x, 150), ARENA_SIZE - 150)
                point.y = min(max(point.y, 150), ARENA_SIZE - 150)
            if self.is_free(point, margin) and self.terrain_at(point.x, point.y) is None:
                return point
        return Vector2(START)

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    @staticmethod
    def _register(grid, item, radius):
        x, y = item.pos.x, item.pos.y
        for cx in range(int((x - radius) // LOOKUP_CELL), int((x + radius) // LOOKUP_CELL) + 1):
            for cy in range(int((y - radius) // LOOKUP_CELL), int((y + radius) // LOOKUP_CELL) + 1):
                grid.setdefault((cx, cy), []).append(item)

    def _clear_of_patches(self, pos, radius, gap):
        for patch in self._patches:
            if (pos - patch.pos).length() < patch.radius + radius + gap:
                return False
        return True

    def _clear_of_obstacles(self, pos, radius, gap):
        for obstacle in self._obstacles:
            if (pos - obstacle.pos).length() < obstacle.radius + radius + gap:
                return False
        return True

    def _build_terrain(self, rng):
        for biome, kind, count in (("ember", "lava", 8), ("mire", "swamp", 8), ("frost", "frost", 8)):
            placed = tries = 0
            while placed < count and tries < 600:
                tries += 1
                pos = Vector2(rng.uniform(200, ARENA_SIZE - 200), rng.uniform(200, ARENA_SIZE - 200))
                if self.biome_id_at(pos.x, pos.y) != biome:
                    continue
                radius = rng.uniform(95, 190)
                if (pos - START).length() < START_SAFE_RADIUS + radius + 200:
                    continue
                if not self._clear_of_patches(pos, radius, 70):
                    continue
                blobs = tuple((rng.uniform(-0.45, 0.45) * radius, rng.uniform(-0.45, 0.45) * radius,
                               radius * rng.uniform(0.45, 0.7)) for _ in range(6))
                patch = TerrainPatch(pos, radius * 0.92, kind, blobs, rng.randrange(1 << 30))
                self._patches.append(patch)
                blob_extent = max(math.hypot(dx, dy) + blob_radius for dx, dy, blob_radius in blobs)
                self._register(self._patch_grid, patch, max(patch.radius, blob_extent))
                placed += 1

    def _try_obstacle(self, rng, pos, kind_hint=None):
        biome = self.biome_id_at(pos.x, pos.y)
        kind = kind_hint or rng.choice(OBSTACLE_KINDS[biome])
        low, high = OBSTACLE_RADIUS[kind]
        radius = rng.uniform(low, high)
        if not 100 < pos.x < ARENA_SIZE - 100 or not 100 < pos.y < ARENA_SIZE - 100:
            return None
        if (pos - START).length() < START_SAFE_RADIUS + radius:
            return None
        if not self._clear_of_patches(pos, radius, 24) or not self._clear_of_obstacles(pos, radius, 26):
            return None
        obstacle = Obstacle(Vector2(pos), radius, kind, rng.randrange(1 << 30))
        self._obstacles.append(obstacle)
        self._register(self._obstacle_grid, obstacle, radius + 70)   # margin: entities have a radius too
        return obstacle

    def _build_obstacles(self, rng):
        # a ring of ruined pillars around the start plaza
        for i in range(8):
            angle = math.tau * i / 8 + 0.2
            self._try_obstacle(rng, START + Vector2(math.cos(angle), math.sin(angle)) * 520, "pillar")
        # clusters (landmarks) and lone rocks in every outer biome
        for biome in OUTER_CENTERS:
            clusters = 0
            for _ in range(500):
                if clusters >= (9 if biome == "stone" else 6):
                    break
                center = Vector2(rng.uniform(200, ARENA_SIZE - 200), rng.uniform(200, ARENA_SIZE - 200))
                if self.biome_id_at(center.x, center.y) != biome:
                    continue
                members = 0
                for _ in range(14):
                    offset = Vector2(rng.uniform(-150, 150), rng.uniform(-150, 150))
                    if self._try_obstacle(rng, center + offset):
                        members += 1
                    if members >= rng.randint(3, 6):
                        break
                if members:
                    clusters += 1
            singles = 0
            for _ in range(600):
                if singles >= 16:
                    break
                pos = Vector2(rng.uniform(150, ARENA_SIZE - 150), rng.uniform(150, ARENA_SIZE - 150))
                if self.biome_id_at(pos.x, pos.y) == biome and self._try_obstacle(rng, pos):
                    singles += 1

    def _build_props(self, rng):
        for _ in range(1300):
            x, y = rng.uniform(40, ARENA_SIZE - 40), rng.uniform(40, ARENA_SIZE - 40)
            biome = self.biome_id_at(x, y)
            pos = Vector2(x, y)
            if not self._clear_of_obstacles(pos, 0, 6) or self.terrain_at(x, y):
                continue
            prop = (x, y, rng.choice(PROP_KINDS[biome]), rng.randrange(1 << 20))
            self._props.setdefault((int(x // LOOKUP_CELL), int(y // LOOKUP_CELL)), []).append(prop)
