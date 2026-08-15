"""LangGraph orchestration for the Aipreneur C-level board.

Each executive has one node/job. The CEO node receives the four specialist
outputs and synthesizes the final decision. The public runner returns a stable
role-keyed dictionary so API clients can render who said what.
"""

from __future__ import annotations

import json
import os
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from openai import OpenAI

from llm_config import BASE_URL, DEFAULT_MODEL


ROLES = ("CMO", "CFO", "CTO", "COO")
ROLE_BRIEFS = {
    "CMO": "marketing, akuisisi customer, konten, positioning, funnel, dan retensi",
    "CFO": "pricing, margin, unit economics, cashflow, risiko finansial, dan ROI",
    "CTO": "produk, AI tools, otomasi workflow, kelayakan teknis, dan skalabilitas",
    "COO": "operasional, kapasitas tim, delivery, proses, dan kualitas eksekusi",
}


class BoardState(TypedDict, total=False):
    question: str
    context: str
    model: str | None
    agents: Annotated[dict[str, str], operator.ior]


def _client(model: str | None) -> tuple[OpenAI, str]:
    return OpenAI(base_url=BASE_URL, api_key=os.environ["API_KEY_9ROUTER"]), (model or os.getenv("CONTENT_MODEL", DEFAULT_MODEL)).removeprefix("openai/")


def _ask(role: str, state: BoardState, extra: str = "") -> str:
    client, model = _client(state.get("model"))
    prompt = (
        f"Kamu adalah {role} dalam dewan direksi Aipreneur. Fokus kamu: {ROLE_BRIEFS.get(role, 'keputusan bisnis')}.\n\n"
        f"Pertanyaan: {state['question']}\n\nKonteks bisnis:\n{state.get('context', '')}\n\n"
        f"{extra}\nJawab ringkas dan konkret sebagai teks biasa. Sertakan analisis, risiko/peluang, dan rekomendasi."
    )
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": "Kamu memberi nasihat bisnis yang spesifik dan dapat dieksekusi."}, {"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=1200,
    )
    return (response.choices[0].message.content or "").strip()


def _specialist(role: str):
    def node(state: BoardState) -> BoardState:
        agents = dict(state.get("agents", {}))
        agents[role] = _ask(role, state)
        return {"agents": agents}

    return node


def ceo_node(state: BoardState) -> BoardState:
    analyses = "\n\n".join(f"{role}:\n{state.get('agents', {}).get(role, '')}" for role in ROLES)
    answer = _ask(
        "CEO",
        state,
        "Baca analisis berikut:\n" + analyses + "\n\nSintesiskan keputusan akhir (YA/TIDAK/KONDISIONAL), 3-5 action items ber-PIC, dan metrik pemantauan.",
    )
    agents = dict(state.get("agents", {}))
    agents["CEO"] = answer
    return {"agents": agents}


def build_graph():
    graph = StateGraph(BoardState)
    for role in ROLES:
        graph.add_node(role.lower(), _specialist(role))
    graph.add_node("ceo", ceo_node)
    # Keempat spesialis tidak saling bergantung, jadi LangGraph menjalankannya
    # paralel. Reducer `operator.ior` menggabungkan hasil tiap node ke state.
    for role in ROLES:
        graph.add_edge(START, role.lower())
        graph.add_edge(role.lower(), "ceo")
    graph.add_edge("ceo", END)
    return graph.compile()


GRAPH = build_graph()


def run(question: str, model: str | None = None, context: str = "") -> dict[str, dict[str, str]]:
    result = GRAPH.invoke({"question": question, "model": model, "context": context, "agents": {}})
    return {"agents": result.get("agents", {})}


if __name__ == "__main__":
    print(json.dumps(run(" ".join(os.sys.argv[1:]) or "Apa prioritas bisnis hari ini?"), ensure_ascii=False, indent=2))
