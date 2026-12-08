"""Draws the World. Reads game objects, never changes them.

Rendering is kept completely separate from the combat logic: the logic
classes only expose read-only properties (pos, radius, kind, statuses...)
and this module decides what they look like. Every visual is procedural.
"""
import math
import random

import pygame
from pygame.math import Vector2

from arena import BIOMES, CELL, GRID
from gfx import (blit_glow, blit_alpha_circle, scale_color, lerp_color, regular_polygon)
from settings import (ARENA_SIZE, DARK, ACCENT, WHITE, ELEMENT_COLORS, STATUS_COLORS,
                      SCREEN_W, SCREEN_H, FIRE, ICE)

EDGE_COLOR = (90, 60, 140)
DYNAMIC_PROPS = frozenset({"mushroom", "glow_stone"})     # animated: drawn every frame


class Camera:
    def __init__(self, width=SCREEN_W, height=SCREEN_H):
        self._size = Vector2(width, height)
        self._center = Vector2()
        self._shake = 0.0
        self._shake_offset = Vector2()
        self._shake_enabled = True
        self._rng = random.Random()

    @property
    def offset(self):
        top_left = self._center - self._size / 2 + self._shake_offset
        return (top_left.x, top_left.y)

    @property
    def view_rect(self):
        ox, oy = self.offset
        return pygame.Rect(int(ox) - 80, int(oy) - 80, int(self._size.x) + 160, int(self._size.y) + 160)

    def set_shake_enabled(self, enabled):
        self._shake_enabled = bool(enabled)

    def snap(self, target):
        self._center = Vector2(target)

    def follow(self, target, dt):
        self._center += (Vector2(target) - self._center) * min(1.0, 9.0 * dt)

    def shake(self, amount):
        if self._shake_enabled:
            self._shake = min(16.0, max(self._shake, float(amount)))

    def update(self, dt):
        if self._shake > 0.1:
            self._shake_offset = Vector2(self._rng.uniform(-1, 1), self._rng.uniform(-1, 1)) * self._shake
            self._shake *= max(0.0, 1.0 - 9.0 * dt)
        else:
            self._shake = 0.0
            self._shake_offset = Vector2()

    def to_screen(self, pos):
        ox, oy = self.offset
        return (pos[0] - ox, pos[1] - oy)


# --------------------------------------------------------------------------
# Floor tiles: every biome has its own look (4 variants each, drawn once)
# --------------------------------------------------------------------------
def _poly_line(surface, color, rng, start, steps, step_len, width=1):
    x, y = start
    angle = rng.uniform(0, math.tau)
    points = [(x, y)]
    for _ in range(steps):
        angle += rng.uniform(-0.9, 0.9)
        x += math.cos(angle) * step_len
        y += math.sin(angle) * step_len
        points.append((x, y))
    pygame.draw.lines(surface, color, False, points, width)


def _decorate_tile(surface, biome_id, rng, floor):
    size = CELL
    if biome_id == "plaza":
        edge = scale_color(floor, 1.35)
        pygame.draw.rect(surface, edge, (0, 0, size, size), 1)
        for _ in range(3):
            x, y = rng.randint(10, size - 10), rng.randint(10, size - 10)
            pygame.draw.circle(surface, scale_color(floor, 1.25), (x, y), rng.randint(3, 9), 1)
        if rng.random() < 0.4:
            _poly_line(surface, scale_color(floor, 0.7), rng, (rng.randint(5, 95), rng.randint(5, 95)), 4, 12)
    elif biome_id == "ember":
        for _ in range(2):
            start = (rng.randint(8, 92), rng.randint(8, 92))
            _poly_line(surface, (20, 10, 12), rng, start, 4, 13, 3)
            if rng.random() < 0.5:
                _poly_line(surface, (150, 55, 25), rng, start, 3, 11, 1)
        for _ in range(26):
            surface.set_at((rng.randint(1, size - 2), rng.randint(1, size - 2)), scale_color(floor, rng.uniform(0.6, 1.5)))
    elif biome_id == "frost":
        for _ in range(2):
            _poly_line(surface, (150, 190, 215), rng, (rng.randint(8, 92), rng.randint(8, 92)), 3, 14, 1)
        if rng.random() < 0.6:
            pygame.draw.ellipse(surface, scale_color(floor, 1.18),
                                (rng.randint(5, 50), rng.randint(5, 50), rng.randint(30, 50), rng.randint(18, 30)))
        for _ in range(18):
            surface.set_at((rng.randint(1, size - 2), rng.randint(1, size - 2)), (230, 245, 255))
    elif biome_id == "mire":
        for _ in range(2):
            rect = pygame.Rect(rng.randint(4, 60), rng.randint(4, 66), rng.randint(20, 36), rng.randint(10, 20))
            pygame.draw.ellipse(surface, scale_color(floor, 0.72), rect)
            pygame.draw.ellipse(surface, scale_color(floor, 1.3), rect, 1)
        for _ in range(5):
            x, y = rng.randint(6, 94), rng.randint(10, 94)
            pygame.draw.line(surface, (40, 100, 70), (x, y), (x + rng.randint(-3, 3), y - rng.randint(5, 9)), 1)
    else:   # stone
        for _ in range(7):
            x, y = rng.randint(4, 96), rng.randint(4, 96)
            pygame.draw.ellipse(surface, scale_color(floor, rng.uniform(0.7, 1.4)), (x, y, rng.randint(3, 8), rng.randint(2, 6)))
        if rng.random() < 0.6:
            _poly_line(surface, scale_color(floor, 0.62), rng, (rng.randint(8, 92), rng.randint(8, 92)), 4, 12)


def _make_floor_tiles():
    tiles = {}
    for biome_id, biome in BIOMES.items():
        variants = []
        for variant in range(4):
            rng = random.Random(f"{biome_id}-{variant}")
            surface = pygame.Surface((CELL, CELL))
            surface.fill(scale_color(biome.floor, rng.uniform(0.94, 1.08)))
            _decorate_tile(surface, biome_id, rng, biome.floor)
            variants.append(surface)
        tiles[biome_id] = variants
    return tiles


