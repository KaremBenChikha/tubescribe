"""Pure text logic: VTT parsing, rolling-duplicate removal, paragraphs, Markdown."""
import html
import re
from typing import NamedTuple

TIME = re.compile(
    r"(?:(\d+):)?(\d+):(\d+)\.(\d+)\s+-->\s+(?:(\d+):)?(\d+):(\d+)\.(\d+)"
)
TAG = re.compile(r"<[^>]*>")


class Line(NamedTuple):
    start: float
    end: float
    text: str


def _secs(h, m, s, ms):
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(ms) / 10 ** len(ms)


def parse_vtt(text):
    """Return caption lines with rolling duplicates removed.

    Auto-captions repeat the previous line in the next cue (plus tiny filler
    cues). A line is dropped if it also appeared in the previous cue.
    shortcut: a genuine repeat in consecutive cues ("No." / "No.") is dropped too.
    """
    out, prev = [], []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        rows = block.strip().split("\n")
        i = next((i for i, r in enumerate(rows) if TIME.search(r)), None)
        if i is None:  # header, NOTE, STYLE
            continue
        g = TIME.search(rows[i]).groups()
        start, end = _secs(*g[:4]), _secs(*g[4:])
        lines = []
        for r in rows[i + 1:]:
            r = " ".join(html.unescape(TAG.sub("", r)).split())
            if r:
                lines.append(r)
        for line in lines:
            if line not in prev:
                out.append(Line(start, end, line))
        if lines:
            prev = lines
    return out


def paragraphs(lines, every=0, max_chars=600, pause=3.0):
    """Merge lines into [(start_seconds, text)].

    A paragraph ends at a pause longer than `pause` seconds, at a sentence end
    once it passes `max_chars`, hard at 2*max_chars, and (if `every` > 0) at
    each `every`-second boundary of the video.
    """
    paras, cur, start, last_end = [], [], 0.0, 0.0
    for ln in lines:
        if cur:
            text = " ".join(cur)
            if (
                (every and int(ln.start // every) != int(start // every))
                or ln.start - last_end > pause
                or (len(text) >= max_chars and text[-1] in ".?!")
                or len(text) >= 2 * max_chars
            ):
                paras.append((start, text))
                cur = []
        if not cur:
            start = ln.start
        cur.append(ln.text)
        last_end = max(last_end, ln.end)
    if cur:
        paras.append((start, " ".join(cur)))
    return paras


def fmt_time(t):
    t = int(t)
    h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def render(info, paras, kind, lang, timestamps=False):
    """Markdown: title, one metadata line, then paragraphs."""
    url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={info.get('id', '')}"
    d = info.get("upload_date") or ""
    meta = []
    if info.get("channel") or info.get("uploader"):
        meta.append("Channel: " + (info.get("channel") or info.get("uploader")))
    if len(d) == 8:
        meta.append(f"Published: {d[:4]}-{d[4:6]}-{d[6:]}")
    meta.append(f"[Video]({url})")
    meta.append(f"Captions: {lang} ({kind})")
    out = [f"# {info.get('title') or 'Transcript'}", "", " | ".join(meta), ""]
    sep = "&" if "?" in url else "?"
    for start, text in paras:
        if timestamps:
            text = f"**[{fmt_time(start)}]({url}{sep}t={int(start)}s)** {text}"
        out += [text, ""]
    return "\n".join(out)


def _find(pool, key):
    if key in pool:
        return key
    return next((n for n in pool if n.startswith(key + "-")), None)


def pick_track(info, lang):
    """Return (kind, track_lang, vtt_url): manual captions first, then auto."""
    manual = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    # "-orig" is the speaker's language; plain keys in auto may be machine translations
    for kind, pool, keys in (("manual", manual, [lang]), ("auto", auto, [lang + "-orig", lang])):
        for key in keys:
            name = _find(pool, key)
            for fmt in pool.get(name, []):
                if fmt.get("ext") == "vtt":
                    return kind, name, fmt["url"]
    have = sorted(set(manual) | set(auto))
    raise LookupError(f"no '{lang}' captions found; available: {', '.join(have) or 'none'}")
