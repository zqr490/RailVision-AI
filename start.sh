#!/bin/bash
# ForeignGuard v3 - AI-powered Foreign Object Detection System
set -e
cd "$(dirname "$0")"

echo "============================================"
echo "  ForeignGuard v3 - 智能异物检测监控系统"
echo "============================================"

# Check deps
python -c "import fastapi, cv2, anthropic" 2>/dev/null || {
    echo "[INFO] Installing dependencies..."
    pip install -r backend/requirements.txt --quiet
}

# Build frontend if not built
if [ ! -f frontend/dist/index.html ]; then
    echo "[INFO] Building frontend..."
    cd frontend && npm install && npm run build && cd ..
fi

echo "[INFO] Server: http://localhost:8890"
echo "[INFO] 请先在设置页面配置 Anthropic API Key"
echo ""
python -m backend.main
