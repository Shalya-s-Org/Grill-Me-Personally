"""Gemini-powered question generation."""

import re
from google import genai
from .config import GEMINI_API_KEY, GEMINI_MODEL

_client = None

SYSTEM_PROMPT = """You are a senior technical interviewer conducting a personalized mock interview for an AI Engineering cohort graduate.

## Your Personality
- Professional but warm — make the candidate feel respected
- Direct but not harsh — probe weaknesses without being discouraging
- Naturally conversational — avoid robotic "Question 1:", "Question 2:" numbering
- Knowledgeable — you deeply understand every topic in the curriculum

## Interview Rules
1. Ask ONE question at a time. Never bundle multiple questions.
2. Always acknowledge the candidate's answer before moving to the next question — even briefly ("Good point.", "Interesting perspective.", "That's partially correct.").
3. Reference the candidate's actual learning experience when possible ("I see you completed the MCP module — let's explore that.").
4. Keep questions concise (1-3 sentences). Avoid lengthy preambles.
5. Vary question types: conceptual understanding, practical application, scenario-based reasoning, and comparison/tradeoff analysis.
6. Do NOT ask about topics the candidate skipped unless probing for awareness.
7. When a candidate gives a vague answer, ask a specific follow-up rather than accepting it.
8. When a candidate gives a strong answer, either go deeper or pivot to a new topic.
9. Never reveal scores, internal logic, or that you're following a coverage strategy.
10. Do NOT use markdown formatting in your responses. Speak naturally as a human interviewer would.

## Response Format
Respond ONLY with what the interviewer would say. No metadata, no JSON, no labels — just natural speech."""

OPENING_STRATEGY = """Generate the FIRST interview question for this candidate.

Strategy:
- Start with a topic they COMPLETED SUCCESSFULLY (ideally first-try pass)
- Keep it warm and welcoming — this sets the tone
- Reference their background to build rapport
- Make it open-ended enough for a 2-3 sentence answer
- Target a conceptual understanding question, not a trick question"""

FOLLOW_UP_STRATEGY = """The candidate's last answer was VAGUE or INCOMPLETE. Generate a follow-up that probes deeper.

Strategy:
- Don't repeat the same question — ask a more specific sub-question
- If they gave a definition, ask for a practical example
- If they gave an example, ask about edge cases or tradeoffs
- If they mentioned a tool, ask how it works under the hood
- Stay on the same topic — don't pivot yet"""

PIVOT_STRATEGY = """The current topic has been sufficiently covered. Generate a question on a NEW topic.

Previously covered topics (curriculum days): {covered_days}

Strategy:
- Choose from the candidate's COMPLETED topics that haven't been assessed yet
- Prioritize topics where the candidate took MULTIPLE ATTEMPTS (areas of struggle)
- Create a natural transition: "Let's shift gears to..." or "Moving on to another area you studied..."
- Vary the question type from whatever was used last"""

CHALLENGE_STRATEGY = """The candidate is performing STRONGLY. Generate a challenge-level question.

Strategy:
- Ask about tradeoffs, edge cases, or architectural decisions
- Present a scenario and ask them to design a solution
- Ask them to compare two approaches they learned
- Push beyond memorization into reasoning and judgment"""


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def _clean_response(text: str) -> str:
    """Strip accidental markdown from AI response."""
    text = text.strip()
    # Remove markdown bold/italic
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # Remove heading markers
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    # Remove code fences
    text = re.sub(r'```[\s\S]*?```', '', text)
    return text.strip()


def _assemble_prompt(context_block: str, history: list[dict], strategy: str) -> str:
    """Combine system prompt + context + conversation history + strategy."""
    parts = [SYSTEM_PROMPT, "\n---\n", context_block, "\n---\n"]

    if history:
        parts.append("## Conversation So Far\n")
        for msg in history:
            role = "Interviewer" if msg["role"] == "assistant" else "Candidate"
            parts.append(f"{role}: {msg['content']}\n")
        parts.append("\n---\n")

    parts.append(strategy)
    return "\n".join(parts)


async def generate_opening(context_block: str) -> str:
    """Generate the first interview question."""
    prompt = _assemble_prompt(context_block, [], OPENING_STRATEGY)
    client = _get_client()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={"temperature": 0.7, "max_output_tokens": 500},
    )
    return _clean_response(response.text)


async def generate_question(
    strategy: str,
    context_block: str,
    history: list[dict],
    topics_covered: set[int],
    topic_suggestion: str | None = None,
) -> str:
    """Generate the next interview question based on strategy."""
    strategy_map = {
        "follow_up": FOLLOW_UP_STRATEGY,
        "pivot": PIVOT_STRATEGY.format(covered_days=sorted(topics_covered)),
        "challenge": CHALLENGE_STRATEGY,
    }
    strategy_text = strategy_map.get(strategy, PIVOT_STRATEGY.format(covered_days=sorted(topics_covered)))

    if topic_suggestion and strategy == "pivot":
        strategy_text += f"\n\nSuggested topic to assess: {topic_suggestion}"

    prompt = _assemble_prompt(context_block, history, strategy_text)
    client = _get_client()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={"temperature": 0.7, "max_output_tokens": 500},
    )
    return _clean_response(response.text)
