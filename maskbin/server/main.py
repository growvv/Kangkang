from typing import Optional
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import config
import database
import notifier

BASE_DIR = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    yield


app = FastAPI(title="康康智能垃圾桶", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


class Report(BaseModel):
    kind: str = "level"                       # 'mask' / 'other' / 'level'
    distance_cm: Optional[float] = None


def capacity_percent(distance_cm: Optional[float]) -> Optional[float]:
    """把测距(cm)换算成容量百分比，距离越近越满。"""
    if distance_cm is None:
        return None
    span = config.DIST_EMPTY - config.DIST_FULL
    if span <= 0:
        return 100.0 if distance_cm <= config.DIST_FULL else 0.0
    pct = (config.DIST_EMPTY - distance_cm) / span * 100
    return max(0.0, min(100.0, pct))


def get_summary() -> dict:
    conn = database.get_conn()
    cur = conn.cursor()
    total_masks = cur.execute("SELECT COUNT(*) FROM events WHERE kind='mask'").fetchone()[0]
    total_others = cur.execute("SELECT COUNT(*) FROM events WHERE kind='other'").fetchone()[0]
    today_masks = cur.execute(
        "SELECT COUNT(*) FROM events WHERE kind='mask' AND date(ts)=date('now','localtime')"
    ).fetchone()[0]
    last = cur.execute(
        "SELECT distance_cm, ts FROM events WHERE distance_cm IS NOT NULL ORDER BY id DESC LIMIT 1"
    ).fetchone()
    notified = cur.execute("SELECT notified FROM notify_state WHERE id=1").fetchone()[0]
    conn.close()

    distance = last["distance_cm"] if last else None
    return {
        "total_masks": total_masks,
        "total_others": total_others,
        "total_items": total_masks + total_others,
        "today_masks": today_masks,
        "capacity_percent": capacity_percent(distance),
        "last_distance_cm": distance,
        "last_ts": last["ts"] if last else None,
        "full_threshold": config.FULL_THRESHOLD,
        "notified": bool(notified),
    }


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


def _check_full_notify(cur, pct, distance_cm, background_tasks):
    """快满判断 + 后台发通知（带去重：满过之后清空前不再重复发）。"""
    notified = cur.execute("SELECT notified FROM notify_state WHERE id=1").fetchone()[0]

    if pct is not None and pct >= config.FULL_THRESHOLD and not notified:
        total = cur.execute("SELECT COUNT(*) FROM events WHERE kind='mask'").fetchone()[0]
        background_tasks.add_task(notifier.send_full_alert, total, pct, distance_cm)
        cur.execute(
            "UPDATE notify_state SET notified=1, last_notified_ts=datetime('now','localtime') WHERE id=1"
        )
        cur.execute(
            "INSERT INTO logs (action, detail) VALUES ('notify', ?)",
            (f"容量达 {pct:.0f}%，累计口罩 {total} 个，已触发快满邮件",),
        )
        return True
    # 容量降到回差线以下 -> 解除提醒，下次再满会重新发
    if pct is not None and pct <= config.FULL_THRESHOLD - config.HYSTERESIS and notified:
        cur.execute("UPDATE notify_state SET notified=0 WHERE id=1")
    return False


@app.post("/api/report")
def report(r: Report, background_tasks: BackgroundTasks):
    conn = database.get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO events (kind, distance_cm) VALUES (?, ?)", (r.kind, r.distance_cm))
    _check_full_notify(cur, capacity_percent(r.distance_cm), r.distance_cm, background_tasks)
    conn.commit()
    conn.close()
    return get_summary()


@app.get("/api/summary")
def summary():
    return get_summary()


@app.get("/api/history")
def history(limit: int = 500):
    conn = database.get_conn()
    rows = conn.execute(
        "SELECT id, ts, kind, distance_cm FROM events ORDER BY id DESC LIMIT ?",
        (min(limit, 2000),),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows][::-1]  # 按时间正序返回


@app.get("/api/hourly")
def hourly():
    """今日各小时口罩投放量（0-23 时，用于分时柱状图）。"""
    conn = database.get_conn()
    rows = conn.execute(
        "SELECT strftime('%H', ts) AS h, COUNT(*) AS c "
        "FROM events WHERE kind='mask' AND date(ts)=date('now','localtime') "
        "GROUP BY h"
    ).fetchall()
    conn.close()
    counts = {int(r["h"]): r["c"] for r in rows}
    return {"hours": list(range(24)), "counts": [counts.get(i, 0) for i in range(24)]}


@app.get("/api/logs")
def logs(limit: int = 50):
    conn = database.get_conn()
    rows = conn.execute(
        "SELECT id, ts, action, detail FROM logs ORDER BY id DESC LIMIT ?",
        (min(limit, 200),),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/clear")
def clear():
    """清运完成：解除提醒状态。"""
    conn = database.get_conn()
    conn.execute("UPDATE notify_state SET notified=0, last_notified_ts=NULL WHERE id=1")
    conn.execute("INSERT INTO logs (action, detail) VALUES ('clear', '清运完成，提醒已重置')")
    conn.commit()
    conn.close()
    return {"ok": True, **get_summary()}


@app.post("/api/add_mask")
def add_mask(background_tasks: BackgroundTasks):
    """手动投放一个口罩（测试/演示用）：计数 +1，模拟容量增加，并触发快满判断。"""
    conn = database.get_conn()
    cur = conn.cursor()
    last = cur.execute(
        "SELECT distance_cm FROM events WHERE distance_cm IS NOT NULL ORDER BY id DESC LIMIT 1"
    ).fetchone()
    prev = last["distance_cm"] if last else config.DIST_EMPTY
    new_dist = max(config.DIST_FULL, prev - config.PER_MASK_CM)
    cur.execute("INSERT INTO events (kind, distance_cm) VALUES ('mask', ?)", (new_dist,))
    _check_full_notify(cur, capacity_percent(new_dist), new_dist, background_tasks)
    conn.commit()
    conn.close()
    return get_summary()


@app.post("/api/reset")
def reset():
    """清空所有数据（测试/演示用）。"""
    conn = database.get_conn()
    conn.execute("DELETE FROM events")
    conn.execute("UPDATE notify_state SET notified=0, last_notified_ts=NULL WHERE id=1")
    conn.execute("INSERT INTO logs (action, detail) VALUES ('reset', '清空所有计数数据')")
    conn.commit()
    conn.close()
    return get_summary()
