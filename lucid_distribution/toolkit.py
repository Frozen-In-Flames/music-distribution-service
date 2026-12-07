"""Toolkit registry: the artist-facing differentiator, stated honestly.

Two axes are kept separate for every tool, because conflating them is how
roadmap promises get sold as shipped support:
- tool_status: what the tool itself is (SHIPPED, or PARTIAL where the
  record says parts are still being built).
- service_integration: what this service's connection to it is in v1
  (a registry link, the Kindling registry and cadence this service runs,
  or an interface only).
"""

import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional


class ToolStatus(Enum):
    SHIPPED = "SHIPPED"
    PARTIAL = "PARTIAL"


class Integration(Enum):
    REGISTRY_LINK = "REGISTRY_LINK"
    REGISTRY_AND_CADENCE = "REGISTRY_AND_CADENCE"
    INTERFACE_ONLY = "INTERFACE_ONLY"


@dataclass
class ToolkitEntry:
    name: str
    role: str
    tool_status: ToolStatus
    service_integration: Integration
    evidence: str
    integration_note: str
    url: Optional[str] = None


class ToolkitRegistry:
    def __init__(self, entries):
        self._entries = list(entries)

    @classmethod
    def load(cls, path) -> "ToolkitRegistry":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        entries = [
            ToolkitEntry(
                name=raw["name"],
                role=raw["role"],
                tool_status=ToolStatus(raw["tool_status"]),
                service_integration=Integration(raw["service_integration"]),
                evidence=raw["evidence"],
                integration_note=raw["integration_note"],
                url=raw.get("url"),
            )
            for raw in data["tools"]
        ]
        return cls(entries)

    def entries(self) -> list:
        return list(self._entries)

    def get(self, name: str) -> ToolkitEntry:
        for entry in self._entries:
            if entry.name.lower() == name.lower():
                return entry
        raise KeyError(name)

    def shipped(self) -> list:
        return [e for e in self._entries if e.tool_status is ToolStatus.SHIPPED]

    def interface_only_integrations(self) -> list:
        return [e for e in self._entries if e.service_integration is Integration.INTERFACE_ONLY]
