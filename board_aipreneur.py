"""AI Board Aipreneur: dewan 5 C-level (CMO, CFO, CTO, COO -> CEO menyintesis).

Kasih satu pertanyaan/keputusan bisnis, tiap C-level menganalisis dari sudutnya,
lalu CEO merangkum jadi keputusan + action items.

Jalankan:
    .venv/bin/python board_aipreneur.py "haruskah kita naikkan harga program 60 hari?"
    .venv/bin/python board_aipreneur.py --check   # smoke test tanpa panggil LLM (gratis)

Key OpenRouter dari ~/api/.env. Model diganti lewat .env (CONTENT_MODEL).

Integrasi ke sistem Aipreneur (mcp_sistem): isi konteks data nyata (finance/OKR/
deals/KPI) ke dalam `context_bisnis` di build_inputs() -- itu seam integrasinya.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/api/.env"))
load_dotenv()

from crewai import Agent, Crew, LLM, Process, Task
from llm_config import make_llm

PERUSAHAAN = (
    "Aipreneur: inkubator AI Marketing praktis #1 di Indonesia (aipreneur.co.id). "
    "Program 60 hari full praktek. Segmen: Pemula, UMKM, Business Owner. "
    "Tagline: 'Modal Ratusan Ribu, Hemat Ratusan Juta'."
)

llm = make_llm()  # 9router via llm_config.py


def c_agent(role: str, goal: str, sudut: str) -> Agent:
    return Agent(
        role=role,
        goal=goal,
        backstory=f"{PERUSAHAAN} Kamu {role} Aipreneur. {sudut} "
        "Jawab ringkas, konkret, berbasis dampak nyata -- bukan teori kosong. "
        "PENTING: tulis sebagai TEKS POLOS. Jangan pakai format markdown apa pun -- "
        "tanpa tanda bintang (*, **, ***), tanpa tagar (#), tanpa tabel. Untuk poin "
        "pakai penomoran biasa (1. 2. 3.) atau kalimat mengalir.",
        llm=llm,
        verbose=True,
    )


cmo = c_agent("CMO", "Menilai dari sisi marketing, akuisisi, funnel, brand",
              "Fokus: akuisisi customer, konten, ads, positioning, retensi.")
cfo = c_agent("CFO", "Menilai dari sisi keuangan, harga, margin, cashflow",
              "Fokus: unit economics, pricing, margin, risiko finansial, ROI.")
cto = c_agent("CTO", "Menilai dari sisi produk, AI tools, otomasi, teknologi",
              "Fokus: tooling AI, otomasi workflow, kelayakan teknis, skalabilitas.")
coo = c_agent("COO", "Menilai dari sisi operasional, tim, proses, delivery",
              "Fokus: delivery program 60 hari, kapasitas tim, proses, kualitas.")
ceo = c_agent("CEO", "Menyintesis semua masukan jadi satu keputusan + action items",
              "Fokus: visi, prioritas, trade-off, keputusan akhir yang jelas.")


def analisis_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Keputusan/pertanyaan bisnis: {pertanyaan}\n\n"
            "Konteks bisnis (data nyata bila ada): {context_bisnis}\n\n"
            f"Sebagai {agent.role}, beri analisis dari sudut kamu: 2-3 poin utama, "
            "risiko/peluang, dan rekomendasi singkat."
        ),
        expected_output=f"Analisis {agent.role}: poin utama + risiko/peluang + rekomendasi.",
        agent=agent,
    )


t_cmo = analisis_task(cmo)
t_cfo = analisis_task(cfo)
t_cto = analisis_task(cto)
t_coo = analisis_task(coo)

t_ceo = Task(
    description=(
        "Pertanyaan: {pertanyaan}\n\n"
        "Baca analisis CMO, CFO, CTO, COO di atas. Sebagai CEO, rangkum jadi:\n"
        "1) Keputusan akhir (YA/TIDAK/KONDISIONAL) + alasan singkat,\n"
        "2) 3-5 action items konkret dengan penanggung jawab (C-level mana),\n"
        "3) Metrik yang harus dipantau."
    ),
    expected_output="Keputusan akhir + action items ber-PIC + metrik pantau.",
    agent=ceo,
    context=[t_cmo, t_cfo, t_cto, t_coo],
)

crew = Crew(
    agents=[cmo, cfo, cto, coo, ceo],
    tasks=[t_cmo, t_cfo, t_cto, t_coo, t_ceo],
    process=Process.sequential,
    verbose=True,
)


def build_inputs(pertanyaan: str) -> dict:
    # SEAM INTEGRASI: ganti string di bawah dengan data nyata dari sistem Aipreneur
    # (mcp_sistem: finance/OKR/deals/KPI) saat integrasi dilakukan.
    context_bisnis = "(belum ada data sistem -- pakai asumsi wajar)"
    return {"pertanyaan": pertanyaan, "context_bisnis": context_bisnis}


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--check"]
    if "--check" in sys.argv:
        assert len(crew.agents) == 5, "harus 5 C-level"
        assert len(crew.tasks) == 5, "harus 5 task"
        assert crew.tasks[-1].agent.role == "CEO", "task terakhir harus CEO (sintesis)"
        assert crew.tasks[-1].context == [t_cmo, t_cfo, t_cto, t_coo], "CEO harus baca 4 C-level"
        print("OK: board wiring valid (5 C-level, CEO menyintesis).")
        return
    pertanyaan = " ".join(args) or "haruskah kita naikkan harga program 60 hari Aipreneur?"
    result = crew.kickoff(inputs=build_inputs(pertanyaan))
    print("\n===== KEPUTUSAN BOARD =====\n")
    print(result)


if __name__ == "__main__":
    main()
