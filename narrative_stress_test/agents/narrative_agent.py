"""NarrativeAgent for role-based perceptual analysis."""

import sys
from typing import List

from narrative_stress_test.agents.base import BaseAgent
from narrative_stress_test.llm_client import OllamaClient, parse_narrative_output
from narrative_stress_test.prompts.narrative import NARRATIVE_AGENT_SYSTEM, NARRATIVE_AGENT_TASK
from narrative_stress_test.schemas.narrative import NarrativeAnalysis


READER_ROLES = [
    "opposition_reader",
    "supporter_reader",
    "undecided_voter",
    "media_editor",
]


class NarrativeAgent(BaseAgent):
    """Agent that analyzes text through a specific reader role lens.

    Hard Rules:
        - No recommendations
        - No rewriting
        - No meta-commentary
        - No reasoning explanation

    Output Schema:
        - role
        - detected_themes
        - narrative_pressure_points
    """

    def __init__(self, role: str) -> None:
        """Initialize with a reader role.

        Args:
            role: One of the supported reader roles.

        Raises:
            ValueError: If role is not supported.
        """
        if role not in READER_ROLES:
            raise ValueError(f"Invalid role: {role}. Must be one of {READER_ROLES}")
        super().__init__(role)
        self.llm_client = OllamaClient()

    def execute(self, text: str) -> NarrativeAnalysis:
        """Analyze text from the assigned role's perspective.

        Args:
            text: The political text to analyze.

        Returns:
            Structured perceptual analysis.
        """
        system_prompt = NARRATIVE_AGENT_SYSTEM.format(role=self.role)
        user_prompt = NARRATIVE_AGENT_TASK.format(role=self.role, text=text)

        try:
            result = self.llm_client.generate_structured(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                parser=parse_narrative_output,
                max_retries=2,
            )

            print(
                f"[ROLE] {self.role} → themes:{len(result['detected_themes'])} pressure_points:{len(result['narrative_pressure_points'])}",
                file=sys.stderr,
            )

            return NarrativeAnalysis(
                role=self.role,
                detected_themes=result["detected_themes"],
                narrative_pressure_points=result["narrative_pressure_points"],
            )
        except RuntimeError as e:
            print(f"[ERROR] {self.role} failed: {e}", file=sys.stderr)
            raise
