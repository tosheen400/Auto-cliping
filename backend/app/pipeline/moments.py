"""Moment / highlight detection.

Heuristic v1 (fast, no extra models needed):

- Score each transcript segment by:
    * speech density (words per second)
    * presence of "hook-y" cues ("?", "!", numbers, superlatives)
    * sentiment-ish keywords
- Greedy-pack non-overlapping windows of CLIP_MIN..CLIP_MAX seconds
  centered on the highest-scoring segments.

If `OPENAI_API_KEY` is set, we additionally ask the LLM to re-rank and
suggest start/end refinements based on the transcript text.

This is intentionally swappable. A v2 would add audio-energy / laughter /
face-tracking signals.
"""
from __future__ import annotations

import json
import logging
import re

from ..config import get_settings
from ..models import Moment, Transcript, TranscriptSegment

log = logging.getLogger(__name__)

HOOK_KEYWORDS = {
    "secret", "never", "always", "biggest", "best", "worst", "first",
    "last", "shocking", "crazy", "insane", "honestly", "truth", "actually",
    "imagine", "remember", "story", "love", "hate", "money", "rich",
    "important", "lesson", "trick", "tip", "hack", "mistake", "fail",
}


def _segment_score(seg: TranscriptSegment) -> tuple[float, str]:
    text = seg.text.lower()
    duration = max(seg.end - seg.start, 0.001)
    words = re.findall(r"\w+", text)
    wps = len(words) / duration

    score = 0.0
    reasons: list[str] = []

    if wps > 2.2:
        score += 1.5
        reasons.append("high pace")
    elif wps > 1.5:
        score += 0.7

    if "?" in seg.text:
        score += 1.0
        reasons.append("question")
    if "!" in seg.text:
        score += 0.8
        reasons.append("emphasis")
    if re.search(r"\b\d+\b", seg.text):
        score += 0.4
        reasons.append("contains numbers")

    hits = sum(1 for w in words if w in HOOK_KEYWORDS)
    if hits:
        score += 0.6 * hits
        reasons.append(f"keywords:{hits}")

    return score, ", ".join(reasons) or "baseline"


def _pack_window(
    transcript: Transcript,
    center: TranscriptSegment,
    min_s: float,
    max_s: float,
) -> tuple[float, float, str]:
    """Expand around `center` by adjacent segments until length is in [min_s, max_s]."""
    segs = transcript.segments
    idx = segs.index(center)
    start_i = end_i = idx
    while True:
        cur_start = segs[start_i].start
        cur_end = segs[end_i].end
        length = cur_end - cur_start
        if length >= min_s:
            break
        # Expand toward whichever side has a segment, prefer earlier (context).
        grew = False
        if start_i > 0 and (cur_end - segs[start_i - 1].start) <= max_s:
            start_i -= 1
            grew = True
        elif end_i < len(segs) - 1 and (segs[end_i + 1].end - cur_start) <= max_s:
            end_i += 1
            grew = True
        if not grew:
            break

    text = " ".join(segs[i].text for i in range(start_i, end_i + 1)).strip()
    return segs[start_i].start, segs[end_i].end, text


def detect(transcript: Transcript) -> list[Moment]:
    settings = get_settings()
    if not transcript.segments:
        return []

    scored: list[tuple[float, str, TranscriptSegment]] = []
    for seg in transcript.segments:
        score, reason = _segment_score(seg)
        scored.append((score, reason, seg))
    scored.sort(key=lambda t: t[0], reverse=True)

    moments: list[Moment] = []
    used_ranges: list[tuple[float, float]] = []
    for score, reason, seg in scored:
        start, end, text = _pack_window(
            transcript, seg, settings.clip_min_seconds, settings.clip_max_seconds
        )
        if any(not (end <= a or start >= b) for a, b in used_ranges):
            continue  # overlaps existing pick
        moments.append(Moment(start=start, end=end, score=score, reason=reason, text=text))
        used_ranges.append((start, end))
        if len(moments) >= settings.clip_target_count:
            break

    moments.sort(key=lambda m: m.start)
    return _maybe_llm_rerank(moments)


def _maybe_llm_rerank(moments: list[Moment]) -> list[Moment]:
    settings = get_settings()
    if not settings.openai_api_key or not moments:
        return moments
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        prompt = (
            "You are picking short-form video clips from a long video. "
            "For each candidate, estimate how viral it would be on TikTok/Reels (0-10) "
            "and explain in <=8 words. Return JSON: "
            '{"items":[{"index":int,"score":number,"reason":str}]}.\n\n'
            "Candidates:\n"
            + "\n".join(f"[{i}] {m.text[:400]}" for i, m in enumerate(moments))
        )
        resp = client.chat.completions.create(
            model=settings.openai_model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.4,
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        for item in data.get("items", []):
            i = item.get("index")
            if isinstance(i, int) and 0 <= i < len(moments):
                moments[i].score = float(item.get("score", moments[i].score))
                moments[i].reason = str(item.get("reason", moments[i].reason))
    except Exception as e:  # noqa: BLE001
        log.warning("LLM rerank failed: %s", e)
    return moments
