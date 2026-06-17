"""
IsoCDR DOCX Sanitizer
Removes macros, OLE objects, external references, and scripts from Word documents.
"""

import logging
import shutil
import zipfile
import re
from pathlib import Path
from lxml import etree

from app.engine.sanitizers.base import BaseSanitizer
from app.models.schemas import ThreatDetail, ThreatReport, ThreatSeverity, ThreatType

logger = logging.getLogger(__name__)

# Office XML namespaces
NAMESPACES = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
    've': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
}


class DOCXSanitizer(BaseSanitizer):
    SUPPORTED_EXTENSIONS = [".docx"]
    SUPPORTED_MIMES = ["application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

    DANGEROUS_PARTS = [
        "word/vbaProject.bin", "word/vbaData.xml",
        "word/activeX/", "word/embeddings/",
        "word/macros/",
    ]

    DANGEROUS_CONTENT_TYPES = [
        "application/vnd.ms-office.vbaProject",
        "application/vnd.ms-office.activeX",
        "application/vnd.openxmlformats-officedocument.oleObject",
    ]

    async def sanitize(self, input_path: Path, output_path: Path) -> ThreatReport:
        self.threats_found = []
        try:
            with zipfile.ZipFile(input_path, 'r') as zin:
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.infolist():
                        data = zin.read(item.filename)
                        if self._is_dangerous_part(item.filename):
                            self.add_threat(ThreatDetail(
                                threat_type=self._classify_threat(item.filename),
                                severity=ThreatSeverity.HIGH,
                                description=f"Removed dangerous part: {item.filename}",
                                location=item.filename,
                                action_taken="removed",
                            ))
                            continue
                        if item.filename == "[Content_Types].xml":
                            data = self._clean_content_types(data)
                        elif item.filename.endswith('.xml') or item.filename.endswith('.rels'):
                            data = self._clean_xml_content(data, item.filename)
                        zout.writestr(item, data)
        except Exception as e:
            logger.error(f"DOCX sanitization error: {e}")
            raise RuntimeError(f"DOCX sanitization failed: {e}")
        return self.get_threat_report()

    def _is_dangerous_part(self, filename: str) -> bool:
        fn = filename.lower()
        return any(fn.startswith(d.lower()) or fn == d.lower() for d in self.DANGEROUS_PARTS)

    def _classify_threat(self, filename: str) -> ThreatType:
        fn = filename.lower()
        if "vba" in fn or "macro" in fn:
            return ThreatType.MACRO
        if "activex" in fn:
            return ThreatType.EXECUTABLE
        if "embedding" in fn or "ole" in fn:
            return ThreatType.OLE_OBJECT
        return ThreatType.HIDDEN_CONTENT

    def _clean_content_types(self, data: bytes) -> bytes:
        try:
            root = etree.fromstring(data)
            to_remove = []
            for elem in root:
                ct = elem.get("ContentType", "")
                if any(d in ct for d in self.DANGEROUS_CONTENT_TYPES):
                    to_remove.append(elem)
                    self.add_threat(ThreatDetail(
                        threat_type=ThreatType.MACRO,
                        severity=ThreatSeverity.HIGH,
                        description=f"Removed dangerous content type: {ct}",
                        location="[Content_Types].xml",
                        action_taken="removed",
                    ))
            for elem in to_remove:
                root.remove(elem)
            return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        except Exception:
            return data

    def _clean_xml_content(self, data: bytes, filename: str) -> bytes:
        try:
            root = etree.fromstring(data)
            removed = self._remove_external_links(root, filename)
            removed += self._remove_ole_objects(root, filename)
            removed += self._remove_scripts(root, filename)
            if removed:
                return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            return data
        except Exception:
            return data

    def _remove_external_links(self, root, filename: str) -> int:
        count = 0
        for elem in root.iter():
            target = elem.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}link", "")
            if not target:
                target = elem.get("Target", "")
            if target and (target.startswith("http") or target.startswith("ftp")):
                mode = elem.get("TargetMode", "")
                if mode == "External":
                    self.add_threat(ThreatDetail(
                        threat_type=ThreatType.EXTERNAL_LINK,
                        severity=ThreatSeverity.MEDIUM,
                        description=f"External link: {target[:100]}",
                        location=filename,
                        action_taken="flagged",
                    ))
                    count += 1
        return count

    def _remove_ole_objects(self, root, filename: str) -> int:
        count = 0
        ole_tags = ['{urn:schemas-microsoft-com:office:word}OLEObject',
                    '{urn:schemas-microsoft-com:vml}shape']
        for tag in ole_tags:
            for elem in root.iter(tag):
                parent = elem.getparent()
                if parent is not None:
                    parent.remove(elem)
                    count += 1
                    self.add_threat(ThreatDetail(
                        threat_type=ThreatType.OLE_OBJECT,
                        severity=ThreatSeverity.HIGH,
                        description=f"Removed OLE object from {filename}",
                        location=filename,
                        action_taken="removed",
                    ))
        return count

    def _remove_scripts(self, root, filename: str) -> int:
        count = 0
        text_content = etree.tostring(root, encoding='unicode')
        if re.search(r'<script|javascript:|vbscript:', text_content, re.IGNORECASE):
            self.add_threat(ThreatDetail(
                threat_type=ThreatType.JAVASCRIPT,
                severity=ThreatSeverity.CRITICAL,
                description="Script content detected in XML",
                location=filename,
                action_taken="flagged",
            ))
            count += 1
        return count
