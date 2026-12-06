"""Captura de audio del sistema (macOS vía dispositivo virtual; Windows WASAPI)."""

from __future__ import annotations

import platform
import queue
import sys
from dataclasses import dataclass

import numpy as np
import sounddevice as sd

# Nombres típicos de drivers virtuales en Mac para “loopback” de Ableton/sistema.
_MAC_VIRTUAL_INPUT_HINTS = (
    "blackhole",
    "loopback",
    "soundflower",
    "background music",
    "vb-cable",
    "cable",
)


@dataclass(frozen=True)
class AudioDeviceInfo:
    index: int
    name: str
    hostapi_name: str
    max_input_channels: int
    max_output_channels: int
    default_samplerate: float
    is_system_audio_candidate: bool


def _system_name() -> str:
    return platform.system()


def _is_mac_virtual_input(name: str) -> bool:
    lowered = name.lower()
    return any(hint in lowered for hint in _MAC_VIRTUAL_INPUT_HINTS)


def list_devices() -> list[AudioDeviceInfo]:
    """Lista todos los dispositivos de audio visibles para PortAudio."""
    hostapis = sd.query_hostapis()
    system = _system_name()
    devices: list[AudioDeviceInfo] = []

    for index, device in enumerate(sd.query_devices()):
        api_name = hostapis[device["hostapi"]]["name"]
        name = str(device["name"])
        max_in = int(device["max_input_channels"])
        max_out = int(device["max_output_channels"])

        if system == "Darwin":
            # En Mac capturamos un dispositivo de *entrada* virtual (BlackHole, etc.).
            candidate = max_in > 0 and _is_mac_virtual_input(name)
        elif system == "Windows":
            candidate = "WASAPI" in api_name.upper() and max_out > 0
        else:
            candidate = max_in > 0

        devices.append(
            AudioDeviceInfo(
                index=index,
                name=name,
                hostapi_name=api_name,
                max_input_channels=max_in,
                max_output_channels=max_out,
                default_samplerate=float(device["default_samplerate"]),
                is_system_audio_candidate=candidate,
            )
        )
    return devices


def list_system_audio_devices() -> list[AudioDeviceInfo]:
    """
    Dispositivos recomendados para capturar lo que reproduce Ableton.

    - macOS: entradas virtuales (BlackHole / Loopback / …)
    - Windows: salidas WASAPI (loopback)
    - otros: cualquier entrada
    """
    preferred = [d for d in list_devices() if d.is_system_audio_candidate]
    if preferred:
        return preferred

    # Fallback: cualquier entrada (micrófono) para poder probar la UI.
    return [d for d in list_devices() if d.max_input_channels > 0]


# Alias usados por la CLI / README anteriores.
list_loopback_devices = list_system_audio_devices


def print_device_table(devices: list[AudioDeviceInfo] | None = None) -> None:
    devices = devices if devices is not None else list_devices()
    print(f"{'IDX':>4}  {'IN':>3}  {'OUT':>3}  {'SYS':>3}  HOSTAPI / NOMBRE")
    print("-" * 72)
    for device in devices:
        sys_flag = "yes" if device.is_system_audio_candidate else "-"
        print(
            f"{device.index:4d}  {device.max_input_channels:3d}  "
            f"{device.max_output_channels:3d}  {sys_flag:>3}  "
            f"{device.hostapi_name} / {device.name}"
        )


def resolve_device(device_arg: str | int | None) -> AudioDeviceInfo:
    candidates = list_system_audio_devices()
    if not candidates:
        if _system_name() == "Darwin":
            raise RuntimeError(
                "No hay dispositivos de captura. En Mac instala BlackHole "
                "(https://existential.audio/blackhole/) y vuelve a listar con "
                "`python main.py --list-system`."
            )
        raise RuntimeError(
            "No se encontraron dispositivos de audio. "
            "¿Está instalado PortAudio / el runtime de sounddevice?"
        )

    if device_arg is None:
        # Preferir BlackHole 2ch si existe; si no, el primer candidato.
        for device in candidates:
            if "blackhole 2ch" in device.name.lower():
                return device
        for device in candidates:
            if "blackhole" in device.name.lower():
                return device
        return candidates[0]

    if isinstance(device_arg, int) or str(device_arg).isdigit():
        index = int(device_arg)
        for device in list_devices():
            if device.index == index:
                return device
        raise ValueError(f"No existe el dispositivo con índice {index}.")

    needle = str(device_arg).lower()
    matches = [d for d in candidates if needle in d.name.lower()]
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
        self._use_wasapi_loopback = (
            _system_name() == "Windows"
            and "WASAPI" in device.hostapi_name.upper()
            and device.max_output_channels > 0
            and device.max_input_channels == 0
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
        if self._use_wasapi_loopback:
            extra_settings = sd.WasapiSettings(loopback=True)
            channels = min(self.channels, max(self.device.max_output_channels, 1))
            mode = "WASAPI loopback"
        else:
            channels = min(self.channels, max(self.device.max_input_channels, 1))
            if _system_name() == "Darwin" and self.device.is_system_audio_candidate:
                mode = "Core Audio (dispositivo virtual)"
            else:
                mode = "entrada estándar"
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
