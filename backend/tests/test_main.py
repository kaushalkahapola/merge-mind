import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "timestamp" in response.json()


def test_cors_middleware():
    # Pre-flight request for CORS check
    headers = {
        "Origin": "http://localhost:3000",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type",
    }
    response = client.options("/parse", headers=headers)
    assert response.status_code == 200
    assert (
        response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    )


def test_global_exception_handler():
    # Force an error by calling a nonexistent route or sending malformed data to a route that might error
    # For now, let's create a temporary error route for testing
    @app.get("/error-test")
    async def cause_error():
        raise ValueError("Simulated error")

    response = client.get("/error-test")
    assert response.status_code == 500
    assert response.json()["message"] == "An internal server error occurred"
    assert "Simulated error" in response.json()["detail"]


def test_parse_empty_placeholder():
    response = client.post("/parse", json={"file_content": "", "file_path": "test.py"})
    assert response.status_code == 200
    assert response.json() == []


def test_parse_conflict_endpoint():
    content = """<<<<<<< HEAD
print("ours")
=======
print("theirs")
>>>>>>> branch
"""
    response = client.post(
        "/parse", json={"file_content": content, "file_path": "test.py"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["ours_raw"] == 'print("ours")'
    assert data[0]["ours_ast_valid"] == True
    assert data[0]["theirs_ast_valid"] == True
