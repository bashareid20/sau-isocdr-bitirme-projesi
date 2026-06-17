"""
IsoCDR API Routes
Core REST API endpoints for file upload, processing status, and download.
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect, status
from fastapi.responses import FileResponse

from app.auth.jwt_handler import get_current_user, require_auth
from app.config import settings
from app.engine.pipeline import pipeline
from app.models.schemas import (
    APIResponse, DashboardStats, FileInfo, FileUploadResponse,
    ProcessingResult, ProcessingStatus, ProcessingUpdate, ThreatSeverity,
)
from app.utils.file_utils import (
    cleanup_process_files, compute_sha256, generate_process_id,
    get_quarantine_path, validate_file_extension, validate_mime_type,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["CDR Operations"])

# WebSocket connection manager
active_connections: dict = {}


@router.post("/upload", response_model=APIResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Upload a file for CDR sanitization.
    The file is quarantined and processed asynchronously.
    """
    # Validate file extension
    valid_ext, ext = validate_file_extension(file.filename or "unknown")
    if not valid_ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' is not supported. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}",
        )

    # Validate MIME type
    valid_mime, mime = validate_mime_type(file.filename or "", file.content_type)
    if not valid_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"MIME type '{mime}' is not allowed.",
        )

    # Read file content
    content = await file.read()

    # Validate file size
    if len(content) > settings.MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB}MB",
        )

    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )

    # Generate process ID and quarantine the file
    process_id = generate_process_id()
    quarantine_path = get_quarantine_path(process_id, file.filename)

    # Write to quarantine
    quarantine_path.write_bytes(content)

    # Queue background processing
    background_tasks.add_task(
        pipeline.process_file,
        process_id=process_id,
        input_path=quarantine_path,
        original_filename=file.filename,
        mime_type=mime,
    )

    upload_response = FileUploadResponse(
        process_id=process_id,
        filename=file.filename,
        file_size=len(content),
        mime_type=mime,
        status=ProcessingStatus.QUEUED,
        message="File quarantined and queued for sanitization",
        uploaded_at=datetime.utcnow(),
    )

    return APIResponse(
        success=True,
        message="File uploaded successfully",
        data=upload_response.model_dump(),
    )


@router.get("/status/{process_id}", response_model=APIResponse)
async def get_processing_status(process_id: str):
    """Get the current processing status for a file."""
    result = pipeline.get_result(process_id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Process {process_id} not found",
        )

    return APIResponse(
        success=True,
        message=f"Status: {result.status.value}",
        data=result.model_dump(),
    )


@router.get("/download/{process_id}")
async def download_sanitized_file(process_id: str):
    """Download the sanitized version of a processed file."""
    result = pipeline.get_result(process_id)

    if not result:
        raise HTTPException(status_code=404, detail="Process not found")

    if result.status != ProcessingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File is not ready. Current status: {result.status.value}",
        )

    output_dir = settings.OUTPUT_DIR / process_id
    sanitized_file = output_dir / result.sanitized_filename

    if not sanitized_file.exists():
        raise HTTPException(status_code=404, detail="Sanitized file not found")

    return FileResponse(
        path=str(sanitized_file),
        filename=result.sanitized_filename,
        media_type="application/octet-stream",
    )


@router.get("/history", response_model=APIResponse)
async def get_processing_history():
    """Get all processing results."""
    results = pipeline.get_all_results()
    data = [r.model_dump() for r in results.values()]
    # Sort by most recent first
    data.sort(key=lambda x: x.get("started_at", ""), reverse=True)

    return APIResponse(
        success=True,
        message=f"Found {len(data)} processed files",
        data=data,
    )


@router.get("/dashboard", response_model=APIResponse)
async def get_dashboard_stats():
    """Get dashboard statistics."""
    results = pipeline.get_all_results()
    today = datetime.utcnow().date()

    total = len(results)
    today_count = sum(1 for r in results.values()
                      if r.started_at and r.started_at.date() == today)

    total_threats = sum(r.threat_report.total_threats for r in results.values())
    threats_today = sum(
        r.threat_report.total_threats for r in results.values()
        if r.started_at and r.started_at.date() == today
    )

    processing_times = [r.processing_time_seconds for r in results.values()
                        if r.processing_time_seconds > 0]
    avg_time = sum(processing_times) / len(processing_times) if processing_times else 0

    # Files by type
    files_by_type = {}
    for r in results.values():
        ft = r.file_type
        files_by_type[ft] = files_by_type.get(ft, 0) + 1

    # Threats by type
    threats_by_type = {}
    severity_dist = {}
    for r in results.values():
        for t in r.threat_report.threats:
            tt = t.threat_type.value
            threats_by_type[tt] = threats_by_type.get(tt, 0) + 1
            sv = t.severity.value
            severity_dist[sv] = severity_dist.get(sv, 0) + 1

    # Recent files
    recent = sorted(results.values(), key=lambda x: x.started_at or datetime.min, reverse=True)[:10]
    recent_files = [
        FileInfo(
            process_id=r.process_id,
            filename=r.original_filename,
            file_size=r.original_size,
            mime_type="",
            file_extension=r.file_type,
            hash_sha256=r.original_hash,
            status=r.status,
            uploaded_at=r.started_at,
            threat_report=r.threat_report,
            processing_time=r.processing_time_seconds,
        ) for r in recent
    ]

    stats = DashboardStats(
        total_files_processed=total,
        files_today=today_count,
        total_threats_found=total_threats,
        threats_today=threats_today,
        avg_processing_time=round(avg_time, 3),
        files_by_type=files_by_type,
        threats_by_type=threats_by_type,
        severity_distribution=severity_dist,
        recent_files=recent_files,
    )

    return APIResponse(success=True, message="Dashboard stats", data=stats.model_dump())


@router.delete("/cleanup/{process_id}", response_model=APIResponse)
async def cleanup_files(process_id: str):
    """Clean up quarantine and output files for a process."""
    cleanup_process_files(process_id)
    return APIResponse(success=True, message=f"Cleaned up files for {process_id}")


# WebSocket endpoint for real-time updates
@router.websocket("/ws/{process_id}")
async def websocket_status(websocket: WebSocket, process_id: str):
    """WebSocket endpoint for real-time processing updates."""
    await websocket.accept()
    active_connections[process_id] = websocket

    async def send_update(update: ProcessingUpdate):
        try:
            await websocket.send_json(update.model_dump(mode="json"))
        except Exception:
            pass

    pipeline.register_callback(process_id, send_update)

    try:
        # Send current status immediately
        result = pipeline.get_result(process_id)
        if result:
            await websocket.send_json({
                "process_id": process_id,
                "status": result.status.value,
                "progress": 100 if result.status == ProcessingStatus.COMPLETED else 0,
                "message": f"Current status: {result.status.value}",
            })

        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        pipeline.unregister_callback(process_id, send_update)
        active_connections.pop(process_id, None)
