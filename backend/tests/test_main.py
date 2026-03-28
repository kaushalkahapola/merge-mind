import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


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


def test_classify_endpoint():
    # Setup a mock conflict block
    block = {
        "index": 0,
        "start_line": 1,
        "end_line": 5,
        "ours_raw": "x = 1",
        "theirs_raw": "x = 1",  # Identical
        "ours_ast_valid": True,
        "theirs_ast_valid": True,
    }
    response = client.post("/classify", json=[block])
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["conflict_class"] == "IDENTICAL"
    assert data[0]["resolution"] == "x = 1"


def test_resolve_full_endpoint():
    content = """<<<<<<< HEAD
import os
=======
import sys
>>>>>>> branch
"""
    response = client.post(
        "/resolve/full", json={"file_content": content, "file_path": "test.py"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["conflict_class"] == "IMPORT_ADD"
    assert "import os" in data[0]["resolution"]
    assert "import sys" in data[0]["resolution"]
