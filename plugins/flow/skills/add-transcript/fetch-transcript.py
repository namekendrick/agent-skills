#!/usr/bin/env python3
"""Fetch a YouTube transcript and scaffold it into docs/reference/transcripts/.

Does every deterministic part of adding a transcript: pulls metadata and captions with
yt-dlp, converts the rolling caption VTT into wrapped prose, and writes the file with its
frontmatter already populated. The three fields that need judgment — subject, speakers,
topics — are left as PENDING markers, alongside a PENDING summary section, for the agent
to fill in afterward.

Stdlib only, so it runs against the system python with no environment setup.

    ./fetch-transcript.py <url> [--channel-slug S] [--title-slug S] [--out-dir DIR] [--force]
"""
import argparse
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import textwrap
import unicodedata

CUE_TIMING = re.compile(r"^\d\d:\d\d:\d\d\.\d\d\d\s+-->\s+\d\d:\d\d:\d\d\.\d\d\d")
INLINE_TAG = re.compile(r"<[^>]*>")
TURN_MARKER = re.compile(r"\s*>>+\s*")
QUESTION_END = re.compile(r"(?<=\?)\s+(?=[A-Z])")
BREAK = "\x00"
WRAP_WIDTH = 100

DEFAULT_OUT_DIR = pathlib.Path("docs/reference/transcripts")
OTHER_DIR = "_other"
PENDING = "PENDING"

CAVEAT = (
    "Speaker labels are not available in the source captions. Paragraph breaks are inferred from\n"
    "the ASR's own turn markers and question boundaries — they approximate speaker changes but are\n"
    "not a reliable record of who said what.\n"
)


# ---------------------------------------------------------------- caption conversion

def caption_lines(vtt_text):
    """Yield every caption line in order, with inline tags and HTML entities resolved."""
    for block in re.split(r"\n\s*\n", vtt_text):
        lines = block.strip("\n").split("\n")
        timing = next((i for i, line in enumerate(lines) if CUE_TIMING.match(line)), None)
        if timing is None:
            continue
        for line in lines[timing + 1:]:
            resolved = html.unescape(INLINE_TAG.sub("", line)).strip()
            if resolved:
                yield resolved


def dedupe(lines):
    """Drop the rolling carry-over: auto-captions repeat the previous line in every cue."""
    kept = []
    for line in lines:
        if not kept or kept[-1] != line:
            kept.append(line)
    return kept


def paragraphs(text):
    """Split on the ASR's own turn markers, then on question boundaries.

    Casing is left exactly as the ASR emitted it, including turns that open lowercase.
    The file is a verbatim record; tidying its capitalization would edit the evidence.
    """
    for turn in TURN_MARKER.sub(BREAK, text).split(BREAK):
        for block in QUESTION_END.split(turn):
            collapsed = re.sub(r"\s+", " ", block).strip()
            if collapsed:
                yield collapsed


def vtt_to_prose(vtt_text):
    blocks = list(paragraphs(" ".join(dedupe(caption_lines(vtt_text)))))
    return "\n\n".join(
        textwrap.fill(block, width=WRAP_WIDTH, break_long_words=False, break_on_hyphens=False)
        for block in blocks
    )


# ---------------------------------------------------------------- yt-dlp

def run(command, **kwargs):
    return subprocess.run(command, check=True, capture_output=True, text=True, **kwargs)


def fetch_metadata(url):
    try:
        result = run(["yt-dlp", "--skip-download", "--dump-json", "--socket-timeout", "30", url])
    except FileNotFoundError:
        sys.exit("yt-dlp not found. Install it with: brew install yt-dlp")
    except subprocess.CalledProcessError as error:
        sys.exit(f"yt-dlp could not read {url}:\n{error.stderr.strip()[-800:]}")
    return json.loads(result.stdout)


def fetch_captions(url, video_id, workdir):
    """Download English captions, preferring human-written subtitles over auto-generated.

    `en.*` matches several redundant tracks (`en`, `en-orig`, `en-en-US`), and YouTube will
    rate-limit some of them on a single run. A partial download is still a usable transcript,
    so failures are tolerated here and the real check is whether any VTT landed.
    """
    result = subprocess.run([
        "yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs",
        "--sub-langs", "en.*", "--sub-format", "vtt", "--socket-timeout", "30",
        "-o", f"{workdir}/%(id)s.%(ext)s", url,
    ], capture_output=True, text=True)
    found = sorted(workdir.glob(f"{video_id}*.vtt"))
    if not found:
        # A rate limit on every track reads like a video with no captions; yt-dlp's stderr tells them apart.
        said = result.stderr.strip()[-800:] or "(nothing)"
        sys.exit(f"No English captions landed for this video. yt-dlp said:\n{said}")
    preferred = next((p for p in found if p.name == f"{video_id}.en.vtt"), found[0])
    return preferred.read_text(encoding="utf-8")


