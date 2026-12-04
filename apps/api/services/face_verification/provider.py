"""
Face Verification Provider Interface.

This abstraction allows swapping between AWS Rekognition and open-source
implementations (InsightFace + MiniFASNet) without changing business logic.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class LivenessStatus(str, Enum):
    """Liveness check result status."""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"
    ERROR = "ERROR"


@dataclass
class LivenessResult:
    """Result of a liveness check."""
    session_id: str
    status: LivenessStatus
    confidence: float  # 0.0 to 1.0
    reference_image_bytes: Optional[bytes] = None
    audit_images: Optional[list[bytes]] = None
    error_message: Optional[str] = None

    @property
    def passed(self) -> bool:
        """Check if liveness check passed (confidence above threshold)."""
        return self.status == LivenessStatus.SUCCESS


@dataclass
class FaceMatchResult:
    """Result of face comparison (1:1 verification)."""
    similarity: float  # 0.0 to 1.0
    matched: bool
    confidence: float  # Same as similarity for now
    error_message: Optional[str] = None


class FaceVerificationProvider(ABC):
    """
    Abstract interface for face verification providers.

    Implementations:
    - AWSRekognitionProvider: Uses AWS Rekognition Face Liveness + CompareFaces
    - OpenSourceProvider: Uses InsightFace + MiniFASNet (future)
    """

    @abstractmethod
    async def start_liveness_session(self) -> str:
        """
        Start a new liveness detection session.

        Returns:
            Session ID to use with the client SDK.
        """
        ...

    @abstractmethod
    async def get_liveness_result(self, session_id: str) -> LivenessResult:
        """
        Get the result of a completed liveness session.

        Args:
            session_id: The session ID returned by start_liveness_session.

        Returns:
            LivenessResult with status, confidence, and reference image.
        """
        ...

    @abstractmethod
    async def compare_faces(
        self,
        source_image_bytes: bytes,
        target_image_bytes: bytes,
    ) -> FaceMatchResult:
        """
        Compare two faces (1:1 verification).

        Args:
            source_image_bytes: Reference image (e.g., from liveness check).
            target_image_bytes: Enrolled face image.

        Returns:
            FaceMatchResult with similarity score and match decision.
        """
        ...


# Provider registry for easy switching
_PROVIDER_REGISTRY: dict[str, type[FaceVerificationProvider]] = {}


def register_provider(name: str, provider_class: type[FaceVerificationProvider]) -> None:
    """Register a face verification provider."""
    _PROVIDER_REGISTRY[name] = provider_class


def get_provider(name: str) -> FaceVerificationProvider:
    """Get a provider instance by name."""
    if name not in _PROVIDER_REGISTRY:
        raise ValueError(f"Unknown face verification provider: {name}")
    return _PROVIDER_REGISTRY[name]()


# Import and register AWS provider
from services.face_verification.aws_provider import AWSRekognitionProvider  # noqa: E402

register_provider("aws", AWSRekognitionProvider)