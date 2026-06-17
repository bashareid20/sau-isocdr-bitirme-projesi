"""
IsoCDR PPTX Sanitizer
Removes macros, embedded scripts, OLE objects from PowerPoint files.
"""

import logging
import re
import zipfile
from pathlib import Path
from lxml import etree

from app.engine.sanitizers.base import BaseSanitizer
from app.models.schemas import ThreatDetail, ThreatReport, ThreatSeverity, ThreatType

logger = logging.getLogger(__name__)


class PPTXSanitizer(BaseSanitizer):
    SUPPORTED_EXTENSIONS = [".pptx"]
    SUPPORTED_MIMES = ["application/vnd.openxmlformats-officedocument.presentationml.presentation"]

    DANGEROUS_PARTS = [
        "ppt/vbaProject.bin", "ppt/vbaData.xml",
        "ppt/activeX/", "ppt/embeddings/", "ppt/macros/",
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
                                threat_type=ThreatType.MACRO, severity=ThreatSeverity.HIGH,
                                description=f"Removed: {item.filename}",
                                location=item.filename, action_taken="removed",
                            ))
                            continue

                        if item.filename == "[Content_Types].xml":
                            data = self._clean_content_types(data)
                        elif fn.endswith('.xml') or fn.endswith('.rels'):
                            data = self._clean_xml(data, item.filename)

                        zout.writestr(item, data)
        except Exception as e:
            logger.error(f"PPTX sanitization error: {e}")
            raise RuntimeError(f"PPTX sanitization failed: {e}")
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

    def _clean_xml(self, data: bytes, filename: str) -> bytes:
        try:
            root = etree.fromstring(data)
            # Remove action elements (hyperlinks with actions, etc.)
            for elem in root.iter():
                action = elem.get("action", "")
                if action and ("ppaction://macro" in action.lower() or "script" in action.lower()):
                    elem.attrib.pop("action", None)
                    self.add_threat(ThreatDetail(
                        threat_type=ThreatType.MACRO, severity=ThreatSeverity.HIGH,
                        description=f"Removed macro action: {action[:80]}",
                        location=filename, action_taken="removed",
                    ))
            text = etree.tostring(root, encoding='unicode')
            if re.search(r'<script|javascript:|vbscript:', text, re.IGNORECASE):
                self.add_threat(ThreatDetail(
                    threat_type=ThreatType.JAVASCRIPT, severity=ThreatSeverity.CRITICAL,
                    description="Script in XML", location=filename, action_taken="flagged",
                ))
            return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        except Exception:
            return data
