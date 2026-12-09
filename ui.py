"""User-interface building blocks: fonts, text, buttons, menus, icons, HUD, cards."""
import math

import pygame

from gfx import blit_glow, scale_color, regular_polygon
from settings import (WHITE, GREY, PANEL, PANEL_LIGHT, ACCENT, HP_RED, XP_BLUE, GOLD,
                      ELEMENT_COLORS, SCREEN_W, SCREEN_H, FIRE, WATER, LIGHTNING, ICE, EARTH, WIND)
from fusions import FUSIONS_BY_ID
from settings import ARENA_SIZE


class Fonts:
    """Caches fonts by size. Falls back to pygame's default font if needed."""

    def __init__(self):
        self._cache = {}

    def get(self, size, bold=False):
        key = (size, bold)
        font = self._cache.get(key)
        if font is None:
            try:
                font = pygame.font.SysFont("segoeui,trebuchetms,arial,dejavusans", size, bold=bold)
            except (pygame.error, OSError):
                font = pygame.font.Font(None, int(size * 1.3))
            self._cache[key] = font
        return font


_text_cache = {}


def _render(font, text, color):
    """Rendering text is slow, and the HUD draws the same strings every frame: cache them."""
    key = (id(font), text, tuple(color))
    image = _text_cache.get(key)
    if image is None:
        if len(_text_cache) > 700:
            _text_cache.clear()
        image = font.render(text, True, color)
        _text_cache[key] = image
    return image


def draw_text(surface, text, font, color, pos, anchor="topleft", shadow=True):
    text = str(text)
    image = _render(font, text, color)
    rect = image.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    if shadow:
        surface.blit(_render(font, text, (8, 8, 16)), rect.move(2, 2))
    surface.blit(image, rect)
    return rect


def wrap_text(text, font, width):
    """Split text into lines that fit `width` pixels."""
    lines = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split()
        line = ""
        for word in words:
            test = f"{line} {word}".strip()
            if font.size(test)[0] <= width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = word
        lines.append(line)
    return lines


def draw_wrapped(surface, text, font, color, rect, line_gap=2, anchor_center=False):
    y = rect.top
    for line in wrap_text(text, font, rect.width):
        if anchor_center:
            draw_text(surface, line, font, color, (rect.centerx, y), "midtop", shadow=False)
        else:
            draw_text(surface, line, font, color, (rect.left, y), shadow=False)
        y += font.get_linesize() + line_gap
    return y


def draw_panel(surface, rect, color=PANEL, border=PANEL_LIGHT, alpha=235, radius=14, width=2):
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, (*color, alpha), panel.get_rect(), border_radius=radius)
    if width:
        pygame.draw.rect(panel, (*border, 255), panel.get_rect(), width, border_radius=radius)
    surface.blit(panel, rect.topleft)


def dim_screen(surface, alpha=150):
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((6, 6, 14, alpha))
    surface.blit(overlay, (0, 0))


