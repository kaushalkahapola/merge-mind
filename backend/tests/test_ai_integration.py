import os
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from app.main import app

# Load environment variables from .env
load_dotenv()

client = TestClient(app, raise_server_exceptions=False)


def read_fixture(filename):
    fixtures_dir = os.path.join(os.path.dirname(__file__), "fixtures")
    with open(os.path.join(fixtures_dir, filename), "r") as f:
        return f.read()


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"), reason="OPENAI_API_KEY not set in .env"
)
def test_ai_resolution_integration():
    """
    End-to-end test of the AI resolution pipeline.
    Requires a valid .env file with OPENAI_API_KEY.
    """
    # 1. First get a structural conflict via /resolve/full
    content = read_fixture("structural_conflict.py")
    response = client.post(
        "/resolve/full", json={"file_content": content, "file_path": "structural.py"}
    )
    assert response.status_code == 200
    conflicts = response.json()

    assert conflicts[0]["conflict_class"] == "STRUCTURAL"

    # 2. Now call /resolve/ai
    ai_request = {
        "conflict": conflicts[0],
        "file_context": "def some_other_function():\n    pass\n\n" + content,
        "api_key": os.getenv("OPENAI_API_KEY"),
        "model": os.getenv("OPENAI_MODEL", "gpt-4o"),
        "base_url": os.getenv("OPENAI_BASE_URL"),
    }

    response = client.post("/resolve/ai", json=ai_request)
    assert response.status_code == 200
    result = response.json()

    assert "resolution" in result
    assert "explanation" in result
    assert len(result["resolution"]) > 0
    assert "EXPLANATION:" not in result["resolution"]  # Should be parsed out
    print(f"\nAI Resolution: {result['resolution']}")
    print(f"AI Explanation: {result['explanation']}")
