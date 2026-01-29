"""Main orchestration for Narrative Stress Test Engine."""

import json
import os
import sys
from typing import Dict

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from narrative_stress_test.agents.narrative_agent import NarrativeAgent, READER_ROLES
from narrative_stress_test.agents.fracture_agent import FractureAgent
from narrative_stress_test.agents.moderator_agent import ModeratorAgent
from narrative_stress_test.memory.short_term import ShortTermMemory
from narrative_stress_test.memory.long_term import LongTermMemory
from narrative_stress_test.schemas.narrative import NarrativeAnalysis
from narrative_stress_test.schemas.fracture import FractureAnalysis
from narrative_stress_test.schemas.moderator import StressReport


class StressTestEngine:
    """Orchestrates the narrative stress test pipeline.

    Note:
        LongTermMemory is injected but not mutated in this pipeline.
        Pattern promotion is an explicit future step.

    Flow:
        1. Input text -> ShortTermMemory
        2. Independent NarrativeAgent runs (per role)
        3. FractureAgent analyzes schema outputs only
        4. ModeratorAgent synthesizes final report
    """

    def __init__(self, long_term_memory: LongTermMemory) -> None:
        """Initialize engine with long-term memory dependency.

        Args:
            long_term_memory: Long-term memory instance (dependency injection).
        """
        self.long_term_memory = long_term_memory
        self.fracture_agent = FractureAgent()
        self.moderator_agent = ModeratorAgent()

    def run(self, text: str) -> StressReport:
        """Execute full stress test pipeline.

        Args:
            text: Political text to analyze.

        Returns:
            Final stress test report.
        """
        short_term_memory = ShortTermMemory(input_text=text)

        try:
            narrative_outputs = self._run_narrative_agents(text)
            for role, output in narrative_outputs.items():
                short_term_memory.store_narrative_output(role, output)

            fracture_analysis = self.fracture_agent.execute(narrative_outputs)

            stress_report = self.moderator_agent.execute(
                fracture_analysis, narrative_outputs
            )
            return stress_report
        finally:
            short_term_memory.destroy()

    def _run_narrative_agents(self, text: str) -> Dict[str, NarrativeAnalysis]:
        """Run NarrativeAgents for all roles.

        Sequential execution for determinism.

        Args:
            text: Political text to analyze.

        Returns:
            Mapping of role to narrative analysis output.
        """
        outputs: Dict[str, NarrativeAnalysis] = {}
        for role in READER_ROLES:
            agent = NarrativeAgent(role=role)
            outputs[role] = agent.execute(text)
        return outputs


def main() -> None:
    """Entry point for stress test execution."""
    long_term_memory = LongTermMemory()
    engine = StressTestEngine(long_term_memory=long_term_memory)

    with open("test_input_short.txt", "r", encoding="utf-8") as f:
        sample_text = f.read()

    report = engine.run(text=sample_text)

    # Print structured report as JSON
    output = {
        "grouped_fractures": report.grouped_fractures,
        "summary": report.summary,
        "debug_info": report.debug_info,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
