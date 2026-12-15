# AI Interview Platform

AI-powered interview prep: generates personalized questions from your resume, job description and target role, runs a real-time (WebSocket) interview session, scores each answer and produces a final feedback report.

**Stack:** React (Vite) · FastAPI · Groq LLaMA 3.3 · Docker

## Run with Docker

```bash
cp .env.example .env   # add your GROQ_API_KEY
docker compose up --build
```

Open http://localhost:3000.

## Local dev

```bash
# backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
GROQ_API_KEY=... uvicorn app.main:app --reload

# frontend
cd frontend && npm install && npm run dev   # http://localhost:5173
```

Tests: `cd backend && pytest`

## API

- `POST /api/sessions` (multipart: role, job_description, resume_file/resume_text, num_questions, difficulty) → questions
- `WS /ws/sessions/{id}` → question → answer → evaluation → next … → complete
- `GET /api/sessions/{id}/report` → score, summary, strengths, study plan
