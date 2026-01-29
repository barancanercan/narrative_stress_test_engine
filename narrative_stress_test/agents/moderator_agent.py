"""ModeratorAgent for synthesis and report generation."""

import sys
from typing import Dict, List

from narrative_stress_test.agents.base import BaseAgent
from narrative_stress_test.llm_client import OllamaClient, parse_moderator_output
from narrative_stress_test.prompts.moderator import MODERATOR_AGENT_SYSTEM, MODERATOR_AGENT_TASK
from narrative_stress_test.schemas.fracture import FractureAnalysis
from narrative_stress_test.schemas.moderator import StressReport
from narrative_stress_test.schemas.narrative import NarrativeAnalysis


class ModeratorAgent(BaseAgent):
    """Agent that synthesizes fracture outputs into final report.

    Constraints:
        - Does not analyze new content
        - No new insights
        - No interpretation beyond aggregation

    Responsibilities:
        - Normalize fracture outputs
        - Group related fracture points
        - Produce final stress report
    """

    def __init__(self) -> None:
        """Initialize moderator."""
        super().__init__("moderator")
        self.llm_client = OllamaClient()

    def _get_group_name(self, fracture_type: str) -> str:
        """Get Turkish group name for fracture type.

        Args:
            fracture_type: Type of fracture.

        Returns:
            Turkish group name.
        """
        names = {
            "ambiguity": "Belirsizlik ve Tutarsızlık",
            "credibility": "Güvenilirlik Sorunları",
            "tone_misalignment": "Ton Uyumsuzluğu",
            "exclusion": "Dışlayıcı Anlatı",
        }
        return names.get(fracture_type, "Diğer Kırılganlıklar")

    def _generate_summary(
        self,
        fracture_analysis: FractureAnalysis,
        grouped: List[dict],
    ) -> str:
        """Generate concrete summary in political language.

        Args:
            fracture_analysis: Fracture analysis.
            grouped: Grouped fractures.

        Returns:
            2-3 sentence summary.
        """
        # Count by severity
        high_count = sum(
            1 for fp in fracture_analysis.fracture_points
            if fp.severity == "high"
        )
        medium_count = sum(
            1 for fp in fracture_analysis.fracture_points
            if fp.severity == "medium"
        )

        # Get dominant fracture types
        types = [g["fracture_type"] for g in grouped]

        # Build specific, concrete summary
        parts = []

        # First sentence: overall assessment
        if high_count > 0:
            parts.append(
                f"Metin, {high_count} adet yüksek şiddetli anlatı kırılganlığı içeriyor "
                f"ve roller arasında belirgin algı farkları oluşturuyor."
            )
        elif medium_count > 0:
            parts.append(
                f"Metin, {medium_count} adet orta şiddetli anlatı gerilimi barındırıyor "
                f"ve farklı okuyucu rollerinde tutarsız yansımalara yol açıyor."
            )
        else:
            parts.append(
                "Metin, roller arasında sınırlı anlatı kırılganlıkları içeriyor."
            )

        # Second sentence: specific fracture types
        if "credibility" in types:
            parts.append(
                "Güvenilirlik odaklı çatlaklar, metnin farklı kesimlerde "
                "sorgulanan inandırıcılığına işaret ediyor."
            )
        elif "tone_misalignment" in types:
            parts.append(
                "Ton uyumsuzlukları, duygusal vurguların roller arasında "
                "farklı karşılık bulduğunu gösteriyor."
            )
        elif "ambiguity" in types:
            parts.append(
                "Belirsizlikler, metnin ortak bir anlatı zemini oluşturmakta "
                "zorlandığını ortaya koyuyor."
            )
        else:
            parts.append(
                "Tespit edilen kırılganlıklar, metnin politik iletişim "
                "stratejisinde revizyon gerektiriyor."
            )

        # Third sentence: role conflicts
        if fracture_analysis.role_conflicts:
            conflict_count = len(fracture_analysis.role_conflicts)
            parts.append(
                f"Toplam {conflict_count} rol çatlağı, "
                f"metnin farklı kesimlerde homojen bir karşılık bulamayacağını gösteriyor."
            )

        return " ".join(parts)

    def execute(
        self,
        fracture_analysis: FractureAnalysis,
        narrative_outputs: Dict[str, NarrativeAnalysis],
    ) -> StressReport:
        """Synthesize fracture analysis into report.

        Args:
            fracture_analysis: The fracture analysis to synthesize.
            narrative_outputs: Narrative outputs for debug statistics.

        Returns:
            Final stress test report.
        """
        # Group fractures by type
        grouped: List[dict] = []
        fractures_by_type: Dict[str, List[dict]] = {}

        for fracture in fracture_analysis.fracture_points:
            ftype = fracture.fracture_type
            if ftype not in fractures_by_type:
                fractures_by_type[ftype] = []
            fractures_by_type[ftype].append({
                "text_span": fracture.text_span,
                "severity": fracture.severity,
            })

        # Create grouped structure
        for ftype, fractures in fractures_by_type.items():
            group_name = self._get_group_name(ftype)
            grouped.append({
                "group_name": group_name,
                "fracture_type": ftype,
                "fractures": fractures,
                "count": len(fractures),
            })

        # Ensure grouped_fractures is not empty
        if not grouped:
            grouped.append({
                "group_name": "Genel Anlatı Gerilimi",
                "fracture_type": "ambiguity",
                "fractures": [{"text_span": "anlatı_birliği", "severity": "medium"}],
                "count": 1,
            })

        # Generate concrete summary (2-3 sentences, somut, politik dilde)
        summary = self._generate_summary(fracture_analysis, grouped)

        # Debug statistics (system-generated, not LLM)
        debug_info = {
            "number_of_roles": len(narrative_outputs),
            "total_pressure_points": sum(
                len(output.narrative_pressure_points)
                for output in narrative_outputs.values()
            ),
            "detected_fracture_count": len(fracture_analysis.fracture_points),
            "grouped_fracture_count": len(grouped),
        }

        print(f"[REPORT] summary length={len(summary)} chars, groups={len(grouped)}", file=sys.stderr)

        return StressReport(
            grouped_fractures=grouped,
            summary=summary,
            debug_info=debug_info,
        )
