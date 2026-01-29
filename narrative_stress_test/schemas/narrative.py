"""Schemas for NarrativeAgent outputs."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class NarrativeAnalysis:
    """Perceptual analysis output from a NarrativeAgent.

    Attributes:
        role: The reader role identifier.
        detected_themes: Themes detected in the text.
        narrative_pressure_points: Points where narrative pressure is detected.
    """
    role: str = ""
    detected_themes: List[str] = field(default_factory=list)
    narrative_pressure_points: List[str] = field(default_factory=list)
