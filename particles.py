"""Visual feedback: particles, damage numbers, lightning arcs, rings, banners.

This is pure presentation. EffectsDirector reads the GameEvents produced by
the logic layer and turns them into effects and sounds.
"""
import math
import random

import pygame

from gfx import blit_glow, jagged_line, scale_color, lerp_color, regular_polygon
from reactions import REACTIONS_BY_ID
from settings import ELEMENT_COLORS, ICE, EARTH, WHITE, SCREEN_W, SCREEN_H
from ui import draw_fusion_icon

STREAK_NAMES = {10: "NICE!", 25: "RAMPAGE!", 50: "UNSTOPPABLE!", 100: "GODLIKE!",
                200: "ELEMENTAL CHAOS!", 400: "LEGENDARY!"}
HITSTOP_SCALE = 0.04          # the world runs at 4% speed during a hit-stop

MAX_PARTICLES = 1400
MAX_NUMBERS = 16


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color", "drag", "gravity", "glow")

    def __init__(self, x, y, vx, vy, life, size, color, drag=3.0, gravity=0.0, glow=False):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.size = size
        self.color = color
        self.drag = drag
        self.gravity = gravity
        self.glow = glow


class ParticleSystem:
    """A reusable pool of simple particles."""

    def __init__(self):
        self._particles = []
        self._rng = random.Random()

    def __len__(self):
        return len(self._particles)

    def emit(self, pos, color, count=8, speed=120, life=0.5, size=3.0, spread=math.tau,
             direction=0.0, drag=3.0, gravity=0.0, glow=False):
        rng = self._rng
        room = MAX_PARTICLES - len(self._particles)
        for _ in range(min(count, room)):
            angle = direction + rng.uniform(-spread / 2, spread / 2)
            s = speed * rng.uniform(0.35, 1.0)
            self._particles.append(Particle(pos[0], pos[1], math.cos(angle) * s, math.sin(angle) * s,
                                            life * rng.uniform(0.6, 1.0), size * rng.uniform(0.6, 1.2),
                                            color, drag, gravity, glow))

    def update(self, dt):
        alive = []
        for p in self._particles:
            p.life -= dt
            if p.life <= 0:
                continue
            factor = max(0.0, 1.0 - p.drag * dt)
            p.vx *= factor
            p.vy = p.vy * factor + p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            alive.append(p)
        self._particles = alive

    def draw(self, surface, camera):
        ox, oy = camera.offset
        width, height = surface.get_size()
        draw_circle = pygame.draw.circle
        for p in self._particles:
            x, y = p.x - ox, p.y - oy
            if x < -20 or y < -20 or x > width + 20 or y > height + 20:
                continue
            t = p.life / p.max_life
            radius = p.size * (0.4 + 0.6 * t)
            if p.glow:
                blit_glow(surface, (x, y), radius * 3, scale_color(p.color, t))
            if radius >= 1:
                draw_circle(surface, p.color, (int(x), int(y)), int(radius))


class FloatingText:
    __slots__ = ("x", "y", "vy", "life", "max_life", "surface")

    def __init__(self, x, y, surface, life=0.75, rise=55):
        self.x, self.y = x, y
        self.vy = -rise
        self.life = self.max_life = life
        self.surface = surface


class LightningArc:
    __slots__ = ("points", "color", "life", "max_life", "width")

    def __init__(self, points, color, life, width):
        self.points = points
        self.color = color
        self.life = self.max_life = life
        self.width = width


class Ring:
    __slots__ = ("x", "y", "radius", "color", "life", "max_life", "width")

    def __init__(self, x, y, radius, color, life=0.35, width=4):
        self.x, self.y = x, y
        self.radius = radius
        self.color = color
        self.life = self.max_life = life
        self.width = width


