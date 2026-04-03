import sqlite3
import json
from datetime import datetime
from pathlib import Path
from backend.config import DB_PATH


def get_conn():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_name TEXT NOT NULL,
            frame_index INTEGER,
            object_type TEXT NOT NULL,
            description TEXT,
            confidence REAL DEFAULT 0,
            level TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            bbox_json TEXT,
            snapshot_path TEXT,
            ai_analysis TEXT,
            handler TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            resolved_at TEXT
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);
        CREATE INDEX IF NOT EXISTS idx_alerts_created ON alerts(created_at);
    """)
    conn.commit()
    conn.close()


def create_alert(data: dict) -> int:
    conn = get_conn()
    now = datetime.now().isoformat()
    cur = conn.execute(
        """INSERT INTO alerts (video_name, frame_index, object_type, description,
           confidence, level, status, bbox_json, snapshot_path, ai_analysis, created_at, updated_at)
           VALUES (?,?,?,?,?,?,'pending',?,?,?,?,?)""",
        (data.get('video_name', ''), data.get('frame_index', 0),
         data.get('object_type', 'unknown'), data.get('description', ''),
         data.get('confidence', 0), data.get('level', 'medium'),
         json.dumps(data.get('bbox')) if data.get('bbox') else None,
         data.get('snapshot_path'), data.get('ai_analysis', ''), now, now)
    )
    conn.commit()
    aid = cur.lastrowid
    conn.close()
    return aid


def get_alerts(status=None, page=1, page_size=20):
    conn = get_conn()
    where = "WHERE 1=1"
    params = []
    if status:
        where += " AND status=?"
        params.append(status)
    total = conn.execute(f"SELECT COUNT(*) FROM alerts {where}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM alerts {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        params + [page_size, (page - 1) * page_size]
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows], total


def get_alert(aid: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM alerts WHERE id=?", (aid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_alert(aid: int, data: dict):
    conn = get_conn()
    now = datetime.now().isoformat()
    sets, params = ["updated_at=?"], [now]
    for k in ['status', 'handler', 'notes']:
        if k in data:
            sets.append(f"{k}=?")
            params.append(data[k])
    if data.get('status') in ('resolved', 'false_alarm'):
        sets.append("resolved_at=?")
        params.append(now)
    params.append(aid)
    conn.execute(f"UPDATE alerts SET {','.join(sets)} WHERE id=?", params)
    conn.commit()
    conn.close()
    return get_alert(aid)


def delete_alert(aid: int):
    conn = get_conn()
    conn.execute("DELETE FROM alerts WHERE id=?", (aid,))
    conn.commit()
    conn.close()


def get_stats():
    conn = get_conn()
    today = datetime.now().strftime('%Y-%m-%d')
    r = {
        'total': conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0],
        'pending': conn.execute("SELECT COUNT(*) FROM alerts WHERE status='pending'").fetchone()[0],
        'resolved': conn.execute("SELECT COUNT(*) FROM alerts WHERE status='resolved'").fetchone()[0],
        'false_alarm': conn.execute("SELECT COUNT(*) FROM alerts WHERE status='false_alarm'").fetchone()[0],
        'today': conn.execute("SELECT COUNT(*) FROM alerts WHERE created_at>=?", (today,)).fetchone()[0],
    }
    conn.close()
    r['false_alarm_rate'] = round(r['false_alarm'] / max(r['resolved'] + r['false_alarm'], 1) * 100, 1)
    return r


def get_setting(key, default=''):
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row['value'] if row else default


def set_setting(key, value):
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?,?)", (key, str(value)))
    conn.commit()
    conn.close()


init_db()
