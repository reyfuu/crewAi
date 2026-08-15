"""Read-only web performance board for the native Aipreneur assistant."""
from __future__ import annotations
import concurrent.futures
import json
import os
from openai import OpenAI
from llm_config import BASE_URL, DEFAULT_MODEL

ROLES = {
    "Frontend Performance": "Vue rendering, bundles, navigation, browser cache, and interaction latency",
    "Backend Performance": "Laravel controllers, API latency, queues, and N+1 queries",
    "Database Performance": "SQL shape, indexes, slow queries, and connection health",
    "Infrastructure Performance": "Nginx, PHP-FPM, CPU, memory, and network",
    "QA Performance": "smoke tests, regressions, measurements, and verification evidence",
}

def _ask(role: str, question: str, context: str, model: str | None) -> str:
    client = OpenAI(base_url=BASE_URL, api_key=os.environ["API_KEY_9ROUTER"])
    model = (model or os.getenv("CONTENT_MODEL", DEFAULT_MODEL)).removeprefix("openai/")  # raw SDK: bare
    response = client.chat.completions.create(model=model, messages=[
        {"role": "system", "content": f"You are the {role} specialist for Aipreneur. Read-only analysis only."},
        {"role": "user", "content": f"Question: {question}\nContext: {context}\nGive evidence, impact, priority, and a safe next action."},
    ], temperature=0.1, max_tokens=900)
    return (response.choices[0].message.content or "").strip()

def run_performance(question: str, context: dict | str, model: str | None = None) -> dict[str, str]:
    context_text = json.dumps(context, ensure_ascii=False) if isinstance(context, dict) else str(context)
    result: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(ROLES)) as pool:
        jobs = {pool.submit(_ask, role, question, context_text, model): role for role in ROLES}
        for job in concurrent.futures.as_completed(jobs):
            role = jobs[job]
            try:
                result[role] = job.result()
            except Exception as exc:
                result[role] = f"Agent gagal merespons: {exc}"
    findings = "\n\n".join(f"{role}:\n{result[role]}" for role in ROLES)
    result["Performance Lead"] = _ask("Performance Lead", question, context_text + "\nSpecialist findings:\n" + findings, model)
    return result
