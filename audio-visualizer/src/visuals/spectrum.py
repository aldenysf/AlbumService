"""Visualizador de barras de espectro (estilo v1)."""

from __future__ import annotations

import math

import numpy as np
import pygame

from .base import Visual


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _band_color(t: float, energy: float) -> tuple[int, int, int]:
    # Gradiente cian → magenta según la banda; brillo por energía.
    r = int(_lerp(30, 255, t) * (0.35 + 0.65 * energy))
    g = int(_lerp(210, 40, t) * (0.35 + 0.65 * energy))
    b = int(_lerp(255, 180, t) * (0.45 + 0.55 * energy))
    return (min(255, r), min(255, g), min(255, b))


class SpectrumBarsVisual(Visual):
    name = "spectrum"

    def __init__(self, width: int, height: int) -> None:
        super().__init__(width, height)
        self._peaks = np.zeros(0, dtype=np.float32)
        self._pulse = 0.0

    def draw(
        self,
        surface: pygame.Surface,
        bands: np.ndarray,
        bass: float,
        mids: float,
        highs: float,
        dt: float,
    ) -> None:
        self._pulse = 0.85 * self._pulse + 0.15 * bass
        bg = (
            int(8 + 20 * self._pulse),
            int(10 + 10 * mids),
            int(18 + 30 * highs),
        )
        surface.fill(bg)

        n = len(bands)
        if n == 0:
            return

        if len(self._peaks) != n:
            self._peaks = bands.copy()

        # Picos que caen despacio.
        rising = bands > self._peaks
        self._peaks[rising] = bands[rising]
        self._peaks[~rising] = np.maximum(0.0, self._peaks[~rising] - 0.6 * dt)

        margin_x = 24
        margin_bottom = 28
        margin_top = 48
        gap = 2
        usable_w = max(1, self.width - 2 * margin_x)
        usable_h = max(1, self.height - margin_top - margin_bottom)
        bar_w = max(2, usable_w // n - gap)

        # Resplandor de fondo impulsado por graves.
        if self._pulse > 0.05:
            glow = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            radius = int(80 + 220 * self._pulse)
            alpha = int(40 + 90 * self._pulse)
            pygame.draw.circle(
                glow,
                (80, 40, 160, alpha),
                (self.width // 2, self.height),
                radius,
            )
            surface.blit(glow, (0, 0))

        for i, value in enumerate(bands):
            t = i / max(1, n - 1)
            color = _band_color(t, float(value))
            h = int(value * usable_h)
            x = margin_x + i * (bar_w + gap)
            y = self.height - margin_bottom - h
            pygame.draw.rect(surface, color, (x, y, bar_w, h), border_radius=2)

            peak_h = int(self._peaks[i] * usable_h)
            peak_y = self.height - margin_bottom - peak_h
            pygame.draw.rect(
                surface,
                (240, 240, 255),
                (x, max(margin_top, peak_y - 2), bar_w, 2),
            )

        # Anillo reactivo central (forma impulsada por mids/highs).
        cx, cy = self.width // 2, int(self.height * 0.38)
        radius = int(28 + 50 * mids + 20 * highs)
        thickness = max(2, int(3 + 8 * highs))
        hue_shift = (math.sin(pygame.time.get_ticks() * 0.002) + 1) * 0.5
        ring = _band_color(hue_shift, 0.7 + 0.3 * mids)
        pygame.draw.circle(surface, ring, (cx, cy), radius, thickness)
