"""Persistensi job ke MariaDB (PyMySQL).

Config via .env (default: socket lokal Homebrew MariaDB, user OS tanpa password):
    DB_NAME=crew_ai
    DB_USER=wrapxbake
    DB_SOCKET=/tmp/mysql.sock      # kosongkan untuk pakai host/port
    DB_HOST=127.0.0.1 / DB_PORT=3306 / DB_PASSWORD=...  (untuk koneksi TCP)

ponytail: koneksi dibuka per-operasi (thread-safe tanpa pool). Tambah pool
(mis. DBUtils/SQLAlchemy) kalau trafik naik. Raw SQL sengaja portable MariaDB/MySQL.
"""

import os
from datetime import datetime

import pymysql
from pymysql.cursors import DictCursor


def _conn() -> pymysql.Connection:
    socket = os.getenv("DB_SOCKET", "/tmp/mysql.sock")
    kw = dict(
        user=os.getenv("DB_USER", "wrapxbake"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "crew_ai"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
    )
    if socket:
        kw["unix_socket"] = socket
    else:
        kw["host"] = os.getenv("DB_HOST", "127.0.0.1")
        kw["port"] = int(os.getenv("DB_PORT", "3306"))
    return pymysql.connect(**kw)


DDL = """
CREATE TABLE IF NOT EXISTS jobs (
  id          VARCHAR(16)  PRIMARY KEY,
  crew        VARCHAR(64)  NOT NULL,
  input       MEDIUMTEXT   NOT NULL,
  model       VARCHAR(48)  NULL,
  status      VARCHAR(16)  NOT NULL,
  result      LONGTEXT     NULL,
  error       TEXT         NULL,
  created_at  DATETIME(3)  NOT NULL,
  finished_at DATETIME(3)  NULL,
  INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""


def init() -> None:
    with _conn() as c, c.cursor() as cur:
        cur.execute(DDL)
        # tabel lama: tambah kolom model kalau belum ada (MariaDB 10.5+)
        cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS model VARCHAR(48) NULL")


def _row_to_job(r: dict) -> dict:
    # Map kolom DB -> shape JSON yang dipakai dashboard.
    return {
        "id": r["id"], "crew": r["crew"], "input": r["input"], "model": r.get("model"),
        "status": r["status"], "result": r["result"], "error": r["error"],
        "created": r["created_at"].isoformat() if r["created_at"] else None,
        "finished": r["finished_at"].isoformat() if r["finished_at"] else None,
    }


def create_job(jid: str, crew: str, input_text: str, model: str | None = None) -> dict:
    with _conn() as c, c.cursor() as cur:
        cur.execute(
            "INSERT INTO jobs (id, crew, input, model, status, created_at) VALUES (%s,%s,%s,%s,'queued',%s)",
            (jid, crew, input_text, model, datetime.now()),
        )
    return get_job(jid)


def set_running(jid: str) -> None:
    with _conn() as c, c.cursor() as cur:
        cur.execute("UPDATE jobs SET status='running' WHERE id=%s", (jid,))


def finish_job(jid: str, result: str | None, error: str | None) -> None:
    status = "error" if error else "done"
    with _conn() as c, c.cursor() as cur:
        cur.execute(
            "UPDATE jobs SET status=%s, result=%s, error=%s, finished_at=%s WHERE id=%s",
            (status, result, error, datetime.now(), jid),
        )


def get_job(jid: str) -> dict | None:
    with _conn() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM jobs WHERE id=%s", (jid,))
        r = cur.fetchone()
    return _row_to_job(r) if r else None


def delete_job(jid: str) -> bool:
    with _conn() as c, c.cursor() as cur:
        n = cur.execute("DELETE FROM jobs WHERE id=%s", (jid,))
    return n > 0


def list_jobs(limit: int = 50) -> list[dict]:
    with _conn() as c, c.cursor() as cur:
        cur.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT %s", (limit,))
        rows = cur.fetchall()
    return [_row_to_job(r) for r in rows]
