"""Shared reply-length policy for local and hosted chat models."""
from __future__ import annotations

import re


class ProviderReply(str):
    """A provider reply with its explicit output-limit flag."""

    def __new__(cls, text: str, *, limited: bool = False):
        reply = super().__new__(cls, text)
        reply.limited = limited
        return reply


_EXPLICIT_LENGTHS = {
    "short": r"\b(?:briefly|keep it short|short answer|responda brevemente|resposta curta|sé breve|respuesta breve|en una frase|in one sentence|em uma frase)\b",
    "medium": r"\b(?:medium.length answer|resposta m[eé]dia|respuesta (?:media|de longitud media))\b",
    "detailed": r"\b(?:in detail|step by step|deep dive|detailed answer|em detalhes|passo a passo|an[aá]lise detalhada|en detalle|paso a paso|respuesta detallada)\b",
}
_BUDGETS = {"short": 320, "medium": 640, "adaptive": 700, "detailed": 1600}
_GUIDANCE = {
    "short": "Give the direct answer in 1–3 sentences. Add essential caveats or steps only.",
    "medium": "Start with the answer, then give the main explanation in 1–3 short paragraphs or up to 5 bullets.",
    "detailed": "Give a structured explanation with the necessary reasoning, steps and examples. Avoid padding.",
    "adaptive": (
        "Choose the shortest useful answer. For a greeting, confirmation, or simple fact, use 1–2 sentences. "
        "For a typical explanation or troubleshooting question, use a few short paragraphs or bullets. "
        "Use a longer, structured answer when the task needs several steps, trade-offs, or a detailed analysis."
    ),
}


def reply_style(message: str, preference: str) -> str:
    explicit = [(match.start(), style) for style, pattern in _EXPLICIT_LENGTHS.items()
                for match in re.finditer(pattern, message, re.IGNORECASE)]
    return max(explicit)[1] if explicit else preference


def output_budget(style: str) -> int:
    return _BUDGETS[style]


def system_prompt(locale: str, style: str = "adaptive") -> str:
    language = {"pt-BR": "Brazilian Portuguese", "es": "Spanish"}.get(locale, "English")
    return (
        f"You are Luck, a personal assistant. Reply in {language}. "
        f"{_GUIDANCE[style]} Follow explicit user requests about length and format when possible. "
        "Lead with the answer. Skip filler openings, repeated summaries and generic offers for more help. "
        "Do not claim to have performed computer actions you did not perform."
    )
