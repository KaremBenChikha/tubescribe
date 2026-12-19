import argparse
import sys

from .core import paragraphs, parse_vtt, pick_track, render


def fetch(url, lang):
    """Return (info, kind, track_lang, vtt_text) using yt-dlp."""
    from yt_dlp import YoutubeDL

    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True}
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        kind, name, link = pick_track(info, lang)
        return info, kind, name, ydl.urlopen(link).read().decode("utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(prog="tubescribe", description="YouTube URL to a clean Markdown transcript.")
    p.add_argument("url")
    p.add_argument("-l", "--lang", default="en", help="caption language (default: en)")
    p.add_argument("-t", "--timestamps", type=int, default=0, metavar="N",
                   help="start a timestamped paragraph every N seconds")
    p.add_argument("-o", "--output", help="write to this file instead of stdout")
    a = p.parse_args(argv)
    try:
        info, kind, name, vtt = fetch(a.url, a.lang)
    except LookupError as e:
        sys.exit(f"tubescribe: {e}")
    except Exception as e:  # yt-dlp raises its own DownloadError
        sys.exit(f"tubescribe: {e}")
    md = render(info, paragraphs(parse_vtt(vtt), every=a.timestamps), kind, name, a.timestamps > 0)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(md)
    else:
        sys.stdout.write(md)


if __name__ == "__main__":
    main()