def draw_bar(surface, rect, ratio, color, back=(30, 30, 50), border=True, radius=6):
    ratio = max(0.0, min(1.0, ratio))
    if back is not None:
        pygame.draw.rect(surface, back, rect, border_radius=radius)
    if ratio > 0:
        fill = rect.copy()
        fill.width = max(radius * 2, int(rect.width * ratio))
        pygame.draw.rect(surface, color, fill, border_radius=radius)
        shine = fill.copy()
        shine.height = max(1, fill.height // 3)
        pygame.draw.rect(surface, scale_color(color, 1.3), shine, border_radius=radius)
    if border:
        pygame.draw.rect(surface, (12, 12, 22), rect, 2, border_radius=radius)


# --------------------------------------------------------------------------
# Icons (all procedural)
# --------------------------------------------------------------------------
def draw_element_icon(surface, element_id, center, size, glow=True):
    x, y = center
    color = ELEMENT_COLORS.get(element_id, WHITE)
    s = size
    if glow:
        blit_glow(surface, center, s * 1.4, scale_color(color, 0.45))
    if element_id == FIRE:
        pts = [(x, y - s * 0.9), (x + s * 0.45, y - s * 0.1), (x + s * 0.55, y + s * 0.35),
               (x, y + s * 0.75), (x - s * 0.55, y + s * 0.35), (x - s * 0.45, y - s * 0.1)]
        pygame.draw.polygon(surface, color, pts)
        inner = [(x, y - s * 0.2), (x + s * 0.25, y + s * 0.3), (x, y + s * 0.6), (x - s * 0.25, y + s * 0.3)]
        pygame.draw.polygon(surface, (255, 230, 130), inner)
    elif element_id == WATER:
        pygame.draw.circle(surface, color, (int(x), int(y + s * 0.25)), int(s * 0.5))
        pygame.draw.polygon(surface, color, [(x, y - s * 0.85), (x + s * 0.46, y + s * 0.1),
                                             (x - s * 0.46, y + s * 0.1)])
        pygame.draw.circle(surface, (200, 230, 255), (int(x - s * 0.18), int(y + s * 0.2)), max(1, int(s * 0.12)))
    elif element_id == LIGHTNING:
        pts = [(x + s * 0.15, y - s * 0.9), (x - s * 0.45, y + s * 0.1), (x - s * 0.02, y + s * 0.1),
               (x - s * 0.2, y + s * 0.9), (x + s * 0.45, y - s * 0.15), (x + s * 0.02, y - s * 0.15)]
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.polygon(surface, WHITE, pts, 1)
    elif element_id == ICE:
        for k in range(3):
            angle = k * math.pi / 3
            dx, dy = math.cos(angle) * s * 0.85, math.sin(angle) * s * 0.85
            pygame.draw.line(surface, color, (x - dx, y - dy), (x + dx, y + dy), max(2, int(s * 0.16)))
        pygame.draw.circle(surface, WHITE, (int(x), int(y)), max(2, int(s * 0.18)))
    elif element_id == EARTH:
        pts = regular_polygon((x, y), s * 0.8, 6, 0.3)
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.polygon(surface, scale_color(color, 0.5), pts, max(1, int(s * 0.12)))
        pygame.draw.line(surface, scale_color(color, 0.5), (x - s * 0.3, y - s * 0.2), (x + s * 0.1, y + s * 0.3), 2)
    elif element_id == WIND:
        for k, off in enumerate((-0.35, 0.05, 0.45)):
            rect = pygame.Rect(0, 0, s * (1.6 - k * 0.3), s * 0.7)
            rect.center = (x, y + off * s)
            pygame.draw.arc(surface, color, rect, 0.2, math.pi * 0.95, max(2, int(s * 0.14)))
    else:
        pygame.draw.circle(surface, color, (int(x), int(y)), int(s * 0.6))


STAT_ICON_SHAPES = {
    "damage": "sword", "move_speed": "boot", "attack_speed": "clock", "projectile_size": "expand",
    "extra_projectiles": "multi", "pickup_radius": "magnet", "max_hp": "heart", "regen": "plus",
}


def draw_stat_icon(surface, stat, center, size, color):
    x, y = center
    s = size
    blit_glow(surface, center, s * 1.3, scale_color(color, 0.35))
    shape = STAT_ICON_SHAPES.get(stat, "plus")
    if shape == "sword":
        pygame.draw.line(surface, color, (x - s * 0.6, y + s * 0.6), (x + s * 0.6, y - s * 0.6), max(3, int(s * 0.2)))
        pygame.draw.line(surface, color, (x - s * 0.55, y + s * 0.1), (x - s * 0.1, y + s * 0.55), max(3, int(s * 0.18)))
    elif shape == "boot":
        pts = [(x - s * 0.3, y - s * 0.7), (x + s * 0.1, y - s * 0.7), (x + s * 0.1, y + s * 0.2),
               (x + s * 0.7, y + s * 0.3), (x + s * 0.7, y + s * 0.6), (x - s * 0.3, y + s * 0.6)]
        pygame.draw.polygon(surface, color, pts)
    elif shape == "clock":
        pygame.draw.circle(surface, color, (int(x), int(y)), int(s * 0.7), max(2, int(s * 0.14)))
        pygame.draw.line(surface, color, (x, y), (x, y - s * 0.45), 3)
        pygame.draw.line(surface, color, (x, y), (x + s * 0.35, y), 3)
    elif shape == "expand":
        pygame.draw.circle(surface, color, (int(x), int(y)), int(s * 0.25))
        pygame.draw.circle(surface, color, (int(x), int(y)), int(s * 0.7), 2)
    elif shape == "multi":
        for k in (-1, 0, 1):
            pygame.draw.circle(surface, color, (int(x + k * s * 0.45), int(y - abs(k) * s * 0.15)), int(s * 0.22))
    elif shape == "magnet":
        rect = pygame.Rect(0, 0, s * 1.2, s * 1.2)
        rect.center = (x, y)
        pygame.draw.arc(surface, color, rect, 0, math.pi, max(3, int(s * 0.25)))
        pygame.draw.line(surface, color, (rect.left + s * 0.12, y), (rect.left + s * 0.12, y + s * 0.5), max(3, int(s * 0.25)))
        pygame.draw.line(surface, color, (rect.right - s * 0.14, y), (rect.right - s * 0.14, y + s * 0.5), max(3, int(s * 0.25)))
    elif shape == "heart":
        pygame.draw.circle(surface, color, (int(x - s * 0.3), int(y - s * 0.15)), int(s * 0.36))
        pygame.draw.circle(surface, color, (int(x + s * 0.3), int(y - s * 0.15)), int(s * 0.36))
        pygame.draw.polygon(surface, color, [(x - s * 0.64, y - s * 0.05), (x + s * 0.64, y - s * 0.05), (x, y + s * 0.7)])
    else:
        pygame.draw.rect(surface, color, (x - s * 0.15, y - s * 0.6, s * 0.3, s * 1.2))
        pygame.draw.rect(surface, color, (x - s * 0.6, y - s * 0.15, s * 1.2, s * 0.3))


_question_cache = {}


def _question_mark(size):
    image = _question_cache.get(size)
    if image is None:
        image = pygame.font.Font(None, size).render("?", True, GREY)
        _question_cache[size] = image
    return image


def draw_fusion_icon(surface, fusion_id, center, size, discovered=True):
    """A fusion is shown as its two element icons overlapping inside a ring."""
    x, y = center
    recipe = FUSIONS_BY_ID.get(fusion_id)
    if recipe is None or not discovered:
        pygame.draw.circle(surface, (60, 60, 90), (int(x), int(y)), int(size), 2)
        image = _question_mark(int(size * 1.6))
        surface.blit(image, image.get_rect(center=(int(x), int(y))))
        return
    blit_glow(surface, center, size * 1.6, scale_color(recipe.color, 0.5))
    pygame.draw.circle(surface, recipe.color, (int(x), int(y)), int(size), 2)
    a, b = sorted(recipe.elements)
    draw_element_icon(surface, a, (x - size * 0.35, y), size * 0.5, glow=False)
    draw_element_icon(surface, b, (x + size * 0.35, y), size * 0.5, glow=False)


def draw_upgrade_icon(surface, upgrade, center, size):
    kind, key = upgrade.icon
    if kind == "element":
        draw_element_icon(surface, key, center, size)
    elif kind == "fusion":
        draw_fusion_icon(surface, key, center, size)
    else:
        draw_stat_icon(surface, key, center, size, upgrade.color)


# --------------------------------------------------------------------------
# Widgets
# --------------------------------------------------------------------------
class Button:
    def __init__(self, rect, label, action, color=ACCENT):
        self._rect = pygame.Rect(rect)
        self._label = label
        self._action = action
        self._color = color

    @property
    def rect(self):
        return self._rect

    @property
    def label(self):
        return self._label

    def set_label(self, label):
        self._label = label

    def activate(self):
        self._action()

    def draw(self, surface, fonts, selected):
        rect = self._rect
        base = PANEL_LIGHT if selected else PANEL
        border = self._color if selected else (70, 74, 110)
        if selected:
            glow_rect = rect.inflate(10, 10)
            draw_panel(surface, glow_rect, scale_color(self._color, 0.35), self._color, alpha=90, radius=16, width=0)
        draw_panel(surface, rect, base, border, alpha=240, radius=12, width=2)
        draw_text(surface, self._label, fonts.get(26, bold=selected), WHITE if selected else (200, 200, 215),
                  rect.center, "center")


class Menu:
    """A vertical list of buttons controllable with keyboard and mouse."""

    def __init__(self, labels_actions, center_x, top, width=320, height=52, gap=14, audio=None):
        self._buttons = []
        for i, (label, action) in enumerate(labels_actions):
            rect = pygame.Rect(0, 0, width, height)
            rect.midtop = (center_x, top + i * (height + gap))
            self._buttons.append(Button(rect, label, action))
        self._index = 0
        self._audio = audio

    @property
    def buttons(self):
        return list(self._buttons)

    @property
    def index(self):
        return self._index

    def _play(self, name):
        if self._audio is not None:
            self._audio.play(name, 0.6, 0.02)

    def handle_event(self, event):
        """Returns True if the event was used."""
        if not self._buttons:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self._index = (self._index - 1) % len(self._buttons)
                self._play("move")
                return True
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self._index = (self._index + 1) % len(self._buttons)
                self._play("move")
                return True
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._play("select")
                self._buttons[self._index].activate()
                return True
        elif event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self._buttons):
                if button.rect.collidepoint(event.pos) and i != self._index:
                    self._index = i
                    self._play("move")
                    return True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self._buttons):
                if button.rect.collidepoint(event.pos):
                    self._index = i
                    self._play("select")
                    button.activate()
                    return True
        return False

    def draw(self, surface, fonts):
        for i, button in enumerate(self._buttons):
            button.draw(surface, fonts, i == self._index)


