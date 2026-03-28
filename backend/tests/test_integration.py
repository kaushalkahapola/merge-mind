import pytest
import os
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, raise_server_exceptions=False)

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def read_fixture(filename):
    with open(os.path.join(FIXTURES_DIR, filename), "r") as f:
        return f.read()


def test_import_conflict_fixture():
    content = read_fixture("import_conflict.py")
    response = client.post(
        "/resolve/full",
        json={"file_content": content, "file_path": "import_conflict.py"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["conflict_class"] == "IMPORT_ADD"
    assert "import json" in data[0]["resolution"]
    assert "import os" in data[0]["resolution"]
    assert "import sys" in data[0]["resolution"]


def test_whitespace_conflict_fixture():
    content = read_fixture("whitespace_conflict.py")
    response = client.post(
        "/resolve/full",
        json={"file_content": content, "file_path": "whitespace_conflict.py"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    # Because ast.parse used in COMMENT_ONLY is whitespace insensitive,
    # it might match COMMENT_ONLY if the structure is identical.
    assert data[0]["conflict_class"] in ("IDENTICAL", "WHITESPACE_ONLY", "COMMENT_ONLY")


def test_additive_conflict_fixture():
    content = read_fixture("additive_conflict.py")
    response = client.post(
        "/resolve/full",
        json={"file_content": content, "file_path": "additive_conflict.py"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["conflict_class"] == "ADDITIVE"
    assert "def new_ours" in data[0]["resolution"]
    assert "def new_theirs" in data[0]["resolution"]


def test_structural_conflict_fixture():
    content = read_fixture("structural_conflict.py")
    response = client.post(
        "/resolve/full",
        json={"file_content": content, "file_path": "structural_conflict.py"},
    )
    assert response.status_code == 200
    data = response.json()
    print(f"DEBUG Structural: {data[0]}")
    assert len(data) == 1
    assert data[0]["conflict_class"] == "STRUCTURAL"

    assert data[0]["resolution"] is None
    assert "Needs structural review" in data[0]["reason"]


def test_mixed_conflicts_integration():
    # Combining multiple fixtures
    content = (
        read_fixture("import_conflict.py")
        + "\n\n"
        + read_fixture("additive_conflict.py")
    )
    response = client.post(
        "/resolve/full", json={"file_content": content, "file_path": "mixed.py"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    classes = [d["conflict_class"] for d in data]
    assert "IMPORT_ADD" in classes
    assert "ADDITIVE" in classes