class EffectsDirector:
    """Consumes logic events and manages every short-lived visual effect."""

    def __init__(self, fonts, audio, settings):
        self._fonts = fonts
        self._audio = audio
        self._settings = settings
        self._rng = random.Random()
        self.particles = ParticleSystem()
        self._texts = []
        self._arcs = []
        self._rings = []
        self._toasts = []          # (text, color, remaining)
        self._banner = None        # [title, subtitle, color, remaining, total]
        self._flash = 0.0
        self._flash_color = WHITE
        self._hurt = 0.0
        self._number_cache = {}
        self._hitstop = 0.0
        self._sigils = []          # rune circles on the ground: [x, y, colour, life, max_life]
        self._reveal = None        # big fusion icon in the middle of the screen: [id, colour, left, total]
        self._time = 0.0
        self._low_hp = 0.0         # 0..1, how close to death (for the red pulse)
        self._border_cache = {}

    @property
    def hurt_overlay(self):
        return self._hurt

    @property
    def time_scale(self):
        """Game speed factor: almost zero for a few frames on big moments (hit-stop)."""
        return HITSTOP_SCALE if self._hitstop > 0 else 1.0

    def hitstop(self, seconds):
        self._hitstop = max(self._hitstop, seconds)

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_events(self, events, camera):
        play = self._audio.play
        for event in events:
            kind = event.kind
            x, y = event.pos
            if kind == "hit":
                if event.text != "dot":
                    play("hit", 0.5, 0.045)
                self._damage_number(x, y, event.value, event.color, event.big, event.text == "dot", event.text)
            elif kind == "impact":
                pass
            elif kind == "death":
                count = 14 if event.big else 3
                self.particles.emit(event.pos, event.color, count=count, speed=170 if event.big else 110,
                                    life=0.4, size=3.5 if event.big else 2.5)
                if event.big:
                    self._rings.append(Ring(x, y, event.value * 3, event.color, 0.5, 5))
                    camera.shake(4)
                play("death", 0.4, 0.08)
            elif kind == "explosion":
                radius = event.value
                self._rings.append(Ring(x, y, radius, event.color, 0.3, 3))
                self.particles.emit(event.pos, event.color, count=int(3 + radius / 24), speed=radius * 2.5,
                                    life=0.35, size=3)
                play("explosion", 0.45 if radius > 70 else 0.25, 0.08)
            elif kind == "reaction":
                self._rings.append(Ring(x, y, 40, event.color, 0.25, 2))
                play("reaction", 0.6, 0.12)
            elif kind == "first_reaction":
                reaction = REACTIONS_BY_ID.get(event.text)
                if reaction is not None:
                    self.show_banner(reaction.name.upper() + "!", reaction.description, reaction.color, 2.6)
                self.hitstop(0.1)
                self._rings.append(Ring(x, y, 110, event.color, 0.5, 5))
                self.particles.emit(event.pos, event.color, count=14, speed=240, life=0.6, size=3.5)
                play("unlock", 0.8, 0.3)
            elif kind == "beam":
                self._arcs.append(LightningArc(list(event.points), event.color, 0.3, 2))
            elif kind == "heal_pulse" or kind == "lava_burn":
                pass
            elif kind == "lightning":
                width = 3 if event.big else 2
                pts = jagged_line(event.points, self._rng, jitter=12 if event.big else 8)
                self._arcs.append(LightningArc(pts, event.color, 0.22 if event.big else 0.16, width))
                play("thunder" if event.big else "zap", 0.5, 0.09)
            elif kind == "freeze":
                self.particles.emit(event.pos, ELEMENT_COLORS[ICE], count=3, speed=100, life=0.35, size=2.5)
                play("freeze", 0.4, 0.12)
            elif kind == "wildfire":
                self._rings.append(Ring(x, y, event.value, event.color, 0.4, 3))
                self.particles.emit(event.pos, event.color, count=5, speed=220, life=0.4, size=3)
            elif kind == "dust":
                self.particles.emit(event.pos, ELEMENT_COLORS[EARTH], count=2, speed=90, life=0.3, size=3)
            elif kind == "spike":
                self.particles.emit(event.pos, (210, 245, 255), count=2, speed=90, life=0.3, size=2.5,
                                    direction=-math.pi / 2, spread=1.2)
            elif kind == "shake":
                camera.shake(event.value)
            elif kind == "level_up":
                self._rings.append(Ring(x, y, 110, event.color, 0.5, 4))
                play("level_up", 0.8, 0.3)
            elif kind == "nova":
                self._rings.append(Ring(x, y, event.value, event.color, 0.45, 5))
                camera.shake(3 if event.big else 2)
                play("explosion", 0.5, 0.2)
            elif kind == "upgrade":
                pass
            elif kind == "streak":
                play("reaction", 0.4, 0.3)          # the combo counter in the HUD is enough
            elif kind == "shrine":
                self._float_text(x, y - 60, event.text, event.color, 24, life=1.6, rise=30)
                self._rings.append(Ring(x, y, 220, event.color, 0.6, 5))
                self.particles.emit(event.pos, event.color, count=20, speed=260, life=0.8, size=3.5)
                play("unlock", 0.9, 0.5)
            elif kind == "chest_spawn":
                play("reaction", 0.6, 0.5)           # the arrow on the screen edge shows where it is
            elif kind == "chest_open":
                self._rings.append(Ring(x, y, 160, event.color, 0.5, 5))
                self.particles.emit(event.pos, event.color, count=18, speed=260, life=0.8, size=3.5,
                                    direction=-math.pi / 2, spread=2.6)
                play("unlock", 0.8, 0.4)
            elif kind == "pickup":
                play("pickup", 0.35, 0.03)
            elif kind == "heal":
                self.particles.emit(event.pos, (120, 255, 150), count=6, speed=100, life=0.5, size=3,
                                    gravity=-80)
                play("heal", 0.6)
            elif kind == "core":
                self._rings.append(Ring(x, y, 220, event.color, 0.8, 8))
                self.particles.emit(event.pos, event.color, count=60, speed=360, life=0.9, size=4, glow=True)
                self.show_banner(event.text, "Choose a powerful reward", event.color)
                camera.shake(8)
                play("unlock", 0.9, 0.5)
            elif kind == "text":
                self._float_text(x, y - 40, event.text, event.color, 22, life=1.4, rise=30)
            elif kind == "player_hurt":
                self._hurt = 0.35
                camera.shake(4)
                self.particles.emit(event.pos, (255, 80, 90), count=4, speed=140, life=0.3, size=3)
                play("hurt", 0.7, 0.15)
            elif kind == "player_death":
                self.particles.emit(event.pos, (255, 255, 255), count=80, speed=380, life=1.2, size=4, glow=True)
                self._rings.append(Ring(x, y, 260, (255, 255, 255), 1.0, 8))
                camera.shake(12)
                play("explosion", 1.0, 0.0)
            elif kind == "boss_warning":
                self.show_banner("WARNING", event.text, (255, 70, 90), 3.0)
                play("boss", 0.9, 1.0)
            elif kind == "boss_spawn":
                self.show_banner(event.text.upper(), "has entered the arena", event.color, 2.6)
                camera.shake(10)
                play("boss", 1.0, 1.0)
            elif kind == "boss_defeated":
                self.show_banner("BOSS DEFEATED", event.text, (255, 210, 90), 2.6)
                self._flash, self._flash_color = 0.35, (255, 240, 200)
                self.hitstop(0.22)
                camera.shake(14)
            elif kind == "fusion_cast":
                # a rune circle burns on the ground and two shock rings expand: you SEE the fusion fire
                self._sigils.append([x, y, event.color, 1.0, 1.0])
                self._rings.append(Ring(x, y, 170, event.color, 0.5, 6))
                self.particles.emit(event.pos, event.color, count=8, speed=300, life=0.5, size=3.5)
                play("fusion", 0.45, 0.2)
            elif kind == "fusion_unlocked":
                # no text: the icon of the fusion grows in the middle of the screen with rays and shock rings
                self._reveal = [event.text, event.color, 2.4, 2.4]
                self._sigils.append([x, y, event.color, 1.6, 1.6])
                self._flash, self._flash_color = 0.3, event.color
                for k, radius in enumerate((200, 340)):
                    self._rings.append(Ring(x, y, radius, event.color, 0.6 + 0.2 * k, 7 - 2 * k))
                self.particles.emit(event.pos, event.color, count=36, speed=380, life=0.9, size=4, glow=True)
                self.hitstop(0.15)
                camera.shake(6)
                play("unlock", 1.0, 0.5)
            elif kind == "fusion_ready":
                # something can be fused: a golden-coloured spiral of sparks around the player
                self._rings.append(Ring(x, y, 80, event.color, 0.8, 4))
                for k in range(8):
                    angle = k * math.tau / 8
                    self.particles.emit((x + math.cos(angle) * 40, y + math.sin(angle) * 40), event.color,
                                        count=1, speed=120, life=0.9, size=4, glow=True,
                                        direction=angle + math.pi / 2, spread=0.3)
                play("reaction", 0.5, 0.3)
            elif kind == "discovery":
                play("unlock", 0.4, 0.6)       # shown in the summary at the end, not during the fight
            elif kind == "sound":
                play(event.text, 0.35, 0.08)

    def _number_surface(self, text, color, size):
        key = (text, color, size)
        surface = self._number_cache.get(key)
        if surface is None:
            font = self._fonts.get(size, bold=True)
            main = font.render(text, True, color)
            surface = pygame.Surface((main.get_width() + 2, main.get_height() + 2), pygame.SRCALPHA)
            surface.blit(font.render(text, True, (10, 10, 20)), (2, 2))
            surface.blit(main, (0, 0))
            self._number_cache[key] = surface
            if len(self._number_cache) > 900:
                self._number_cache.clear()
        return surface

    def _damage_number(self, x, y, value, color, big, dot, tag=""):
        if not self._settings.damage_numbers or value < 0.5:
            return
        if not (big or tag == "weak"):           # plain hits would drown the screen in numbers
            return
        if len(self._texts) >= MAX_NUMBERS:
            return
        if dot:
            color, size = scale_color(color, 0.8), 13
        elif tag == "weak":                      # hit its weakness: golden and bigger
            size, color = 22, (255, 215, 90)
        elif tag == "resist":                    # resisted: small and grey
            size, color = 12, (150, 150, 165)
        else:
            size = 22 if big else 16
            color = (255, 255, 255) if big else color
        text = str(int(round(value)))
        surface = self._number_surface(text, color, size)
        self._texts.append(FloatingText(x + self._rng.uniform(-8, 8), y - 14, surface,
                                        life=0.8 if big else 0.6, rise=70 if big else 50))

    def _float_text(self, x, y, text, color, size, life=0.9, rise=50):
        surface = self._number_surface(text, color, size)
        self._texts.append(FloatingText(x, y, surface, life, rise))

    def show_banner(self, title, subtitle, color, duration=2.2):
        self._banner = [title, subtitle, color, duration, duration]

    def emit_status_particles(self, world, camera_rect):
        """Ambient particles for enemies with visible statuses (fire, sparks)."""
        rng = self._rng
        for enemy in world.enemies:
            if not camera_rect.collidepoint(enemy.pos):
                continue
            if enemy.has_status("burning") and rng.random() < 0.05:
                self.particles.emit(enemy.pos, (255, 140, 40), count=1, speed=40, life=0.45, size=3,
                                    direction=-math.pi / 2, spread=1.0, gravity=-60)
            if enemy.has_status("electrified") and rng.random() < 0.025:
                self.particles.emit(enemy.pos, (255, 240, 120), count=2, speed=150, life=0.15, size=2)

    # ------------------------------------------------------------------
    def emit_player_effects(self, world):
        """Constant visual feedback of how strong the player is: trail and fusion sparks."""
        player = world.player
        rng = self._rng
        pos = player.pos
        elements = player.elements
        if player.moving and elements and rng.random() < 0.2:
            element = elements[rng.randrange(len(elements))]
            self.particles.emit(pos, element.color, count=1, speed=25, life=0.3, size=2.5)
        for fusion in player.fusions:
            if rng.random() < 0.06:
                angle = rng.random() * math.tau
                spot = (pos.x + math.cos(angle) * 48, pos.y + math.sin(angle) * 48)
                self.particles.emit(spot, fusion.color, count=1, speed=60, life=0.7, size=3.5, glow=True,
                                    direction=angle, spread=1.0)
        self._low_hp = max(0.0, 1.0 - (player.hp / player.stats.max_hp) / 0.3)

    def update(self, dt):
        self._time += dt
        if self._hitstop > 0:
            self._hitstop = max(0.0, self._hitstop - dt)
        for sigil in self._sigils:
            sigil[3] -= dt
        self._sigils = [g for g in self._sigils if g[3] > 0]
        if self._reveal is not None:
            self._reveal[2] -= dt
            if self._reveal[2] <= 0:
                self._reveal = None
        self.particles.update(dt)
        for text in self._texts:
            text.life -= dt
            text.y += text.vy * dt
            text.vy *= max(0.0, 1 - 2.5 * dt)
        self._texts = [t for t in self._texts if t.life > 0]
        for arc in self._arcs:
            arc.life -= dt
        self._arcs = [a for a in self._arcs if a.life > 0]
        for ring in self._rings:
            ring.life -= dt
        self._rings = [r for r in self._rings if r.life > 0]
        for toast in self._toasts:
            toast[2] -= dt
        self._toasts = [t for t in self._toasts if t[2] > 0][-4:]
        if self._banner is not None:
            self._banner[3] -= dt
            if self._banner[3] <= 0:
                self._banner = None
        self._flash = max(0.0, self._flash - dt)
        self._hurt = max(0.0, self._hurt - dt)

    def draw_world_effects(self, surface, camera):
        """Effects that live in world space (drawn under the HUD)."""
        ox, oy = camera.offset
        for ring in self._rings:
            t = 1 - ring.life / ring.max_life
            radius = int(ring.radius * (0.3 + 0.7 * t))
            width = max(1, int(ring.width * (1 - t)))
            if radius > width:
                pygame.draw.circle(surface, scale_color(ring.color, 1 - t * 0.6),
                                   (int(ring.x - ox), int(ring.y - oy)), radius, width)
        for arc in self._arcs:
            pts = [(px - ox, py - oy) for px, py in arc.points]
            t = arc.life / arc.max_life
            if len(pts) >= 2:
                pygame.draw.lines(surface, scale_color(arc.color, 0.6 + 0.4 * t), False, pts, arc.width + 2)
                pygame.draw.lines(surface, (255, 255, 255), False, pts, max(1, arc.width - 1))
                blit_glow(surface, pts[-1], 18, scale_color(arc.color, t))
        for gx, gy, color, life, max_life in self._sigils:
            self._draw_sigil(surface, gx - ox, gy - oy, color, life / max_life)
        self.particles.draw(surface, camera)
        for text in self._texts:
            t = text.life / text.max_life
            surf = text.surface
            if t < 0.3:
                surf = surf.copy()
                surf.set_alpha(int(255 * t / 0.3))
            surface.blit(surf, (int(text.x - ox - surf.get_width() / 2), int(text.y - oy)))

    def _border(self, size, color, thickness):
        """A full-screen red frame, drawn once and faded with set_alpha (cheap every frame)."""
        key = (size, color, thickness)
        overlay = self._border_cache.get(key)
        if overlay is None:
            overlay = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.rect(overlay, (*color, 255), overlay.get_rect(), thickness, border_radius=10)
            self._border_cache[key] = overlay
        return overlay

    def _draw_sigil(self, surface, x, y, color, ratio):
        """Rotating rune circle burned on the ground when a fusion fires."""
        t = 1.0 - ratio
        radius = 70 + 90 * min(1.0, t * 3)
        fade = min(1.0, ratio * 2.2)
        blit_glow(surface, (x, y), radius * 1.4, scale_color(color, 0.5 * fade))
        for r2, width in ((radius, 3), (radius * 0.72, 2)):
            pygame.draw.circle(surface, scale_color(color, fade), (int(x), int(y)), int(r2), width)
        for k in range(6):
            angle = t * 5 + k * math.tau / 6
            pygame.draw.line(surface, scale_color(color, fade), (x + math.cos(angle) * radius * 0.72, y + math.sin(angle) * radius * 0.72),
                             (x + math.cos(angle + 2.1) * radius * 0.72, y + math.sin(angle + 2.1) * radius * 0.72), 2)
        pygame.draw.polygon(surface, scale_color(lerp_color(color, WHITE, 0.4), fade),
                            regular_polygon((x, y), radius * 0.4, 6, -t * 4), 2)

    def draw_screen_effects(self, surface):
        """Full-screen overlays: hurt vignette, flashes, banners, toasts."""
        width, height = surface.get_size()
        if self._low_hp > 0:                       # pulsing red border when close to dying
            pulse = 0.5 + 0.5 * math.sin(self._time * 7)
            overlay = self._border((width, height), (200, 20, 40), 38)
            overlay.set_alpha(int(110 * self._low_hp * pulse))
            surface.blit(overlay, (0, 0))
        if self._reveal is not None:
            fusion_id, color, remaining, total = self._reveal
            t = 1.0 - remaining / total
            grow = min(1.0, t * 5)
            fade = min(1.0, remaining * 2.5)
            cx, cy = width / 2, 250
            blit_glow(surface, (cx, cy), 260 * grow * fade + 10, scale_color(color, 0.7 * fade))
            for k in range(14):
                angle = k * math.tau / 14 + t * 1.2
                length = (150 + 70 * math.sin(t * 6 + k)) * grow * fade
                pygame.draw.line(surface, scale_color(color, fade), (cx + math.cos(angle) * 70, cy + math.sin(angle) * 70),
                                 (cx + math.cos(angle) * (70 + length), cy + math.sin(angle) * (70 + length)), 3)
            draw_fusion_icon(surface, fusion_id, (cx, cy), 74 * grow * (0.4 + 0.6 * fade) + 2)
        if self._hurt > 0:
            overlay = self._border((width, height), (255, 30, 50), 26)
            overlay.set_alpha(int(150 * self._hurt / 0.35))
            surface.blit(overlay, (0, 0))
        if self._flash > 0:
            overlay = pygame.Surface((width, height))
            overlay.fill(self._flash_color)
            overlay.set_alpha(int(110 * self._flash / 0.35))
            surface.blit(overlay, (0, 0))
        if self._banner is not None:
            title, subtitle, color, remaining, total = self._banner
            t = remaining / total
            alpha = int(255 * min(1.0, t * 4, (1 - t) * 8 + 0.2))
            big = self._fonts.get(54, bold=True).render(title, True, color)
            small = self._fonts.get(24).render(subtitle, True, WHITE)
            band = pygame.Surface((width, 120), pygame.SRCALPHA)
            band.fill((8, 8, 18, min(170, alpha)))
            band.blit(big, (width / 2 - big.get_width() / 2, 14))
            band.blit(small, (width / 2 - small.get_width() / 2, 80))
            band.set_alpha(alpha)
            surface.blit(band, (0, 150))
        for i, (text, color, remaining) in enumerate(self._toasts):
            label = self._fonts.get(20, bold=True).render(text, True, color)
            box = pygame.Rect(0, 0, label.get_width() + 36, 40)
            box.topright = (SCREEN_W - 16, 350 + i * 48)
            panel = pygame.Surface(box.size, pygame.SRCALPHA)
            panel.fill((14, 14, 30, 220))
            pygame.draw.rect(panel, color, panel.get_rect(), 2, border_radius=8)
            panel.blit(label, (18, 20 - label.get_height() / 2))
            panel.set_alpha(int(255 * min(1.0, remaining / 0.5)))
            surface.blit(panel, box.topleft)
