"""ForeignGuard v3 - AI-powered foreign object detection backend."""
import os
import sys
import json
import asyncio
import time
import logging
import cv2
import numpy as np
import base64
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.config import UPLOAD_DIR, SNAPSHOT_DIR, FRONTEND_DIR, SERVER_PORT
from backend import database as db
from backend.ai_detector import analyze_frame, draw_ai_detections, PROVIDERS

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("ForeignGuard")

app = FastAPI(title="ForeignGuard v3", version="3.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# WebSocket connections
ws_clients = []


async def ws_broadcast(msg: dict):
    dead = []
    for ws in ws_clients:
        try:
            await ws.send_json(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        ws_clients.remove(ws)


# ---- Static files ----
app.mount("/snapshots", StaticFiles(directory=str(SNAPSHOT_DIR)), name="snapshots")
if FRONTEND_DIR.exists() and (FRONTEND_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

FRONTEND_PUBLIC = FRONTEND_DIR.parent / "public"

@app.get("/liaoning.json")
async def liaoning_map():
    p = FRONTEND_PUBLIC / "liaoning.json"
    if p.exists():
        return FileResponse(p, media_type="application/json")
    raise HTTPException(404)


@app.get("/", response_class=HTMLResponse)
async def index():
    if FRONTEND_DIR.exists() and (FRONTEND_DIR / "index.html").exists():
        return HTMLResponse(content=(FRONTEND_DIR / "index.html").read_text(encoding='utf-8'))
    return HTMLResponse(content="<h1>ForeignGuard</h1><p>Frontend not built. Run: cd frontend && npm run build</p>")


# ---- Video Management ----
@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(('.mp4', '.avi', '.mkv', '.mov')):
        raise HTTPException(400, "Unsupported format")
    path = UPLOAD_DIR / file.filename
    content = await file.read()
    with open(path, 'wb') as f:
        f.write(content)
    # Convert to H.264 for browser playback
    h264_path = UPLOAD_DIR / f"{path.stem}_h264.mp4"
    os.system(f'ffmpeg -y -i "{path}" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -movflags +faststart "{h264_path}" 2>/dev/null')
    if h264_path.exists():
        os.replace(str(h264_path), str(path))
    return {"filename": file.filename, "size": len(content)}


@app.get("/api/videos")
async def list_videos():
    videos = []
    for p in UPLOAD_DIR.iterdir():
        if p.suffix.lower() in ('.mp4', '.avi', '.mkv', '.mov'):
            cap = cv2.VideoCapture(str(p))
            fps = cap.get(cv2.CAP_PROP_FPS)
            frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()
            videos.append({
                "filename": p.name,
                "size": p.stat().st_size,
                "resolution": f"{w}x{h}",
                "fps": round(fps, 1),
                "frames": frames,
                "duration": round(frames / max(fps, 1), 1),
            })
    return sorted(videos, key=lambda x: x['filename'])


@app.get("/api/video/{filename}")
async def serve_video(filename: str):
    path = UPLOAD_DIR / filename
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path, media_type="video/mp4")


@app.get("/api/video-frame/{filename}/{frame_idx}")
async def get_frame(filename: str, frame_idx: int):
    path = UPLOAD_DIR / filename
    if not path.exists():
        raise HTTPException(404)
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        raise HTTPException(400, "Cannot read frame")
    _, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return JSONResponse({
        "image": f"data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode()}"
    })


# ---- AI Detection ----
@app.post("/api/analyze")
async def analyze_video(request: Request):
    """Run AI analysis on video frames. This is the core detection endpoint."""
    body = await request.json()
    filename = body.get('filename', '')
    provider = body.get('provider', '') or db.get_setting('provider', 'qwen')
    api_key = body.get('api_key', '') or db.get_setting(f'api_key_{provider}') or db.get_setting('api_key', '')
    model = body.get('model', '') or db.get_setting(f'model_{provider}', '')

    if not api_key:
        raise HTTPException(400, "请先在设置中配置 Anthropic API Key")

    path = UPLOAD_DIR / filename
    if not path.exists():
        raise HTTPException(404, "Video not found")

    frame_indices = body.get('frame_indices', None)
    sample_interval = body.get('sample_interval', 10)

    cap = cv2.VideoCapture(str(path))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if frame_indices is None:
        frame_indices = list(range(0, total_frames, sample_interval))

    results = []
    all_alerts = []

    await ws_broadcast({"type": "analysis_start", "data": {"filename": filename, "total_frames": len(frame_indices)}})

    for i, fi in enumerate(frame_indices):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ret, frame = cap.read()
        if not ret:
            continue

        await ws_broadcast({"type": "analysis_progress", "data": {
            "current": i + 1, "total": len(frame_indices), "frame": fi,
            "progress": round((i + 1) / len(frame_indices) * 100, 1)
        }})

        # Call AI Vision API (provider-agnostic)
        analysis = await analyze_frame(frame, provider, api_key, model or None)

        if analysis.get('error'):
            results.append({"frame": fi, "error": analysis['error']})
            if 'api_key' in str(analysis['error']).lower() or 'auth' in str(analysis['error']).lower():
                cap.release()
                raise HTTPException(401, f"API Key 无效: {analysis['error']}")
            continue

        frame_result = {
            "frame": fi,
            "scene": analysis.get('scene_description', ''),
            "has_objects": analysis.get('has_foreign_objects', False),
            "objects": analysis.get('objects', []),
        }
        snap_name = None

        # Create alerts for detected foreign objects
        if analysis.get('has_foreign_objects') and analysis.get('objects'):
            annotated = draw_ai_detections(frame, analysis['objects'])
            snap_name = f"ai_{filename.split('.')[0][:8]}_f{fi}_{int(time.time())}.jpg"
            cv2.imwrite(str(SNAPSHOT_DIR / snap_name), annotated, [cv2.IMWRITE_JPEG_QUALITY, 92])
            frame_result['snapshot'] = snap_name

            for obj in analysis['objects']:
                alert_data = {
                    'video_name': filename, 'frame_index': fi,
                    'object_type': obj.get('type', 'unknown'),
                    'description': obj.get('description', ''),
                    'confidence': obj.get('confidence', 0.5),
                    'level': obj.get('level', 'medium'),
                    'bbox': obj.get('bbox_percent'),
                    'snapshot_path': snap_name,
                    'ai_analysis': json.dumps(analysis, ensure_ascii=False),
                }
                aid = db.create_alert(alert_data)
                alert = db.get_alert(aid)
                all_alerts.append(alert)
                await ws_broadcast({"type": "new_alert", "data": alert})

        # Push per-frame result to frontend for real-time reasoning log
        await ws_broadcast({"type": "frame_result", "data": {
            "frame": fi, "scene": frame_result['scene'],
            "has_objects": frame_result['has_objects'],
            "objects": frame_result.get('objects', []),
            "snapshot": snap_name,
        }})

        results.append(frame_result)

    cap.release()

    await ws_broadcast({"type": "analysis_complete", "data": {
        "filename": filename, "frames_analyzed": len(results),
        "alerts_generated": len(all_alerts)
    }})

    return {
        "filename": filename,
        "frames_analyzed": len(results),
        "results": results,
        "alerts_count": len(all_alerts),
    }


# ---- Alerts ----
@app.get("/api/alerts")
async def get_alerts(status: Optional[str] = None, page: int = 1, page_size: int = 20):
    alerts, total = db.get_alerts(status, page, page_size)
    return {"alerts": alerts, "total": total, "page": page}


@app.get("/api/alerts/{aid}")
async def get_alert(aid: int):
    alert = db.get_alert(aid)
    if not alert:
        raise HTTPException(404)
    return alert


@app.put("/api/alerts/{aid}")
async def update_alert(aid: int, request: Request):
    body = await request.json()
    alert = db.update_alert(aid, body)
    if alert:
        await ws_broadcast({"type": "alert_updated", "data": alert})
    return alert or HTTPException(404)


@app.delete("/api/alerts/{aid}")
async def delete_alert(aid: int):
    db.delete_alert(aid)
    return {"ok": True}


@app.post("/api/alerts/batch")
async def batch_alerts(request: Request):
    body = await request.json()
    for aid in body.get('ids', []):
        db.update_alert(aid, {'status': body.get('status', 'resolved')})
    return {"ok": True, "count": len(body.get('ids', []))}


# ---- Stats ----
@app.get("/api/stats")
async def get_stats():
    return db.get_stats()


# ---- Settings ----
@app.get("/api/settings")
async def get_settings():
    provider = db.get_setting('provider', 'qwen')
    return {
        "provider": provider,
        "api_key_qwen": db.get_setting('api_key_qwen', ''),
        "api_key_claude": db.get_setting('api_key_claude', ''),
        "api_key_openai": db.get_setting('api_key_openai', ''),
        "model_qwen": db.get_setting('model_qwen', 'qwen-vl-max'),
        "model_claude": db.get_setting('model_claude', 'claude-sonnet-4-20250514'),
        "model_openai": db.get_setting('model_openai', 'gpt-4o'),
        "api_key_set": bool(db.get_setting(f'api_key_{provider}', '')),
        "sample_interval": int(db.get_setting('sample_interval', '5')),
        "providers": {k: {"name": v["name"], "models": v["models"]} for k, v in PROVIDERS.items()},
    }


@app.get("/api/providers")
async def get_providers():
    return {k: {"name": v["name"], "models": v["models"]} for k, v in PROVIDERS.items()}


@app.put("/api/settings")
async def save_settings(request: Request):
    body = await request.json()
    for k, v in body.items():
        db.set_setting(k, str(v))
    return {"ok": True}


# ---- WebSocket ----
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    ws_clients.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        if websocket in ws_clients:
            ws_clients.remove(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=SERVER_PORT, reload=False)
