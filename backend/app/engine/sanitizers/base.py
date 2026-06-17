"""
IsoCDR Base Sanitizer
Abstract base class for all file type sanitizers.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from app.models.schemas import ThreatDetail, ThreatReport, ThreatSeverity


class BaseSanitizer(ABC):
    """
    Abstract base class for file sanitizers.
    Each file type implements its own sanitization logic.
    """

    SUPPORTED_EXTENSIONS: List[str] = []
    SUPPORTED_MIMES: List[str] = []

    def __init__(self):
        self.threats_found: List[ThreatDetail] = []

    def add_threat(self, threat: ThreatDetail):
        """Record a detected threat."""
        self.threats_found.append(threat)

    def get_threat_report(self) -> ThreatReport:
        """Generate threat report from findings."""
        if not self.threats_found:
            return ThreatReport(
                total_threats=0,
                max_severity=ThreatSeverity.NONE,
                threats=[],
                risk_score=0.0,
                summary="No threats detected. File appears clean.",
            )

        # Calculate max severity
        severity_order = {
            ThreatSeverity.NONE: 0,
            ThreatSeverity.LOW: 1,
            ThreatSeverity.MEDIUM: 2,
            ThreatSeverity.HIGH: 3,
            ThreatSeverity.CRITICAL: 4,
        }

        max_sev = max(self.threats_found, key=lambda t: severity_order[t.severity])

        # Calculate risk score (0-100)
        score = 0.0
        for threat in self.threats_found:
            score += {
                ThreatSeverity.NONE: 0,
                ThreatSeverity.LOW: 5,
                ThreatSeverity.MEDIUM: 15,
                ThreatSeverity.HIGH: 30,
                ThreatSeverity.CRITICAL: 50,
            }[threat.severity]
        score = min(score, 100.0)

        # Generate summary
        threat_types = set(t.threat_type.value for t in self.threats_found)
        summary = (
            f"Detected {len(self.threats_found)} threat(s) "
            f"including: {', '.join(threat_types)}. "
            f"All threats have been neutralized."
        )

        return ThreatReport(
            total_threats=len(self.threats_found),
            max_severity=max_sev.severity,
            threats=self.threats_found,
            risk_score=score,
            summary=summary,
        )

    @abstractmethod
    async def sanitize(self, input_path: Path, output_path: Path) -> ThreatReport:
        """
        Sanitize a file and write the clean version to output_path.

        Args:
            input_path: Path to the original (untrusted) file
            output_path: Path to write the sanitized file

        Returns:
            ThreatReport with all findings
        """
        pass

    @classmethod
    def supports_file(cls, extension: str, mime_type: str = "") -> bool:
        """Check if this sanitizer supports the given file type."""
        ext_match = extension.lower() in cls.SUPPORTED_EXTENSIONS
        mime_match = mime_type in cls.SUPPORTED_MIMES if mime_type else False
        return ext_match or mime_match
