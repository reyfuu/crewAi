"""Registry crew: nama -> fungsi runner(input_text, model) -> hasil (str).

Fokus: hanya AI Board 5 C-level (CMO/CFO/CTO/COO -> CEO), lihat board_aipreneur.py.
'echo' = runner tanpa LLM untuk health-check/test queue.

Model bisa dipilih per job antar Gemini / ChatGPT / Claude (lihat MODELS).
Karena worker jalan serial (1 thread), aman membangun-ulang LLM tiap agent sebelum
kickoff (lihat _apply_model). Semua model pakai prefix openai/ (provider sama).
"""

import json

from llm_config import make_llm

import langgraph_board
from performance_crew import run_performance

# Nama ramah -> model 9router (prefix openai/ untuk provider OpenAI-compatible).
MODELS = {
    "gemini": "ag/gemini-3.7-flash-high",   # ✅ konek (Antigravity)
    "chatgpt": "cx/gpt-5.6-terra",          # ✅ konek (Codex)
    # "claude": "openai/cc/claude-opus-5",  # dihapus: provider cc/ belum ke-auth (401).
    #   Re-auth Claude di http://localhost:20128/dashboard lalu buka komentar ini.
}


def _apply_model(mod, model: str | None) -> None:
    # Bangun ulang LLM untuk model terpilih dan pasang ke tiap agent crew.
    if not model or model not in MODELS:
        return
    llm = make_llm(model=MODELS[model])
    for agent in mod.crew.agents:
        agent.llm = llm


CREW_INFO = {
    "aipreneur_board": {
        "id": "aipreneur_board",
        "label": "AI Board Aipreneur (5 C-Level)",
        "description": "Dewan Direksi AI (CMO, CFO, CTO, COO -> CEO) menyintesis keputusan & action items bisnis Aipreneur.",
    },
    "content_qa": {
        "id": "content_qa",
        "label": "Content Scriptwriter & QA (Skor 95)",
        "description": "Menulis naskah konten AI Marketing dan melakukan audit QA otomatis dengan Rubrik Skor 95.",
    },
    "echo": {
        "id": "echo",
        "label": "Health Check (Echo)",
        "description": "Pengujian cepat tanpa LLM untuk cek status antrean.",
    },
    "web_performance": {
        "id": "web_performance",
        "label": "Web Performance Board",
        "description": "Frontend, backend, database, infrastructure, dan QA dengan Performance Lead.",
    },
}


def _board(q: str, model: str | None = None) -> str:
    context = ""
    question = q
    try:
        payload = json.loads(q)
        if isinstance(payload, dict):
            question = payload.get("question") or payload.get("pertanyaan") or q
            context = json.dumps(payload.get("organization") or payload.get("context") or {}, ensure_ascii=False)
    except json.JSONDecodeError:
        pass
    return json.dumps(langgraph_board.run(str(question), model=MODELS.get(model, model), context=context), ensure_ascii=False)


def _content_qa(q: str, model: str | None = None) -> str:
    import content_qa

    _apply_model(content_qa, model)
    return content_qa.run(q, model)


def _echo(q: str, model: str | None = None) -> str:  # tanpa LLM — cek queue/dashboard cepat
    return f"echo: {q}"


def _performance(q: str, model: str | None = None) -> str:
    try:
        payload = json.loads(q)
        question, context = payload.get("question", q), payload.get("context", {})
    except json.JSONDecodeError:
        question, context = q, {}
    return json.dumps({"agents": run_performance(str(question), context, MODELS.get(model, model))}, ensure_ascii=False)


RUNNERS = {
    "aipreneur_board": _board,  # AI Board 5 C-level Aipreneur (CMO/CFO/CTO/COO -> CEO)
    "board": _board,           # Alias backward-compatibility
    "content_qa": _content_qa, # Content Scripting & QA Gatekeeper (Skor 95)
    "echo": _echo,             # health-check instan
    "web_performance": _performance,
}
