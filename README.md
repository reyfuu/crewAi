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

## REST API Integrasi (untuk `app.aipreneur`)

API sudah dilengkapi CORS support dan endpoint untuk submit job (async/sync), cek status, dan callback Webhook.

### 1. Submit Job Async (Queue)
`POST /api/jobs`
```json
{
  "crew": "board",
  "input": "Haruskah kita meluncurkan fitur subscription baru?",
  "model": "gemini",
  "webhook_url": "https://app.aipreneur.co.id/api/webhooks/crew-ai"
}
```
**Response:**
```json
{
  "id": "a1b2c3d4",
  "crew": "board",
  "input": "Haruskah kita meluncurkan fitur subscription baru?",
  "model": "gemini",
  "webhook_url": "https://app.aipreneur.co.id/api/webhooks/crew-ai",
  "status": "queued",
  "result": null,
  "error": null,
  "created": "2026-08-10T14:15:00.000000",
  "finished": null
}
```

### 2. Cek Hasil Job & Prompt Input
`GET /api/jobs/{jid}`
```json
{
  "id": "a1b2c3d4",
  "crew": "board",
  "input": "Haruskah kita meluncurkan fitur subscription baru?",
  "model": "gemini",
  "status": "done",
  "result": "Analisis CMO...\nAnalisis CFO...\nSintesis CEO...",
  "error": null,
  "created": "2026-08-10T14:15:00.000000",
  "finished": "2026-08-10T14:15:20.000000"
}
```

### 3. Submit Job Sync (Tunggu sampai selesai)
`POST /api/jobs/sync` atau `POST /api/board/sync`
Menunggu hingga job selesai (atau timeout) dan mengembalikan hasil beserta input prompt yang disubmit.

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

## Deploy cepat ke MCP server (mcp.aipreneur.co.id)

Gunakan skrip ini saat di server (yang sudah punya akses Docker):

```bash
# dari root repo
API_KEY_9ROUTER=<token_9router> \
NINEROUTER_BASE_URL=http://host.docker.internal:20128/v1 \
DB_PASSWORD=<password-db> \
./deploy-mcp.sh
```

Jika domain berbeda untuk 9router, ganti `NINEROUTER_BASE_URL`.

Setelah selesai, cek:

```bash
docker compose ps
docker compose logs -f app
curl -I http://127.0.0.1:8000
```

Kalau perlu reverse proxy ke `https://mcp.aipreneur.co.id`, arahkan ke `127.0.0.1:8000`.
