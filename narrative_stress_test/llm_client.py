"""Ollama LLM client for local model inference."""

import json
import os
import re
from typing import Any, Dict, List, Optional

import requests


class OllamaClient:
    """Client for Ollama API."""

    def __init__(
        self,
        model: str = None,
        base_url: str = None,
        temperature: float = None,
        top_p: float = None,
        timeout: int = None,
    ) -> None:
        # Load from environment variables with defaults
        model = model or os.getenv("OLLAMA_MODEL", "qwen2.5:7b-instruct")
        base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        temperature = temperature if temperature is not None else float(os.getenv("TEMPERATURE", "0.3"))
        top_p = top_p if top_p is not None else float(os.getenv("TOP_P", "0.9"))
        timeout = timeout if timeout is not None else int(os.getenv("TIMEOUT", "300"))
        """Initialize Ollama client.

        Args:
            model: Model name to use.
            base_url: Ollama API base URL.
            temperature: Sampling temperature.
            top_p: Nucleus sampling parameter.
            timeout: Request timeout in seconds.
        """
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.top_p = top_p
        self.timeout = timeout

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_retries: int = 2,
    ) -> str:
        """Generate text using Ollama API.

        Args:
            system_prompt: System prompt.
            user_prompt: User prompt.
            max_retries: Maximum number of retries on failure.

        Returns:
            Generated text.

        Raises:
            RuntimeError: If generation fails after retries.
        """
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": user_prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "top_p": self.top_p,
            },
        }

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                response = requests.post(
                    url,
                    json=payload,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                result = response.json()
                return result.get("response", "").strip()
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    continue

        raise RuntimeError(
            f"LLM generation failed after {max_retries + 1} attempts: {last_error}"
        )

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        parser: Any,
        max_retries: int = 2,
    ) -> Any:
        """Generate and parse structured output.

        Args:
            system_prompt: System prompt.
            user_prompt: User prompt.
            parser: Function to parse the output.
            max_retries: Maximum retries on parse failure.

        Returns:
            Parsed output.

        Raises:
            RuntimeError: If parsing fails after retries.
        """
        last_error = None
        for attempt in range(max_retries + 1):
            try:
                raw_output = self.generate(system_prompt, user_prompt, max_retries=0)
                return parser(raw_output)
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    continue

        raise RuntimeError(
            f"Failed to parse LLM output after {max_retries + 1} attempts: {last_error}"
        )


def parse_narrative_output(raw: str) -> Dict[str, List[str]]:
    """Parse narrative agent output.

    Args:
        raw: Raw LLM output.

    Returns:
        Dict with detected_themes and narrative_pressure_points.

    Raises:
        ValueError: If parsing fails.
    """
    themes: List[str] = []
    pressure_points: List[str] = []

    # Parse detected_themes
    themes_match = re.search(
        r"detected_themes:\s*\n((?:- .+\n?)+)",
        raw,
        re.IGNORECASE,
    )
    if themes_match:
        themes_section = themes_match.group(1)
        themes = [
            line.strip()[2:].strip()
            for line in themes_section.strip().split("\n")
            if line.strip().startswith("- ")
        ]

    # Parse narrative_pressure_points
    pressure_match = re.search(
        r"narrative_pressure_points:\s*\n((?:- .+\n?)+)",
        raw,
        re.IGNORECASE,
    )
    if pressure_match:
        pressure_section = pressure_match.group(1)
        pressure_points = [
            line.strip()[2:].strip()
            for line in pressure_section.strip().split("\n")
            if line.strip().startswith("- ")
        ]

    if len(themes) < 3 or len(pressure_points) < 3:
        raise ValueError(
            f"Insufficient output: themes={len(themes)}, pressure_points={len(pressure_points)}"
        )

    return {
        "detected_themes": themes,
        "narrative_pressure_points": pressure_points,
    }


