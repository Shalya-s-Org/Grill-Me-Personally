"""Core interview orchestrator — routes questions, enforces coverage, delegates to generators."""

import json
import re
from google import genai
from .config import GEMINI_API_KEY, GEMINI_MODEL, MIN_QUESTIONS, MIN_TOPICS, MAX_QUESTIONS
from .models import CandidateProfile, InterviewResponse, InterviewSession, RoutingDecision
from . import context_engine, session_manager, question_generator, feedback_engine

_client = None

ROUTING_PROMPT = """You are an interview strategy advisor. Based on the conversation so far, decide what the interviewer should do next.

## Current Interview State
- Questions asked: {questions_asked}
- Curriculum days covered: {days_covered}
- Minimum questions required: 8
- Minimum days required: 4

## Last Exchange
Interviewer asked: "{last_question}"
Candidate answered: "{last_answer}"

## Instructions
Analyze the candidate's last answer and return a JSON object:

{{
  "answer_quality": "strong" or "adequate" or "vague" or "incorrect",
  "brief_assessment": "One sentence explaining your rating",
  "next_action": "follow_up" or "pivot" or "challenge" or "conclude",
  "topic_suggestion": "Day X: Topic name (if pivoting, else null)",
  "reasoning": "Why this action"
}}

Rules:
- If answer_quality is "vague" or "incorrect" → next_action should be "follow_up"
- If answer_quality is "strong" and current topic has 2+ questions → next_action should be "pivot" or "challenge"
- If questions >= 8 AND days covered >= 4 AND you've seen enough → next_action can be "conclude"
- Never conclude before minimum requirements are met"""


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def _extract_json(text: str) -> dict:
    """Extract JSON from a response that may be wrapped in markdown fences."""
    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try extracting from code fences
    match = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    # Default fallback
    return {
        "answer_quality": "adequate",
        "brief_assessment": "Unable to parse routing response",
        "next_action": "pivot",
        "topic_suggestion": None,
        "reasoning": "Fallback due to parse failure",
    }


async def _route_next_action(session: InterviewSession, user_message: str) -> RoutingDecision:
    """Use Gemini to decide what to do next based on the last answer."""
    last_question = ""
    for msg in reversed(session.conversation_history):
        if msg["role"] == "assistant":
            last_question = msg["content"]
            break

    prompt = ROUTING_PROMPT.format(
        questions_asked=session.questions_asked,
        days_covered=sorted(session.topics_covered),
        last_question=last_question,
        last_answer=user_message,
    )

    try:
        client = _get_client()
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "temperature": 0.2,
                "max_output_tokens": 300,
                "response_mime_type": "application/json",
            },
        )
        data = _extract_json(response.text)
    except Exception:
        data = {
            "answer_quality": "adequate",
            "brief_assessment": "API error — defaulting to pivot",
            "next_action": "pivot",
            "topic_suggestion": None,
            "reasoning": "Gemini API failure",
        }

    return RoutingDecision(**data)


async def start_interview(session_id: str, candidate: CandidateProfile) -> InterviewResponse:
    """Initialize a new interview and return the opening question."""
    context_block = context_engine.build_context_block(candidate)
    session_manager.create_session(session_id, candidate, context_block)

    try:
        opening = await question_generator.generate_opening(context_block)
    except Exception:
        opening = (
            f"Welcome, {candidate.member.name}! Thanks for joining this technical interview. "
            f"I can see you completed the AI Engineering cohort. "
            f"Let's start — can you tell me what you found most interesting about the curriculum?"
        )

    # Record in session
    session_manager.update_session(
        session_id,
        message={"role": "assistant", "content": opening},
        increment_questions=True,
        add_topic=candidate.missions[0].day if candidate.missions else 7,
        set_current_topic=candidate.missions[0].day if candidate.missions else 7,
    )

    return InterviewResponse(reply=opening, done=False)


async def process_response(session_id: str, user_message: str) -> InterviewResponse:
    """Process a candidate answer, route, and generate next question or feedback."""
    session = session_manager.get_session(session_id)

    if session.status == "completed":
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Interview already completed")

    # Record user message
    session_manager.update_session(session_id, message={"role": "user", "content": user_message})

    # Hard stop check
    if session.questions_asked >= MAX_QUESTIONS:
        return await _conclude(session)

    # Route
    routing = await _route_next_action(session, user_message)

    # Enforce coverage minimums
    if routing.next_action == "conclude":
        if session.questions_asked < MIN_QUESTIONS or len(session.topics_covered) < MIN_TOPICS:
            routing.next_action = "pivot"

    if routing.next_action == "conclude":
        return await _conclude(session)

    # Generate next question
    try:
        question = await question_generator.generate_question(
            strategy=routing.next_action,
            context_block=session.context_block,
            history=session.conversation_history,
            topics_covered=session.topics_covered,
            topic_suggestion=routing.topic_suggestion,
        )
    except Exception:
        question = "That's an interesting point. Can you elaborate on how that connects to the broader AI engineering workflow?"

    # Determine topic day for tracking
    topic_day = session.current_topic_day
    if routing.next_action == "pivot" and routing.topic_suggestion:
        # Try to extract day number from suggestion like "Day 12: ..."
        import re
        match = re.search(r'Day\s+(\d+)', routing.topic_suggestion)
        if match:
            topic_day = int(match.group(1))

    session_manager.update_session(
        session_id,
        message={"role": "assistant", "content": question},
        increment_questions=True,
        add_topic=topic_day,
        set_current_topic=topic_day,
    )

    return InterviewResponse(reply=question, done=False)


async def _conclude(session: InterviewSession) -> InterviewResponse:
    """End the interview and generate feedback."""
    fb = await feedback_engine.generate_feedback(session)
    session_manager.end_session(session.session_id)
    return InterviewResponse(
        reply="That wraps up our interview. Thank you for your thoughtful responses — I've prepared some feedback for you.",
        done=True,
        feedback=fb,
    )
