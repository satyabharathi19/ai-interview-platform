from __future__ import annotations

import json
from typing import Any

from groq import AsyncGroq

from .config import settings

_client: AsyncGroq | None = None


def _get_client() -> AsyncGroq:
    global _client
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not set")
    if _client is None:
        _client = AsyncGroq(api_key=settings.groq_api_key)
    return _client


async def _chat_json(system: str, user: str, temperature: float = 0.5) -> dict[str, Any]:
    resp = await _get_client().chat.completions.create(
        model=settings.groq_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
        response_format={"type": "json_object"},
    )
    return json.loads(resp.choices[0].message.content)


async def generate_questions(
    role: str, job_description: str, resume: str, count: int, difficulty: str
) -> list[dict[str, str]]:
    system = (
        "You are an expert technical interviewer. Produce interview questions tailored "
        "to the candidate's resume, the job description and the target role. Mix "
        "technical, behavioral and resume-specific questions. Respond ONLY with JSON: "
        '{"questions":[{"question":str,"category":"technical|behavioral|resume|system-design",'
        '"expected_points":[str]}]}'
    )
    user = (
        f"Role: {role}\nDifficulty: {difficulty}\nNumber of questions: {count}\n\n"
        f"Job description:\n{job_description or 'N/A'}\n\n"
        f"Resume:\n{resume[: settings.max_resume_chars] or 'N/A'}"
    )
    data = await _chat_json(system, user, temperature=0.7)
    qs = data.get("questions", [])[:count]
    return [
        {
            "question": q["question"],
            "category": q.get("category", "technical"),
            "expected_points": q.get("expected_points", []),
        }
        for q in qs
        if q.get("question")
    ]


async def evaluate_answer(
    role: str, question: str, expected_points: list[str], answer: str
) -> dict[str, Any]:
    system = (
        "You are a strict but fair interviewer evaluating a candidate's answer. "
        "Respond ONLY with JSON: "
        '{"score":int 0-10,"feedback":str,"strengths":[str],"improvements":[str]}'
    )
    user = (
        f"Role: {role}\nQuestion: {question}\n"
        f"Key points a good answer covers: {expected_points}\n\nCandidate answer:\n{answer}"
    )
    data = await _chat_json(system, user, temperature=0.2)
    score = max(0, min(10, int(data.get("score", 0))))
    return {
        "score": score,
        "feedback": data.get("feedback", ""),
        "strengths": data.get("strengths", []),
        "improvements": data.get("improvements", []),
    }


async def generate_report(role: str, transcript: list[dict[str, Any]]) -> dict[str, Any]:
    system = (
        "You are a hiring panel summarizing an interview. Respond ONLY with JSON: "
        '{"summary":str,"top_strengths":[str],"areas_to_improve":[str],'
        '"recommendation":"strong_hire|hire|borderline|no_hire","study_plan":[str]}'
    )
    user = f"Role: {role}\nTranscript with scores:\n{json.dumps(transcript)[:12000]}"
    return await _chat_json(system, user, temperature=0.3)
