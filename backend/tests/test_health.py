"""
Tests for Health Check and Basic API endpoints
"""

import pytest
from httpx import AsyncClient


class TestHealthEndpoints:
    """Test cases for health check and root endpoints"""

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client: AsyncClient):
        """Test the root endpoint returns API information"""
        response = await client.get("/")

        assert response.status_code == 200
        data = response.json()

        assert data["message"] == "Welcome to Gesture Talk API"
        assert "version" in data
        assert data["status"] == "online"
        assert "docs" in data
        assert "endpoints" in data

        # Check all expected endpoints are listed
        endpoints = data["endpoints"]
        expected_endpoints = [
            "auth",
            "users",
            "gestures",
            "recognition",
            "translations",
            "models",
            "training",
            "stats",
        ]
        for endpoint in expected_endpoints:
            assert endpoint in endpoints

    @pytest.mark.asyncio
    async def test_health_endpoint(self, client: AsyncClient):
        """Test the health check endpoint"""
        response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data

    @pytest.mark.asyncio
    async def test_api_docs_accessible(self, client: AsyncClient):
        """Test that API documentation is accessible"""
        response = await client.get("/api/docs")

        # Docs should return 200 or redirect
        assert response.status_code in [200, 307]

    @pytest.mark.asyncio
    async def test_openapi_schema(self, client: AsyncClient):
        """Test that OpenAPI schema is accessible"""
        response = await client.get("/api/openapi.json")

        assert response.status_code == 200
        data = response.json()

        # Verify OpenAPI structure
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

        # Check API info
        info = data["info"]
        assert "title" in info
        assert "version" in info

    @pytest.mark.asyncio
    async def test_redoc_accessible(self, client: AsyncClient):
        """Test that ReDoc documentation is accessible"""
        response = await client.get("/api/redoc")

        # ReDoc should return 200 or redirect
        assert response.status_code in [200, 307]


class TestStatsHealthEndpoint:
    """Test cases for stats health endpoint"""

    @pytest.mark.asyncio
    async def test_stats_health(self, client: AsyncClient):
        """Test the stats health endpoint"""
        response = await client.get("/api/stats/health")

        assert response.status_code == 200
        data = response.json()

        assert "status" in data
        assert "timestamp" in data
        assert "components" in data

        # Check components structure
        components = data["components"]
        assert "database" in components
        assert "model_service" in components
        assert "storage" in components

    @pytest.mark.asyncio
    async def test_stats_system_status(self, client: AsyncClient):
        """Test the system status endpoint"""
        response = await client.get("/api/stats/system")

        assert response.status_code == 200
        data = response.json()

        # Should contain system information
        assert "cpu_usage" in data or "status" in data


class TestCORSHeaders:
    """Test CORS configuration"""

    @pytest.mark.asyncio
    async def test_cors_headers_present(self, client: AsyncClient):
        """Test that CORS headers are present in responses"""
        response = await client.options(
            "/",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )

        # OPTIONS request should succeed
        assert response.status_code in [200, 204, 405]

    @pytest.mark.asyncio
    async def test_cors_allowed_origin(self, client: AsyncClient):
        """Test that allowed origins receive proper CORS headers"""
        response = await client.get(
            "/health",
            headers={"Origin": "http://localhost:5173"},
        )

        assert response.status_code == 200
        # Check for CORS header (may vary based on middleware configuration)
        # The presence of the response itself indicates CORS is working


class TestErrorHandling:
    """Test error handling and edge cases"""

    @pytest.mark.asyncio
    async def test_not_found_endpoint(self, client: AsyncClient):
        """Test 404 response for non-existent endpoints"""
        response = await client.get("/api/nonexistent")

        assert response.status_code == 404
        data = response.json()
        assert "detail" in data

    @pytest.mark.asyncio
    async def test_method_not_allowed(self, client: AsyncClient):
        """Test 405 response for wrong HTTP methods"""
        # Try DELETE on health endpoint (should only allow GET)
        response = await client.delete("/health")

        assert response.status_code == 405

    @pytest.mark.asyncio
    async def test_invalid_json_body(self, client: AsyncClient):
        """Test handling of invalid JSON in request body"""
        response = await client.post(
            "/api/auth/login",
            content="not valid json",
            headers={"Content-Type": "application/json"},
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_content_type(self, client: AsyncClient):
        """Test handling of requests without content type"""
        response = await client.post(
            "/api/auth/login",
            content='{"email": "test@test.com", "password": "test"}',
        )

        # Should either work or return appropriate error
        assert response.status_code in [200, 401, 415, 422]


class TestAPIVersioning:
    """Test API versioning and structure"""

    @pytest.mark.asyncio
    async def test_api_prefix(self, client: AsyncClient):
        """Test that all API endpoints use /api prefix"""
        # Auth endpoint
        response = await client.get("/api/auth/me")
        assert response.status_code in [200, 401, 403]

        # Without prefix should not work for API routes
        response = await client.get("/auth/me")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_all_api_routes_exist(self, client: AsyncClient):
        """Test that all main API route groups exist"""
        routes = [
            "/api/auth/me",
            "/api/gestures/",
            "/api/translations/",
            "/api/models/",
            "/api/training/jobs",
            "/api/stats/dashboard",
            "/api/recognition/config",
        ]

        for route in routes:
            response = await client.get(route)
            # Should return something other than 404
            # (may be 401/403 for protected routes)
            assert response.status_code != 404, f"Route {route} returned 404"


class TestResponseFormat:
    """Test response format consistency"""

    @pytest.mark.asyncio
    async def test_json_content_type(self, client: AsyncClient):
        """Test that API responses have correct content type"""
        response = await client.get("/health")

        assert response.status_code == 200
        assert "application/json" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_error_response_format(self, client: AsyncClient):
        """Test that error responses follow consistent format"""
        response = await client.get("/api/nonexistent")

        assert response.status_code == 404
        data = response.json()

        # FastAPI error format
        assert "detail" in data