class TextInput:
    """A small, safe text box: only letters, digits, spaces, - and _; length-limited."""

    def __init__(self, rect, max_length=12, text=""):
        self._rect = pygame.Rect(rect)
        self._max = max_length
        self._text = ""
        self._error = ""
        self._error_timer = 0.0
        for ch in text:
            self._add_char(ch)

    @property
    def text(self):
        return self._text

    @property
    def rect(self):
        return self._rect

    def _add_char(self, ch):
        if not (ch.isalnum() or ch in " -_") or not ch.isprintable():
            self._show_error("Only letters, numbers, space, - and _")
            return
        if len(self._text) >= self._max:
            self._show_error(f"Max {self._max} characters")
            return
        self._text += ch

    def _show_error(self, message):
        self._error = message
        self._error_timer = 1.6

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self._text = self._text[:-1]
                return True
            if event.unicode and event.key not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE,
                                                   pygame.K_TAB):
                for ch in event.unicode:
                    self._add_char(ch)
                return True
        return False

    def update(self, dt):
        self._error_timer = max(0.0, self._error_timer - dt)

    def draw(self, surface, fonts, active=True):
        draw_panel(surface, self._rect, (18, 18, 34), ACCENT if active else PANEL_LIGHT, radius=10)
        cursor = "|" if active and pygame.time.get_ticks() // 450 % 2 == 0 else " "
        shown = self._text + cursor if self._text or active else "Player"
        draw_text(surface, shown, fonts.get(26), WHITE if self._text else GREY,
                  (self._rect.left + 14, self._rect.centery), "midleft", shadow=False)
        if self._error_timer > 0:
            draw_text(surface, self._error, fonts.get(16), (255, 120, 120),
                      (self._rect.centerx, self._rect.bottom + 6), "midtop")


