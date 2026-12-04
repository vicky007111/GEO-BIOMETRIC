"""
Liveness API Endpoints.

POST /api/v1/liveness/session - Create a new liveness session
GET /api/v1/liveness/session/{session_id}/result - Get liveness result
"""
import base64
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db_session
from services.face_verification.provider import get_provider
from schemas.liveness import (
    LivenessSessionResponse,
    LivenessResultResponse,
)

router = APIRouter(prefix="/liveness", tags=["liveness"])
logger = logging.getLogger(__name__)


@router.post(
    "/session",
    response_model=LivenessSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new face liveness session",
    description="Starts a new AWS Rekognition Face Liveness session. Returns a session ID "
                "that the mobile app uses to stream video to Rekognition.",
)
async def create_liveness_session(
    db: AsyncSession = Depends(get_db_session),
) -> LivenessSessionResponse:
    """
    Create a new liveness detection session.

    The mobile app will use the returned session_id with the AWS Amplify
    Face Liveness SDK to capture and stream a selfie video for liveness detection.
    """
    provider = get_provider("aws")

    try:
        session_id = await provider.start_liveness_session()

        # AWS sessions expire after a few minutes (typically 3-5 min)
        # We don't store the session in DB - it's managed by AWS
        from datetime import datetime, timedelta, timezone
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

        logger.info(f"Created liveness session: {session_id}")

        return LivenessSessionResponse(
            session_id=session_id,
            expires_at=expires_at,
        )

    except Exception as e:
        logger.error(f"Failed to create liveness session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create liveness session",
        )


@router.get(
    "/session/{session_id}/result",
    response_model=LivenessResultResponse,
    summary="Get liveness session result",
    description="Retrieves the result of a completed liveness check. "
                "Call this after the mobile app finishes streaming video.",
)
async def get_liveness_result(
    session_id: str,
    db: AsyncSession = Depends(get_db_session),
) -> LivenessResultResponse:
    """
    Get the result of a liveness session.

    The mobile app should call this after completing the face scan.
    Returns the liveness confidence score and reference image for face matching.
    """
    provider = get_provider("aws")

    try:
        result = await provider.get_liveness_result(session_id)

        # Convert reference image to base64 if available
        reference_image_base64 = None
        if result.reference_image_bytes:
            reference_image_base64 = base64.b64encode(result.reference_image_bytes).decode("utf-8")

        # Determine if passed based on threshold
        from core.config import settings
        passed = result.confidence >= settings.REKOGNITION_LIVENESS_THRESHOLD

        logger.info(
            f"Liveness result for {session_id}: "
            f"status={result.status.value}, confidence={result.confidence:.4f}, "
            f"passed={passed}"
        )

        return LivenessResultResponse(
            session_id=result.session_id,
            status=result.status.value,
            confidence=result.confidence,
            passed=passed,
            reference_image_base64=reference_image_base64,
            error_message=result.error_message,
        )

    except Exception as e:
        logger.error(f"Failed to get liveness result: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve liveness result",
        )