# ---------------------------------------------------------------- formatting

def slugify(value):
    """Lowercase ASCII slug. Apostrophes vanish rather than becoming separators."""
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    text = re.sub(r"['\u2019]", "", text).lower()
    return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9]+", "-", text)).strip("-")


def resolve_channel_dir(out_dir, channel_slug):
    """Locate the channel's directory across both tiers, defaulting new channels to _other/.

    Promoted channels sit directly under transcripts/; everything else lives under
    transcripts/_other/<channel>/. An existing directory always wins, so a channel already
    promoted is never shadowed by a second copy under _other/.
    """
    promoted = out_dir / channel_slug
    if promoted.is_dir():
        return promoted, "promoted"
    return out_dir / OTHER_DIR / channel_slug, "other"


def format_duration(seconds):
    if not seconds:
        return PENDING
    total = int(seconds)
    return f"{total // 3600}h{total % 3600 // 60:02d}m"


def format_date(upload_date):
    if not upload_date or len(upload_date) != 8:
        return PENDING
    return f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}"


def yaml_scalar(value):
    """Quote only when YAML would otherwise misread the value."""
    if value.startswith(("'", '"')) or any(c in value for c in ":#") or value.endswith(":"):
        return "'" + value.replace("'", "''") + "'"
    return value


def build_document(meta, body, caption_kind):
    front = "\n".join([
        "---",
        f"title: {yaml_scalar(meta['title'])}",
        f"channel: {yaml_scalar(meta['channel'])}",
        f"subject: {PENDING}",
        f"speakers: [{PENDING}]",
        f"url: {meta['url']}",
        f"published: {meta['published']}",
        f"duration: {meta['duration']}",
        f"source: {caption_kind}",
        f"topics: [{PENDING}]",
        "---",
    ])
    return (
        f"{front}\n\n"
        f"# {meta['title']}\n\n"
        f"{CAVEAT}\n"
        "---\n\n"
        "## Summary\n\n"
        f"{PENDING}\n\n"
        "---\n\n"
        f"{body}\n"
    )


# ---------------------------------------------------------------- entry point

def main():
    parser = argparse.ArgumentParser(description="Fetch a YouTube transcript into the reference corpus.")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("--channel-slug", help="override the channel directory name")
    parser.add_argument("--title-slug", help="override the filename slug")
    parser.add_argument("--out-dir", type=pathlib.Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--force", action="store_true", help="overwrite an existing file")
    args = parser.parse_args()

    info = fetch_metadata(args.url)
    channel = info.get("channel") or info.get("uploader") or PENDING
    meta = {
        "title": info["title"],
        "channel": channel,
        "url": info.get("webpage_url", args.url),
        "published": format_date(info.get("upload_date")),
        "duration": format_duration(info.get("duration")),
    }
    caption_kind = "youtube-captions" if info.get("subtitles", {}).get("en") else "youtube-auto-captions"

    with tempfile.TemporaryDirectory() as tmp:
        vtt = fetch_captions(args.url, info["id"], pathlib.Path(tmp))

    body = vtt_to_prose(vtt)
    if not body.strip():
        sys.exit("Captions downloaded but converted to an empty transcript — inspect the VTT by hand.")

    channel_slug = args.channel_slug or slugify(channel)
    title_slug = args.title_slug or slugify(info["title"])
    channel_dir, tier = resolve_channel_dir(args.out_dir, channel_slug)
    path = channel_dir / f"{title_slug}.md"
    if path.exists() and not args.force:
        sys.exit(f"{path} already exists. Pass --force to overwrite.")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_document(meta, body, caption_kind), encoding="utf-8")

    siblings = sorted(p.name for p in path.parent.glob("*.md") if p != path)
    print(f"wrote     {path}")
    print(f"title     {meta['title']}")
    print(f"channel   {meta['channel']}  ({meta['published']}, {meta['duration']}, {caption_kind})")
    print(f"tier      {tier}" + ("" if tier == "promoted" else " — pass --channel-slug to reuse a promoted directory"))
    print(f"body      {len(body.split())} words, {body.count(chr(10) + chr(10)) + 1} paragraphs")
    print(f"siblings  {siblings if siblings else 'none — new channel directory'}")
    print(f"\nStill {PENDING}: subject, speakers, topics, and the summary section.")


if __name__ == "__main__":
    main()
