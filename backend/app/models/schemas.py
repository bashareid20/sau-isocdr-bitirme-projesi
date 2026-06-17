"""
IsoCDR Pydantic Schemas
Data models for API requests, responses, and internal processing.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import uuid


class ProcessingStatus(str, Enum):
    """File processing status states."""
    QUEUED = "queued"
    QUARANTINED = "quarantined"
    PROCESSING = "processing"
    DECONSTRUCTING = "deconstructing"
    SANITIZING = "sanitizing"
    RECONSTRUCTING = "reconstructing"
    COMPLETED = "completed"
    FAILED = "failed"


class ThreatSeverity(str, Enum):
    """Threat severity levels."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatType(str, Enum):
    """Types of threats detected."""
    MACRO = "macro"
    JAVASCRIPT = "javascript"
    EMBEDDED_FILE = "embedded_file"
    EXTERNAL_LINK = "external_link"
    OLE_OBJECT = "ole_object"
    METADATA = "metadata"
    HIDDEN_CONTENT = "hidden_content"
    EXECUTABLE = "executable"
    AUTO_ACTION = "auto_action"
    SUSPICIOUS_FORMULA = "suspicious_formula"


# --- Auth Schemas ---

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)
    email: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    id: str
    username: str
    email: Optional[str] = None
    created_at: datetime


# --- Threat Schemas ---

class ThreatDetail(BaseModel):
    """Individual threat finding."""
    threat_type: ThreatType
    severity: ThreatSeverity
    description: str
    location: Optional[str] = None
    action_taken: str = "removed"


class ThreatReport(BaseModel):
    """Complete threat analysis report for a file."""
    total_threats: int = 0
    max_severity: ThreatSeverity = ThreatSeverity.NONE
    threats: List[ThreatDetail] = []
    risk_score: float = Field(default=0.0, ge=0.0, le=100.0)
    summary: str = ""


# --- File Processing Schemas ---

class FileUploadResponse(BaseModel):
    """Response after file upload."""
    process_id: str
    filename: str
    file_size: int
    mime_type: str
    status: ProcessingStatus
    message: str
    uploaded_at: datetime


class ProcessingUpdate(BaseModel):
    """Real-time processing status update."""
    process_id: str
    status: ProcessingStatus
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    current_step: str = ""
    message: str = ""
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ProcessingResult(BaseModel):
    """Final processing result."""
    process_id: str
    status: ProcessingStatus
    original_filename: str
    original_size: int
    original_hash: str
    sanitized_filename: Optional[str] = None
    sanitized_size: Optional[int] = None
    sanitized_hash: Optional[str] = None
    file_type: str
    threat_report: ThreatReport
    processing_time_seconds: float
    started_at: datetime
    completed_at: Optional[datetime] = None
    sandbox_id: Optional[str] = None


class FileInfo(BaseModel):
    """File metadata."""
    process_id: str
    filename: str
    file_size: int
    mime_type: str
    file_extension: str
    hash_sha256: str
    status: ProcessingStatus
    uploaded_at: datetime
    threat_report: Optional[ThreatReport] = None
    processing_time: Optional[float] = None


# --- Dashboard Schemas ---

class DashboardStats(BaseModel):
    """Dashboard statistics."""
    total_files_processed: int = 0
    files_today: int = 0
    total_threats_found: int = 0
    threats_today: int = 0
    avg_processing_time: float = 0.0
    files_by_type: Dict[str, int] = {}
    threats_by_type: Dict[str, int] = {}
    severity_distribution: Dict[str, int] = {}
    recent_files: List[FileInfo] = []


# --- API Response Schemas ---

class APIResponse(BaseModel):
    """Standard API response wrapper."""
    success: bool
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
