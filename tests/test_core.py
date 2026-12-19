import pathlib

import pytest

from tubescribe import cli
from tubescribe.core import fmt_time, paragraphs, parse_vtt, pick_track, render

VTT = (pathlib.Path(__file__).parent / "fixture.vtt").read_text()
INFO = {"id": "abc", "title": "Demo", "channel": "Chan", "upload_date": "20240102",
        "webpage_url": "https://www.youtube.com/watch?v=abc"}


def test_rolling_duplicates_removed():
    texts = [l.text for l in parse_vtt(VTT)]
    assert texts == [
        "the quick brown fox",
        "jumps over the lazy dog.",
        "Tom & Jerry then nap.",
        "after a long pause it ends",
        "a minute later",
    ]


def test_line_start_times_and_tags_stripped():
    lines = parse_vtt(VTT)
    assert lines[0].start == 0 and lines[1].start == 3.01
    assert "<" not in "".join(l.text for l in lines)


def test_paragraph_breaks_on_pause():
    paras = paragraphs(parse_vtt(VTT))
    assert paras[0] == (0.0, "the quick brown fox jumps over the lazy dog. Tom & Jerry then nap.")
    assert paras[1][1].startswith("after a long pause")


def test_paragraph_breaks_on_length_at_sentence_end():
    paras = paragraphs(parse_vtt(VTT), max_chars=20, pause=999)
    assert [p[1] for p in paras][:2] == [
        "the quick brown fox jumps over the lazy dog.",
        "Tom & Jerry then nap.",
    ]


def test_paragraph_breaks_every_n_seconds():
    paras = paragraphs(parse_vtt(VTT), every=5, pause=999)
    assert [int(s) for s, _ in paras] == [0, 6, 20, 65]


def test_render_header_and_timestamp_links():
    md = render(INFO, [(65.0, "hello")], "auto", "en-orig", timestamps=True)
    assert md.startswith("# Demo\n\nChannel: Chan | Published: 2024-01-02 | [Video](")
    assert "Captions: en-orig (auto)" in md
    assert "**[01:05](https://www.youtube.com/watch?v=abc&t=65s)** hello" in md


def test_fmt_time():
    assert fmt_time(65) == "01:05" and fmt_time(3725) == "1:02:05"


def _tracks(**kw):
    return {k: [{"ext": "json3", "url": "x"}, {"ext": "vtt", "url": k + "-url"}] for k in kw}


def test_manual_preferred_over_auto():
    info = {"subtitles": _tracks(en=1), "automatic_captions": _tracks(**{"en-orig": 1})}
    assert pick_track(info, "en") == ("manual", "en", "en-url")


def test_auto_orig_preferred_and_regional_manual_matches():
    assert pick_track({"automatic_captions": _tracks(**{"en": 1, "en-orig": 1})}, "en")[1] == "en-orig"
    assert pick_track({"subtitles": _tracks(**{"en-US": 1})}, "en")[1] == "en-US"


def test_missing_language_lists_available():
    with pytest.raises(LookupError, match="available: fr"):
        pick_track({"subtitles": _tracks(fr=1)}, "en")


def test_cli_writes_markdown(monkeypatch, capsys):
    monkeypatch.setattr(cli, "fetch", lambda url, lang: (INFO, "manual", "en", VTT))
    cli.main(["https://example.invalid/v", "-t", "30"])
    out = capsys.readouterr().out
    assert out.startswith("# Demo") and "**[00:00]" in out and "**[01:05]" in out
