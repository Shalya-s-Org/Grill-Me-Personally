"""Pydantic models and data classes for the interview agent."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# --- Request/Response Models ---

class MemberInfo(BaseModel):
    id: str
    name: str
    jobRole: str
    yearsExperience: int
    education: str
    status: str


class Mission(BaseModel):
    day: int
    title: str
    passed: Optional[bool] = None
    attempts: Optional[int] = None
    skipped: Optional[bool] = None


class Signals(BaseModel):
    commitDays: int
    missionsCompleted: int
    missionsFirstTry: int


class CandidateProfile(BaseModel):
    member: MemberInfo
    missions: list[Mission]
    signals: Signals


class InterviewRequest(BaseModel):
    """Unified request — start (has candidate) or continue (has message)."""
    sessionId: str
    candidate: Optional[CandidateProfile] = None
    message: Optional[str] = None


class FeedbackResponse(BaseModel):
    summary: str
    strengths: list[str]
    gaps: list[str]
    next: list[str]


class InterviewResponse(BaseModel):
    reply: str
    done: bool
    feedback: Optional[FeedbackResponse] = None


class RoutingDecision(BaseModel):
    answer_quality: str
    brief_assessment: str
    next_action: str
    topic_suggestion: Optional[str] = None
    reasoning: str


# --- Internal Session State ---

@dataclass
class InterviewSession:
    session_id: str
    candidate: CandidateProfile
    context_block: str
    conversation_history: list[dict] = field(default_factory=list)
    questions_asked: int = 0
    topics_covered: set = field(default_factory=set)
    current_topic_day: int | None = None
    status: str = "active"
    created_at: datetime = field(default_factory=datetime.now)
