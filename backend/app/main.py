from __future__ import annotations
import io
import logging
from statistics import mean
from typing import Any, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader

from . import llm, store
from .config import settings

logger = logging.getLogger("interview")
app = FastAPI(title="AI Interview Platform")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _extract_resume(upload: Optional[UploadFile], text: str) -> str:
    if upload is None or not upload.filename:
        return text
    data = upload.file.read()
    if upload.filename.lower().endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(p.extract_text() or "" for p in reader.pages)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(400, f"Could not read PDF: {e}") from e
    return data.decode("utf-8", errors="ignore")


def _public_questions(s: store.Session) -> list[dict[str, Any]]:
    return [{"index": i, "question": q["question"], "category": q["category"]}
            for i, q in enumerate(s.questions)]


def _scores(s: store.Session) -> dict[str, Any]:
    vals = [a["evaluation"]["score"] for a in s.answers]
    return {"average_score": round(mean(vals), 1) if vals else 0, "answered": len(vals)}


@app.get("/api/health")
def health():
    return {"status": "ok", "groq_configured": bool(settings.groq_api_key)}


@app.post("/api/sessions")
async def create_session(
    role: str = Form(...),
    job_description: str = Form(""),
    resume_text: str = Form(""),
    num_questions: int = Form(5),
    difficulty: str = Form("medium"),
    resume_file: Optional[UploadFile] = File(None),
):
    if not 1 <= num_questions <= 15:
        raise HTTPException(400, "num_questions must be 1-15")
    resume = _extract_resume(resume_file, resume_text)
    try:
        questions = await llm.generate_questions(role, job_description, resume, num_questions, difficulty)
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from e
    except Exception as e:  # noqa: BLE001
        logger.exception("question generation failed")
        raise HTTPException(502, f"LLM error: {e}") from e
    if not questions:
        raise HTTPException(502, "LLM returned no questions")
    s = store.create(role, questions)
    return {"session_id": s.id, "role": role, "questions": _public_questions(s)}


@app.get("/api/sessions/{session_id}/report")
async def get_report(session_id: str):
    s = store.get(session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    if not s.done:
        raise HTTPException(409, "Interview not finished")
    if s.report is None:
        transcript = [
            {"question": q["question"], "answer": a["answer"], "score": a["evaluation"]["score"],
             "feedback": a["evaluation"]["feedback"]}
            for q, a in zip(s.questions, s.answers)
        ]
        s.report = await llm.generate_report(s.role, transcript)
    return {
        **_scores(s),
        **s.report,
        "answers": [
            {"question": q["question"], "answer": a["answer"], **a["evaluation"]}
            for q, a in zip(s.questions, s.answers)
        ],
    }


@app.websocket("/ws/sessions/{session_id}")
async def interview_ws(ws: WebSocket, session_id: str):
    """Real-time loop: server sends a question, client sends an answer, server
    replies with an evaluation, then the next question (or completion)."""
    s = store.get(session_id)
    await ws.accept()
    if not s:
        await ws.send_json({"type": "error", "message": "Session not found"})
        await ws.close()
        return
    total = len(s.questions)
    try:
        while True:
            if s.done:
                await ws.send_json({"type": "complete", "scores": _scores(s)})
                break
            q = s.questions[s.current]
            await ws.send_json({"type": "question", "index": s.current, "total": total,
                                "question": q["question"], "category": q["category"]})
            msg = await ws.receive_json()
            answer = (msg.get("text") or "").strip()
            if msg.get("type") != "answer" or not answer:
                await ws.send_json({"type": "error", "message": "Send {type:'answer', text:'...'}"})
                continue
            await ws.send_json({"type": "evaluating"})
            try:
                ev = await llm.evaluate_answer(s.role, q["question"], q["expected_points"], answer)
            except Exception as e:  # noqa: BLE001
                logger.exception("evaluation failed")
                await ws.send_json({"type": "error", "message": f"Evaluation failed: {e}"})
                continue
            s.answers.append({"answer": answer, "evaluation": ev})
            await ws.send_json({"type": "evaluation", "index": s.current - 1, **ev})
            # wait for client to request the next question
            nxt = await ws.receive_json()
            if nxt.get("type") != "next":
                break
    except WebSocketDisconnect:
        return
    await ws.close()
