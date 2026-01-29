"""Schemas for FractureAgent outputs."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class FractureType(Enum):
    """Types of narrative fractures."""
    AMBIGUITY = "ambiguity"
    CREDIBILITY = "credibility"
    TONE_MISALIGNMENT = "tone_misalignment"
    EXCLUSION = "exclusion"


class Severity(Enum):
    """Severity levels for fracture points."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class FracturePoint:
    """A single detected fracture point.

    Attributes:
        text_span: The relevant text segment.
        fracture_type: Classification of the fracture.
        severity: Severity level of the fracture.
    """
    text_span: str = ""
    fracture_type: str = ""
    severity: str = ""


@dataclass
class FractureAnalysis:
    """Complete fracture analysis output.

    Attributes:
        fracture_points: List of detected fracture points.
        severity: Overall severity assessment.
        role_conflicts: Conflicts detected between roles.
    """
    fracture_points: List[FracturePoint] = field(default_factory=list)
    severity: str = ""
    role_conflicts: List[str] = field(default_factory=list)