def parse_fracture_output(raw: str) -> Dict[str, Any]:
    """Parse fracture agent output.

    Args:
        raw: Raw LLM output.

    Returns:
        Dict with fracture_points, severity, and role_conflicts.

    Raises:
        ValueError: If parsing fails.
    """
    fracture_points: List[Dict[str, Any]] = []
    severity: str = "medium"
    role_conflicts: List[str] = []

    # Parse fracture_points
    # Look for fracture points in the format:
    # - text_span: "..."
    #   fracture_type: "..."
    #   affected_roles:
    #     - role1
    #     - role2
    #   severity: "..."
    fracture_section_match = re.search(
        r"fracture_points:\s*\n((?:  - .+\n(?:    .+\n?)*?)+)",
        raw,
        re.IGNORECASE,
    )

    if fracture_section_match:
        section = fracture_section_match.group(1)
        # Split into individual fracture points
        # Each starts with "  - text_span:"
        entries = re.split(r"\n  - (?=text_span:)", section)

        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue

            # Ensure it starts with text_span
            if not entry.startswith("text_span:"):
                entry = "text_span:" + entry

            text_span_match = re.search(r'text_span:\s*["\']?([^"\'\n]+)["\']?', entry)
            fracture_type_match = re.search(r'fracture_type:\s*["\']?([^"\'\n]+)["\']?', entry)
            sev_match = re.search(r'severity:\s*["\']?([^"\'\n]+)["\']?', entry)

            # Parse affected_roles list
            roles_match = re.search(
                r'affected_roles:\s*\n((?:    - .+\n?)+)',
                entry
            )
            affected_roles: List[str] = []
            if roles_match:
                roles_section = roles_match.group(1)
                affected_roles = [
                    line.strip()[6:].strip().strip('"\'')
                    for line in roles_section.strip().split("\n")
                    if line.strip().startswith("- ")
                ]

            if text_span_match and fracture_type_match:
                fracture_points.append({
                    "text_span": text_span_match.group(1).strip().strip('"\''),
                    "fracture_type": fracture_type_match.group(1).strip().strip('"\''),
                    "severity": sev_match.group(1).strip().strip('"\'') if sev_match else "medium",
                    "affected_roles": affected_roles,
                })

    # Parse severity (overall)
    severity_match = re.search(
        r'^severity:\s*["\']?([^"\'\n]+)["\']?',
        raw,
        re.IGNORECASE | re.MULTILINE,
    )
    if severity_match:
        severity = severity_match.group(1).strip().strip('"\'')

    # Parse role_conflicts
    conflicts_match = re.search(
        r"role_conflicts:\s*\n((?:  - .+\n?)+)",
        raw,
        re.IGNORECASE,
    )
    if conflicts_match:
        conflicts_section = conflicts_match.group(1)
        role_conflicts = [
            line.strip()[2:].strip().strip('"\'')
            for line in conflicts_section.strip().split("\n")
            if line.strip().startswith("- ")
        ]

    if not fracture_points:
        raise ValueError(f"No fracture points found in output: {raw[:200]}")

    # Ensure minimum severity is medium per architecture
    if severity.lower() == "low":
        severity = "medium"

    return {
        "fracture_points": fracture_points,
        "severity": severity,
        "role_conflicts": role_conflicts,
    }


def parse_moderator_output(raw: str) -> Dict[str, Any]:
    """Parse moderator agent output.

    Args:
        raw: Raw LLM output.

    Returns:
        Dict with grouped_fractures and summary.

    Raises:
        ValueError: If parsing fails.
    """
    grouped_fractures: List[Dict[str, Any]] = []
    summary: str = ""

    # Parse grouped_fractures
    # Look for grouped fractures in the format:
    # - group_name: "..."
    #   fracture_type: "..."
    #   fractures:
    #     - text_span: "..."
    #       severity: "..."
    #   count: N
    grouped_section_match = re.search(
        r"grouped_fractures:\s*\n((?:  - .+\n(?:    .+\n?)*?)+)",
        raw,
        re.IGNORECASE,
    )

    if grouped_section_match:
        section = grouped_section_match.group(1)
        # Split into individual groups
        entries = re.split(r"\n  - (?=group_name:)", section)

        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue

            if not entry.startswith("group_name:"):
                entry = "group_name:" + entry

            group_name_match = re.search(r'group_name:\s*["\']?([^"\'\n]+)["\']?', entry)
            fracture_type_match = re.search(r'fracture_type:\s*["\']?([^"\'\n]+)["\']?', entry)
            count_match = re.search(r'count:\s*(\d+)', entry)

            # Parse fractures list within the group
            fractures: List[Dict[str, str]] = []
            fractures_match = re.search(
                r'fractures:\s*\n((?:      - .+\n(?:        .+\n?)*?)+)',
                entry
            )
            if fractures_match:
                frac_section = fractures_match.group(1)
                frac_entries = re.split(r'\n      - ', frac_section)
                for frac_entry in frac_entries:
                    frac_entry = frac_entry.strip()
                    if not frac_entry:
                        continue
                    if not frac_entry.startswith("text_span:"):
                        frac_entry = "text_span:" + frac_entry

                    ts_match = re.search(r'text_span:\s*["\']?([^"\'\n]+)["\']?', frac_entry)
                    sev_match = re.search(r'severity:\s*["\']?([^"\'\n]+)["\']?', frac_entry)

                    if ts_match:
                        fractures.append({
                            "text_span": ts_match.group(1).strip().strip('"\''),
                            "severity": sev_match.group(1).strip().strip('"\'') if sev_match else "medium",
                        })

            if group_name_match and fracture_type_match:
                grouped_fractures.append({
                    "group_name": group_name_match.group(1).strip().strip('"\''),
                    "fracture_type": fracture_type_match.group(1).strip().strip('"\''),
                    "fractures": fractures,
                    "count": int(count_match.group(1)) if count_match else len(fractures),
                })

    # Parse summary (handle multiline with |)
    summary_match = re.search(
        r'^summary:\s*\|?\s*\n?((?:(?:  )?[^\n]+\n?)+)',
        raw,
        re.IGNORECASE | re.MULTILINE,
    )
    if summary_match:
        summary = summary_match.group(1).strip()
        # Remove leading spaces from each line
        summary = '\n'.join(line.strip() for line in summary.split('\n'))

    if not grouped_fractures:
        raise ValueError(f"No grouped fractures found in output: {raw[:200]}")

    if not summary:
        raise ValueError(f"No summary found in output: {raw[:200]}")

    return {
        "grouped_fractures": grouped_fractures,
        "summary": summary,
    }
