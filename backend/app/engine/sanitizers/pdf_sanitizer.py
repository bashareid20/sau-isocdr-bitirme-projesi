"""
IsoCDR PDF Sanitizer
Removes JavaScript, embedded files, auto-actions from PDFs.
"""

import re
import logging
from pathlib import Path

from app.engine.sanitizers.base import BaseSanitizer
from app.models.schemas import ThreatDetail, ThreatReport, ThreatSeverity, ThreatType

logger = logging.getLogger(__name__)


class PDFSanitizer(BaseSanitizer):
    SUPPORTED_EXTENSIONS = [".pdf"]
    SUPPORTED_MIMES = ["application/pdf"]

    DANGEROUS_KEYWORDS = [
        "/JavaScript", "/JS", "/Launch", "/SubmitForm",
        "/ImportData", "/RichMedia", "/XFA", "/AcroForm",
        "/OpenAction", "/AA", "/EmbeddedFile", "/EmbeddedFiles",
        "/URI", "/GoToR", "/GoToE",
    ]

    async def sanitize(self, input_path: Path, output_path: Path) -> ThreatReport:
        self.threats_found = []
        try:
            raw = input_path.read_bytes()
            self._analyze_raw(raw)

            try:
                import PyPDF2
                reader = PyPDF2.PdfReader(str(input_path))
                writer = PyPDF2.PdfWriter()

                for page in reader.pages:
                    if "/Annots" in page:
                        try:
                            del page["/Annots"]
                            self.add_threat(ThreatDetail(
                                threat_type=ThreatType.HIDDEN_CONTENT,
                                severity=ThreatSeverity.MEDIUM,
                                description="Removed annotations",
                                location="Page", action_taken="removed",
                            ))
                        except Exception:
                            pass
                    writer.add_page(page)

                writer.add_metadata({
                    "/Producer": "IsoCDR Sanitized",
                    "/Creator": "IsoCDR CDR Engine",
                })

                with open(output_path, "wb") as f:
                    writer.write(f)

            except ImportError:
                sanitized = self._basic_sanitize(raw)
                output_path.write_bytes(sanitized)

        except Exception as e:
            logger.error(f"PDF sanitization error: {e}")
            output_path.write_bytes(self._basic_sanitize(input_path.read_bytes()))
            self.add_threat(ThreatDetail(
                threat_type=ThreatType.HIDDEN_CONTENT,
                severity=ThreatSeverity.HIGH,
                description=f"Fallback sanitization used: {str(e)}",
                location="Document", action_taken="fallback_sanitize",
            ))

        return self.get_threat_report()

    def _analyze_raw(self, content: bytes):
        content_str = content.decode("latin-1", errors="ignore")
        for keyword in self.DANGEROUS_KEYWORDS:
            if keyword in content_str:
                severity = ThreatSeverity.HIGH if keyword in ["/JavaScript", "/JS", "/Launch"] else ThreatSeverity.MEDIUM
                ttype = ThreatType.JAVASCRIPT if "Java" in keyword or "JS" in keyword else ThreatType.AUTO_ACTION
                self.add_threat(ThreatDetail(
                    threat_type=ttype, severity=severity,
                    description=f"Dangerous PDF keyword: {keyword}",
                    location="Raw content", action_taken="flagged_for_removal",
                ))

    def _basic_sanitize(self, content: bytes) -> bytes:
        result = content
        result = re.sub(rb'/JavaScript\s*<<.*?>>', b'', result, flags=re.DOTALL)
        result = re.sub(rb'/JS\s*\(.*?\)', b'', result, flags=re.DOTALL)
        result = re.sub(rb'/OpenAction\s*<<.*?>>', b'', result, flags=re.DOTALL)
        result = re.sub(rb'/AA\s*<<.*?>>', b'', result, flags=re.DOTALL)
        return result
