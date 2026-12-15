from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Session:
    id: str
    role: str
    questions: list[dict[str, Any]]
    answers: list[dict[str, Any]] = field(default_factory=list)
    report: dict[str, Any] | None = None

    @property
    def current(self) -> int:
        return len(self.answers)

    @property
    def done(self) -> bool:
        return self.current >= len(self.questions)


_sessions: dict[str, Session] = {}


def create(role: str, questions: list[dict[str, Any]]) -> Session:
    s = Session(id=uuid.uuid4().hex, role=role, questions=questions)
    _sessions[s.id] = s
    return s


def get(session_id: str) -> Session | None:
    return _sessions.get(session_id)
