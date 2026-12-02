"""Captura de audio del sistema vía WASAPI loopback (Windows)."""

from __future__ import annotations

import platform
import queue
import sys
from dataclasses import dataclass
from typing import Callable

import numpy as np
import sounddevice as sd


@dataclass(frozen=True)
class AudioDeviceInfo:
    index: int
    name: str
    hostapi_name: str
    max_input_channels: int
    max_output_channels: int
    default_samplerate: float
    is_loopback_candidate: bool


def _wasapi_hostapi_index() -> int | None:
    for index, api in enumerate(sd.query_hostapis()):
        if "WASAPI" in api["name"].upper():
            return index
    return None


def list_devices() -> list[AudioDeviceInfo]:
    """Lista todos los dispositivos de audio visibles para PortAudio."""
    hostapis = sd.query_hostapis()
    devices: list[AudioDeviceInfo] = []
    for index, device in enumerate(sd.query_devices()):
        api_name = hostapis[device["hostapi"]]["name"]
        is_wasapi_output = (
            "WASAPI" in api_name.upper() and int(device["max_output_channels"]) > 0
        )
        devices.append(
            AudioDeviceInfo(
                index=index,
                name=str(device["name"]),
                hostapi_name=api_name,
                max_input_channels=int(device["max_input_channels"]),
                max_output_channels=int(device["max_output_channels"]),
                default_samplerate=float(device["default_samplerate"]),
                is_loopback_candidate=is_wasapi_output,
            )
        )
    return devices


def list_loopback_devices() -> list[AudioDeviceInfo]:
    """
    Dispositivos aptos para captura loopback.

    En Windows/WASAPI el loopback se abre sobre un dispositivo de *salida*
    (por ejemplo Speakers / Headphones), no sobre un micrófono.
    """
    devices = [d for d in list_devices() if d.is_loopback_candidate]
    if devices:
        return devices

    # Fallback fuera de Windows: entradas normales para desarrollo/pruebas.
    return [d for d in list_devices() if d.max_input_channels > 0]


def print_device_table(devices: list[AudioDeviceInfo] | None = None) -> None:
    devices = devices if devices is not None else list_devices()
    print(f"{'IDX':>4}  {'IN':>3}  {'OUT':>3}  {'LOOP':>4}  HOSTAPI / NOMBRE")
    print("-" * 72)
    for device in devices:
        loop = "yes" if device.is_loopback_candidate else "-"
        print(
            f"{device.index:4d}  {device.max_input_channels:3d}  "
            f"{device.max_output_channels:3d}  {loop:>4}  "
            f"{device.hostapi_name} / {device.name}"
        )


def resolve_device(device_arg: str | int | None) -> AudioDeviceInfo:
    loopback = list_loopback_devices()
    if not loopback:
        raise RuntimeError(
            "No se encontraron dispositivos de audio. "
            "¿Está instalado PortAudio / el runtime de sounddevice?"
        )

    if device_arg is None:
        # Preferir el output por defecto del host WASAPI si existe.
        wasapi = _wasapi_hostapi_index()
        if wasapi is not None:
            default_out = sd.query_hostapis()[wasapi].get("default_output_device", -1)
            for device in loopback:
                if device.index == default_out:
                    return device
        return loopback[0]

    if isinstance(device_arg, int) or str(device_arg).isdigit():
        index = int(device_arg)
        for device in list_devices():
            if device.index == index:
                return device
        raise ValueError(f"No existe el dispositivo con índice {index}.")

    needle = str(device_arg).lower()
    matches = [d for d in loopback if needle in d.name.lower()]
    if not matches:
        matches = [d for d in list_devices() if needle in d.name.lower()]
    if not matches:
        raise ValueError(f"Ningún dispositivo coincide con '{device_arg}'.")
    return matches[0]


class AudioCapture:
    """Captura audio en un buffer circular thread-safe."""

    def __init__(
        self,
        device: AudioDeviceInfo,
        samplerate: int = 44100,
        blocksize: int = 1024,
        channels: int = 2,
    ) -> None:
        self.device = device
        self.samplerate = int(samplerate or device.default_samplerate or 44100)
        self.blocksize = blocksize
        self.channels = channels
        self._queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=32)
        self._stream: sd.InputStream | None = None
        self._use_loopback = (
            platform.system() == "Windows"
            and "WASAPI" in device.hostapi_name.upper()
            and device.max_output_channels > 0
        )

    def _callback(
        self, indata: np.ndarray, frames: int, time_info, status
    ) -> None:  # noqa: ANN001
        if status:
            print(f"[audio] {status}", file=sys.stderr)
        try:
            self._queue.put_nowait(indata.copy())
        except queue.Full:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(indata.copy())
            except queue.Full:
                pass

    def start(self) -> None:
        extra_settings = None
        if self._use_loopback:
            # Captura lo que sale por el dispositivo (Ableton, Spotify, etc.).
            extra_settings = sd.WasapiSettings(loopback=True)

        # En loopback, PortAudio usa el dispositivo de salida como "input".
        channels = min(self.channels, max(self.device.max_output_channels, 1))
        if not self._use_loopback:
            channels = min(self.channels, max(self.device.max_input_channels, 1))
        self.channels = channels

        self._stream = sd.InputStream(
            device=self.device.index,
            channels=self.channels,
            samplerate=self.samplerate,
            blocksize=self.blocksize,
            dtype="float32",
            callback=self._callback,
            extra_settings=extra_settings,
        )
        self._stream.start()
        mode = "WASAPI loopback" if self._use_loopback else "entrada estándar"
        print(
            f"Capturando ({mode}): [{self.device.index}] {self.device.name} "
            f"@ {self.samplerate} Hz, {self.channels} ch"
        )

    def read(self, max_blocks: int = 8) -> np.ndarray | None:
        blocks: list[np.ndarray] = []
        for _ in range(max_blocks):
            try:
                blocks.append(self._queue.get_nowait())
            except queue.Empty:
                break
        if not blocks:
            return None
        return np.concatenate(blocks, axis=0)

    def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def __enter__(self) -> "AudioCapture":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:  # noqa: ANN001
        self.stop()
