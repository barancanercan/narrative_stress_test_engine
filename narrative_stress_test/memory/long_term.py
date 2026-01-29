"""Long-term memory for behavioral patterns only."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from pathlib import Path
import json


class PatternLifecycle(Enum):
    """Lifecycle states for patterns."""
    CANDIDATE = "candidate"
    ACTIVE = "active"
    DORMANT = "dormant"
    ARCHIVED = "archived"


@dataclass
class FracturePattern:
    """A stored fracture pattern.

    Attributes:
        pattern_id: Unique identifier.
        fracture_type: Type of fracture.
        affected_roles: Roles affected by this pattern.
        semantic_category: Semantic weakness category.
        occurrence_count: Number of times observed.
        first_seen: First observation timestamp.
        last_seen: Last observation timestamp.
        average_severity: Average severity score.
        lifecycle: Current lifecycle state.
    """
    pattern_id: str = ""
    fracture_type: str = ""
    affected_roles: List[str] = field(default_factory=list)
    semantic_category: str = ""
    occurrence_count: int = 0
    first_seen: datetime = field(default_factory=datetime.utcnow)
    last_seen: datetime = field(default_factory=datetime.utcnow)
    average_severity: float = 0.0
    lifecycle: PatternLifecycle = PatternLifecycle.CANDIDATE


@dataclass
class LongTermMemory:
    """Persistent memory storing patterns, not content.

    Disallowed:
        - Raw political texts
        - Full analysis outputs
        - One-off observations

    Access Rules:
        - Read-only during stress test execution
        - NarrativeAgents never access this memory
        - FractureAgent may only check pattern matches
        - ModeratorAgent may only label known patterns
        - No agent may alter behavior based on patterns

    Promotion Rules:
        - Minimum occurrences: 3 runs
        - Time spread: at least 2 separate days
        - Average severity: medium or higher
        - Role diversity: at least 2 roles
        - Promotion is rule-based, NOT LLM-decided

    Attributes:
        patterns: Stored fracture patterns.
        storage_path: Path for persistence.
    """
    patterns: Dict[str, FracturePattern] = field(default_factory=dict)
    storage_path: Path = field(default_factory=lambda: Path("memory.json"))

    def load(self) -> None:
        """Load memory from disk if exists."""
        if not self.storage_path.exists():
            return
        # Implementation deferred to persistence layer

    def save(self) -> None:
        """Save memory to disk."""
        # Implementation deferred to persistence layer
        pass

    def find_matching_patterns(
        self,
        fracture_type: str,
        affected_roles: List[str],
        semantic_category: str
    ) -> List[FracturePattern]:
        """Find patterns matching given criteria.

        Args:
            fracture_type: Type of fracture to match.
            affected_roles: Roles affected.
            semantic_category: Semantic category to match.

        Returns:
            List of matching patterns.
        """
        matches = []
        for pattern in self.patterns.values():
            if pattern.fracture_type != fracture_type:
                continue
            if pattern.semantic_category != semantic_category:
                continue
            if not any(role in pattern.affected_roles for role in affected_roles):
                continue
            matches.append(pattern)
        return matches

    def _check_promotion_eligibility(self, pattern: FracturePattern) -> bool:
        """Check if pattern meets promotion criteria.

        Rules:
            - Minimum 3 occurrences
            - At least 2 separate days
            - Average severity >= medium (1.0)
            - At least 2 roles affected

        Args:
            pattern: Pattern to evaluate.

        Returns:
            True if eligible for promotion.
        """
        if pattern.occurrence_count < 3:
            return False

        days_spread = (pattern.last_seen - pattern.first_seen).days
        if days_spread < 1:
            return False

        severity_threshold = 1.0
        if pattern.average_severity < severity_threshold:
            return False

        if len(pattern.affected_roles) < 2:
            return False

        return True

    def promote_pattern(self, pattern_id: str) -> bool:
        """Promote a pattern to active status if eligible.

        Args:
            pattern_id: ID of pattern to promote.

        Returns:
            True if promotion occurred.
        """
        pattern = self.patterns.get(pattern_id)
        if not pattern:
            return False

        if pattern.lifecycle != PatternLifecycle.CANDIDATE:
            return False

        if not self._check_promotion_eligibility(pattern):
            return False

        pattern.lifecycle = PatternLifecycle.ACTIVE
        return True
