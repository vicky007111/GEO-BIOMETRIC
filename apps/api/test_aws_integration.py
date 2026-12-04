#!/usr/bin/env python
"""
Test AWS Face Liveness integration directly.
Run with: python test_aws_integration.py
"""
import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import settings
from services.face_verification.aws_provider import AWSRekognitionProvider
from services.face_verification.provider import LivenessStatus

async def test_aws_liveness():
    """Test AWS Face Liveness session creation and result retrieval."""
    print("=" * 60)
    print("AWS Face Liveness Integration Test")
    print("=" * 60)
    print(f"AWS Region: {settings.AWS_REGION}")
    print(f"AWS Access Key: {settings.AWS_ACCESS_KEY_ID[:5]}..." if settings.AWS_ACCESS_KEY_ID else "NOT SET")
    print(f"Liveness Threshold: {settings.REKOGNITION_LIVENESS_THRESHOLD}")
    print(f"Match Threshold: {settings.REKOGNITION_MATCH_THRESHOLD}")
    print("=" * 60)

    provider = AWSRekognitionProvider()

    # Test 1: Create liveness session
    print("\n[TEST 1] Creating Face Liveness Session...")
    try:
        session_id = await provider.start_liveness_session()
        print(f"✓ Session created: {session_id}")
    except Exception as e:
        print(f"✗ Failed to create session: {e}")
        return False

    # Test 2: Get liveness result (will likely be EXPIRED or FAILED since no client completed it)
    print("\n[TEST 2] Getting Liveness Result...")
    try:
        result = await provider.get_liveness_result(session_id)
        print(f"  Status: {result.status.value}")
        print(f"  Confidence: {result.confidence:.4f}")
        print(f"  Error: {result.error_message}")
        print(f"  Reference Image: {'Yes' if result.reference_image_bytes else 'No'}")
        print(f"  Audit Images: {len(result.audit_images) if result.audit_images else 0}")

        if result.status == LivenessStatus.SUCCESS:
            print("✓ Liveness check PASSED")
        elif result.status == LivenessStatus.FAILED:
            print("✗ Liveness check FAILED")
        elif result.status == LivenessStatus.EXPIRED:
            print("⚠ Session EXPIRED (expected if no client completed it)")
        else:
            print(f"? Status: {result.status.value}")
    except Exception as e:
        print(f"✗ Failed to get result: {e}")
        return False

    print("\n" + "=" * 60)
    print("Integration test complete!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    asyncio.run(test_aws_liveness())