"""Small drawing helpers shared by the renderer, the particles and the UI.

Expensive surfaces (glows, translucent circles) are generated once and cached,
so the main loop only blits them.
"""
import math

import pygame

_glow_cache = {}
_circle_cache = {}


def clamp_color(color):
    r, g, b = color[0], color[1], color[2]
    return (0 if r < 0 else 255 if r > 255 else int(r),
            0 if g < 0 else 255 if g > 255 else int(g),
            0 if b < 0 else 255 if b > 255 else int(b))


def scale_color(color, factor):
    r, g, b = color[0] * factor, color[1] * factor, color[2] * factor
    return (0 if r < 0 else 255 if r > 255 else int(r),
            0 if g < 0 else 255 if g > 255 else int(g),
            0 if b < 0 else 255 if b > 255 else int(b))


def lerp_color(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return clamp_color((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))


def _glow_radius(radius):
    """Round radii to a few buckets so the cache stays small (a glow does not need pixel accuracy)."""
    r = int(radius)
    if r <= 24:
        return max(2, r // 2 * 2)
    if r <= 64:
        return r // 6 * 6
    if r <= 160:
        return r // 16 * 16
    return r // 32 * 32


def glow(radius, color):
    """A soft radial gradient, meant to be blitted with BLEND_RGB_ADD.

    Radius and colour are quantised: glows are drawn thousands of times per second with
    continuously changing colours (fades, pulses), and without this the cache never hits.
    """
    radius = _glow_radius(radius)
    key = (radius, (int(color[0]) + 8) // 16, (int(color[1]) + 8) // 16, (int(color[2]) + 8) // 16)
    surface = _glow_cache.get(key)
    if surface is None:
        tint = (min(255, key[1] * 16), min(255, key[2] * 16), min(255, key[3] * 16))
        size = radius * 2
        surface = pygame.Surface((size, size))
        surface.fill((0, 0, 0))
        steps = min(radius, 24)
        for i in range(steps, 0, -1):
            t = i / steps
            strength = (1 - t) ** 1.8
            pygame.draw.circle(surface, scale_color(tint, strength * 0.9), (radius, radius),
                               max(1, int(radius * t)))
        if len(_glow_cache) > 1500:
            _glow_cache.clear()
        _glow_cache[key] = surface
    return surface


def blit_glow(target, pos, radius, color):
    surface = glow(radius, color)
    r = surface.get_width() // 2
    target.blit(surface, (int(pos[0]) - r, int(pos[1]) - r), special_flags=pygame.BLEND_RGB_ADD)


def alpha_circle(radius, color, alpha, width=0):
    """Translucent circle surface (cached; radius rounded to 4 px steps)."""
    radius = max(2, int(radius) // 4 * 4)
    key = (radius, tuple(color[:3]), int(alpha) // 8 * 8, width)
    surface = _circle_cache.get(key)
    if surface is None:
        surface = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*color[:3], int(alpha) // 8 * 8), (radius + 1, radius + 1), radius, width)
        _circle_cache[key] = surface
        if len(_circle_cache) > 800:
            _circle_cache.clear()
    return surface


def blit_alpha_circle(target, pos, radius, color, alpha, width=0):
    surface = alpha_circle(radius, color, alpha, width)
    half = surface.get_width() // 2
    target.blit(surface, (int(pos[0]) - half, int(pos[1]) - half))


def jagged_line(points, rng, jitter=10, segments=4):
    """Turn a polyline into a jagged lightning bolt."""
    result = [points[0]]
    for a, b in zip(points, points[1:]):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length, dx / length
        for s in range(1, segments):
            t = s / segments
            offset = rng.uniform(-jitter, jitter)
            result.append((ax + dx * t + nx * offset, ay + dy * t + ny * offset))
        result.append(b)
    return result


def regular_polygon(center, radius, sides, rotation=0.0):
    cx, cy = center
    return [(cx + math.cos(rotation + math.tau * i / sides) * radius,
             cy + math.sin(rotation + math.tau * i / sides) * radius) for i in range(sides)]
