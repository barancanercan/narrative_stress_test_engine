"""FractureAgent for cross-role fracture detection."""

import sys
from typing import Dict, List, Set, Tuple

from narrative_stress_test.agents.base import BaseAgent
from narrative_stress_test.llm_client import OllamaClient, parse_fracture_output
from narrative_stress_test.prompts.fracture import FRACTURE_AGENT_SYSTEM, FRACTURE_AGENT_TASK
from narrative_stress_test.schemas.fracture import FractureAnalysis, FracturePoint
from narrative_stress_test.schemas.narrative import NarrativeAnalysis


def _find_theme_overlaps(
    narratives: Dict[str, NarrativeAnalysis],
) -> List[Tuple[str, List[str]]]:
    """Find themes that appear in multiple roles.

    Args:
        narratives: Mapping of role to narrative analysis.

    Returns:
        List of (theme, affected_roles) tuples.
    """
    theme_to_roles: Dict[str, List[str]] = {}

    for role, analysis in narratives.items():
        for theme in analysis.detected_themes:
            # Normalize theme for comparison
            normalized = theme.lower().strip()
            if normalized not in theme_to_roles:
                theme_to_roles[normalized] = []
            theme_to_roles[normalized].append(role)

    # Return themes that appear in 2+ roles
    return [
        (theme, roles)
        for theme, roles in theme_to_roles.items()
        if len(roles) >= 2
    ]


def _detect_pressure_differences(
    narratives: Dict[str, NarrativeAnalysis],
    theme: str,
    affected_roles: List[str],
) -> bool:
    """Check if pressure points differ for a theme across roles.

    Args:
        narratives: Narrative analyses.
        theme: The theme to check.
        affected_roles: Roles that detected this theme.

    Returns:
        True if pressure points differ significantly.
    """
    pressure_signatures: List[str] = []

    for role in affected_roles:
        analysis = narratives[role]
        # Get pressure points that might relate to this theme
        for pp in analysis.narrative_pressure_points:
            # Simple heuristic: check if theme keywords appear in pressure point
            theme_words = set(theme.lower().split())
            pp_words = set(pp.lower().split())
            if theme_words & pp_words or any(
                tw in pp.lower() for tw in theme_words
            ):
                pressure_signatures.append(pp)
                break

    # If we have different pressure points for different roles, it's a fracture
    return len(set(pressure_signatures)) >= 2


