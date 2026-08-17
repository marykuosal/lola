"""Generates a draft post in the configured persona, then moderates it."""

from src.llm_client import get_llm_client
from src.persona_config import PERSONA

MAX_TWEET_LENGTH = 280

# Placeholder blocklist — swap in a real moderation API (e.g. OpenAI's
# moderation endpoint) here if you need more than a keyword filter.
BLOCKED_TERMS = {"kill", "hate", "slur"}


def _moderate(text: str) -> tuple[bool, list[str]]:
    reasons = []
    if len(text) > MAX_TWEET_LENGTH:
        reasons.append(f"exceeds {MAX_TWEET_LENGTH} characters ({len(text)})")

    lowered = text.lower()
    hits = [term for term in BLOCKED_TERMS if term in lowered]
    if hits:
        reasons.append(f"contains blocked terms: {', '.join(hits)}")

    return (len(reasons) == 0, reasons)


def create_post(prompt: str) -> dict:
    """Generate a draft post and run it through moderation.

    Returns a dict with the raw draft ("candidate"), whether it passed
    moderation, and the approved text ("post") if it did.
    """
    client = get_llm_client()
    candidate = client.generate(PERSONA.system_prompt(), prompt)
    passed, reasons = _moderate(candidate)

    return {
        "candidate": candidate,
        "passed_moderation": passed,
        "moderation_reasons": reasons,
        "post": candidate if passed else None,
    }


def create_reply(mention_text: str) -> dict:
    """Generate a moderated in-character reply to an incoming mention."""
    prompt = f'Someone tweeted at you: "{mention_text}". Write a short, in-character reply.'
    return create_post(prompt)
