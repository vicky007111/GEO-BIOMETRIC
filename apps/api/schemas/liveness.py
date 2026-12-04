"""
Pydantic schemas for Liveness API.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class LivenessSessionResponse(BaseModel):
    """Response for starting a liveness session."""
    session_id: str = Field(..., description="Session ID for the liveness check")
    expires_at: datetime = Field(..., description="Session expiration timestamp")

    class Config:
        from_attributes = True


class LivenessResultResponse(BaseModel):
    """Response for liveness check result."""
    session_id: str
    status: str = Field(..., description="SUCCESS, FAILED, EXPIRED, ERROR")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Liveness confidence (0-1)")
    passed: bool = Field(..., description="Whether liveness check passed threshold")
    reference_image_base64: Optional[str] = Field(
        None, description="Base64 encoded reference image"
    )
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class FaceMatchResponse(BaseModel):
    """Response for face comparison (1:1 verification)."""
    similarity: float = Field(..., ge=0.0, le=1.0)
    matched: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    passed: bool = Field(..., description="Whether face match passed threshold")
    error_message: Optional[str] = None

    class Config:
        from_attributes = True