"""End-of-interview feedback generation via Gemini."""

import json
from google import genai
from .config import GEMINI_API_KEY, GEMINI_MODEL
from .models import InterviewSession, FeedbackResponse

_client = None

FEEDBACK_PROMPT = """You are evaluating a technical interview that just concluded. Based on the full conversation transcript, generate a structured performance assessment.

{context_block}

## Full Interview Transcript
{transcript}

## Instructions
Generate a JSON feedback object with this exact structure:

{{
  "summary": "A 2-3 sentence narrative summary of the candidate's overall performance. Be specific — reference actual topics discussed and quality of responses.",
  "strengths": [
    "Specific strength 1 — reference what they said well",
    "Specific strength 2",
    "Specific strength 3"
  ],
  "gaps": [
    "Specific gap 1 — reference where they struggled",
    "Specific gap 2",
    "Specific gap 3"
  ],
  "next": [
    "Specific study recommendation 1 — reference curriculum days",
    "Specific study recommendation 2",
    "Specific study recommendation 3"
  ]
}}

Rules:
- Each array should have 2-5 items
- Be specific and actionable — no generic platitudes
- Reference actual curriculum days and topics in recommendations
- Return ONLY the JSON object, no additional text"""

FALLBACK_FEEDBACK = FeedbackResponse(
    summary="Thank you for completing the interview. Your responses demonstrated engagement with the AI Engineering curriculum topics.",
    strengths=["Participated in a comprehensive technical interview"],
    gaps=["Detailed assessment unavailable due to processing error"],
    next=["Review curriculum materials for topics discussed during the interview"],
)


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def _format_transcript(history: list[dict]) -> str:
    lines = []
    for msg in history:
        role = "Interviewer" if msg["role"] == "assistant" else "Candidate"
        lines.append(f"{role}: {msg['content']}")
    return "\n\n".join(lines)


async def generate_feedback(session: InterviewSession) -> FeedbackResponse:
    """Generate structured feedback from the full interview transcript."""
    transcript = _format_transcript(session.conversation_history)
    prompt = FEEDBACK_PROMPT.format(
        context_block=session.context_block,
        transcript=transcript,
    )

    try:
        client = _get_client()
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "temperature": 0.3,
                "max_output_tokens": 1000,
                "response_mime_type": "application/json",
            },
        )
        data = json.loads(response.text)
        return FeedbackResponse(
            summary=data.get("summary", FALLBACK_FEEDBACK.summary),
            strengths=data.get("strengths", FALLBACK_FEEDBACK.strengths),
            gaps=data.get("gaps", FALLBACK_FEEDBACK.gaps),
            next=data.get("next", FALLBACK_FEEDBACK.next),
        )
    except Exception:
        return FALLBACK_FEEDBACK
