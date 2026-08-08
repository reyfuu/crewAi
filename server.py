"""Backend dashboard crew: queue job + worker thread + serve dashboard Vue.

Jalankan:
    .venv/bin/uvicorn server:app --port 8000
lalu buka http://localhost:8000

Queue: in-memory (queue.Queue) + 1 worker thread. Job DISIMPAN di MariaDB (db.py)
supaya persist & mudah migrasi. ponytail: cukup untuk 1 user lokal; kalau butuh
paralel/lintas mesin, tambah beberapa worker / broker (Celery+Redis).
"""

import os
import queue
import threading
import uuid
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/api/.env"))
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import db
from crews import RUNNERS, MODELS

app = FastAPI(title="Aipreneur Crew Dashboard")
db.init()  # buat tabel kalau belum ada (idempotent)

Q: "queue.Queue[str]" = queue.Queue()


class JobIn(BaseModel):
    crew: str
    input: str = ""
    model: str | None = None  # gemini | chatgpt | claude (lihat /api/models)


def _worker() -> None:
    # ponytail: single worker = job diproses serial. Tambah worker kalau throughput perlu.
    while True:
        jid = Q.get()
        db.set_running(jid)
        job = db.get_job(jid)
        try:
            result = RUNNERS[job["crew"]](job["input"], job.get("model"))
            db.finish_job(jid, result, None)
        except Exception as e:  # noqa: BLE001 — tampilkan error apa pun ke dashboard
            db.finish_job(jid, None, str(e))
        finally:
            Q.task_done()


threading.Thread(target=_worker, daemon=True).start()


@app.get("/api/crews")
def list_crews() -> list[str]:
    return list(RUNNERS.keys())


@app.get("/api/models")
def list_models() -> list[str]:
    return list(MODELS.keys())


@app.post("/api/jobs")
def create_job(j: JobIn) -> dict:
    if j.crew not in RUNNERS:
        raise HTTPException(400, f"crew tidak dikenal: {j.crew}")
    if j.model and j.model not in MODELS:
        raise HTTPException(400, f"model tidak dikenal: {j.model}")
    jid = uuid.uuid4().hex[:8]
    job = db.create_job(jid, j.crew, j.input, j.model)
    Q.put(jid)
    return job


@app.get("/api/jobs")
def list_jobs() -> list[dict]:
    return db.list_jobs()


@app.get("/api/jobs/{jid}")
def get_job(jid: str) -> dict:
    job = db.get_job(jid)
    if not job:
        raise HTTPException(404, "job tidak ditemukan")
    return job


# Prod: serve hasil build Vite (frontend/dist). Dev: pakai `npm run dev` (:5173)
# yang sudah proxy /api ke sini. Mount di paling akhir supaya route /api menang.
@app.delete("/api/jobs/{jid}")
def delete_job(jid: str) -> dict:
    if not db.delete_job(jid):
        raise HTTPException(404, "job tidak ditemukan")
    return {"ok": True}


# Serve hasil build Vite (frontend/dist) di prod. Mount di paling akhir supaya
# route /api menang. Dev: pakai `npm run dev` (:5173) yang proxy /api ke sini.
from fastapi.staticfiles import StaticFiles  # noqa: E402
from fastapi.responses import PlainTextResponse  # noqa: E402

_DIST = Path(__file__).parent / "frontend" / "dist"

if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_DIST), html=True), name="frontend")
else:
    @app.get("/")
    def index() -> PlainTextResponse:  # belum di-build
        return PlainTextResponse(
            "Frontend belum di-build. Jalankan: cd frontend && npm install && npm run build",
            status_code=503,
        )
