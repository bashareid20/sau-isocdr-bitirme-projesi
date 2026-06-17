"""
IsoCDR Threat Analyzer
Performs pre-sanitization threat analysis on uploaded files.
"""

import hashlib
import logging
import mimetypes
import re
from pathlib import Path
from typing import Dict, List, Tuple

from app.models.schemas import ThreatDetail, ThreatSeverity, ThreatType

logger = logging.getLogger(__name__)


class ThreatAnalyzer:
    """Pre-sanitization file threat analyzer."""

    # Known malicious signatures (magic bytes)
    EXECUTABLE_SIGNATURES = {
        b'MZ': 'Windows Executable (PE)',
        b'\x7fELF': 'Linux Executable (ELF)',
        b'#!/': 'Shell Script',
        b'PK\x03\x04': 'ZIP Archive (may contain macros)',
    }

    SUSPICIOUS_STRINGS = [
        (rb'powershell', ThreatSeverity.CRITICAL, 'PowerShell command'),
        (rb'cmd\.exe', ThreatSeverity.CRITICAL, 'Command prompt reference'),
        (rb'WScript\.Shell', ThreatSeverity.CRITICAL, 'Windows Script Host'),
        (rb'Shell\.Application', ThreatSeverity.HIGH, 'Shell Application'),
        (rb'CreateObject', ThreatSeverity.HIGH, 'COM Object creation'),
        (rb'AutoOpen', ThreatSeverity.HIGH, 'Auto-open macro'),
        (rb'Auto_Open', ThreatSeverity.HIGH, 'Auto-open macro'),
        (rb'Document_Open', ThreatSeverity.HIGH, 'Document open macro'),
        (rb'Workbook_Open', ThreatSeverity.HIGH, 'Workbook open macro'),
        (rb'eval\s*\(', ThreatSeverity.HIGH, 'Code evaluation'),
        (rb'exec\s*\(', ThreatSeverity.HIGH, 'Code execution'),
        (rb'base64', ThreatSeverity.MEDIUM, 'Base64 encoding (possible obfuscation)'),
        (rb'\\x[0-9a-f]{2}', ThreatSeverity.MEDIUM, 'Hex-encoded content'),
    ]

    @staticmethod
    def compute_hash(file_path: Path) -> str:
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def validate_mime(file_path: Path, expected_extension: str) -> Tuple[str, bool]:
        guessed_type, _ = mimetypes.guess_type(str(file_path))
        ext_type, _ = mimetypes.guess_type(f"file{expected_extension}")
        is_valid = guessed_type == ext_type if guessed_type and ext_type else True
        return guessed_type or "application/octet-stream", is_valid

    def analyze(self, file_path: Path) -> List[ThreatDetail]:
        threats = []
        try:
            content = file_path.read_bytes()
            # Check for executable signatures
            for sig, desc in self.EXECUTABLE_SIGNATURES.items():
                if content[:len(sig)] == sig and file_path.suffix.lower() not in ['.docx', '.xlsx', '.pptx', '.zip']:
                    threats.append(ThreatDetail(
                        threat_type=ThreatType.EXECUTABLE,
                        severity=ThreatSeverity.CRITICAL,
                        description=f"File signature matches: {desc}",
                        location="File header", action_taken="flagged",
                    ))

            # Check for suspicious strings
            for pattern, severity, desc in self.SUSPICIOUS_STRINGS:
                if re.search(pattern, content, re.IGNORECASE):
                    threats.append(ThreatDetail(
                        threat_type=ThreatType.HIDDEN_CONTENT,
                        severity=severity,
                        description=f"Suspicious content: {desc}",
                        location="File content", action_taken="flagged",
                    ))
        except Exception as e:
            logger.error(f"Threat analysis error: {e}")

        return threats
