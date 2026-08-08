# Aipreneur Crew Dashboard

> ⚠️ **Status: masih testing.** Belum production-ready.

AI Board 5 C-level (**CMO · CFO · CTO · COO → CEO**) berbasis [CrewAI](https://github.com/crewAIInc/crewAI):
kasih satu pertanyaan/keputusan bisnis, tiap C-level menganalisis dari sudutnya,
CEO menyintesis jadi keputusan + action items. Dilengkapi dashboard untuk submit
job (async via queue), pilih model, input/output suara, dan riwayat tersimpan.

## Stack
- **LLM**: 9router (proxy OpenAI-compatible lokal) — pilih Gemini / ChatGPT / Claude per job
- **Backend**: FastAPI + queue in-memory + worker thread
- **DB**: MariaDB (persist job)
- **Frontend**: Vite + Vue 3 (SFC), light mode, 🎤 input suara & 🔊 output suara (Web Speech API)

## Prasyarat
- Python **3.11** (CrewAI belum dukung 3.14), [uv](https://github.com/astral-sh/uv)
- Node 18+ / npm
- MariaDB berjalan
- [9router](https://github.com/decolua/9router) berjalan (default `http://localhost:20128`)

## Setup
```bash
# Backend
uv venv --python 3.11 .venv
uv pip install --python .venv -r requirements.txt

# DB
mysql -e "CREATE DATABASE IF NOT EXISTS crew_ai CHARACTER SET utf8mb4;"

# Env
cp .env.example .env   # lalu isi API_KEY_9ROUTER, DB, dll

# Frontend
cd frontend && npm install && cd ..
```

## Menjalankan
**Dev** (backend + frontend sekaligus, hot-reload):
```bash
cd frontend && npm run dev      # http://localhost:5173 (backend :8000 ikut nyala)
```

**Prod** (satu proses):
```bash
cd frontend && npm run build    # -> frontend/dist
.venv/bin/uvicorn server:app --host 0.0.0.0 --port 8000   # http://localhost:8000
```

## Struktur
| File | Isi |
|------|-----|
| `board_aipreneur.py` | 5 agent C-level + task + crew |
| `crews.py` | registry crew + daftar MODELS (gemini/chatgpt/claude) |
| `llm_config.py` | koneksi LLM ke 9router |
| `server.py` | FastAPI + queue + endpoint `/api/*` + serve dashboard |
| `db.py` | persistensi job ke MariaDB (PyMySQL) |
| `frontend/` | dashboard Vite + Vue |

## Catatan
- Provider Claude (`cc/`) di 9router butuh re-auth OAuth di dashboard-nya; kalau expired, pakai gemini/chatgpt.
- Integrasi data bisnis nyata (pipeline/finance) ke board = seam di `board_aipreneur.py::build_inputs()` (belum tersambung).

## Deploy ke server (Docker Compose)

Butuh Docker + Docker Compose di server. Sudah termasuk MariaDB.

```bash
git clone https://github.com/reyfuu/crewAi.git && cd crewAi
cp .env.example .env         # isi API_KEY_9ROUTER, NINEROUTER_BASE_URL, DB_PASSWORD
docker compose up -d --build # app di :8000 + MariaDB
```

Penting soal LLM: 9router harus bisa diakses dari container. `localhost` tidak
akan kena. Set `NINEROUTER_BASE_URL` ke 9router yang reachable dari server
(mis. `http://host.docker.internal:20128/v1` bila 9router jalan di host yang sama,
atau domain/IP). Tanpa ini dashboard tetap tampil tapi job LLM akan error.
