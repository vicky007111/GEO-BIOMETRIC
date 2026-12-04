"""
AWS Rekognition Face Verification Provider.

Implements FaceVerificationProvider using:
- CreateFaceLivenessSession / GetFaceLivenessSessionResults for liveness
- CompareFaces for 1:1 face verification
"""
import base64
import logging
from typing import Optional

import boto3
from botocore.exceptions import ClientError, BotoCoreError

from core.config import settings
from services.face_verification.provider import (
    FaceVerificationProvider,
    LivenessResult,
    LivenessStatus,
    FaceMatchResult,
)

logger = logging.getLogger(__name__)


class AWSRekognitionProvider(FaceVerificationProvider):
    """AWS Rekognition implementation of face verification."""

    def __init__(self):
        self._rekognition_client = None
        self._s3_client = None
        self._region = settings.AWS_REGION
        self._access_key = settings.AWS_ACCESS_KEY_ID
        self._secret_key = settings.AWS_SECRET_ACCESS_KEY

    @property
    def rekognition(self):
        """Lazy-initialized Rekognition client."""
        if self._rekognition_client is None:
            self._rekognition_client = boto3.client(
                "rekognition",
                region_name=self._region,
                aws_access_key_id=self._access_key or None,
                aws_secret_access_key=self._secret_key or None,
            )
        return self._rekognition_client

    @property
    def s3(self):
        """Lazy-initialized S3 client."""
        if self._s3_client is None:
            self._s3_client = boto3.client(
                "s3",
                region_name=self._region,
                aws_access_key_id=self._access_key or None,
                aws_secret_access_key=self._secret_key or None,
            )
        return self._s3_client

    async def start_liveness_session(self) -> str:
        """
        Create a new Face Liveness session.

        Returns:
            Session ID for the client to use with AWS Amplify Face Liveness.
        """
        try:
            response = self.rekognition.create_face_liveness_session()
            session_id = response["SessionId"]
            logger.info(f"Created liveness session: {session_id}")
            return session_id
        except (ClientError, BotoCoreError) as e:
            logger.error(f"Failed to create liveness session: {e}")
            raise

    async def get_liveness_result(self, session_id: str) -> LivenessResult:
        """
        Get the result of a completed liveness session.

        Args:
            session_id: The session ID from start_liveness_session.

        Returns:
            LivenessResult with status, confidence, and reference image.
        """
        try:
            response = self.rekognition.get_face_liveness_session_results(
                SessionId=session_id
            )

            # Parse response
            status_str = response.get("Status", "FAILED")
            confidence = response.get("Confidence", 0.0)

            # Map AWS status to our enum
            status_map = {
                "SUCCESS": LivenessStatus.SUCCESS,
                "FAILED": LivenessStatus.FAILED,
                "EXPIRED": LivenessStatus.EXPIRED,
            }
            status = status_map.get(status_str, LivenessStatus.ERROR)

            # Get reference image (base64 encoded in response)
            reference_image_bytes = None
            if "ReferenceImage" in response:
                reference_image_bytes = base64.b64decode(response["ReferenceImage"]["Bytes"])

            # Get audit images if available
            audit_images = None
            if "AuditImages" in response:
                audit_images = [
                    base64.b64decode(img["Bytes"]) for img in response["AuditImages"]
                ]

            logger.info(
                f"Liveness result for {session_id}: status={status.value}, "
                f"confidence={confidence:.4f}"
            )

            return LivenessResult(
                session_id=session_id,
                status=status,
                confidence=confidence / 100.0,  # AWS returns 0-100, we use 0-1
                reference_image_bytes=reference_image_bytes,
                audit_images=audit_images,
            )

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code == "ResourceNotFoundException":
                logger.warning(f"Liveness session not found: {session_id}")
                return LivenessResult(
                    session_id=session_id,
                    status=LivenessStatus.EXPIRED,
                    confidence=0.0,
                    error_message="Session not found or expired",
                )
            logger.error(f"AWS error getting liveness result: {e}")
            return LivenessResult(
                session_id=session_id,
                status=LivenessStatus.ERROR,
                confidence=0.0,
                error_message=str(e),
            )
        except (BotoCoreError, Exception) as e:
            logger.error(f"Error getting liveness result: {e}")
            return LivenessResult(
                session_id=session_id,
                status=LivenessStatus.ERROR,
                confidence=0.0,
                error_message=str(e),
            )

    async def compare_faces(
        self,
        source_image_bytes: bytes,
        target_image_bytes: bytes,
    ) -> FaceMatchResult:
        """
        Compare two faces using AWS Rekognition CompareFaces.

        Args:
            source_image_bytes: Source image (e.g., liveness reference image).
            target_image_bytes: Target image (enrolled face).

        Returns:
            FaceMatchResult with similarity and match decision.
        """
        try:
            response = self.rekognition.compare_faces(
                SourceImage={"Bytes": source_image_bytes},
                TargetImage={"Bytes": target_image_bytes},
                SimilarityThreshold=settings.REKOGNITION_MATCH_THRESHOLD * 100,  # AWS uses 0-100
            )

            face_matches = response.get("FaceMatches", [])

            if face_matches:
                # Take the highest similarity match
                best_match = max(face_matches, key=lambda m: m["Similarity"])
                similarity = best_match["Similarity"] / 100.0  # Convert to 0-1
                matched = similarity >= settings.REKOGNITION_MATCH_THRESHOLD

                logger.info(
                    f"Face compare: similarity={similarity:.4f}, matched={matched}, "
                    f"threshold={settings.REKOGNITION_MATCH_THRESHOLD}"
                )

                return FaceMatchResult(
                    similarity=similarity,
                    matched=matched,
                    confidence=similarity,
                )
            else:
                logger.info("Face compare: no matches found")
                return FaceMatchResult(
                    similarity=0.0,
                    matched=False,
                    confidence=0.0,
                )

        except (ClientError, BotoCoreError) as e:
            logger.error(f"AWS error comparing faces: {e}")
            return FaceMatchResult(
                similarity=0.0,
                matched=False,
                confidence=0.0,
                error_message=str(e),
            )
        except Exception as e:
            logger.error(f"Error comparing faces: {e}")
            return FaceMatchResult(
                similarity=0.0,
                matched=False,
                confidence=0.0,
                error_message=str(e),
            )

    async def upload_image(self, bucket: str, key: str, image_bytes: bytes) -> str:
        """
        Upload an image to S3.

        Returns:
            S3 URL of the uploaded image.
        """
        try:
            self.s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=image_bytes,
                ContentType="image/jpeg",
                ServerSideEncryption="AES256",
            )
            return f"s3://{bucket}/{key}"
        except (ClientError, BotoCoreError) as e:
            logger.error(f"Failed to upload image to S3: {e}")
            raise