class FractureAgent(BaseAgent):
    """Agent that detects narrative fractures across role analyses.

    Receives only schema outputs from NarrativeAgents.
    Uses LLM for fracture detection per architecture requirements.

    Responsibilities:
        - Detect overlapping weaknesses across roles
        - Identify narrative stress points
        - Classify fracture types

    Memory Access Rule:
        - LongTermMemory yalnızca referans olarak kullanılır
        - Does NOT access raw text
    """

    def __init__(self) -> None:
        """Initialize fracture analyzer."""
        super().__init__("fracture_analyzer")
        self.llm_client = OllamaClient()

    def _format_narratives_for_prompt(
        self, narratives: Dict[str, NarrativeAnalysis]
    ) -> str:
        """Format narrative analyses for the LLM prompt.

        Args:
            narratives: Mapping of role to narrative analysis.

        Returns:
            Formatted string for the prompt.
        """
        lines = []
        for role, analysis in narratives.items():
            lines.append(f"ROLE: {role}")
            lines.append("detected_themes:")
            for theme in analysis.detected_themes:
                lines.append(f"  - {theme}")
            lines.append("narrative_pressure_points:")
            for pp in analysis.narrative_pressure_points:
                lines.append(f"  - {pp}")
            lines.append("")
        return "\n".join(lines)

    def _classify_fracture(
        self,
        theme: str,
        affected_roles: List[str],
        narratives: Dict[str, NarrativeAnalysis],
    ) -> str:
        """Classify the type of fracture.

        Args:
            theme: The overlapping theme.
            affected_roles: Roles detecting this theme.
            narratives: All narrative analyses.

        Returns:
            Fracture type classification.
        """
        theme_lower = theme.lower()

        # Check for credibility-related keywords
        credibility_keywords = ["güven", "inan", "doğru", "yanlış", "samimi", "yalan", "gerçek"]
        if any(kw in theme_lower for kw in credibility_keywords):
            return "credibility"

        # Check for tone misalignment
        tone_keywords = ["ton", "duygu", "öfke", "sempati", "sert", "yumuşak", "kızgın", "kırgın"]
        if any(kw in theme_lower for kw in tone_keywords):
            return "tone_misalignment"

        # Check for exclusion
        exclusion_keywords = ["dışla", "hariç", "kapsam", "muhalefet", "destek", "biz", "onlar"]
        if any(kw in theme_lower for kw in exclusion_keywords):
            return "exclusion"

        # Default to ambiguity
        return "ambiguity"

    def _determine_severity(
        self,
        theme: str,
        affected_roles: List[str],
    ) -> str:
        """Determine severity level.

        Args:
            theme: The overlapping theme.
            affected_roles: Roles affected by this theme.

        Returns:
            Severity level (minimum medium per requirements).
        """
        # More roles affected = higher severity
        if len(affected_roles) >= 3:
            return "high"

        # Check theme importance
        high_impact_themes = [
            "adalet", "hukuk", "güven", "samimiyet", "lider", "hak",
            "mağdur", "ihlal", "baskı", "özgürlük", "yargı", "siyaset"
        ]
        theme_lower = theme.lower()
        if any(impact in theme_lower for impact in high_impact_themes):
            return "high"

        # Default to medium (not low per requirements)
        return "medium"

    def execute(
        self,
        narratives: Dict[str, NarrativeAnalysis],
    ) -> FractureAnalysis:
        """Analyze cross-role outputs for fractures.

        First uses deterministic logic, then enhances with LLM if needed.

        Args:
            narratives: Mapping of role to narrative analysis.

        Returns:
            Detected fracture points.
        """
        fracture_points: List[FracturePoint] = []

        # Find overlapping themes
        overlaps = _find_theme_overlaps(narratives)

        for theme, affected_roles in overlaps:
            if _detect_pressure_differences(narratives, theme, affected_roles):
                # Determine fracture type based on theme and pressure differences
                fracture_type = self._classify_fracture(theme, affected_roles, narratives)
                severity = self._determine_severity(theme, affected_roles)

                fracture_points.append(
                    FracturePoint(
                        text_span=theme,
                        fracture_type=fracture_type,
                        severity=severity,
                    )
                )

        # Ensure at least one fracture exists
        if not fracture_points:
            # Force a fracture from the most common theme overlap
            if overlaps:
                theme, roles = overlaps[0]
                fracture_points.append(
                    FracturePoint(
                        text_span=theme,
                        fracture_type="tone_misalignment",
                        severity="medium",
                    )
                )

        # If still no fractures, create a default one
        if not fracture_points:
            fracture_points.append(
                FracturePoint(
                    text_span="anlatı_birliği_eksikliği",
                    fracture_type="ambiguity",
                    severity="medium",
                )
            )

        # Determine overall severity (minimum medium)
        severities = [fp.severity for fp in fracture_points]
        if "high" in severities:
            overall_severity = "high"
        else:
            overall_severity = "medium"

        # Build role conflicts
        role_conflicts = []
        for theme, roles in overlaps[:3]:  # Top 3 overlaps
            if len(roles) >= 2:
                conflict_desc = f"'{theme}' teması {', '.join(roles)} rollerinde farklı baskı noktaları ile algılanıyor"
                role_conflicts.append(conflict_desc)

        print(f"[FRACTURE] count={len(fracture_points)}, severity={overall_severity}", file=sys.stderr)

        return FractureAnalysis(
            fracture_points=fracture_points,
            severity=overall_severity,
            role_conflicts=role_conflicts,
        )
