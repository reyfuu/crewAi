"""Config LLM terpusat untuk semua crew — pakai 9router (proxy lokal, OpenAI-compatible).

9router jalan di http://localhost:20128/v1 (lihat github.com/decolua/9router).
Key dibaca dari ~/api/.env (API_KEY_9ROUTER). Model & base URL bisa dioverride
lewat .env (CONTENT_MODEL, NINEROUTER_BASE_URL).

Model 9router dinamai <provider>/<model> dan ditulis BARE (tanpa 'openai/'):
ag/=Antigravity, cx/=Codex, cc/=Claude adalah provider 9router. JANGAN prepend
'openai/' ke nama model (9router baca segmen pertama sbg provider -> 'openai/ag/...'
gagal 'No active credentials for provider: openai'). Prefix 'openai/' HANYA untuk
klien litellm/CrewAI (ditambah di make_llm, di-strip litellm sebelum kirim). Konsumen
raw openai SDK (langgraph_board, performance_crew) pakai nama bare langsung.
"""

import os

from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/api/.env"))
load_dotenv()

from crewai import LLM

# Default gemini karena provider Claude (cc/) di 9router butuh re-auth OAuth.
# Untuk kualitas lebih tinggi, re-auth Claude di dashboard 9router lalu set
# CONTENT_MODEL=cc/claude-opus-4-7 di .env (BARE, tanpa openai/).
DEFAULT_MODEL = "ag/gemini-3.5-flash-low"
BASE_URL = os.getenv("NINEROUTER_BASE_URL", "http://localhost:20128/v1")


def make_llm(max_tokens: int = 2000, model: str | None = None) -> LLM:
    # model harus di-set saat konstruksi (CrewAI parse provider & strip 'openai/'
    # di init) — jangan mutasi .model setelahnya.
    m = model or os.getenv("CONTENT_MODEL", DEFAULT_MODEL)
    if not m.startswith("openai/"):  # litellm butuh prefix; nama 9router disimpan bare
        m = "openai/" + m
    return LLM(
        model=m,
        base_url=BASE_URL,
        api_key=os.environ["API_KEY_9ROUTER"],
        max_tokens=max_tokens,
    )
