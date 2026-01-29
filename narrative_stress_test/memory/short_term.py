"""Short-term ephemeral memory for single analysis runs."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from narrative_stress_test.schemas.narrative import NarrativeAnalysis
from narrative_stress_test.schemas.fracture import FractureAnalysis


@dataclass
class ShortTermMemory:
    """Ephemeral memory scoped to a single analysis run.

    Lifecycle:
        - Created at run start
        - Destroyed at run completion
        - Never persisted

    Attributes:
        input_text: The political text being analyzed.
        narrative_outputs: Outputs from all NarrativeAgents.
        fracture_data: Intermediate data from FractureAgent.
    """
    input_text: str = ""
    narrative_outputs: Dict[str, NarrativeAnalysis] = field(default_factory=dict)
    fracture_data: Optional[FractureAnalysis] = None

    def store_narrative_output(self, role: str, output: NarrativeAnalysis) -> None:
        """Store output from a NarrativeAgent.

        Args:
            role: The reader role identifier.
            output: The narrative analysis output.
        """
        self.narrative_outputs[role] = output

    def store_fracture_data(self, data: FractureAnalysis) -> None:
        """Store FractureAgent intermediate data.

        Args:
            data: The fracture analysis output.
        """
        self.fracture_data = data

    def destroy(self) -> None:
        """Explicitly destroy memory at run completion.

        Clears all stored data to ensure no persistence.
        """
        self.input_text = ""
        self.narrative_outputs.clear()
        self.fracture_data = None
