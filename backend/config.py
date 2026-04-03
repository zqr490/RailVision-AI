import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
SNAPSHOT_DIR = BASE_DIR / "snapshots"
DB_PATH = BASE_DIR / "foreign_guard.db"
FRONTEND_DIR = BASE_DIR / "frontend" / "dist"

for d in [UPLOAD_DIR, SNAPSHOT_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# AI Vision API configuration - user provides key via settings page
AI_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
AI_MODEL = "claude-sonnet-4-20250514"
FRAME_SAMPLE_INTERVAL = 5  # analyze every Nth frame
MAX_FRAMES_PER_ANALYSIS = 1  # frames per API call

SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8890
