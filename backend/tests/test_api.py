from fastapi.testclient import TestClient

from app import llm, main


async def fake_questions(*a, **k):
    return [{"question": "What is FastAPI?", "category": "technical", "expected_points": ["async"]},
            {"question": "Tell me about a conflict.", "category": "behavioral", "expected_points": []}]


async def fake_eval(*a, **k):
    return {"score": 8, "feedback": "good", "strengths": ["clear"], "improvements": []}


async def fake_report(*a, **k):
    return {"summary": "ok", "top_strengths": [], "areas_to_improve": [],
            "recommendation": "hire", "study_plan": []}


def test_full_flow(monkeypatch):
    monkeypatch.setattr(llm, "generate_questions", fake_questions)
    monkeypatch.setattr(llm, "evaluate_answer", fake_eval)
    monkeypatch.setattr(llm, "generate_report", fake_report)
    c = TestClient(main.app)
    r = c.post("/api/sessions", data={"role": "Backend Dev", "num_questions": 2})
    assert r.status_code == 200
    sid = r.json()["session_id"]
    with c.websocket_connect(f"/ws/sessions/{sid}") as ws:
        for _ in range(2):
            assert ws.receive_json()["type"] == "question"
            ws.send_json({"type": "answer", "text": "my answer"})
            assert ws.receive_json()["type"] == "evaluating"
            assert ws.receive_json()["score"] == 8
            ws.send_json({"type": "next"})
        assert ws.receive_json()["type"] == "complete"
    rep = c.get(f"/api/sessions/{sid}/report").json()
    assert rep["average_score"] == 8 and rep["recommendation"] == "hire"
