"""Interfaz base para estilos visuales intercambiables."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
import pygame


class Visual(ABC):
    name: str = "base"

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height

    def resize(self, width: int, height: int) -> None:
        self.width = width
        self.height = height

    @abstractmethod
    def draw(
        self,
        surface: pygame.Surface,
        bands: np.ndarray,
        bass: float,
        mids: float,
        highs: float,
        dt: float,
    ) -> None:
        raise NotImplementedError
