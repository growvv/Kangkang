import sqlite3
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 让查询结果可用 row["字段"] 访问
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts DATETIME DEFAULT (datetime('now', 'localtime')),
            kind TEXT NOT NULL,          -- 'mask' 口罩 / 'other' 其他垃圾 / 'level' 测距
            distance_cm REAL
        );
        CREATE TABLE IF NOT EXISTS notify_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            notified INTEGER NOT NULL DEFAULT 0,
            last_notified_ts DATETIME
        );
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts DATETIME DEFAULT (datetime('now', 'localtime')),
            action TEXT NOT NULL,        -- 'notify' / 'clear' / 'reset'
            detail TEXT
        );
        INSERT OR IGNORE INTO notify_state (id, notified) VALUES (1, 0);
        """
    )
    conn.commit()
    conn.close()
