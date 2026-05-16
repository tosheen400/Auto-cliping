"""AI hook + title generation per clip.

Falls back to a heuristic if no OPENAI_API_KEY is configured so the
pipeline still produces useful output offline.
"""
from __future__ import annotations

import json
import logging
import re

from ..config import get_settings
from ..models import Clip, Moment

log = logging.getLogger(__name__)


def generate(moment: Moment) -> tuple[str, str]:
    """Return (title, hook) for a moment."""
    settings = get_settings()
    if settings.openai_api_key:
        try:
            return _llm_hook(moment)
        except Exception as e:  # noqa: BLE001
            log.warning("LLM hook failed: %s -- falling back", e)
    return _heuristic_hook(moment)


def _heuristic_hook(moment: Moment) -> tuple[str, str]:
    text = moment.text.strip()
    first_sentence = re.split(r"(?<=[.!?])\s+", text)[0] if text else ""
    title_words = re.findall(r"\w+", first_sentence)[:8]
    title = " ".join(title_words).title() or "Highlight"
    hook = first_sentence[:120] or title
    return title, hook


def _llm_hook(moment: Moment) -> tuple[str, str]:
    from openai import OpenAI

    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)
    prompt = (
        "Write a punchy short-form video TITLE and a 1-line HOOK for this clip. "
        "Title: <=8 words, no emojis, sentence case. Hook: <=14 words, written to "
        "stop scrolling. Return JSON: {\"title\":str,\"hook\":str}.\n\n"
        f"Transcript:\n{moment.text[:1200]}"
    )
    resp = client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.7,
    )
    data = json.loads(resp.choices[0].message.content or "{}")
    return str(data.get("title", "Highlight")), str(data.get("hook", ""))


def attach(clip: Clip, moment: Moment) -> Clip:
    title, hook = generate(moment)
    clip.title = title
    clip.hook = hook
    return clip
