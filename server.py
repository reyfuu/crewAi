"""Backend dashboard crew: queue job + worker thread + serve dashboard Vue.

Jalankan:
    .venv/bin/uvicorn server:app --port 8000
lalu buka http://localhost:8000
"""

import json
import os
import queue
import threading
import time
import urllib.request
import uuid
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/api/.env"))
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import db
from crews import RUNNERS, MODELS

app = FastAPI(
    title="Aipreneur Crew API & Dashboard",
    description="REST API & Dashboard untuk AI Board (CMO, CFO, CTO, COO, CEO)",
    version="1.0.0",
)

# Enable CORS for external access (e.g. app.aipreneur.co.id)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init()  # buat tabel kalau belum ada

Q: "queue.Queue[str]" = queue.Queue()


class JobIn(BaseModel):
    crew: str = Field(default="board", description="Nama crew (default: board)")
    input: str = Field(default="", description="Input/prompt pertanyaan bisnis")
    prompt: str | None = Field(default=None, description="Alias untuk input")
    model: str | None = Field(default=None, description="Model LLM (gemini | chatgpt | claude)")
    webhook_url: str | None = Field(default=None, description="URL webhook callback saat job selesai")


def _send_webhook(webhook_url: str, job_data: dict) -> None:
    try:
        payload = json.dumps({"event": "job.completed", "job": job_data}).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "AipreneurCrew/1.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception as err:
        print(f"[webhook error] gagal kirim ke {webhook_url}: {err}")


def _worker() -> None:
    while True:
        jid = Q.get()
        db.set_running(jid)
        job = db.get_job(jid)
        try:
            result = RUNNERS[job["crew"]](job["input"], job.get("model"))
            db.finish_job(jid, result, None)
        except Exception as e:  # noqa: BLE001
            db.finish_job(jid, None, str(e))
        finally:
            finished_job = db.get_job(jid)
            if finished_job and finished_job.get("webhook_url"):
                threading.Thread(
                    target=_send_webhook,
                    args=(finished_job["webhook_url"], finished_job),
                    daemon=True,
                ).start()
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
    input_text = j.prompt if (j.prompt is not None and j.prompt.strip()) else j.input
    if j.crew not in RUNNERS:
        raise HTTPException(400, f"crew tidak dikenal: {j.crew}")
    if j.model and j.model not in MODELS:
        raise HTTPException(400, f"model tidak dikenal: {j.model}")
    jid = uuid.uuid4().hex[:8]
    job = db.create_job(jid, j.crew, input_text, j.model, j.webhook_url)
    Q.put(jid)
    return job


@app.post("/api/jobs/sync")
@app.post("/api/board/sync")
def run_job_sync(j: JobIn, timeout: int = 180) -> dict:
    """Jalankan job secara synchronous (tunggu sampai selesai atau timeout)."""
    job = create_job(j)
    jid = job["id"]
    start_time = time.time()

    while time.time() - start_time < timeout:
        current = db.get_job(jid)
        if current and current["status"] in ("done", "error"):
            return current
        time.sleep(1)

    return db.get_job(jid) or job


@app.get("/api/jobs")
def list_jobs(limit: int = 50) -> list[dict]:
    return db.list_jobs(limit=limit)


@app.get("/api/jobs/{jid}")
def get_job(jid: str) -> dict:
    job = db.get_job(jid)
    if not job:
        raise HTTPException(404, "job tidak ditemukan")
    return job


@app.delete("/api/jobs/{jid}")
def delete_job(jid: str) -> dict:
    if not db.delete_job(jid):
        raise HTTPException(404, "job tidak ditemukan")
    return {"ok": True}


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