class WorldRenderer:
    def __init__(self):
        self._tiles = _make_floor_tiles()
        self._time = 0.0
        self._arena = None
        self._cells = {}
        self._cell_blobs = {}

    # ------------------------------------------------------------------
    def _prepare(self, arena):
        """Soft transition blobs where two biomes meet (so borders do not look like squares).

        Blobs and static props are baked into per-cell surfaces the first time a cell is seen,
        so drawing the floor is just one blit per cell.
        """
        self._arena = arena
        self._cells = {}
        rng = random.Random(5)
        self._cell_blobs = {}
        for cx in range(GRID):
            for cy in range(GRID):
                biome = arena.cell_biome(cx, cy)
                for nx, ny in ((cx + 1, cy), (cx, cy + 1)):
                    if nx >= GRID or ny >= GRID:
                        continue
                    other = arena.cell_biome(nx, ny)
                    if other.biome_id == biome.biome_id:
                        continue
                    for k in range(3):
                        # a point on the shared edge, then a blob of each biome overlapping the other side
                        if nx != cx:
                            ex, ey = (cx + 1) * CELL, cy * CELL + rng.uniform(8, CELL - 8)
                        else:
                            ex, ey = cx * CELL + rng.uniform(8, CELL - 8), (cy + 1) * CELL
                        radius = rng.uniform(16, 32)
                        for source, sign in ((biome, 1), (other, -1)):
                            bx = ex + (rng.uniform(4, 22) * sign if nx != cx else rng.uniform(-14, 14))
                            by = ey + (rng.uniform(4, 22) * sign if ny != cy else rng.uniform(-14, 14))
                            for ccx in range(max(0, int((bx - radius) // CELL)), min(GRID - 1, int((bx + radius) // CELL)) + 1):
                                for ccy in range(max(0, int((by - radius) // CELL)), min(GRID - 1, int((by + radius) // CELL)) + 1):
                                    self._cell_blobs.setdefault((ccx, ccy), []).append((bx, by, radius, source.floor))

    def _cell_surface(self, arena, cx, cy):
        cached = self._cells.get((cx, cy))
        if cached is not None:
            return cached
        variants = self._tiles[arena.cell_biome(cx, cy).biome_id]
        base = variants[(cx * 7 + cy * 13) % len(variants)]
        blobs = self._cell_blobs.get((cx, cy))
        area = pygame.Rect(cx * CELL - 16, cy * CELL - 16, CELL + 32, CELL + 32)
        props = [p for p in arena.props_in_rect(area, exclude=DYNAMIC_PROPS) if area.collidepoint(p[0], p[1])]
        if not blobs and not props:
            surface = base
        else:
            surface = base.copy()
            for bx, by, radius, color in blobs or ():
                blit_alpha_circle(surface, (bx - cx * CELL, by - cy * CELL), radius, color, 150)
            for px, py, kind, seed in props:
                self._draw_prop(surface, px - cx * CELL, py - cy * CELL, kind, seed, 0.0)
        if len(self._cells) > 1100:
            self._cells.clear()
        self._cells[(cx, cy)] = surface
        return surface

    def draw(self, surface, world, camera, effects, dt):
        self._time += dt
        arena = world.arena
        if arena is not self._arena:
            self._prepare(arena)
        ox, oy = camera.offset
        view = camera.view_rect
        self._draw_floor(surface, world, ox, oy, view)
        self._draw_terrain(surface, arena, ox, oy, view)
        self._draw_props(surface, arena, ox, oy, view)
        self._draw_pickups(surface, world, ox, oy, view)
        self._draw_pois(surface, world, ox, oy, view)
        self._draw_zones(surface, world, ox, oy, "under")
        self._draw_obstacles(surface, arena, ox, oy, view)
        self._draw_enemies(surface, world, ox, oy, view)
        self._draw_player(surface, world.player, ox, oy)
        self._draw_projectiles(surface, world, ox, oy, view)
        self._draw_zones(surface, world, ox, oy, "over")
        effects.draw_world_effects(surface, camera)

    # ------------------------------------------------------------------
    # Floor, terrain, props, rocks
    # ------------------------------------------------------------------
    def _draw_floor(self, surface, world, ox, oy, view):
        surface.fill(DARK)
        arena = world.arena
        first_x, last_x = max(0, int(ox // CELL)), min(GRID - 1, int((ox + SCREEN_W) // CELL))
        first_y, last_y = max(0, int(oy // CELL)), min(GRID - 1, int((oy + SCREEN_H) // CELL))
        for cx in range(first_x, last_x + 1):
            for cy in range(first_y, last_y + 1):
                surface.blit(self._cell_surface(arena, cx, cy), (cx * CELL - ox, cy * CELL - oy))
        # start plaza rune circle
        center = (ARENA_SIZE / 2 - ox, ARENA_SIZE / 2 - oy)
        if -400 < center[0] < SCREEN_W + 400 and -400 < center[1] < SCREEN_H + 400:
            self._draw_plaza_rune(surface, center)
        arena_rect = pygame.Rect(int(-ox), int(-oy), ARENA_SIZE, ARENA_SIZE)
        pulse = 0.75 + 0.25 * math.sin(self._time * 2)
        pygame.draw.rect(surface, scale_color(EDGE_COLOR, pulse), arena_rect, 6)
        pygame.draw.rect(surface, scale_color(EDGE_COLOR, 0.5), arena_rect.inflate(18, 18), 2)

    def _draw_plaza_rune(self, surface, center):
        t = self._time
        color = (120, 90, 200)
        for radius, width, speed in ((330, 3, 0.05), (250, 2, -0.08), (120, 2, 0.12)):
            pygame.draw.circle(surface, scale_color(color, 0.55), (int(center[0]), int(center[1])), radius, width)
            for i in range(12):
                angle = t * speed + i * math.tau / 12
                px, py = center[0] + math.cos(angle) * radius, center[1] + math.sin(angle) * radius
                pygame.draw.circle(surface, scale_color(color, 0.9), (int(px), int(py)), 4)
        for i in range(6):                       # hexagram
            a1 = i * math.tau / 6 + t * 0.03
            a2 = a1 + math.tau / 3
            pygame.draw.line(surface, scale_color(color, 0.5),
                             (center[0] + math.cos(a1) * 250, center[1] + math.sin(a1) * 250),
                             (center[0] + math.cos(a2) * 250, center[1] + math.sin(a2) * 250), 2)
        blit_glow(surface, center, 160, (50, 36, 90))

    def _draw_terrain(self, surface, arena, ox, oy, view):
        t = self._time
        for patch in arena.patches_in_rect(view):
            x, y = patch.pos.x - ox, patch.pos.y - oy
            if x < -300 or y < -300 or x > SCREEN_W + 300 or y > SCREEN_H + 300:
                continue
            kind = patch.kind
            if kind == "lava":
                edge, base, hot = (24, 8, 8), (70, 16, 10), (255, 120, 30)
            elif kind == "swamp":
                edge, base, hot = (14, 40, 34), (24, 74, 62), (110, 200, 150)
            else:
                edge, base, hot = (120, 175, 205), (175, 220, 240), (240, 252, 255)
            for dx, dy, r in patch.blobs:
                pygame.draw.circle(surface, edge, (int(x + dx), int(y + dy)), int(r + 7))
            pygame.draw.circle(surface, edge, (int(x), int(y)), int(patch.radius * 0.55 + 7))
            for dx, dy, r in patch.blobs:
                pygame.draw.circle(surface, base, (int(x + dx), int(y + dy)), int(r))
            pygame.draw.circle(surface, base, (int(x), int(y)), int(patch.radius * 0.55))
            rng = random.Random(patch.seed)
            if kind == "lava":
                blit_glow(surface, (x, y), patch.radius * 1.5, (110, 36, 10))
                for i, (dx, dy, r) in enumerate(patch.blobs):
                    pulse = 0.5 + 0.5 * math.sin(t * 2.2 + i * 1.3)
                    pygame.draw.circle(surface, lerp_color((150, 40, 14), hot, pulse),
                                       (int(x + dx), int(y + dy)), int(r * (0.55 + 0.15 * pulse)))
                for i in range(5):                # rising bubbles
                    phase = (t * 0.6 + i * 0.37 + rng.random()) % 1.0
                    bx = x + rng.uniform(-0.5, 0.5) * patch.radius
                    by = y + rng.uniform(-0.4, 0.4) * patch.radius - phase * 14
                    pygame.draw.circle(surface, (255, 210, 120), (int(bx), int(by)), max(1, int(3 * (1 - phase))))
            elif kind == "swamp":
                for i in range(4):
                    phase = (t * 0.35 + i * 0.25 + rng.random()) % 1.0
                    rx = x + rng.uniform(-0.5, 0.5) * patch.radius
                    ry = y + rng.uniform(-0.4, 0.4) * patch.radius
                    pygame.draw.ellipse(surface, lerp_color(base, hot, 1 - phase),
                                        (rx - 22 * phase, ry - 9 * phase, 44 * phase, 18 * phase), 1)
                for i in range(4):                # lily pads
                    px = x + rng.uniform(-0.55, 0.55) * patch.radius
                    py = y + rng.uniform(-0.45, 0.45) * patch.radius
                    pygame.draw.ellipse(surface, (50, 130, 70), (px - 10, py - 6, 20, 12))
                    pygame.draw.line(surface, (24, 74, 62), (px, py), (px + 9, py - 3), 2)
            else:
                for i in range(5):
                    start = (x + rng.uniform(-0.5, 0.5) * patch.radius, y + rng.uniform(-0.4, 0.4) * patch.radius)
                    end = (start[0] + rng.uniform(-30, 30), start[1] + rng.uniform(-24, 24))
                    pygame.draw.line(surface, (225, 245, 255), start, end, 1)
                for i in range(6):
                    if int(t * 3 + i * 1.7) % 3 == 0:
                        sx = x + rng.uniform(-0.6, 0.6) * patch.radius
                        sy = y + rng.uniform(-0.5, 0.5) * patch.radius
                        pygame.draw.line(surface, WHITE, (sx - 4, sy), (sx + 4, sy), 1)
                        pygame.draw.line(surface, WHITE, (sx, sy - 4), (sx, sy + 4), 1)

    def _draw_props(self, surface, arena, ox, oy, view):
        """Only the animated props (glowing mushrooms and stones); the rest is baked into the floor."""
        t = self._time
        for px, py, kind, seed in arena.props_in_rect(view, only=DYNAMIC_PROPS):
            x, y = px - ox, py - oy
            if -20 < x < SCREEN_W + 20 and -20 < y < SCREEN_H + 20:
                self._draw_prop(surface, x, y, kind, seed, t)

    def _draw_prop(self, surface, x, y, kind, seed, t):
        if True:
            v = seed % 7
            if kind == "ash":
                pygame.draw.ellipse(surface, (26, 16, 18), (x - 6 - v, y - 3, 12 + v * 2, 6))
            elif kind == "ember_crack":
                pygame.draw.line(surface, (200, 70, 25), (x, y), (x + 8 + v, y + 3), 1)
                pygame.draw.line(surface, (120, 40, 20), (x + 8 + v, y + 3), (x + 12 + v, y - 3), 1)
            elif kind == "bones":
                pygame.draw.line(surface, (200, 195, 180), (x - 6, y - 3), (x + 6, y + 3), 2)
                pygame.draw.line(surface, (200, 195, 180), (x - 5, y + 3), (x + 5, y - 3), 2)
                pygame.draw.circle(surface, (215, 210, 195), (int(x), int(y)), 3)
            elif kind == "ice_shard":
                pygame.draw.polygon(surface, (190, 230, 250), [(x - 3, y + 4), (x, y - 8 - v), (x + 3, y + 4)])
            elif kind == "snow_tuft":
                for k in range(3):
                    pygame.draw.circle(surface, (235, 245, 255), (int(x + (k - 1) * 5), int(y + (k % 2) * 2)), 3)
            elif kind == "pebbles":
                for k in range(3):
                    pygame.draw.circle(surface, (96 + v * 4, 94 + v * 4, 104 + v * 3),
                                       (int(x + k * 5 - 5), int(y + (k * 3 + v) % 5)), 2 + k % 2)
            elif kind == "reeds":
                for k in range(3):
                    sway = math.sin(t * 1.5 + v + k) * 2
                    pygame.draw.line(surface, (60, 140, 90), (x + (k - 1) * 4, y + 5),
                                     (x + (k - 1) * 4 + sway, y - 9 - k * 2), 2)
            elif kind == "mushroom":
                blit_glow(surface, (x, y), 14, (30, 90, 80))
                pygame.draw.circle(surface, (90, 220, 190), (int(x), int(y)), 4)
                pygame.draw.line(surface, (210, 230, 210), (x, y + 1), (x, y + 6), 2)
            elif kind == "dry_grass":
                for k in range(4):
                    pygame.draw.line(surface, (150, 130, 80), (x + (k - 2) * 3, y + 4),
                                     (x + (k - 2) * 4, y - 6 - k % 2 * 3), 1)
            elif kind == "glow_stone":
                pulse = 0.6 + 0.4 * math.sin(t * 2 + v)
                blit_glow(surface, (x, y), 18, scale_color((120, 90, 220), pulse))
                pygame.draw.circle(surface, (170, 140, 255), (int(x), int(y)), 3)

    def _draw_obstacles(self, surface, arena, ox, oy, view):
        t = self._time
        for obstacle in arena.obstacles_in_rect(view):
            x, y = obstacle.pos.x - ox, obstacle.pos.y - oy
            r = obstacle.radius
            if x < -r - 80 or y < -r - 80 or x > SCREEN_W + r + 80 or y > SCREEN_H + r + 80:
                continue
            rng = random.Random(obstacle.seed)
            kind = obstacle.kind
            pygame.draw.ellipse(surface, (6, 6, 12), (x - r * 1.05, y + r * 0.25, r * 2.1, r * 1.0))
            if kind in ("rock", "snow_rock", "obsidian"):
                n = 9
                pts = [(x + math.cos(i * math.tau / n) * r * rng.uniform(0.82, 1.08),
                        y + math.sin(i * math.tau / n) * r * rng.uniform(0.78, 1.0)) for i in range(n)]
                if kind == "rock":
                    body, edge, light = (104, 98, 104), (56, 52, 60), (150, 144, 150)
                elif kind == "snow_rock":
                    body, edge, light = (150, 165, 185), (80, 95, 120), (240, 248, 255)
                else:
                    body, edge, light = (30, 24, 44), (12, 8, 20), (120, 90, 180)
                pygame.draw.polygon(surface, body, pts)
                pygame.draw.polygon(surface, edge, pts, 3)
                top = [(x + (px - x) * 0.55 - r * 0.1, y + (py - y) * 0.55 - r * 0.18) for px, py in pts]
                pygame.draw.polygon(surface, light if kind != "snow_rock" else (225, 238, 250), top)
                pygame.draw.polygon(surface, scale_color(light, 0.7), top, 1)
                if kind == "obsidian":
                    blit_glow(surface, (x, y), r * 1.4, (50, 24, 70))
            elif kind == "basalt":
                blit_glow(surface, (x, y), r * 1.8, (90, 30, 10))
                for i, (dx, dy, k) in enumerate(((-0.45, 0.2, 0.62), (0.4, 0.3, 0.6), (0.0, -0.3, 0.7))):
                    cx, cy = x + dx * r, y + dy * r
                    pts = regular_polygon((cx, cy), r * k, 6, 0.5)
                    pygame.draw.polygon(surface, (40, 34, 42), pts)
                    pygame.draw.polygon(surface, (255, 110, 40) if (i + int(t * 2)) % 3 else (180, 70, 30), pts, 2)
                    pygame.draw.polygon(surface, (62, 54, 64), regular_polygon((cx, cy - 3), r * k * 0.7, 6, 0.5))
            elif kind == "ice_spire":
                blit_glow(surface, (x, y), r * 1.6, (50, 100, 130))
                for dx, h, w in ((-0.55, 1.2, 0.45), (0.5, 1.0, 0.4), (0, 1.8, 0.55)):
                    pts = [(x + dx * r - w * r, y + r * 0.35), (x + dx * r, y + r * 0.35 - h * r * 1.5),
                           (x + dx * r + w * r, y + r * 0.35)]
                    pygame.draw.polygon(surface, (170, 225, 245), pts)
                    pygame.draw.polygon(surface, (235, 250, 255), pts, 2)
                    pygame.draw.line(surface, WHITE, (pts[1][0], pts[1][1] + 4), (pts[0][0] + 6, pts[0][1] - 6), 1)
            elif kind == "dead_tree":
                pygame.draw.circle(surface, (56, 40, 34), (int(x), int(y)), int(r * 0.55))
                for i in range(6):
                    angle = i * math.tau / 6 + rng.uniform(-0.3, 0.3)
                    length = r * rng.uniform(1.3, 1.9)
                    end = (x + math.cos(angle) * length, y + math.sin(angle) * length * 0.8)
                    pygame.draw.line(surface, (70, 52, 42), (x, y), end, 5)
                    for sign in (-1, 1):
                        twig = (end[0] + math.cos(angle + sign * 0.7) * r * 0.5, end[1] + math.sin(angle + sign * 0.7) * r * 0.5)
                        pygame.draw.line(surface, (70, 52, 42), end, twig, 2)
                pygame.draw.circle(surface, (36, 26, 24), (int(x), int(y)), int(r * 0.3))
            elif kind == "giant_mushroom":
                pygame.draw.rect(surface, (205, 220, 200), (x - r * 0.18, y - r * 0.1, r * 0.36, r * 0.8))
                pulse = 0.6 + 0.4 * math.sin(t * 1.8 + obstacle.seed % 5)
                blit_glow(surface, (x, y - r * 0.4), r * 2.0, scale_color((40, 150, 120), pulse))
                cap = pygame.Rect(x - r * 1.05, y - r * 1.05, r * 2.1, r * 1.35)
                pygame.draw.ellipse(surface, (50, 160, 140), cap)
                pygame.draw.ellipse(surface, (140, 240, 210), cap, 3)
                for i in range(5):
                    sx = x + rng.uniform(-0.7, 0.7) * r
                    sy = y - r * 0.5 + rng.uniform(-0.3, 0.3) * r
                    pygame.draw.circle(surface, (210, 255, 235), (int(sx), int(sy)), max(2, int(r * 0.1)))
            elif kind == "pillar":
                glow = 0.5 + 0.5 * math.sin(t * 1.5 + obstacle.seed % 9)
                base = regular_polygon((x, y), r * 1.05, 8, 0.39)
                pygame.draw.polygon(surface, (58, 54, 74), base)
                pygame.draw.polygon(surface, (22, 20, 32), base, 3)
                top = regular_polygon((x, y - r * 0.12), r * 0.8, 8, 0.39)
                pygame.draw.polygon(surface, (112, 108, 136), top)
                pygame.draw.polygon(surface, (160, 156, 186), top, 2)
                for k in range(8):                # fluting: grooves running along the column
                    angle = 0.39 + k * math.tau / 8
                    pygame.draw.line(surface, (80, 76, 100), (x + math.cos(angle) * r * 0.25, y - r * 0.12 + math.sin(angle) * r * 0.25),
                                     (x + math.cos(angle) * r * 0.78, y - r * 0.12 + math.sin(angle) * r * 0.78), 1)
                blit_glow(surface, (x, y - r * 0.12), r * 1.1, scale_color((120, 90, 230), 0.4 + 0.5 * glow))
                pygame.draw.circle(surface, (210, 190, 255), (int(x), int(y - r * 0.12)), max(3, int(r * 0.16)))
                for k in range(3):                # rubble from the broken top
                    angle = obstacle.seed % 6 + k * 2.1
                    pygame.draw.circle(surface, (84, 80, 98), (int(x + math.cos(angle) * r * 1.2), int(y + r * 0.35 + math.sin(angle) * r * 0.5)), 4)
            elif kind == "crystal":
                pulse = 0.65 + 0.35 * math.sin(t * 2 + obstacle.seed % 7)
                blit_glow(surface, (x, y), r * 2.0, scale_color((110, 90, 220), pulse))
                for dx, h, w, color in ((-0.5, 1.1, 0.4, (130, 100, 255)), (0.5, 0.9, 0.36, (100, 190, 255)),
                                        (0, 1.6, 0.5, (170, 140, 255))):
                    pts = [(x + dx * r - w * r, y + r * 0.35), (x + dx * r - w * r * 0.4, y + r * 0.35 - h * r * 1.2),
                           (x + dx * r + w * r * 0.4, y + r * 0.35 - h * r * 1.2 - 6), (x + dx * r + w * r, y + r * 0.35)]
                    pygame.draw.polygon(surface, color, pts)
                    pygame.draw.polygon(surface, (235, 230, 255), pts, 2)

    # ------------------------------------------------------------------
    # Pickups and points of interest
    # ------------------------------------------------------------------
    def _draw_pickups(self, surface, world, ox, oy, view):
        t = self._time
        for pickup in world.pickups:
            pos = pickup.pos
            if not view.collidepoint(pos):
                continue
            x, y = pos.x - ox, pos.y - oy
            kind = pickup.kind
            if kind == "xp":
                r = pickup.radius
                bob = math.sin(t * 4 + pos.x * 0.05) * 2
                pts = [(x, y - r * 1.3 + bob), (x + r, y + bob), (x, y + r * 1.3 + bob), (x - r, y + bob)]
                if r >= 7:
                    blit_glow(surface, (x, y), r * 3, scale_color(pickup.color, 0.6))
                pygame.draw.polygon(surface, pickup.color, pts)
                pygame.draw.polygon(surface, WHITE, pts, 1)
            elif kind == "heal":
                blit_glow(surface, (x, y), 26, (140, 40, 60))
                pygame.draw.circle(surface, pickup.color, (int(x - 4), int(y - 2)), 6)
                pygame.draw.circle(surface, pickup.color, (int(x + 4), int(y - 2)), 6)
                pygame.draw.polygon(surface, pickup.color, [(x - 10, y), (x + 10, y), (x, y + 11)])
            elif kind == "magnet":
                blit_glow(surface, (x, y), 28, (60, 60, 120))
                pygame.draw.arc(surface, (230, 80, 90), (x - 10, y - 10, 20, 20), 0, math.pi, 5)
                pygame.draw.rect(surface, (230, 80, 90), (x - 10, y - 1, 5, 9))
                pygame.draw.rect(surface, (230, 80, 90), (x + 5, y - 1, 5, 9))
                pygame.draw.rect(surface, WHITE, (x - 10, y + 6, 5, 3))
                pygame.draw.rect(surface, WHITE, (x + 5, y + 6, 5, 3))
            elif kind == "core":
                blit_glow(surface, (x, y), 70 + 10 * math.sin(t * 5), (160, 120, 40))
                star = []
                for i in range(10):
                    radius = 20 if i % 2 == 0 else 9
                    angle = t * 2 + i * math.tau / 10
                    star.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
                pygame.draw.polygon(surface, pickup.color, star)
                pygame.draw.polygon(surface, WHITE, star, 2)

    def _draw_pois(self, surface, world, ox, oy, view):
        t = self._time
        for poi in world.pois:
            pos = poi.pos
            if not view.inflate(260, 260).collidepoint(pos):
                continue
            x, y = pos.x - ox, pos.y - oy
            if poi.kind == "shrine":
                self._draw_shrine(surface, poi, x, y, t)
            else:
                self._draw_chest(surface, poi, x, y, t)

    def _draw_shrine(self, surface, shrine, x, y, t):
        r = shrine.radius
        ready = shrine.active
        color = shrine.color if ready else (90, 90, 110)
        blit_alpha_circle(surface, (x, y), r, color, 34 if ready else 18)
        pygame.draw.circle(surface, scale_color(color, 0.9), (int(x), int(y)), int(r), 3)
        for i in range(8):                      # rotating glyphs on the ring
            angle = t * (0.6 if ready else 0.1) + i * math.tau / 8
            px, py = x + math.cos(angle) * r * 0.82, y + math.sin(angle) * r * 0.82
            pygame.draw.polygon(surface, color, regular_polygon((px, py), 6, 3, angle))
        pygame.draw.polygon(surface, scale_color(color, 0.7), regular_polygon((x, y), r * 0.5, 6, t * 0.3), 2)
        # stone pedestal
        pygame.draw.circle(surface, (70, 66, 86), (int(x), int(y)), 20)
        pygame.draw.circle(surface, (110, 106, 130), (int(x), int(y)), 20, 3)
        if ready:
            bob = math.sin(t * 2.5) * 4
            blit_glow(surface, (x, y - 28 + bob), 46, scale_color(color, 0.9))
            pygame.draw.circle(surface, WHITE, (int(x), int(y - 28 + bob)), 6)
            pygame.draw.circle(surface, color, (int(x), int(y - 28 + bob)), 9, 2)
            for i in range(3):                  # light beam
                length = 70 + 30 * math.sin(t * 2 + i)
                pygame.draw.line(surface, scale_color(color, 0.5), (x + (i - 1) * 8, y - 20), (x + (i - 1) * 8, y - 20 - length), 2)
        if shrine.progress > 0:
            rect = pygame.Rect(0, 0, r * 2 + 14, r * 2 + 14)
            rect.center = (x, y)
            end = -math.pi / 2 + shrine.progress * math.tau
            pygame.draw.arc(surface, WHITE, rect, -math.pi / 2, end, 6)
            blit_glow(surface, (x, y), r * 1.2, scale_color(color, 0.5 + 0.5 * shrine.progress))
        elif not ready:
            rect = pygame.Rect(0, 0, r * 2 + 14, r * 2 + 14)
            rect.center = (x, y)
            pygame.draw.arc(surface, (120, 120, 150), rect, -math.pi / 2,
                            -math.pi / 2 + (1 - shrine.cooldown_ratio) * math.tau, 3)

    def _draw_chest(self, surface, chest, x, y, t):
        pygame.draw.ellipse(surface, (6, 6, 12), (x - 28, y + 6, 56, 20))
        open_ratio = min(1.0, chest.open_age / 0.3) if chest.opened else 0.0
        gold = (255, 200, 70)
        pulse = 0.6 + 0.4 * math.sin(t * 3)
        blit_glow(surface, (x, y), 70 + 20 * pulse, scale_color((150, 100, 20), pulse))
        pygame.draw.rect(surface, (110, 66, 36), (x - 22, y - 8, 44, 24), border_radius=4)
        pygame.draw.rect(surface, gold, (x - 22, y - 8, 44, 24), 2, border_radius=4)
        pygame.draw.rect(surface, gold, (x - 4, y - 4, 8, 14))
        lid_lift = open_ratio * 16
        lid = pygame.Rect(x - 22, y - 22 - lid_lift, 44, 16)
        pygame.draw.rect(surface, (130, 80, 44), lid, border_radius=7)
        pygame.draw.rect(surface, gold, lid, 2, border_radius=7)
        if chest.opened:
            blit_glow(surface, (x, y - 10), 90, (255, 220, 120))
            for i in range(5):
                angle = -math.pi / 2 + (i - 2) * 0.25
                pygame.draw.line(surface, (255, 235, 150), (x, y - 12),
                                 (x + math.cos(angle) * 90, y - 12 + math.sin(angle) * 90), 3)

    # ------------------------------------------------------------------
    # Enemies
    # ------------------------------------------------------------------
    def _enemy_color(self, enemy):
        color = enemy.color
        if enemy.has_status("frozen"):
            return lerp_color(color, (190, 240, 255), 0.75)
        if enemy.has_status("wet"):
            color = lerp_color(color, (70, 130, 255), 0.35)
        if enemy.has_status("burning") and int(self._time * 12) % 2 == 0:
            color = lerp_color(color, (255, 140, 40), 0.35)
        return color

    def _draw_telegraph(self, surface, enemy, ox, oy):
        line = enemy.telegraph_line()
        if line is None:
            return
        (sx, sy), (ex, ey) = line
        sx, sy, ex, ey = sx - ox, sy - oy, ex - ox, ey - oy
        progress = enemy.telegraph_progress
        if enemy.kind == "lancer":
            width = int(enemy.radius * 2)
        elif enemy.is_boss:
            width = int(enemy.radius * 1.8)
        else:
            width = 4
        blink = 0.6 + 0.4 * math.sin(self._time * (14 + 22 * progress))
        pygame.draw.line(surface, scale_color((120, 20, 30), 0.5 + progress * 0.5), (sx, sy), (ex, ey), width)
        pygame.draw.line(surface, lerp_color((255, 90, 90), WHITE, blink * progress), (sx, sy), (ex, ey),
                         2 if width > 6 else 3)
        pygame.draw.circle(surface, (255, 90, 90), (int(ex), int(ey)), max(4, width // 2), 2)

    def _draw_enemies(self, surface, world, ox, oy, view):
        t = self._time
        player_pos = world.player.pos
        for enemy in world.enemies:
            pos = enemy.pos
            if not view.collidepoint(pos) and not enemy.is_boss:
                continue
            x, y = pos.x - ox, pos.y - oy
            r = enemy.radius
            if enemy.hidden:
                self._draw_mound(surface, enemy, x, y)
                continue
            self._draw_telegraph(surface, enemy, ox, oy)
            pygame.draw.ellipse(surface, (6, 6, 14), (x - r, y + r * 0.5, r * 2, r * 0.8))
            color = (255, 255, 255) if enemy.flash > 0 else self._enemy_color(enemy)
            outline = scale_color(color, 0.55)
            shape = enemy.shape
            facing = enemy.facing
            if shape == "circle":
                pygame.draw.circle(surface, color, (int(x), int(y)), r)
                pygame.draw.circle(surface, outline, (int(x), int(y)), r, 2)
                self._eyes(surface, x, y, facing, r)
            elif shape == "triangle":
                tip = (x + facing.x * r * 1.4, y + facing.y * r * 1.4)
                side = Vector2(-facing.y, facing.x) * r
                back = (x - facing.x * r, y - facing.y * r)
                pts = [tip, (back[0] + side.x, back[1] + side.y), (back[0] - side.x, back[1] - side.y)]
                pygame.draw.polygon(surface, color, pts)
                pygame.draw.polygon(surface, outline, pts, 2)
            elif shape == "square":
                pts = regular_polygon((x, y), r * 1.25, 4, enemy.age * 0.6 + math.pi / 4)
                pygame.draw.polygon(surface, color, pts)
                pygame.draw.polygon(surface, outline, pts, 3)
                inner = regular_polygon((x, y), r * 0.6, 4, enemy.age * 0.6 + math.pi / 4)
                pygame.draw.polygon(surface, scale_color(color, 0.7), inner)
                self._eyes(surface, x, y, facing, r * 0.8)
            elif shape == "diamond":
                pts = regular_polygon((x, y), r * 1.3, 4, 0)
                pygame.draw.polygon(surface, color, pts)
                pygame.draw.polygon(surface, outline, pts, 2)
                blit_glow(surface, (x, y), 14, scale_color(enemy.color, 0.8))
                pygame.draw.circle(surface, WHITE, (int(x), int(y)), 3)
            elif shape == "elite":
                pulse = 0.6 + 0.4 * math.sin(t * 6)
                blit_glow(surface, (x, y), r * 3.2, scale_color(enemy.color, 0.5 * pulse))
                spikes = []
                for i in range(12):
                    radius = r * (1.35 if i % 2 == 0 else 0.95)
                    angle = enemy.age * 1.5 + i * math.tau / 12
                    spikes.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
                pygame.draw.polygon(surface, color, spikes)
                pygame.draw.polygon(surface, (255, 220, 120), spikes, 2)
                self._eyes(surface, x, y, facing, r * 0.8, (255, 230, 120))
            elif shape == "boss":
                self._draw_boss(surface, enemy, x, y, color, player_pos)
            elif shape == "bomber":
                self._draw_bomber(surface, enemy, x, y, color, outline, facing)
            elif shape == "slime":
                self._draw_slime(surface, enemy, x, y, color, outline, facing)
            elif shape == "lancer":
                self._draw_lancer(surface, enemy, x, y, color, outline, facing)
            elif shape == "sniper":
                self._draw_sniper(surface, enemy, x, y, color, outline, facing)
            elif shape == "mender":
                self._draw_mender(surface, enemy, x, y, color, outline)
            elif shape == "burrower":
                self._draw_burrower(surface, enemy, x, y, color, outline, facing)
            elif shape == "wisp":
                self._draw_wisp(surface, enemy, x, y, color)
            if enemy.has_status("frozen"):
                pygame.draw.polygon(surface, (235, 250, 255), regular_polygon((x, y), r * 1.25, 6, 0.3), 2)
            if enemy.has_status("electrified") and int(t * 20) % 2 == 0:
                pygame.draw.circle(surface, STATUS_COLORS["electrified"], (int(x), int(y)), r + 3, 1)
            if enemy.has_status("slowed") and not enemy.has_status("frozen"):
                pygame.draw.ellipse(surface, STATUS_COLORS["slowed"], (x - r, y + r * 0.55, r * 2, r * 0.7), 1)
            if enemy.is_telegraphing() and shape not in ("bomber", "lancer", "sniper"):
                warn = 0.5 + 0.5 * math.sin(t * 30)
                pygame.draw.circle(surface, lerp_color((255, 60, 60), WHITE, warn), (int(x), int(y)),
                                   int(r * 1.6), 3)
            self._status_pips(surface, enemy, x, y - r - 8)
            show_bar = enemy.is_elite or enemy.kind in ("tank", "mender", "lancer", "burrower", "slime", "wisp")
            if show_bar and enemy.hp_ratio < 1:
                w = r * 2
                pygame.draw.rect(surface, (40, 10, 20), (x - w / 2, y - r - 6, w, 4))
                pygame.draw.rect(surface, (255, 70, 90), (x - w / 2, y - r - 6, w * enemy.hp_ratio, 4))

    def _eyes(self, surface, x, y, facing, r, color=(255, 255, 255)):
        side = Vector2(-facing.y, facing.x) * r * 0.35
        front = facing * r * 0.35
        for sign in (1, -1):
            ex, ey = x + front.x + side.x * sign, y + front.y + side.y * sign
            pygame.draw.circle(surface, color, (int(ex), int(ey)), max(2, int(r * 0.22)))
            pygame.draw.circle(surface, DARK, (int(ex + facing.x * 1.5), int(ey + facing.y * 1.5)),
                               max(1, int(r * 0.11)))

    def _status_pips(self, surface, enemy, x, y):
        names = [n for n in enemy.status_names() if n != "slowed"][:4]
        if not names:
            return
        start = x - (len(names) - 1) * 5
        for i, name in enumerate(names):
            pygame.draw.circle(surface, STATUS_COLORS[name], (int(start + i * 10), int(y)), 3)

    # -- the new enemy types --------------------------------------------------
    def _draw_bomber(self, surface, enemy, x, y, color, outline, facing):
        t = self._time
        ratio = enemy.fuse_ratio
        r = enemy.radius * (1 + 0.3 * ratio)
        if ratio > 0:
            flash = int(t * (10 + 30 * ratio)) % 2 == 0
            color = lerp_color(color, (255, 60, 40) if flash else WHITE, 0.6)
            blit_glow(surface, (x, y), r * 3, scale_color((255, 80, 30), 0.4 + 0.5 * ratio))
        pygame.draw.circle(surface, color, (int(x), int(y)), int(r))
        pygame.draw.circle(surface, (60, 30, 20), (int(x), int(y)), int(r), 3)
        pygame.draw.line(surface, (200, 180, 140), (x, y - r), (x + 5, y - r - 8), 2)       # fuse
        spark = 3 + int(t * 20) % 3
        pygame.draw.circle(surface, (255, 230, 100), (int(x + 5), int(y - r - 8)), spark)
        pygame.draw.circle(surface, (255, 120, 40), (int(x + 5), int(y - r - 8)), spark + 2, 1)
        self._eyes(surface, x, y + 1, facing, r * 0.9, (255, 240, 200))

    def _draw_slime(self, surface, enemy, x, y, color, outline, facing):
        t = self._time
        r = enemy.radius
        wob = math.sin(t * 5 + id(enemy) % 7) * 0.12
        rect = pygame.Rect(0, 0, r * 2 * (1 + wob), r * 1.8 * (1 - wob))
        rect.center = (x, y + r * 0.1)
        pygame.draw.ellipse(surface, color, rect)
        pygame.draw.ellipse(surface, outline, rect, 2)
        shine = pygame.Rect(0, 0, r * 0.8, r * 0.5)
        shine.center = (x - r * 0.35, y - r * 0.4)
        pygame.draw.ellipse(surface, lerp_color(color, WHITE, 0.55), shine)
        self._eyes(surface, x, y, facing, r * 0.85)

    def _draw_lancer(self, surface, enemy, x, y, color, outline, facing):
        r = enemy.radius
        side = Vector2(-facing.y, facing.x)
        tip = (x + facing.x * r * 2.0, y + facing.y * r * 2.0)
        shoulder = (x + facing.x * r * 0.2, y + facing.y * r * 0.2)
        back = (x - facing.x * r * 1.0, y - facing.y * r * 1.0)
        pts = [tip, (shoulder[0] + side.x * r * 1.05, shoulder[1] + side.y * r * 1.05),
               (back[0] + side.x * r * 0.6, back[1] + side.y * r * 0.6),
               (back[0] - side.x * r * 0.6, back[1] - side.y * r * 0.6),
               (shoulder[0] - side.x * r * 1.05, shoulder[1] - side.y * r * 1.05)]
        if enemy.state == "windup":
            blit_glow(surface, (x, y), r * 3.2, scale_color((255, 60, 60), 0.4 + 0.5 * enemy.telegraph_progress))
        elif enemy.state == "dash":
            for k in range(1, 4):                # speed trail
                pygame.draw.circle(surface, scale_color(color, 0.5 - k * 0.1),
                                   (int(x - facing.x * r * 1.2 * k), int(y - facing.y * r * 1.2 * k)), int(r * (1 - k * 0.18)))
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.polygon(surface, outline, pts, 3)
        pygame.draw.line(surface, (255, 220, 200), (x - facing.x * r * 0.4, y - facing.y * r * 0.4), tip, 2)

    def _draw_sniper(self, surface, enemy, x, y, color, outline, facing):
        r = enemy.radius
        side = Vector2(-facing.y, facing.x)
        pts = [(x + facing.x * r * 1.6, y + facing.y * r * 1.6),
               (x + side.x * r * 0.7, y + side.y * r * 0.7),
               (x - facing.x * r * 1.1, y - facing.y * r * 1.1),
               (x - side.x * r * 0.7, y - side.y * r * 0.7)]
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.polygon(surface, outline, pts, 2)
        pygame.draw.circle(surface, (40, 40, 60), (int(x), int(y)), int(r * 0.55))
        pygame.draw.circle(surface, WHITE if enemy.is_telegraphing() else (255, 90, 90), (int(x), int(y)), int(r * 0.55), 1)
        pygame.draw.line(surface, (255, 90, 90), (x - r * 0.4, y), (x + r * 0.4, y), 1)
        pygame.draw.line(surface, (255, 90, 90), (x, y - r * 0.4), (x, y + r * 0.4), 1)

    def _draw_mender(self, surface, enemy, x, y, color, outline):
        t = self._time
        r = enemy.radius
        ratio = enemy.pulse_ratio
        blit_glow(surface, (x, y), r * 3.0, scale_color(enemy.color, 0.35 + 0.3 * ratio))
        ring = int(enemy.HEAL_RADIUS * ratio)
        if ring > 10:
            pygame.draw.circle(surface, scale_color(enemy.color, 0.35 * (1 - ratio) + 0.1), (int(x), int(y)), ring, 2)
        pygame.draw.circle(surface, (22, 50, 34), (int(x), int(y)), int(r * 1.1))
        pygame.draw.rect(surface, color, (x - r * 0.28, y - r * 0.85, r * 0.56, r * 1.7), border_radius=3)
        pygame.draw.rect(surface, color, (x - r * 0.85, y - r * 0.28, r * 1.7, r * 0.56), border_radius=3)
        pygame.draw.rect(surface, WHITE, (x - r * 0.28, y - r * 0.85, r * 0.56, r * 1.7), 1, border_radius=3)
        for i in range(3):
            angle = t * 2 + i * math.tau / 3
            pygame.draw.circle(surface, (200, 255, 220), (int(x + math.cos(angle) * r * 1.5), int(y + math.sin(angle) * r * 1.5)), 2)

    def _draw_mound(self, surface, enemy, x, y):
        t = self._time
        r = enemy.radius
        pygame.draw.ellipse(surface, (40, 30, 24), (x - r * 1.2, y - r * 0.2, r * 2.4, r * 1.1))
        pygame.draw.ellipse(surface, (96, 74, 54), (x - r * 0.9, y - r * 0.35, r * 1.8, r * 0.8))
        for i in range(4):
            angle = t * 6 + i * 1.7
            px, py = x + math.cos(angle) * r * 1.1, y + math.sin(angle) * r * 0.5 - (t * 30 + i * 9) % 10
            pygame.draw.circle(surface, (120, 94, 68), (int(px), int(py)), 2)
        if enemy.state == "warn":
            pygame.draw.circle(surface, (210, 150, 80), (int(x), int(y)), int(r * 1.5 + 3 * math.sin(t * 30)), 1)

    def _draw_burrower(self, surface, enemy, x, y, color, outline, facing):
        t = self._time
        r = enemy.radius
        pygame.draw.ellipse(surface, (70, 52, 40), (x - r * 1.3, y + r * 0.1, r * 2.6, r * 0.9))
        body = pygame.Rect(0, 0, r * 2.1, r * 1.8)
        body.center = (x, y)
        pygame.draw.ellipse(surface, color, body)
        pygame.draw.ellipse(surface, outline, body, 2)
        for sign in (-1, 1):                    # claws
            claw = [(x + sign * r * 1.0, y - r * 0.2), (x + sign * r * 1.7, y - r * 0.7), (x + sign * r * 1.4, y + r * 0.2)]
            pygame.draw.polygon(surface, (230, 220, 190), claw)
        self._eyes(surface, x, y - 2, facing if facing.length_squared() else Vector2(0, 1), r * 0.9, (255, 255, 255))
        if enemy.stunned:
            for i in range(3):
                angle = t * 6 + i * math.tau / 3
                pygame.draw.circle(surface, (255, 230, 90), (int(x + math.cos(angle) * r), int(y - r * 1.3 + math.sin(angle) * 4)), 3)

    def _draw_wisp(self, surface, enemy, x, y, color):
        t = self._time
        r = enemy.radius
        element = enemy.element
        bob = math.sin(t * 3 + id(enemy) % 5) * 3
        y += bob - 6                           # wisps hover above their shadow
        if element == ICE:
            blit_alpha_circle(surface, (x, y + 6), enemy.AURA_RADIUS, (150, 220, 255), 26)
            pygame.draw.circle(surface, (170, 230, 255), (int(x), int(y + 6)), enemy.AURA_RADIUS, 1)
        blit_glow(surface, (x, y), r * 3.6, scale_color(color, 0.75))
        if element == FIRE:
            for k in range(4):                  # flame tongues
                angle = -math.pi / 2 + (k - 1.5) * 0.45 + math.sin(t * 9 + k) * 0.18
                tip = (x + math.cos(angle) * r * 2.0, y + math.sin(angle) * r * 2.0)
                pts = [(x - r * 0.6, y + r * 0.2), tip, (x + r * 0.6, y + r * 0.2)]
                pygame.draw.polygon(surface, lerp_color((255, 80, 20), (255, 210, 90), k / 4), pts)
            pygame.draw.circle(surface, (255, 235, 160), (int(x), int(y)), int(r * 0.7))
        elif element == ICE:
            for k in range(6):
                angle = t * 1.5 + k * math.pi / 3
                pygame.draw.line(surface, (225, 248, 255), (x, y), (x + math.cos(angle) * r * 1.6, y + math.sin(angle) * r * 1.6), 2)
            pygame.draw.circle(surface, (230, 250, 255), (int(x), int(y)), int(r * 0.7))
        else:
            for k in range(4):
                if int(t * 14 + k) % 2 == 0:
                    angle = t * 3 + k * math.pi / 2
                    mid = (x + math.cos(angle) * r * 1.0, y + math.sin(angle) * r * 1.0 + 3)
                    end = (x + math.cos(angle + 0.5) * r * 2.0, y + math.sin(angle + 0.5) * r * 2.0)
                    pygame.draw.lines(surface, (255, 245, 150), False, [(x, y), mid, end], 2)
            pygame.draw.circle(surface, (255, 250, 200), (int(x), int(y)), int(r * 0.7))
        pygame.draw.circle(surface, WHITE, (int(x), int(y)), int(r * 0.4))

    def _draw_boss(self, surface, boss, x, y, color, player_pos):
        t = self._time
        r = boss.radius
        rage = boss.enraged
        glow_color = (200, 40, 60) if rage else scale_color(boss.color, 0.7)
        blit_glow(surface, (x, y), r * 3 + 10 * math.sin(t * 4), glow_color)
        spikes = []
        for i in range(16):
            radius = r * (1.3 if i % 2 == 0 else 1.0)
            angle = -boss.age * (1.6 if rage else 0.8) + i * math.tau / 16
            spikes.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
        pygame.draw.polygon(surface, scale_color(color, 0.6), spikes)
        pygame.draw.circle(surface, color, (int(x), int(y)), int(r * 0.95))
        pygame.draw.circle(surface, scale_color(color, 0.5), (int(x), int(y)), int(r * 0.95), 4)
        # one big eye that follows the player
        look = player_pos - boss.pos
        look = look.normalize() * r * 0.25 if look.length_squared() > 0 else Vector2()
        pygame.draw.circle(surface, (250, 240, 250), (int(x), int(y)), int(r * 0.45))
        iris = (255, 60, 80) if rage else (120, 40, 200)
        pygame.draw.circle(surface, iris, (int(x + look.x), int(y + look.y)), int(r * 0.25))
        pygame.draw.circle(surface, DARK, (int(x + look.x * 1.2), int(y + look.y * 1.2)), int(r * 0.11))

    # ------------------------------------------------------------------
    # Player
    # ------------------------------------------------------------------
    def _draw_player(self, surface, player, ox, oy):
        t = self._time
        pos = player.pos
        x, y = pos.x - ox, pos.y - oy
        r = player.radius
        elements = player.elements
        fusions = player.fusions
        main_color = elements[0].color if elements else ACCENT
        power = sum(e.level for e in elements) + 3 * len(fusions)
        blit_alpha_circle(surface, (x, y), player.stats.pickup_radius, (120, 160, 255), 14, 1)
        pygame.draw.ellipse(surface, (6, 6, 14), (x - r, y + r * 0.6, r * 2, r * 0.8))
        if player.slowed:
            pygame.draw.ellipse(surface, (140, 200, 255), (x - r * 1.4, y + r * 0.4, r * 2.8, r * 1.2), 2)
        blit_glow(surface, (x, y), r * 3.0, scale_color(main_color, 0.4))
        self._draw_fusion_aura(surface, fusions, x, y, r, t)
        for name, ratio, color in player.buffs:
            pygame.draw.circle(surface, color, (int(x), int(y)), int(r * 2.6 + 3 * math.sin(t * 8)), 1)
        visible = not player.invulnerable or int(t * 16) % 2 == 0
        if visible:
            body = (255, 120, 130) if player.hurt_flash > 0 else (64, 54, 120)
            pygame.draw.circle(surface, body, (int(x), int(y)), r)
            pygame.draw.circle(surface, (190, 170, 255), (int(x), int(y)), r, 2)
            facing = player.facing
            tip = (x + facing.x * (r + 8), y + facing.y * (r + 8))
            side = Vector2(-facing.y, facing.x) * 6
            base = (x + facing.x * (r - 1), y + facing.y * (r - 1))
            pygame.draw.polygon(surface, (220, 210, 255),
                                [tip, (base[0] + side.x, base[1] + side.y), (base[0] - side.x, base[1] - side.y)])
            gem = regular_polygon((x, y), 7, 4, t * 2)
            pygame.draw.polygon(surface, main_color, gem)
            pygame.draw.polygon(surface, WHITE, gem, 1)
        # orbiting orbs: one per owned element
        count = len(elements)
        for i, element in enumerate(elements):
            angle = t * 2.2 + i * math.tau / max(1, count)
            ex, ey = x + math.cos(angle) * (r + 14), y + math.sin(angle) * (r + 14)
            ready = element.cooldown_ratio >= 0.98
            blit_glow(surface, (ex, ey), 14 + (6 if ready else 0), scale_color(element.color, 0.8))
            pygame.draw.circle(surface, element.color, (int(ex), int(ey)), 5)

    def _draw_fusion_aura(self, surface, fusions, x, y, r, t):
        """Each fusion is a big rotating rune ring in its own colour: impossible to miss."""
        for index, fusion in enumerate(fusions):
            color = fusion.color
            radius = r + 36 + index * 9
            direction = 1 if index % 2 == 0 else -1
            spin = t * (0.9 + 0.2 * index) * direction
            flash = max(0.0, 1.0 - fusion.cooldown_ratio * 6)       # bright right after casting
            rect = pygame.Rect(0, 0, radius * 2, radius * 2)
            rect.center = (x, y)
            for seg in range(3):                # three arcs with gaps
                start = spin + seg * math.tau / 3
                pygame.draw.arc(surface, lerp_color(color, WHITE, flash), rect, start, start + 1.4, 3)
            for k in range(3):                  # diamond runes on the ring
                angle = spin * 1.6 + k * math.tau / 3
                px, py = x + math.cos(angle) * radius, y + math.sin(angle) * radius
                pygame.draw.polygon(surface, color, regular_polygon((px, py), 6 + 2 * flash, 4, angle))
                pygame.draw.polygon(surface, WHITE, regular_polygon((px, py), 6 + 2 * flash, 4, angle), 1)

    # ------------------------------------------------------------------
    def _draw_projectiles(self, surface, world, ox, oy, view):
        for proj in world.projectiles:
            pos = proj.pos
            if not view.collidepoint(pos):
                continue
            x, y = pos.x - ox, pos.y - oy
            r = proj.radius
            vel = proj.vel
            direction = vel.normalize() if vel.length_squared() > 0 else Vector2(1, 0)
            kind = proj.kind
            color = proj.color
            if kind == "fireball":
                for k in range(1, 4):
                    tx, ty = x - direction.x * r * 1.2 * k, y - direction.y * r * 1.2 * k
                    pygame.draw.circle(surface, scale_color(color, 1 - k * 0.25), (int(tx), int(ty)),
                                       max(1, int(r * (1 - k * 0.22))))
                blit_glow(surface, (x, y), r * 3.2, (200, 80, 20))
                pygame.draw.circle(surface, color, (int(x), int(y)), int(r))
                pygame.draw.circle(surface, (255, 230, 140), (int(x), int(y)), max(1, int(r * 0.55)))
            elif kind == "water":
                tail = (x - direction.x * r * 2.2, y - direction.y * r * 2.2)
                pygame.draw.line(surface, scale_color(color, 0.7), tail, (x, y), int(r * 1.3))
                pygame.draw.circle(surface, color, (int(x), int(y)), int(r))
                pygame.draw.circle(surface, (200, 230, 255), (int(x + 2), int(y - 2)), max(1, int(r * 0.35)))
            elif kind == "ice":
                side = Vector2(-direction.y, direction.x) * r * 0.8
                tip = (x + direction.x * r * 2.2, y + direction.y * r * 2.2)
                back = (x - direction.x * r, y - direction.y * r)
                pts = [tip, (back[0] + side.x, back[1] + side.y), (back[0] - side.x, back[1] - side.y)]
                blit_glow(surface, (x, y), r * 3, (60, 110, 140))
                pygame.draw.polygon(surface, color, pts)
                pygame.draw.polygon(surface, WHITE, pts, 1)
            elif kind == "rock":
                pts = regular_polygon((x, y), r, 6, proj.age * 7)
                pygame.draw.ellipse(surface, (6, 6, 14), (x - r, y + r * 0.6, r * 2, r * 0.7))
                pygame.draw.polygon(surface, color, pts)
                pygame.draw.polygon(surface, scale_color(color, 0.5), pts, 3)
                pygame.draw.circle(surface, scale_color(color, 1.3), (int(x - r * 0.3), int(y - r * 0.3)),
                                   max(1, int(r * 0.25)))
            elif kind == "wind":
                base_angle = math.atan2(direction.y, direction.x)
                pts = []
                for i in range(9):
                    a = base_angle - 1.1 + 2.2 * i / 8
                    pts.append((x - direction.x * r * 0.6 + math.cos(a) * r * 1.4,
                                y - direction.y * r * 0.6 + math.sin(a) * r * 1.4))
                blit_glow(surface, (x, y), r * 2.4, (40, 110, 70))
                pygame.draw.lines(surface, color, False, pts, 4)
                pygame.draw.lines(surface, WHITE, False, pts[2:-2], 1)
            else:
                pygame.draw.circle(surface, color, (int(x), int(y)), int(r))
        for bullet in world.enemy_bullets:
            pos = bullet.pos
            if not view.collidepoint(pos):
                continue
            x, y = pos.x - ox, pos.y - oy
            r = bullet.radius
            vel = bullet.vel
            if vel.length_squared() > 250 ** 2:         # fast bolts (snipers) get a streak
                direction = vel.normalize()
                pygame.draw.line(surface, scale_color(bullet.color, 0.6), (x - direction.x * 26, y - direction.y * 26), (x, y), 4)
            blit_glow(surface, (x, y), r * 3, scale_color(bullet.color, 0.6))
            pygame.draw.circle(surface, bullet.color, (int(x), int(y)), int(r))
            pygame.draw.circle(surface, WHITE, (int(x), int(y)), max(1, int(r * 0.45)))

    # ------------------------------------------------------------------
    def _draw_zones(self, surface, world, ox, oy, layer):
        t = self._time
        for zone in world.effects:
            if zone.layer != layer:
                continue
            pos = zone.pos
            x, y = pos.x - ox, pos.y - oy
            r = zone.radius
            if x < -r - 300 or y < -r - 300 or x > SCREEN_W + r + 300 or y > SCREEN_H + r + 300:
                continue
            fade = min(1.0, (1 - zone.progress) * 4, zone.age * 6)
            kind = zone.kind
            if kind == "danger":
                self._draw_hazard(surface, zone, x, y, r, t)
            elif kind == "steam":
                for i in range(5):
                    a = zone.age * 0.8 + i * math.tau / 5
                    px, py = x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45
                    blit_alpha_circle(surface, (px, py), r * 0.6, (230, 235, 245), 55 * fade)
            elif kind == "tornado":
                blit_alpha_circle(surface, (x, y), r, (255, 120, 40), 40 * fade)
                blit_glow(surface, (x, y), r * 1.2, scale_color((220, 90, 20), fade))
                for arm in range(3):
                    pts = []
                    for i in range(12):
                        f = i / 11
                        angle = zone.age * 9 + arm * math.tau / 3 + f * 3.4
                        pts.append((x + math.cos(angle) * r * f, y + math.sin(angle) * r * f - f * 10))
                    pygame.draw.lines(surface, lerp_color((255, 220, 120), (255, 90, 30), arm / 2), False, pts, 4)
            elif kind == "meteor":
                if not zone.impacted:
                    fp = zone.fall_progress
                    blit_alpha_circle(surface, (x, y), r * (0.3 + 0.7 * fp), (0, 0, 0), 90)
                    pygame.draw.circle(surface, (255, 80, 60), (int(x), int(y)), int(r), 2)
                    mx, my = x - 220 * (1 - fp), y - 420 * (1 - fp)
                    if fp > 0:
                        pygame.draw.line(surface, (255, 150, 60), (mx - 90 * (1 - fp) - 40, my - 160 * (1 - fp) - 70),
                                         (mx, my), 8)
                        blit_glow(surface, (mx, my), 60, (220, 90, 20))
                        pygame.draw.circle(surface, (120, 70, 40), (int(mx), int(my)), 18)
                        pygame.draw.circle(surface, (255, 180, 80), (int(mx), int(my)), 18, 3)
                else:
                    blit_alpha_circle(surface, (x, y), r * 0.6, (255, 100, 30), 70 * fade)
                    blit_glow(surface, (x, y), r * 0.8, scale_color((180, 60, 10), fade))
            elif kind == "electric_storm":
                blit_alpha_circle(surface, (x, y), r, (40, 70, 140), 45 * fade)
                pygame.draw.circle(surface, scale_color((120, 200, 255), fade), (int(x), int(y)), int(r), 2)
                rng = random.Random(int(zone.age * 10))
                for i in range(22):
                    angle = rng.random() * math.tau
                    dist = math.sqrt(rng.random()) * r
                    px, py = x + math.cos(angle) * dist, y + math.sin(angle) * dist
                    pygame.draw.line(surface, (150, 190, 255), (px, py), (px - 3, py + 12), 1)
            elif kind == "blizzard":
                blit_alpha_circle(surface, (x, y), r, (200, 230, 255), 40 * fade)
                pygame.draw.circle(surface, scale_color((220, 245, 255), fade), (int(x), int(y)), int(r), 2)
                for i in range(30):
                    orbit = r * (0.25 + 0.75 * ((i * 37) % 100) / 100)
                    angle = zone.age * (2.5 + (i % 5) * 0.4) + i * 1.7
                    px, py = x + math.cos(angle) * orbit, y + math.sin(angle) * orbit
                    pygame.draw.circle(surface, WHITE, (int(px), int(py)), 2 + i % 2)
            elif kind == "magnet_field":
                blit_alpha_circle(surface, (x, y), r, (120, 90, 40), 40 * fade)
                for k in range(3):
                    f = 1 - ((zone.age * 1.6 + k / 3) % 1.0)
                    pygame.draw.circle(surface, lerp_color((255, 230, 90), (190, 130, 70), f),
                                       (int(x), int(y)), max(3, int(r * f)), 2)
                blit_glow(surface, (x, y), 30 + 50 * zone.progress, (180, 160, 40))
            elif kind == "sandstorm":
                blit_alpha_circle(surface, (x, y), r, (210, 170, 100), 55 * fade)
                for i in range(36):
                    orbit = r * (0.2 + 0.8 * ((i * 53) % 100) / 100)
                    angle = zone.age * (3.0 + (i % 4) * 0.5) + i * 2.1
                    px, py = x + math.cos(angle) * orbit, y + math.sin(angle) * orbit
                    pygame.draw.circle(surface, (235, 200, 140), (int(px), int(py)), 2)
                pygame.draw.circle(surface, scale_color((240, 210, 150), fade), (int(x), int(y)), int(r), 1)
            elif kind == "crystal_spike":
                if not zone.erupted:
                    pygame.draw.circle(surface, (120, 170, 210), (int(x), int(y)), int(r * 0.5), 1)
                else:
                    rise = zone.rise
                    if rise > 0:
                        blit_glow(surface, (x, y), r * 1.4, scale_color((70, 120, 160), rise))
                        for k, (dx, h) in enumerate(((-r * 0.45, 0.8), (0, 1.3), (r * 0.45, 0.9))):
                            height = r * 1.4 * h * rise
                            base_y = y + r * 0.3
                            pts = [(x + dx - r * 0.22, base_y), (x + dx, base_y - height),
                                   (x + dx + r * 0.22, base_y)]
                            pygame.draw.polygon(surface, (180, 230, 255) if k != 1 else (225, 250, 255), pts)
                            pygame.draw.polygon(surface, WHITE, pts, 1)
            elif kind == "thunderstorm":
                pygame.draw.circle(surface, scale_color((150, 200, 255), fade * 0.6), (int(x), int(y)), int(r), 1)
                for i in range(6):
                    angle = i * math.tau / 6 + t * 0.4
                    px, py = x + math.cos(angle) * r * 0.35, y + math.sin(angle) * r * 0.25
                    blit_alpha_circle(surface, (px, py), r * 0.38, (50, 55, 80), 120 * fade)
                blit_alpha_circle(surface, (x, y), r * 0.42, (70, 75, 105), 140 * fade)

    def _draw_hazard(self, surface, zone, x, y, r, t):
        """Enemy danger zones: a warning that fills up, a flash, and optional burning patches."""
        color = zone.color
        style = zone.style
        if not zone.burst:
            wr = zone.warn_ratio
            blink = 1.0 if wr < 0.6 else (0.55 + 0.45 * math.sin(t * 40))
            blit_alpha_circle(surface, (x, y), r, color, 30 + 40 * wr)
            pygame.draw.circle(surface, scale_color(color, blink), (int(x), int(y)), int(r), 3)
            inner = max(3, int(r * wr))
            pygame.draw.circle(surface, lerp_color(color, WHITE, wr * 0.8), (int(x), int(y)), inner, 2)
            if style == "bolt":
                pygame.draw.line(surface, WHITE, (x - r * 0.4, y), (x + r * 0.4, y), 1)
                pygame.draw.line(surface, WHITE, (x, y - r * 0.4), (x, y + r * 0.4), 1)
                blit_glow(surface, (x, y), r * 1.5, scale_color(color, 0.35 * wr))
        elif zone.lingering:
            if style == "fire":
                flicker = 0.7 + 0.3 * math.sin(t * 12 + x)
                blit_glow(surface, (x, y), r * 2.4, scale_color((200, 70, 20), flicker))
                blit_alpha_circle(surface, (x, y), r, (255, 90, 30), 70)
                for k in range(4):
                    angle = k * math.tau / 4 + zone.age * 2
                    bx, by = x + math.cos(angle) * r * 0.45, y + math.sin(angle) * r * 0.45
                    h = r * (0.9 + 0.5 * math.sin(t * 9 + k * 2))
                    pygame.draw.polygon(surface, lerp_color((255, 80, 20), (255, 220, 100), k / 4),
                                        [(bx - 6, by + 4), (bx, by - h), (bx + 6, by + 4)])
            else:
                blit_alpha_circle(surface, (x, y), r, color, 60)
                pygame.draw.circle(surface, color, (int(x), int(y)), int(r), 2)
        else:
            b = min(1.0, zone.burst_age / 0.3)
            blit_glow(surface, (x, y), r * (1.6 - 0.4 * b), scale_color(color, 1 - b))
            pygame.draw.circle(surface, lerp_color(WHITE, color, b), (int(x), int(y)), int(r * (0.9 + 0.25 * b)),
                               max(1, int(6 * (1 - b))))
