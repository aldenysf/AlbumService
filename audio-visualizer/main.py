#!/usr/bin/env python3
"""Punto de entrada del visualizador de audio (pensado para macOS)."""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Visualizador de audio en tiempo real para Mac. Captura Ableton "
            "vía BlackHole (dispositivo virtual) + FFT + espectro."
        )
    )
    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="Lista todos los dispositivos de audio y sale.",
    )
    parser.add_argument(
        "--list-system",
        "--list-loopback",
        action="store_true",
        dest="list_system",
        help="Lista candidatos para audio del sistema (BlackHole, etc.) y sale.",
    )
    parser.add_argument(
        "--device",
        default=None,
        help="Índice o nombre (parcial) del dispositivo a capturar (ej. BlackHole).",
    )
    parser.add_argument(
        "--visual",
        default="spectrum",
        help="Estilo visual (por defecto: spectrum).",
    )
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--samplerate", type=int, default=44100)
    parser.add_argument("--bands", type=int, default=64, help="Número de barras/bandas FFT.")
    parser.add_argument("--fft-size", type=int, default=2048)
    parser.add_argument("--fullscreen", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    from src.audio.capture import (
        list_devices,
        list_system_audio_devices,
        print_device_table,
        resolve_device,
    )

    if args.list_devices:
        print_device_table(list_devices())
        return 0

    if args.list_system:
        devices = list_system_audio_devices()
        if not devices:
            print(
                "No hay candidatos de audio del sistema. "
                "En Mac instala BlackHole: https://existential.audio/blackhole/",
                file=sys.stderr,
            )
            return 1
        print_device_table(devices)
        return 0

    from src.app import run_visualizer
    from src.visuals import VISUALS

    if args.visual not in VISUALS:
        known = ", ".join(sorted(VISUALS))
        print(f"Visual '{args.visual}' desconocido. Disponibles: {known}", file=sys.stderr)
        return 1

    try:
        device = resolve_device(args.device)
    except (RuntimeError, ValueError) as exc:
        print(f"Error de dispositivo: {exc}", file=sys.stderr)
        print("\nDispositivos disponibles:", file=sys.stderr)
        print_device_table(list_devices())
        return 1

    try:
        run_visualizer(
            device=device,
            visual_name=args.visual,
            width=args.width,
            height=args.height,
            samplerate=args.samplerate,
            fft_size=args.fft_size,
            num_bands=args.bands,
            fullscreen=args.fullscreen,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"No se pudo iniciar el visualizador: {exc}", file=sys.stderr)
        print(
            "Consejo (Mac): instala BlackHole, crea un Multi-Output "
            "(Altavoces + BlackHole), pon Ableton a salir por ese Multi-Output "
            "y ejecuta: python main.py --device BlackHole",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
