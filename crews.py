"""Registry crew: nama -> fungsi runner(input_text, model) -> hasil (str).

Fokus: hanya AI Board 5 C-level (CMO/CFO/CTO/COO -> CEO), lihat board_aipreneur.py.
'echo' = runner tanpa LLM untuk health-check/test queue.

Model bisa dipilih per job antar Gemini / ChatGPT / Claude (lihat MODELS).
Karena worker jalan serial (1 thread), aman membangun-ulang LLM tiap agent sebelum
kickoff (lihat _apply_model). Semua model pakai prefix openai/ (provider sama).
"""

import json

from llm_config import make_llm

import board_aipreneur as board

# Nama ramah -> model 9router (prefix openai/ untuk provider OpenAI-compatible).
MODELS = {
    "gemini": "openai/ag/gemini-3.6-flash-high",   # ✅ konek
    "chatgpt": "openai/cx/gpt-5.6-sol",            # ✅ konek
    # "claude": "openai/cc/claude-opus-5",  # dihapus: provider cc/ belum ke-auth (401).
    #   Re-auth Claude di http://localhost:20128/dashboard lalu buka komentar ini.
}


def _apply_model(mod, model: str | None) -> None:
    # Bangun ulang LLM untuk model terpilih dan pasang ke tiap agent crew.
    # (Mutasi mod.llm.model tidak cukup: agent memegang objek LLM lama, dan
    #  CrewAI parse provider hanya saat konstruksi.)
    if not model or model not in MODELS:
        return
    llm = make_llm(model=MODELS[model])
    for agent in mod.crew.agents:
        agent.llm = llm


def _board(q: str, model: str | None = None) -> str:
    _apply_model(board, model)
    # Simpan output tiap C-level (dari tasks_output) sebagai JSON per-role
    # supaya dashboard bisa tampilkan apa yang dikerjakan CMO/CFO/CTO/COO/CEO.
    out = board.crew.kickoff(inputs=board.build_inputs(q))
    per = {to.agent: to.raw for to in out.tasks_output}
    return json.dumps(per, ensure_ascii=False)


def _echo(q: str, model: str | None = None) -> str:  # tanpa LLM — cek queue/dashboard cepat
    return f"echo: {q}"


RUNNERS = {
    "board": _board,  # AI Board 5 C-level (CMO/CFO/CTO/COO -> CEO)
    "echo": _echo,    # health-check instan
}
