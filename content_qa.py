"""CrewAI: Content Scripting & QA Gatekeeper (Objective 4: Standardisasi Konten Skor 95).

Fokus: Menghasilkan naskah/konten AI Marketing & melakukan QA otomatis dengan rubric
skor minimal 95 sebelum lolos publish.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/api/.env"))
load_dotenv()

from crewai import Agent, Crew, Process, Task
from llm_config import make_llm

PERUSAHAAN = (
    "Aipreneur: inkubator AI Marketing praktis #1 di Indonesia (aipreneur.co.id). "
    "Program 60 hari full praktek. Target ICP: Pebisnis, UMKM, Business Owner. "
    "Tagline: 'Modal Ratusan Ribu, Hemat Ratusan Juta'. "
    "Value Ladder: Konten Gratis YouTube/Social -> Ebook Rp50rb/99rb -> Kelas Rp498rb -> Coaching -> Agensi/Software House."
)

llm = make_llm()


def create_content_qa_crew() -> Crew:
    writer = Agent(
        role="Content Scriptwriter",
        goal="Menulis naskah/konten AI for Business yang praktis, tajam, dan relevan bagi pebisnis/UMKM",
        backstory=f"{PERUSAHAAN} Kamu adalah Lead Content Creator Aipreneur. "
        "Tulis naskah konten yang menarik, langsung ke masalah nyata pebisnis (hemat waktu, naikkan omset, otomasi marketing), "
        "dan tidak berteori kosong.",
        llm=llm,
        verbose=True,
    )

    qa_director = Agent(
        role="QA Content Director (Gatekeeper Skor 95)",
        goal="Melakukan evaluasi ketat berdasarkan Rubric Skor 95 dan memastikan konten layak publish",
        backstory=f"{PERUSAHAAN} Kamu adalah Content Director & Gatekeeper QA Aipreneur. "
        "Tugasmu menilai naskah berdasarkan 4 kriteria Rubric Aipreneur:\n"
        "1. Hook Viralitas (0-25 poin): Apakah 3 detik pertama memikat pebisnis?\n"
        "2. Relevansi ICP Pebisnis (0-25 poin): Apakah membahas use case nyata (marketing, sales, productivity, automation)?\n"
        "3. Tone & Clarity Aipreneur (0-25 poin): Praktis, tanpa jargon rumit, enak dibaca/didengar.\n"
        "4. Actionable & CTA Value Ladder (0-25 poin): Ada langkah konkret & CTA yang jelas.\n\n"
        "Hitung Total Skor (0-100). Jika Total Skor < 95, berikan revisi dan perbaiki naskahnya hingga mencapai Skor >= 95.",
        llm=llm,
        verbose=True,
    )

    task_write = Task(
        description=(
            "Topik/Brief Konten: {topic}\n\n"
            "Buat naskah konten lengkap (Hook, Isi Utama/Langkah Praktis, dan CTA) yang disesuaikan untuk ICP Pebisnis Aipreneur."
        ),
        expected_output="Naskah awal berisi Hook, Isi Utama, dan CTA.",
        agent=writer,
    )

    task_qa = Task(
        description=(
            "Evaluasi naskah di atas menggunakan Rubric QA Skor 95:\n"
            "1) Berikan rincian nilai per kriteria (Hook, Relevansi ICP, Tone, CTA).\n"
            "2) Tentukan Total Skor (0-100).\n"
            "3) Tampilkan Naskah Final yang sudah disempurnakan hingga memenuhi standar kelolosan (Skor >= 95)."
        ),
        expected_output="Rincian Skor Rubric QA (minimal 95) + Naskah Final Lolos QA.",
        agent=qa_director,
        context=[task_write],
    )

    return Crew(
        agents=[writer, qa_director],
        tasks=[task_write, task_qa],
        process=Process.sequential,
        verbose=True,
    )


crew = create_content_qa_crew()


def run(topic: str, model: str | None = None) -> str:
    res = crew.kickoff(inputs={"topic": topic})
    return str(res)


if __name__ == "__main__":
    topik = sys.argv[1] if len(sys.argv) > 1 else "Cara membuat naskah iklan Reels dalam 5 menit menggunakan AI"
    print("\n===== HASIL CONTENT & QA SKOR 95 =====\n")
    print(run(topik))
