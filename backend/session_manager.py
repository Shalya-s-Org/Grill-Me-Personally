"""In-memory session management."""

from fastapi import HTTPException
from .models import InterviewSession, CandidateProfile

# Global session store
_sessions: dict[str, InterviewSession] = {}


def create_session(session_id: str, candidate: CandidateProfile, context_block: str) -> InterviewSession:
    session = InterviewSession(
        session_id=session_id,
        candidate=candidate,
        context_block=context_block,
    )
    _sessions[session_id] = session
    return session


def get_session(session_id: str) -> InterviewSession:
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def update_session(
    session_id: str,
    message: dict | None = None,
    increment_questions: bool = False,
    add_topic: int | None = None,
    set_current_topic: int | None = None,
) -> InterviewSession:
    session = get_session(session_id)
    if message:
        session.conversation_history.append(message)
    if increment_questions:
        session.questions_asked += 1
    if add_topic is not None:
        session.topics_covered.add(add_topic)
    if set_current_topic is not None:
        session.current_topic_day = set_current_topic
    return session


def end_session(session_id: str) -> None:
    session = get_session(session_id)
    session.status = "completed"
