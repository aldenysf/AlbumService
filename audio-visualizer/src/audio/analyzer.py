"""Análisis FFT en tiempo real → bandas de frecuencia y energía."""

from __future__ import annotations

import numpy as np


class SpectrumAnalyzer:
    def __init__(
        self,
        samplerate: int = 44100,
        fft_size: int = 2048,
        num_bands: int = 64,
        smoothing: float = 0.65,
        min_hz: float = 40.0,
        max_hz: float | None = None,
    ) -> None:
        self.samplerate = samplerate
        self.fft_size = fft_size
        self.num_bands = num_bands
        self.smoothing = smoothing
        self.min_hz = min_hz
        self.max_hz = max_hz or (samplerate / 2.0)

        self._buffer = np.zeros(fft_size, dtype=np.float32)
        self._window = np.hanning(fft_size).astype(np.float32)
        self._bands = np.zeros(num_bands, dtype=np.float32)
        self._band_edges = self._build_log_edges()

    def _build_log_edges(self) -> np.ndarray:
        # Bordes logarítmicos: más resolución en graves.
        edges = np.geomspace(self.min_hz, self.max_hz, self.num_bands + 1)
        return edges.astype(np.float32)

    def push(self, samples: np.ndarray) -> None:
        if samples.ndim > 1:
            mono = samples.mean(axis=1)
        else:
            mono = samples
        mono = mono.astype(np.float32, copy=False)

        n = len(mono)
        if n >= self.fft_size:
            self._buffer[:] = mono[-self.fft_size :]
        else:
            self._buffer = np.roll(self._buffer, -n)
            self._buffer[-n:] = mono

    def compute(self) -> np.ndarray:
        windowed = self._buffer * self._window
        spectrum = np.fft.rfft(windowed)
        magnitude = np.abs(spectrum).astype(np.float32)

        freqs = np.fft.rfftfreq(self.fft_size, d=1.0 / self.samplerate)
        band_values = np.zeros(self.num_bands, dtype=np.float32)

        for i in range(self.num_bands):
            lo, hi = self._band_edges[i], self._band_edges[i + 1]
            mask = (freqs >= lo) & (freqs < hi)
            if not np.any(mask):
                # Tomar el bin más cercano si la banda cae entre bins.
                idx = int(np.argmin(np.abs(freqs - (lo + hi) * 0.5)))
                band_values[i] = magnitude[idx]
            else:
                band_values[i] = float(np.mean(magnitude[mask]))

        # Escala perceptual aproximada + normalización suave.
        band_values = np.log1p(band_values * 8.0)
        peak = float(band_values.max()) if band_values.size else 0.0
        if peak > 1e-6:
            band_values /= peak

        self._bands = self.smoothing * self._bands + (1.0 - self.smoothing) * band_values
        return self._bands.copy()

    @property
    def bands(self) -> np.ndarray:
        return self._bands

    def energy_groups(self) -> tuple[float, float, float]:
        """Energía agregada grave / medio / agudo en [0, 1]."""
        bands = self._bands
        n = len(bands)
        if n == 0:
            return 0.0, 0.0, 0.0
        bass = float(np.mean(bands[: max(1, n // 6)]))
        mids = float(np.mean(bands[n // 6 : n // 2]))
        highs = float(np.mean(bands[n // 2 :]))
        return bass, mids, highs
