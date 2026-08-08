"""Config LLM terpusat untuk semua crew — pakai 9router (proxy lokal, OpenAI-compatible).

9router jalan di http://localhost:20128/v1 (lihat github.com/decolua/9router).
Key dibaca dari ~/api/.env (API_KEY_9ROUTER). Model & base URL bisa dioverride
lewat .env (CONTENT_MODEL, NINEROUTER_BASE_URL).

Model 9router dinamai <provider>/<model>, mis. cc/claude-opus-4-7,
ag/gemini-3.5-flash-low. CrewAI butuh prefix 'openai/' di depan agar memakai
provider OpenAI-compatible dengan base_url kustom -> 'openai/ag/gemini-3.5-flash-low'.
"""

import os

from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/api/.env"))
load_dotenv()

from crewai import LLM

# Default gemini karena provider Claude (cc/) di 9router butuh re-auth OAuth.
# Untuk kualitas lebih tinggi, re-auth Claude di dashboard 9router lalu set
# CONTENT_MODEL=openai/cc/claude-opus-4-7 di .env.
DEFAULT_MODEL = "openai/ag/gemini-3.5-flash-low"
BASE_URL = os.getenv("NINEROUTER_BASE_URL", "http://localhost:20128/v1")


def make_llm(max_tokens: int = 2000, model: str | None = None) -> LLM:
    # model harus di-set saat konstruksi (CrewAI parse provider & strip 'openai/'
    # di init) — jangan mutasi .model setelahnya.
    return LLM(
        model=model or os.getenv("CONTENT_MODEL", DEFAULT_MODEL),
        base_url=BASE_URL,
        api_key=os.environ["API_KEY_9ROUTER"],
        max_tokens=max_tokens,
    )
