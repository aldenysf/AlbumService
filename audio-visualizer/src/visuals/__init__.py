from .base import Visual
from .spectrum import SpectrumBarsVisual

VISUALS = {
    "spectrum": SpectrumBarsVisual,
}

__all__ = ["Visual", "SpectrumBarsVisual", "VISUALS"]
