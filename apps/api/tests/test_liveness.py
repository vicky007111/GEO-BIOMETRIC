"""
Tests for Liveness API endpoints.
Run with: pytest apps/api/tests/test_liveness.py -v
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from main import create_app


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def mock_provider():
    """Mock the face verification provider."""
    with patch("api.v1.endpoints.liveness.get_provider") as mock:
        provider = MagicMock()
        provider.start_liveness_session = AsyncMock(return_value="test-session-123")
        provider.get_liveness_result = AsyncMock(return_value=MagicMock(
            session_id="test-session-123",
            status=MagicMock(value="SUCCESS"),
            confidence=0.95,
            reference_image_bytes=b"fake-image-bytes",
            error_message=None,
        ))
        mock.return_value = provider
        yield provider


class TestLivenessEndpoints:
    """Test liveness API endpoints."""

    def test_create_liveness_session(self, client, mock_provider):
        """Test POST /api/v1/liveness/session."""
        response = client.post("/api/v1/liveness/session")

        assert response.status_code == 201
        data = response.json()
        assert "session_id" in data
        assert data["session_id"] == "test-session-123"
        assert "expires_at" in data
        mock_provider.start_liveness_session.assert_called_once()

    def test_get_liveness_result(self, client, mock_provider):
        """Test GET /api/v1/liveness/session/{session_id}/result."""
        response = client.get("/api/v1/liveness/session/test-session-123/result")

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test-session-123"
        assert data["status"] == "SUCCESS"
        assert data["confidence"] == 0.95
        assert data["passed"] is True
        assert "reference_image_base64" in data
        mock_provider.get_liveness_result.assert_called_once_with("test-session-123")

    def test_get_liveness_result_failed(self, client, mock_provider):
        """Test GET with failed liveness result."""
        mock_provider.get_liveness_result = AsyncMock(return_value=MagicMock(
            session_id="test-session-123",
            status=MagicMock(value="FAILED"),
            confidence=0.30,
            reference_image_bytes=None,
            error_message="Liveness check failed",
        ))

        response = client.get("/api/v1/liveness/session/test-session-123/result")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "FAILED"
        assert data["confidence"] == 0.30
        assert data["passed"] is False
        assert data["error_message"] == "Liveness check failed"

    def test_get_liveness_result_expired(self, client, mock_provider):
        """Test GET with expired session."""
        mock_provider.get_liveness_result = AsyncMock(return_value=MagicMock(
            session_id="test-session-123",
            status=MagicMock(value="EXPIRED"),
            confidence=0.0,
            reference_image_bytes=None,
            error_message="Session not found or expired",
        ))

        response = client.get("/api/v1/liveness/session/test-session-123/result")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "EXPIRED"
        assert data["passed"] is False


class TestHealthCheck:
    """Test health check endpoint."""

    def test_health_check(self, client):
        """Test GET /health."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "geo-biometric-api"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])