# --------------------------------------------------------------------------
# HUD
# --------------------------------------------------------------------------
def format_time(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def draw_cooldown_ring(surface, center, radius, ratio, color):
    """Radial sweep that fills clockwise as an ability recharges."""
    if ratio >= 1:
        pygame.draw.circle(surface, color, center, radius, 3)
        return
    pygame.draw.circle(surface, (40, 40, 60), center, radius, 3)
    rect = pygame.Rect(0, 0, radius * 2, radius * 2)
    rect.center = center
    start = math.pi / 2
    end = start + max(0.05, ratio) * math.tau
    pygame.draw.arc(surface, color, rect, start, end, 3)


COMBO_TIERS = ((100, (255, 80, 200)), (50, (255, 90, 90)), (25, (255, 170, 70)), (0, (255, 225, 120)))
# title and effect lines shown in the tooltip of each temporary buff (square at the bottom right)
BUFF_INFO = {
    "surge": ("Elemental Surge", ("+30% damage", "+20% attack speed"), "Blessing from a shrine"),
}
MINI = 130                      # minimap size in pixels


class HUD:
    def __init__(self, fonts):
        self._fonts = fonts
        self._ghost = None              # delayed "damage taken" part of the health bar
        self._last_ticks = pygame.time.get_ticks()
        self._minimap = None
        self._minimap_arena = None
        self._combo_pop = 0.0
        self._last_combo = 0

    # ------------------------------------------------------------------
    def draw(self, surface, world, fps=None, camera=None):
        fonts = self._fonts
        player = world.player
        now = pygame.time.get_ticks()
        dt = min(0.1, (now - self._last_ticks) / 1000.0)
        self._last_ticks = now
        # XP bar across the very top
        xp_rect = pygame.Rect(0, 0, SCREEN_W, 12)
        draw_bar(surface, xp_rect, player.xp / max(1, player.xp_to_next), XP_BLUE, (14, 20, 40), border=False, radius=0)
        # health + level panel (with a white "ghost" that shows the damage you just took)
        panel = pygame.Rect(14, 22, 330, 64)
        draw_panel(surface, panel, alpha=200)
        draw_text(surface, f"LV {player.level}", fonts.get(26, bold=True), GOLD, (panel.left + 14, panel.top + 8))
        hp_rect = pygame.Rect(panel.left + 90, panel.top + 14, 222, 18)
        ratio = player.hp / player.stats.max_hp
        if self._ghost is None or ratio >= self._ghost:
            self._ghost = ratio
        else:
            self._ghost = max(ratio, self._ghost - 0.35 * dt)
        draw_bar(surface, hp_rect, self._ghost, (255, 235, 235))
        draw_bar(surface, hp_rect, ratio, HP_RED if ratio > 0.3 else (255, 40, 60), back=None)
        draw_text(surface, f"{int(math.ceil(player.hp))} / {int(player.stats.max_hp)}", fonts.get(14, bold=True),
                  WHITE, hp_rect.center, "center")
        draw_text(surface, f"XP {player.xp}/{player.xp_to_next}", fonts.get(14), (170, 200, 230),
                  (panel.left + 90, panel.top + 38), shadow=False)
        # timer and kills
        draw_text(surface, format_time(world.time), fonts.get(40, bold=True), WHITE, (SCREEN_W / 2, 16), "midtop")
        kills = draw_text(surface, f"{world.kills} kills", fonts.get(18), (210, 210, 225),
                          (SCREEN_W - 20, 24), "topright")
        bottom = kills.bottom + 2
        if fps is not None:
            fps_rect = draw_text(surface, f"{fps:.0f} FPS", fonts.get(14), GREY, (SCREEN_W - 20, bottom), "topright")
            bottom = fps_rect.bottom + 2
        self._draw_combo(surface, world, dt, bottom)
        boss = world.boss
        if boss is not None:
            self._boss_bar(surface, boss)
        else:
            remaining = world.director.time_to_boss - world.time
            if 0 < remaining < 30:
                draw_text(surface, f"Boss in {int(remaining) + 1}s", fonts.get(18, bold=True), (255, 110, 120),
                          (SCREEN_W / 2, 62), "midtop")
        self._elements_panel(surface, player)
        self._fusions_panel(surface, player)
        self._buffs(surface, player)
        self._draw_minimap(surface, world)
        if camera is not None:
            self._draw_markers(surface, world, camera)

    # ------------------------------------------------------------------
    def _draw_combo(self, surface, world, dt, top):
        combo = world.combo
        if combo > self._last_combo:
            self._combo_pop = 0.22
        self._last_combo = combo
        self._combo_pop = max(0.0, self._combo_pop - dt)
        if combo < 10:
            return
        color = next(c for threshold, c in COMBO_TIERS if combo >= threshold)
        size = 26 + min(10, combo // 20) + int(self._combo_pop * 40)
        text = draw_text(surface, f"x{combo}", self._fonts.get(size, bold=True), color, (SCREEN_W - 20, top + 4), "topright")
        bar = pygame.Rect(0, 0, 70, 4)
        bar.topright = (SCREEN_W - 20, text.bottom + 2)
        draw_bar(surface, bar, world.combo_ratio, color, (30, 30, 50), border=False, radius=2)

    def _buffs(self, surface, player):
        """Active buffs are small squares above the fusions panel; hover one to read what it does."""
        buffs = player.buffs
        if not buffs:
            return
        size, gap = 46, 8
        mouse = pygame.mouse.get_pos()
        top = SCREEN_H - 84 - 12 - size
        right = SCREEN_W - 14
        hovered = None
        for i, (name, ratio, color) in enumerate(buffs):
            rect = pygame.Rect(right - (i + 1) * size - i * gap, top, size, size)
            draw_panel(surface, rect, alpha=225, border=color, radius=8, width=2)
            blit_glow(surface, rect.center, size * 0.9, scale_color(color, 0.35))
            self._draw_buff_icon(surface, name, rect.center, color)
            # the dark veil grows from the top as the time runs out
            veil = pygame.Surface((size - 4, int((size - 4) * (1 - ratio))), pygame.SRCALPHA)
            veil.fill((6, 6, 14, 170))
            surface.blit(veil, (rect.left + 2, rect.top + 2))
            seconds = player.buff_remaining(name)
            draw_text(surface, f"{seconds:.0f}s", self._fonts.get(13, bold=True), WHITE,
                      (rect.centerx, rect.bottom - 4), "midbottom")
            if rect.collidepoint(mouse):
                hovered = (name, rect, color, seconds)
        if hovered is not None:
            self._draw_buff_tooltip(surface, *hovered)

    @staticmethod
    def _draw_buff_icon(surface, name, center, color):
        x, y = center
        points = []
        for k in range(10):                    # a star: the "surge" of power
            radius = 12 if k % 2 == 0 else 5
            angle = -math.pi / 2 + k * math.pi / 5
            points.append((x + math.cos(angle) * radius, y - 3 + math.sin(angle) * radius))
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, WHITE, points, 1)

    def _draw_buff_tooltip(self, surface, name, anchor, color, seconds):
        title, lines, source = BUFF_INFO.get(name, (name.title(), (), ""))
        fonts = self._fonts
        rows = [(title, fonts.get(17, bold=True), color)]
        rows += [(line, fonts.get(15), (200, 255, 210)) for line in lines]
        rows.append((f"{seconds:.0f}s remaining", fonts.get(14), WHITE))
        if source:
            rows.append((source, fonts.get(13), GREY))
        width = max(font.size(text)[0] for text, font, _ in rows) + 28
        height = sum(font.get_linesize() + 2 for _, font, _ in rows) + 18
        box = pygame.Rect(0, 0, width, height)
        box.bottomright = (anchor.right, anchor.top - 8)
        box.clamp_ip(surface.get_rect())
        draw_panel(surface, box, (18, 18, 34), color, alpha=245, radius=10)
        y = box.top + 9
        for text, font, text_color in rows:
            draw_text(surface, text, font, text_color, (box.left + 14, y), shadow=False)
            y += font.get_linesize() + 2

    def _boss_bar(self, surface, boss):
        rect = pygame.Rect(0, 0, 560, 18)
        rect.midtop = (SCREEN_W / 2, 74)
        draw_text(surface, boss.name.upper(), self._fonts.get(16, bold=True), (255, 160, 200),
                  (rect.centerx, rect.top - 18), "midtop")
        draw_bar(surface, rect, boss.hp_ratio, (210, 50, 120) if not boss.enraged else (255, 60, 60))

    def _elements_panel(self, surface, player):
        elements = player.elements
        size = 52
        panel = pygame.Rect(14, SCREEN_H - 84, 22 + len(elements) * (size + 10), 72)
        draw_panel(surface, panel, alpha=200)
        for i, element in enumerate(elements):
            cx = panel.left + 16 + size // 2 + i * (size + 10)
            cy = panel.top + 30
            draw_cooldown_ring(surface, (cx, cy), 23, element.cooldown_ratio, element.color)
            draw_element_icon(surface, element.element_id, (cx, cy), 14, glow=False)
            # level pips
            for lv in range(8):
                color = element.color if lv < element.level else (50, 50, 70)
                pygame.draw.rect(surface, color, (cx - 24 + lv * 6, cy + 30, 5, 5))

    def _fusions_panel(self, surface, player):
        fusions = player.fusions
        if not fusions:
            return
        size = 52
        width = 22 + len(fusions) * (size + 10)
        panel = pygame.Rect(SCREEN_W - 14 - width, SCREEN_H - 84, width, 72)
        draw_panel(surface, panel, alpha=200, border=GOLD)
        for i, fusion in enumerate(fusions):
            cx = panel.left + 16 + size // 2 + i * (size + 10)
            cy = panel.top + 30
            ready = fusion.cooldown_ratio
            if ready < 0.2:                       # flashes when the fusion has just fired
                blit_glow(surface, (cx, cy), 46, scale_color(fusion.color, 1.0 - ready * 4))
            draw_fusion_icon(surface, fusion.fusion_id, (cx, cy), 18)
            draw_cooldown_ring(surface, (cx, cy), 24, ready, fusion.color)
            draw_text(surface, f"{fusion.level}", self._fonts.get(13, bold=True), WHITE, (cx, cy + 27), "midtop")

    # ------------------------------------------------------------------
    def _build_minimap(self, arena):
        surface = pygame.Surface((MINI, MINI))
        step = ARENA_SIZE / MINI
        for px in range(MINI):
            for py in range(MINI):
                biome = arena.biome_at((px * step + step / 2, py * step + step / 2))
                surface.set_at((px, py), scale_color(biome.accent, 0.38))
        terrain_color = {"lava": (255, 100, 30), "swamp": (40, 120, 90), "frost": (200, 235, 255)}
        for patch in arena.patches:
            pygame.draw.circle(surface, terrain_color[patch.kind], (int(patch.pos.x / step), int(patch.pos.y / step)),
                               max(2, int(patch.radius / step)))
        self._minimap, self._minimap_arena = surface, arena

    def _draw_minimap(self, surface, world):
        arena = world.arena
        if self._minimap_arena is not arena:
            self._build_minimap(arena)
        rect = pygame.Rect(SCREEN_W - 20 - MINI, 130, MINI, MINI)
        scale = MINI / ARENA_SIZE
        surface.blit(self._minimap, rect.topleft)
        pygame.draw.rect(surface, (120, 120, 160), rect, 2)
        for poi in world.pois:
            if not poi.active:
                continue
            px, py = rect.left + poi.pos.x * scale, rect.top + poi.pos.y * scale
            if poi.kind == "shrine":
                pygame.draw.polygon(surface, poi.marker_color, [(px, py - 5), (px + 4, py), (px, py + 5), (px - 4, py)])
                pygame.draw.polygon(surface, WHITE, [(px, py - 5), (px + 4, py), (px, py + 5), (px - 4, py)], 1)
            else:
                pygame.draw.rect(surface, poi.marker_color, (px - 4, py - 4, 8, 8))
                pygame.draw.rect(surface, WHITE, (px - 4, py - 4, 8, 8), 1)
        boss = world.boss
        if boss is not None:
            pygame.draw.circle(surface, (255, 60, 90), (int(rect.left + boss.pos.x * scale), int(rect.top + boss.pos.y * scale)), 5)
        ppos = world.player.pos
        pygame.draw.circle(surface, WHITE, (int(rect.left + ppos.x * scale), int(rect.top + ppos.y * scale)), 3)
        view = pygame.Rect(0, 0, SCREEN_W * scale, SCREEN_H * scale)
        view.center = (rect.left + ppos.x * scale, rect.top + ppos.y * scale)
        pygame.draw.rect(surface, (255, 255, 255), view, 1)
        biome = arena.biome_at(ppos)
        draw_text(surface, biome.name, self._fonts.get(14, bold=True), biome.accent, (rect.centerx, rect.bottom + 3),
                  "midtop")

    def _draw_markers(self, surface, world, camera):
        """Arrows at the screen edge pointing to shrines, chests and the boss."""
        ox, oy = camera.offset
        center = pygame.Vector2(SCREEN_W / 2, SCREEN_H / 2)
        ppos = world.player.pos
        targets = []
        shrines = sorted((p for p in world.pois if p.kind == "shrine" and p.active),
                         key=lambda p: (p.pos - ppos).length_squared())[:1]
        targets += [(p.pos, p.marker_color, "shrine") for p in shrines]
        targets += [(p.pos, p.marker_color, "chest") for p in world.pois if p.kind == "chest" and p.active]
        if world.boss is not None:
            targets.append((world.boss.pos, (255, 70, 100), "boss"))
        for pos, color, kind in targets:
            screen = pygame.Vector2(pos.x - ox, pos.y - oy)
            if 30 < screen.x < SCREEN_W - 30 and 30 < screen.y < SCREEN_H - 30:
                continue
            delta = screen - center
            scale = min((SCREEN_W / 2 - 46) / max(1.0, abs(delta.x)), (SCREEN_H / 2 - 46) / max(1.0, abs(delta.y)))
            point = center + delta * scale
            point.y = min(max(point.y, 100), SCREEN_H - 100)           # stay clear of the HUD panels
            if point.x > SCREEN_W - 190 and point.y < 300:             # ... and of the minimap
                point.y = 300
            direction = delta.normalize()
            side = pygame.Vector2(-direction.y, direction.x)
            tip = point + direction * 16
            pts = [tip, point - direction * 8 + side * 11, point - direction * 8 - side * 11]
            blit_glow(surface, point, 30, scale_color(color, 0.6))
            pygame.draw.polygon(surface, color, pts)
            pygame.draw.polygon(surface, WHITE, pts, 1)


# --------------------------------------------------------------------------
# Upgrade card
# --------------------------------------------------------------------------
CATEGORY_LABEL = {"basic": "STAT", "element": "ELEMENT", "fusion": "FUSION"}


def draw_upgrade_card(surface, fonts, rect, upgrade, hovered, index, t, player=None):
    rarity = upgrade.rarity
    lift = -10 if hovered else 0
    rect = rect.move(0, lift)
    if hovered or rarity.rank >= 2:
        pulse = 0.6 + 0.4 * math.sin(t * 4)
        draw_panel(surface, rect.inflate(16, 16), scale_color(rarity.color, 0.4 * pulse), rarity.color,
                   alpha=110, radius=20, width=0)
    draw_panel(surface, rect, (24, 24, 44), rarity.color if hovered else scale_color(rarity.color, 0.7),
               alpha=250, radius=16, width=3)
    # header stripe in the upgrade's element colour
    stripe = pygame.Rect(rect.left + 3, rect.top + 3, rect.width - 6, 8)
    pygame.draw.rect(surface, upgrade.color, stripe, border_radius=6)
    draw_text(surface, rarity.name.upper(), fonts.get(16, bold=True), rarity.color,
              (rect.centerx, rect.top + 20), "midtop")
    draw_text(surface, CATEGORY_LABEL.get(upgrade.category, ""), fonts.get(13), GREY,
              (rect.centerx, rect.top + 42), "midtop", shadow=False)
    draw_upgrade_icon(surface, upgrade, (rect.centerx, rect.top + 120), 38)
    title_rect = pygame.Rect(rect.left + 16, rect.top + 182, rect.width - 32, 70)
    y = draw_wrapped(surface, upgrade.title(), fonts.get(22, bold=True), WHITE, title_rect, anchor_center=True)
    desc_rect = pygame.Rect(rect.left + 20, y + 10, rect.width - 40, 150)
    draw_wrapped(surface, upgrade.description(), fonts.get(17), (205, 205, 220), desc_rect, anchor_center=True)
    preview = upgrade.preview(player) if player is not None else ""
    if preview:
        draw_text(surface, preview, fonts.get(16, bold=True), (150, 255, 190), (rect.centerx, rect.bottom - 62), "midtop")
    draw_text(surface, f"[{index + 1}]", fonts.get(18, bold=True), GREY, (rect.centerx, rect.bottom - 30), "midtop")
    if upgrade.tag:                            # e.g. "REACTS WITH FIRE": a ribbon over the top border
        label = fonts.get(16, bold=True).render(upgrade.tag, True, (30, 20, 0))
        ribbon = pygame.Rect(0, 0, label.get_width() + 28, 26)
        ribbon.center = (rect.centerx, rect.top + 2)
        pulse = 0.75 + 0.25 * math.sin(t * 6)
        blit_glow(surface, ribbon.center, ribbon.width * 0.8, scale_color(GOLD, 0.5 * pulse))
        pygame.draw.rect(surface, GOLD, ribbon, border_radius=13)
        pygame.draw.rect(surface, WHITE, ribbon, 2, border_radius=13)
        surface.blit(label, label.get_rect(center=ribbon.center))
    return rect
