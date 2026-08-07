"""Context engine — loads curriculum/candidates, builds prompt context blocks."""

import json
from .config import CURRICULUM_PATH, CANDIDATES_PATH
from .models import CandidateProfile, Mission

# Loaded once at import time
_curriculum: dict = {}
_candidates: list[dict] = []


def load_data():
    """Load curriculum and candidates JSON from disk. Call once at startup."""
    global _curriculum, _candidates
    with open(CURRICULUM_PATH, "r", encoding="utf-8") as f:
        _curriculum = json.load(f)
    with open(CANDIDATES_PATH, "r", encoding="utf-8") as f:
        _candidates = json.load(f)["candidates"]


def get_curriculum() -> dict:
    return _curriculum


def get_all_candidates() -> list[dict]:
    return _candidates


def get_candidate_by_id(candidate_id: str) -> dict | None:
    for c in _candidates:
        if c["member"]["id"] == candidate_id:
            return c
    return None


def _get_module_for_day(day: int) -> str:
    """Return module title for a given curriculum day."""
    for m in _curriculum.get("modules", []):
        start, end = m["days"]
        if start <= day <= end:
            return m["title"]
    return "Unknown Module"


def _get_day_info(day_num: int) -> dict | None:
    """Return curriculum day object by day number."""
    for d in _curriculum.get("days", []):
        if d["day"] == day_num:
            return d
    return None


def build_knowledge_map(candidate: CandidateProfile) -> dict:
    """Categorize candidate missions into strengths, struggles, failures, skipped."""
    strengths = []   # passed, attempts == 1
    moderate = []    # passed, attempts == 2
    struggles = []   # passed, attempts >= 3
    failures = []    # passed == False
    skipped = []     # skipped == True

    for m in candidate.missions:
        if m.skipped:
            skipped.append(m)
        elif m.passed is False:
            failures.append(m)
        elif m.attempts is not None and m.attempts == 1:
            strengths.append(m)
        elif m.attempts is not None and m.attempts == 2:
            moderate.append(m)
        elif m.attempts is not None and m.attempts >= 3:
            struggles.append(m)
        else:
            moderate.append(m)

    total = candidate.signals.missionsCompleted or 1
    return {
        "strengths": strengths,
        "moderate": moderate,
        "struggles": struggles,
        "failures": failures,
        "skipped": skipped,
        "first_try_ratio": candidate.signals.missionsFirstTry / total,
        "engagement_score": candidate.signals.commitDays / 31,
    }


def build_context_block(candidate: CandidateProfile) -> str:
    """Build the full context block for prompt injection."""
    km = build_knowledge_map(candidate)
    lines = []

    # Profile summary
    m = candidate.member
    s = candidate.signals
    lines.append("## Candidate Profile")
    lines.append(f"- Name: {m.name}")
    lines.append(f"- Role: {m.jobRole}")
    lines.append(f"- Experience: {m.yearsExperience} years")
    lines.append(f"- Education: {m.education}")
    lines.append(f"- Commitment: {s.commitDays}/31 days active")
    lines.append(f"- Missions Completed: {s.missionsCompleted}/31")
    lines.append(f"- First-Try Success Rate: {s.missionsFirstTry}/{s.missionsCompleted}")
    lines.append("")

    # Strengths
    if km["strengths"]:
        lines.append("## Candidate Strengths (Passed on First Attempt)")
        for ms in km["strengths"]:
            lines.append(f"- Day {ms.day}: {ms.title}")
        lines.append("")

    # Struggles
    if km["struggles"]:
        lines.append("## Areas of Struggle (Multiple Attempts)")
        for ms in km["struggles"]:
            lines.append(f"- Day {ms.day}: {ms.title} — took {ms.attempts} attempts")
        lines.append("")

    # Failures
    if km["failures"]:
        lines.append("## Failed Missions")
        for ms in km["failures"]:
            lines.append(f"- Day {ms.day}: {ms.title} — FAILED after {ms.attempts} attempts")
        lines.append("")

    # Skipped
    if km["skipped"]:
        lines.append("## Skipped Topics")
        for ms in km["skipped"]:
            lines.append(f"- Day {ms.day}: {ms.title} — SKIPPED")
        lines.append("")

    # Available curriculum topics
    lines.append("## Curriculum Topics Available for Assessment")
    for d in _curriculum.get("days", []):
        module = _get_module_for_day(d["day"])
        objs = "; ".join(d.get("objectives", []))
        lines.append(f"- Day {d['day']}: {d['title']} (Module: {module})")
        lines.append(f"  Objectives: {objs}")

    return "\n".join(lines)
