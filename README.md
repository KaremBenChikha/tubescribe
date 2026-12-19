# tubescribe

Give it a YouTube URL, get a clean Markdown transcript: title, channel and date header,
paragraphs instead of caption fragments, and optional timestamps that link back to the
exact moment in the video.

What it does with the captions:

- Fetches manual captions if the video has them, otherwise the auto-generated ones (`--lang` picks the language).
- Removes the rolling duplicates that auto-captions repeat on every line.
- Merges the lines into paragraphs (breaks on pauses and sentence ends).
- With `-t N`, starts a new paragraph every N seconds, prefixed with a `[mm:ss]` link to that point.

## Install

Python 3.10+.

```bash
pip install git+https://github.com/KaremBenChikha/tubescribe
# or from a clone
pip install .
```

## Usage

```bash
# 1. transcript to the terminal
tubescribe "https://www.youtube.com/watch?v=VIDEO_ID"

# 2. save to a file, with a timestamped link every 60 seconds
tubescribe "https://youtu.be/VIDEO_ID" -t 60 -o notes.md

# 3. another language (manual captions first, then auto)
tubescribe "https://www.youtube.com/watch?v=VIDEO_ID" --lang fr
```

If the language is missing, it lists the languages the video does have.

## Honest notes

- This is a thin layer on [yt-dlp](https://github.com/yt-dlp/yt-dlp), which does all the fetching. If
  YouTube changes something and it breaks, `pip install -U yt-dlp` usually fixes it.
- Auto-captions contain recognition errors and have no punctuation, so paragraph breaks are a best guess.
- A line repeated in two consecutive caption cues is treated as a rolling duplicate and dropped once.
- Transcripts belong to the video's creator. Use them for your own notes and do not republish them.

## Development

```bash
pip install -e ".[test]"
pytest
```

The tests use a small hand-written caption file (`tests/fixture.vtt`), not text from a real video.

## Licence

MIT.
