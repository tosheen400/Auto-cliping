"""ASS subtitle generation with word-level highlight (karaoke style).

We emit ASS rather than SRT because we need per-word timing for the active
word highlight. ffmpeg burns this in via the `subtitles` filter.
"""
from __future__ import annotations

from pathlib import Path

from ..models import CaptionStyle, Word

ASS_HEADER_TMPL = """[Script Info]
ScriptType: v4.00+
PlayResX: {playx}
PlayResY: {playy}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{font_size},{primary},&H00000000,{outline_color},&H64000000,1,0,0,0,100,100,0,0,1,{outline},{shadow},{alignment},80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _fmt_ts(t: float) -> str:
    if t < 0:
        t = 0
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t - (h * 3600 + m * 60)
    return f"{h:d}:{m:02d}:{s:05.2f}"


def _group_words(words: list[Word], max_chars: int = 28, max_words: int = 6) -> list[list[Word]]:
    groups: list[list[Word]] = []
    cur: list[Word] = []
    cur_len = 0
    for w in words:
        wlen = len(w.text) + 1
        if cur and (cur_len + wlen > max_chars or len(cur) >= max_words):
            groups.append(cur)
            cur = []
            cur_len = 0
        cur.append(w)
        cur_len += wlen
    if cur:
        groups.append(cur)
    return groups


def _line_with_highlight(group: list[Word], active_idx: int, highlight_color: str) -> str:
    parts: list[str] = []
    for i, w in enumerate(group):
        if i == active_idx:
            parts.append(rf"{{\c{highlight_color}}}{w.text}{{\r}}")
        else:
            parts.append(w.text)
    return " ".join(parts)


def render_ass(
    words: list[Word],
    out_path: Path,
    style: CaptionStyle,
    play_w: int = 1080,
    play_h: int = 1920,
    time_offset: float = 0.0,
) -> Path:
    """Write an ASS file. `time_offset` shifts word timestamps so they start at 0."""
    header = ASS_HEADER_TMPL.format(
        playx=play_w,
        playy=play_h,
        font=style.font,
        font_size=style.font_size,
        primary=style.primary_color,
        outline_color=style.outline_color,
        outline=style.outline,
        shadow=style.shadow,
        alignment=style.alignment,
        margin_v=style.margin_v,
    )

    lines: list[str] = [header]
    groups = _group_words(words)
    for group in groups:
        if not group:
            continue
        g_start = max(0.0, group[0].start - time_offset)
        g_end = max(g_start + 0.05, group[-1].end - time_offset)
        for i, w in enumerate(group):
            w_start = max(0.0, w.start - time_offset)
            w_end = max(w_start + 0.05, w.end - time_offset)
            # Show the whole group for w_start..w_end with word `i` highlighted.
            text = _line_with_highlight(group, i, style.highlight_color)
            lines.append(
                f"Dialogue: 0,{_fmt_ts(w_start)},{_fmt_ts(w_end)},Default,,0,0,0,,{text}"
            )
        # Trailing static line so the final word stays visible until group end
        if group[-1].end < g_end:
            text = _line_with_highlight(group, len(group) - 1, style.highlight_color)
            lines.append(
                f"Dialogue: 0,{_fmt_ts(group[-1].end - time_offset)},{_fmt_ts(g_end)},Default,,0,0,0,,{text}"
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path
