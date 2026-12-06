"""Bucle principal: captura → FFT → visual."""

from __future__ import annotations

import sys

import pygame

from .audio.analyzer import SpectrumAnalyzer
from .audio.capture import AudioCapture, AudioDeviceInfo
from .visuals import VISUALS


def run_visualizer(
    device: AudioDeviceInfo,
    visual_name: str = "spectrum",
    width: int = 1280,
    height: int = 720,
    samplerate: int = 44100,
    fft_size: int = 2048,
    num_bands: int = 64,
    fullscreen: bool = False,
) -> None:
    if visual_name not in VISUALS:
        known = ", ".join(sorted(VISUALS))
        raise ValueError(f"Visual '{visual_name}' desconocido. Disponibles: {known}")

    pygame.init()
    pygame.display.set_caption("Audio Visualizer — macOS / BlackHole")
    flags = pygame.RESIZABLE
    if fullscreen:
        flags |= pygame.FULLSCREEN
    screen = pygame.display.set_mode((width, height), flags)
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 18)

    visual = VISUALS[visual_name](width, height)
    analyzer = SpectrumAnalyzer(
        samplerate=samplerate,
        fft_size=fft_size,
        num_bands=num_bands,
    )

    running = True
    with AudioCapture(device=device, samplerate=samplerate) as capture:
        analyzer.samplerate = capture.samplerate
        while running:
            dt = clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
                    elif event.key == pygame.K_f:
                        fullscreen = not fullscreen
                        pygame.display.toggle_fullscreen()
                elif event.type == pygame.VIDEORESIZE:
                    width, height = event.w, event.h
                    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
                    visual.resize(width, height)

            block = capture.read()
            if block is not None:
                analyzer.push(block)

            bands = analyzer.compute()
            bass, mids, highs = analyzer.energy_groups()
            visual.draw(screen, bands, bass, mids, highs, dt)

            hud = (
                f"{visual.name} | {device.name[:48]} | "
                f"bass {bass:.2f} mids {mids:.2f} highs {highs:.2f} | "
                f"{clock.get_fps():.0f} fps | Esc/Q salir"
            )
            text = font.render(hud, True, (220, 220, 230))
            screen.blit(text, (16, 12))
            pygame.display.flip()

    pygame.quit()
    print("Cerrado.", file=sys.stderr)
