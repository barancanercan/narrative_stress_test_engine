"""Schemas for ModeratorAgent outputs."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class StressReport:
    """Final stress test report.

    Attributes:
        grouped_fractures: Aggregated and grouped fracture points.
        summary: High-level summary of narrative stress.
        debug_info: Debug statistics (not LLM-generated).
    """
    grouped_fractures: List[dict] = field(default_factory=list)
    summary: str = ""
    debug_info: dict = field(default_factory=dict)
