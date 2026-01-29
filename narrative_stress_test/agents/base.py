"""Base agent class with common functionality."""

from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """Abstract base class for all agents.

    Agents do not self-direct or recurse.
    Each agent has a deterministic role.
    """

    def __init__(self, role: str) -> None:
        """Initialize agent with a specific role.

        Args:
            role: The agent's role identifier.
        """
        self.role = role

    @abstractmethod
    def execute(self, *args: Any, **kwargs: Any) -> Any:
        """Execute the agent's primary function.

        Returns:
            Structured output per agent specification.
        """
        pass
