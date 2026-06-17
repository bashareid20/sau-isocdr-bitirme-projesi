"""
IsoCDR XLSX Sanitizer
Removes macros, dangerous formulas, external references from Excel files.
"""

import logging
import re
import zipfile
from pathlib import Path
from lxml import etree

from app.engine.sanitizers.base import BaseSanitizer
from app.models.schemas import ThreatDetail, ThreatReport, ThreatSeverity, ThreatType

logger = logging.getLogger(__name__)


class XLSXSanitizer(BaseSanitizer):
    SUPPORTED_EXTENSIONS = [".xlsx"]
    SUPPORTED_MIMES = ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]

    DANGEROUS_FORMULAS = [
        "=CMD(", "=EXEC(", "=SYSTEM(", "=CALL(",
        "=REGISTER(", "=REGISTER.ID(",
        "=HYPERLINK(", "=WEBSERVICE(",
        "=IMPORTXML(", "=IMPORTDATA(",
        "=DDE(", "=MSEXCEL|",
    ]

    DANGEROUS_PARTS = [
        "xl/vbaProject.bin", "xl/vbaData.xml",
        "xl/activeX/", "xl/embeddings/", "xl/macros/",
    ]

    async def sanitize(self, input_path: Path, output_path: Path) -> ThreatReport:
        self.threats_found = []
        try:
            with zipfile.ZipFile(input_path, 'r') as zin:
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.infolist():
                        data = zin.read(item.filename)
                        fn = item.filename.lower()

                        if any(fn.startswith(d.lower()) or fn == d.lower() for d in self.DANGEROUS_PARTS):
                            self.add_threat(ThreatDetail(
                                threat_type=ThreatType.MACRO,
                                severity=ThreatSeverity.HIGH,
                                description=f"Removed dangerous part: {item.filename}",
                                location=item.filename,
                                action_taken="removed",
                            ))
                            continue

                        if item.filename == "[Content_Types].xml":
                            data = self._clean_content_types(data)
                        elif fn.startswith("xl/worksheets/") and fn.endswith(".xml"):
                            data = self._clean_worksheet(data, item.filename)
                        elif fn.endswith('.xml') or fn.endswith('.rels'):
                            data = self._clean_xml(data, item.filename)

                        zout.writestr(item, data)
        except Exception as e:
            logger.error(f"XLSX sanitization error: {e}")
            raise RuntimeError(f"XLSX sanitization failed: {e}")
        return self.get_threat_report()

    def _clean_content_types(self, data: bytes) -> bytes:
        try:
            root = etree.fromstring(data)
            to_remove = []
            for elem in root:
                ct = elem.get("ContentType", "")
                if "vbaProject" in ct or "activeX" in ct or "oleObject" in ct:
                    to_remove.append(elem)
                    self.add_threat(ThreatDetail(
                        threat_type=ThreatType.MACRO, severity=ThreatSeverity.HIGH,
                        description=f"Removed content type: {ct}",
                        location="[Content_Types].xml", action_taken="removed",
                    ))
            for elem in to_remove:
                root.remove(elem)
            return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        except Exception:
            return data

    def _clean_worksheet(self, data: bytes, filename: str) -> bytes:
        try:
            root = etree.fromstring(data)
            ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
            for cell in root.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}f'):
                if cell.text:
                    formula_upper = cell.text.upper()
                    for dangerous in self.DANGEROUS_FORMULAS:
                        if dangerous in formula_upper:
                            self.add_threat(ThreatDetail(
                                threat_type=ThreatType.SUSPICIOUS_FORMULA,
                                severity=ThreatSeverity.HIGH,
                                description=f"Dangerous formula: {cell.text[:80]}",
                                location=filename, action_taken="removed",
                            ))
                            parent = cell.getparent()
                            if parent is not None:
                                parent.remove(cell)
                            break
            return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        except Exception:
            return data

    def _clean_xml(self, data: bytes, filename: str) -> bytes:
        try:
            root = etree.fromstring(data)
            text = etree.tostring(root, encoding='unicode')
            if re.search(r'<script|javascript:|vbscript:', text, re.IGNORECASE):
                self.add_threat(ThreatDetail(
                    threat_type=ThreatType.JAVASCRIPT, severity=ThreatSeverity.CRITICAL,
                    description="Script content in XML", location=filename, action_taken="flagged",
                ))
            return data
        except Exception:
            return data
