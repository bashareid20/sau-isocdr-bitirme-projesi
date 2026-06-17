"""
IsoCDR Processing Pipeline
Orchestrates the file sanitization workflow.
"""

import asyncio
import logging
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from app.config import settings
from app.engine.sanitizers.base import BaseSanitizer
from app.engine.sanitizers.pdf_sanitizer import PDFSanitizer
from app.engine.sanitizers.docx_sanitizer import DOCXSanitizer
from app.engine.sanitizers.xlsx_sanitizer import XLSXSanitizer
from app.engine.sanitizers.pptx_sanitizer import PPTXSanitizer
from app.engine.sanitizers.image_sanitizer import ImageSanitizer
from app.engine.threat_analyzer import ThreatAnalyzer
from app.models.schemas import (
    ProcessingResult, ProcessingStatus, ProcessingUpdate,
    ThreatReport, ThreatSeverity,
)

logger = logging.getLogger(__name__)


class ProcessingPipeline:
    """Orchestrates the 3-stage CDR pipeline."""

    def __init__(self):
        self.sanitizers: Dict[str, BaseSanitizer] = {}
        self.threat_analyzer = ThreatAnalyzer()
        self.active_jobs: Dict[str, ProcessingResult] = {}
        self.status_callbacks: Dict[str, list] = {}
        self._register_sanitizers()

    def _register_sanitizers(self):
        """Register all available sanitizers."""
        sanitizer_classes = [
            PDFSanitizer, DOCXSanitizer, XLSXSanitizer,
            PPTXSanitizer, ImageSanitizer,
        ]
        for cls in sanitizer_classes:
            for ext in cls.SUPPORTED_EXTENSIONS:
                self.sanitizers[ext] = cls

    def get_sanitizer(self, extension: str) -> Optional[BaseSanitizer]:
        cls = self.sanitizers.get(extension.lower())
        return cls() if cls else None

    async def process_file(
        self,
        process_id: str,
        input_path: Path,
        original_filename: str,
        mime_type: str,
    ) -> ProcessingResult:
        """Execute the full CDR pipeline."""
        start_time = time.time()
        extension = Path(original_filename).suffix.lower()

        result = ProcessingResult(
            process_id=process_id,
            status=ProcessingStatus.QUARANTINED,
            original_filename=original_filename,
            original_size=input_path.stat().st_size,
            original_hash=ThreatAnalyzer.compute_hash(input_path),
            file_type=extension,
            threat_report=ThreatReport(),
            processing_time_seconds=0,
            started_at=datetime.utcnow(),
        )
        self.active_jobs[process_id] = result

        try:
            # Stage 1: Quarantine & Analysis
            await self._update_status(process_id, ProcessingStatus.PROCESSING, 10, "Analyzing file...")
            pre_threats = self.threat_analyzer.analyze(input_path)

            # Stage 2: Deconstruction & Sanitization
            await self._update_status(process_id, ProcessingStatus.DECONSTRUCTING, 30, "Deconstructing file...")
            sanitizer = self.get_sanitizer(extension)

            if not sanitizer:
                result.status = ProcessingStatus.FAILED
                result.threat_report = ThreatReport(
                    summary=f"No sanitizer available for {extension}"
                )
                return result

            await self._update_status(process_id, ProcessingStatus.SANITIZING, 50, "Sanitizing content...")

            # Create output path
            output_dir = settings.OUTPUT_DIR / process_id
            output_dir.mkdir(parents=True, exist_ok=True)
            output_filename = f"sanitized_{original_filename}"
            output_path = output_dir / output_filename

            # Run sanitization
            threat_report = await sanitizer.sanitize(input_path, output_path)

            # Merge pre-analysis threats
            all_threats = pre_threats + threat_report.threats
            threat_report.threats = all_threats
            threat_report.total_threats = len(all_threats)

            # Recalculate risk score
            if all_threats:
                severity_scores = {
                    ThreatSeverity.NONE: 0, ThreatSeverity.LOW: 5,
                    ThreatSeverity.MEDIUM: 15, ThreatSeverity.HIGH: 30,
                    ThreatSeverity.CRITICAL: 50,
                }
                score = sum(severity_scores[t.severity] for t in all_threats)
                threat_report.risk_score = min(score, 100.0)

                max_sev = max(all_threats, key=lambda t: list(ThreatSeverity).index(t.severity))
                threat_report.max_severity = max_sev.severity

                types_found = set(t.threat_type.value for t in all_threats)
                threat_report.summary = (
                    f"Detected {len(all_threats)} threat(s) including: "
                    f"{', '.join(types_found)}. All threats neutralized."
                )

            # Stage 3: Reconstruction complete
            await self._update_status(process_id, ProcessingStatus.RECONSTRUCTING, 80, "Reconstructing clean file...")
            await asyncio.sleep(0.3)  # Brief pause for UX

            # Finalize
            result.status = ProcessingStatus.COMPLETED
            result.sanitized_filename = output_filename
            result.sanitized_size = output_path.stat().st_size if output_path.exists() else 0
            result.sanitized_hash = ThreatAnalyzer.compute_hash(output_path) if output_path.exists() else ""
            result.threat_report = threat_report
            result.completed_at = datetime.utcnow()
            result.processing_time_seconds = round(time.time() - start_time, 3)

            await self._update_status(process_id, ProcessingStatus.COMPLETED, 100, "Sanitization complete!")

        except Exception as e:
            logger.error(f"Pipeline error for {process_id}: {e}")
            result.status = ProcessingStatus.FAILED
            result.processing_time_seconds = round(time.time() - start_time, 3)
            result.threat_report = ThreatReport(summary=f"Processing failed: {str(e)}")
            await self._update_status(process_id, ProcessingStatus.FAILED, 0, f"Error: {str(e)}")

        self.active_jobs[process_id] = result
        return result

    async def _update_status(self, process_id: str, status: ProcessingStatus, progress: float, message: str):
        """Update processing status and notify listeners."""
        update = ProcessingUpdate(
            process_id=process_id,
            status=status,
            progress=progress,
            current_step=status.value,
            message=message,
        )
        # Notify WebSocket listeners
        callbacks = self.status_callbacks.get(process_id, [])
        for callback in callbacks:
            try:
                await callback(update)
            except Exception:
                pass

    def get_result(self, process_id: str) -> Optional[ProcessingResult]:
        return self.active_jobs.get(process_id)

    def get_all_results(self) -> Dict[str, ProcessingResult]:
        return self.active_jobs

    def register_callback(self, process_id: str, callback):
        if process_id not in self.status_callbacks:
            self.status_callbacks[process_id] = []
        self.status_callbacks[process_id].append(callback)

    def unregister_callback(self, process_id: str, callback):
        if process_id in self.status_callbacks:
            self.status_callbacks[process_id] = [
                cb for cb in self.status_callbacks[process_id] if cb != callback
            ]


# Global pipeline instance
pipeline = ProcessingPipeline()
