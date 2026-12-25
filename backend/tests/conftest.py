import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_ROOT = Path("/tmp/luna-ai-tests")
TEST_ROOT.mkdir(parents=True, exist_ok=True)
DB_PATH = TEST_ROOT / "test.db"
UPLOAD_DIR = TEST_ROOT / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH}"
os.environ["UPLOAD_DIR"] = str(UPLOAD_DIR)
os.environ["DATA_DIR"] = str(TEST_ROOT)
os.environ["STREAM_DELAY_MS"] = "0"
os.environ["LUNA_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["GOOGLE_API_KEY"] = ""
os.environ["XAI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
os.environ["LUNA_ENCRYPTION_KEY"] = "phase2-test-encryption-key"
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["LUNA_AGENT_WORKER"] = "false"

from app.config import get_settings  # noqa: E402
from app.database import Base, SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_defaults  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    init_db()
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def collect_sse(response) -> list[tuple[str, dict]]:
    import json

    events: list[tuple[str, dict]] = []
    event_name = "message"
    for raw in response.iter_lines():
        line = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        if line.startswith("event:"):
            event_name = line.split(":", 1)[1].strip()
        elif line.startswith("data:"):
            payload = json.loads(line.split(":", 1)[1].strip())
            events.append((event_name, payload))
    return events
