#!/usr/bin/env python3
"""Fetch a YouTube talk into docs/reference/transcripts/ as a talk folder.

Does every deterministic part of adding a transcript, in one run per URL: downloads the
audio and the metadata in a single yt-dlp call, transcribes the audio locally with
mlx-whisper, paragraphs the text by the speaker's pauses, and writes
<channel>/<title>/transcript.md with its frontmatter already populated. Given a folder of
screenshots, it copies them in beside the transcript as slide-01 onward. It prints a quality
report on the transcription, keeps a build copy of the file outside the repo, and deletes
the audio. The three fields that need judgment — subject, speakers, topics — are left as
PENDING markers, alongside a PENDING summary section, for the agent to fill in afterward.

Stdlib only, so it runs against the system python with no environment setup. yt-dlp and
mlx-whisper run through uvx, so they live in uv's cache rather than in any Python the user
maintains.

    ./fetch-transcript.py <url> [--prompt "Name, Company, term"] [--slides DIR]
                          [--channel-slug S] [--title-slug S] [--language en]
                          [--captions] [--out-dir DIR] [--force]
    ./fetch-transcript.py --slides DIR --into TALK_DIR [--force]
    ./fetch-transcript.py --check
"""
import argparse
import collections
import datetime
import hashlib
import html
import itertools
import json
import os
import pathlib
import platform
import re
import shutil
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
CAVEAT_WIDTH = 95

DEFAULT_OUT_DIR = pathlib.Path("docs/reference/transcripts")
OTHER_DIR = "_other"
TRANSCRIPT = "transcript.md"
PENDING = "PENDING"

MODEL = "mlx-community/whisper-large-v3-turbo"
SOURCE = MODEL.rsplit("/", 1)[-1]

# Both tools run from uv's cache. "@latest" has uvx look for a newer yt-dlp on every run,
# since YouTube breaks old versions. The [default] extra brings the solver for YouTube's
# JavaScript challenges and leaves out curl_cffi, the browser impersonation.
YT_DLP = ["uvx", "--from", "yt-dlp[default]@latest", "yt-dlp"]
MLX_WHISPER = ["uvx", "--from", "mlx-whisper", "mlx_whisper"]
# The machine's own yt-dlp config and plugins stay out of the run, so every request goes
# out with yt-dlp's plain defaults, logged out.
PLAIN_DEFAULTS = ["--ignore-config", "--no-plugin-dirs"]
AUDIO = ["-f", "bestaudio[ext=m4a]/bestaudio"]
# `en.*` matches several redundant tracks (`en`, `en-orig`, `en-en-US`), and YouTube will
# rate-limit some of them on a single run. A partial download is still a usable transcript,
# so the check is whether any VTT landed.
CAPTION_TRACKS = [
    "--skip-download", "--write-subs", "--write-auto-subs",
    "--sub-langs", "en.*", "--sub-format", "vtt",
]

# YouTube turning the request away, as opposed to a video that isn't there.
BLOCK = re.compile(
    r"HTTP Error 4(?:29|03)|Too Many Requests|\bsign in\b|\blog ?in\b|not a bot|captcha|rate.?limit",
    re.IGNORECASE,
)
BLOCKED = (
    "BLOCKED: YouTube turned this request away, so nothing was written for {url}\n"
    "  yt-dlp said: {said}\n"
    "  Stop here and tell the user: when to try again is their call. A later attempt is\n"
    "  this same command, unchanged."
)

FAILED_COMPRESSION = 2.4
DOUBTFUL_LOGPROB = -1.0
DOUBTFUL_NO_SPEECH = 0.6
PAUSE_SECONDS = 1.5
MIN_BLOCK_WORDS = 60
SENTENCE_END = (".", "?", "!")
REPEAT_WORDS = 8
PUNCTUATION = ".,?!;:\"'()[]"

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".heic", ".webp", ".gif", ".tif", ".tiff", ".bmp"}
# macOS names a screenshot "Screenshot 2026-11-30 at 12.35.38 PM.png", with a narrow no-break
# space (U+202F, which \s matches) before AM/PM. Sorted as text, those names fall out of
# order across noon and across 9 to 12, so the capture time is read out of the name.
SCREENSHOT_TIME = re.compile(
    r"(\d{4})-(\d{2})-(\d{2})\D+?(\d{1,2})\.(\d{2})\.(\d{2})(?:\s*([AaPp])\.?[Mm]\b)?"
)

CAPTION_CAVEAT = (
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


def wrap(paragraph):
    return textwrap.fill(paragraph, width=WRAP_WIDTH, break_long_words=False, break_on_hyphens=False)


def vtt_to_prose(vtt_text):
    return "\n\n".join(wrap(p) for p in paragraphs(" ".join(dedupe(caption_lines(vtt_text)))))


# ---------------------------------------------------------------- whisper conversion

def split_failed(segments):
    """Separate the segments Whisper marked as failed, and the empty ones, from the rest.

    A decode whose text compresses past 2.4 is Whisper's own sign that it went degenerate:
    repetition invented over applause or silence.
    """
    kept, dropped = [], []
    for segment in segments:
        failed = segment.get("compression_ratio", 0) > FAILED_COMPRESSION or not segment["text"].strip()
        (dropped if failed else kept).append(segment)
    return kept, dropped


def words_of(segments):
    for segment in segments:
        yield from segment.get("words") or [
            {"word": segment["text"], "start": segment["start"], "end": segment["end"]}
        ]


def pause_blocks(segments):
    """Cut the words into blocks at the speaker's own pauses.

    Whisper emits none of the ">>" turn markers the captions carry. A block ends at a pause
    of at least PAUSE_SECONDS that follows the end of a sentence, once it holds
    MIN_BLOCK_WORDS words.
    """
    blocks, current, count, last_end = [], [], 0, None
    for word in words_of(segments):
        if (
            count >= MIN_BLOCK_WORDS
            and word["start"] - last_end >= PAUSE_SECONDS
            and current[-1].rstrip().endswith(SENTENCE_END)
        ):
            blocks.append("".join(current).strip())
            current, count = [], 0
        current.append(word["word"])
        count += len(word["word"].split())
        last_end = word["end"]
    if current:
        blocks.append("".join(current).strip())
    return blocks


def whisper_to_prose(segments):
    return "\n\n".join(wrap(p) for block in pause_blocks(segments) for p in paragraphs(block))


def clock(seconds, tenths=False):
    whole = int(seconds)
    hours, minutes, rest = whole // 3600, whole % 3600 // 60, whole % 60
    text = f"{hours}:{minutes:02d}:{rest:02d}" if hours else f"{minutes}:{rest:02d}"
    return text + (f".{int(seconds * 10) % 10}" if tenths else "")


def quality_report(segments, dropped, body, duration):
    """Print what the agent needs to judge the transcription without reading all of it."""
    words = body.split()
    minutes = (duration or segments[-1]["end"]) / 60
    covered = sum(s["end"] - s["start"] for s in segments) / 60
    gaps = sorted(zip(segments, segments[1:]), key=lambda pair: pair[0]["end"] - pair[1]["start"])[:3]
    doubtful = [
        s for s in segments  # "not >=" so that a log-prob Whisper left as NaN counts as doubtful
        if not s.get("avg_logprob", 0) >= DOUBTFUL_LOGPROB or s.get("no_speech_prob", 0) > DOUBTFUL_NO_SPEECH
    ]
    # A short line looped over applause never fills eight words, so a sentence said more than
    # twice in a row counts as a repeat too.
    sentences = (" ".join(s.split()).lower() for s in re.split(r"(?<=[.?!])\s+", body))
    runs = [(sentence, len(list(run))) for sentence, run in itertools.groupby(sentences)]
    tokens = [t for t in (w.strip(PUNCTUATION).lower() for w in words) if t]
    grams = collections.Counter(
        " ".join(tokens[i:i + REPEAT_WORDS]) for i in range(len(tokens) - REPEAT_WORDS + 1)
    )
    repeats = [f"{n}x in a row {sentence!r}" for sentence, n in runs if n > 2]
    repeats += [f"{n}x {gram!r}" for gram, n in grams.most_common() if n > 2]

    def listed(label, lines, none="none"):
        for i, line in enumerate(lines or [none]):
            print(f"  {label if i == 0 else '':<9} {line}")

    print("\nquality report")
    listed("words", [f"{len(words)}, {len(words) / minutes:.0f} a minute"])
    listed("coverage", [
        f"segments cover {covered:.1f} of {minutes:.1f} minutes, "
        f"from {clock(segments[0]['start'])} to {clock(segments[-1]['end'])}"
    ])
    listed("gaps", [
        f"{after['start'] - before['end']:.1f}s at {clock(before['end'])}, between "
        f"{' '.join(before['text'].split()[-4:])!r} and {' '.join(after['text'].split()[:4])!r}"
        for before, after in gaps
    ], none="none: one segment")
    listed("opening", [f"{clock(s['start'])} {s['text'].strip()!r}" for s in segments[:2]])
    listed("dropped", [
        f"{clock(s['start'], tenths=True)} {s['text'].strip()!r} "
        f"(compression {s.get('compression_ratio', 0):.1f})"
        for s in dropped
    ])
    listed("doubtful", [
        f"{clock(s['start'])} {s['text'].strip()!r} "
        f"(log-prob {s.get('avg_logprob', 0):.2f}, no-speech {s.get('no_speech_prob', 0):.2f})"
        for s in doubtful[:10]
    ] + ([f"and {len(doubtful) - 10} more"] if len(doubtful) > 10 else []))
    listed("repeats", repeats[:5] + ([f"and {len(repeats) - 5} more"] if len(repeats) > 5 else []))


# ---------------------------------------------------------------- dependencies

def apple_silicon():
    if platform.system() != "Darwin":
        return False
    if platform.machine() == "arm64":
        return True
    # An Intel build of Python reports x86_64 on any Mac; the hardware answers for itself.
    probe = subprocess.run(["sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True)
    return probe.stdout.strip() == "1"


def missing_dependencies(local):
    """Name each thing this run needs and the machine lacks, with how to get it."""
    missing = []
    if not shutil.which("uvx"):
        missing.append(
            "uv is missing: it runs yt-dlp and mlx-whisper from its own cache. "
            "Get it with `brew install uv`, or from https://docs.astral.sh/uv/"
        )
    if not shutil.which("deno"):
        missing.append(
            "deno is missing: yt-dlp needs it to read YouTube. "
            "Get it with `brew install deno`, or from https://deno.com/"
        )
    if local and not shutil.which("ffmpeg"):
        missing.append(
            "ffmpeg is missing: yt-dlp and mlx-whisper need it to read the audio. "
            "Get it with `brew install ffmpeg`, or from https://ffmpeg.org/download.html"
        )
    if local and not apple_silicon():
        missing.append(
            "Apple Silicon is missing: mlx-whisper runs only on an Apple Silicon Mac. "
            "Run this on one, or pass --captions here to take YouTube's captions instead."
        )
    return missing


def model_cached():
    home = os.environ.get("HF_HOME") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "huggingface"
    )
    hub = pathlib.Path(os.environ.get("HF_HUB_CACHE") or os.path.join(home, "hub"))
    return any((hub / f"models--{MODEL.replace('/', '--')}" / "snapshots").glob("*/weights.*"))


def first_run_downloads():
    """What the first transcription on this machine still has to bring down."""
    waiting = []
    cached = subprocess.run(
        ["uvx", "--offline", "--from", "mlx-whisper", "python", "-c", "pass"], capture_output=True
    )
    if cached.returncode:
        waiting.append("uvx installs mlx-whisper with PyTorch, about 1.3 GB, into uv's cache")
    if not model_cached():
        waiting.append(f"mlx-whisper downloads the {SOURCE} model, 1.6 GB, into the Hugging Face cache")
    return waiting


def check():
    """Report what a fetch would find missing, and what its first run would download."""
    missing = missing_dependencies(local=True)
    for line in missing:
        print(line)
    if missing:
        return 1
    waiting = first_run_downloads()
    for line in waiting:
        print(f"first run: {line}")
    if not waiting:
        print("ready: every dependency is here, and mlx-whisper and its model are already cached")
    return 0


# ---------------------------------------------------------------- yt-dlp and mlx-whisper

def fetch_media(url, workdir, captions):
    """Ask YouTube once for everything the video has to give: its metadata with its audio,
    or with its captions.

    Returns the info JSON, the audio's path or the captions' text, and any line of yt-dlp's
    that reads as YouTube turning a request away.
    """
    result = subprocess.run(
        [*YT_DLP, *PLAIN_DEFAULTS, *(CAPTION_TRACKS if captions else AUDIO),
         "--write-info-json", "--no-playlist", "-P", str(workdir), "-o", "%(id)s.%(ext)s", url],
        capture_output=True, text=True,
    )
    said = result.stderr.strip()
    block = next((line.strip() for line in said.splitlines() if BLOCK.search(line)), None)
    if block:
        # yt-dlp follows a bot check with advice to pass cookies, which this script never does.
        block = re.split(r"\s+Use --cookies", block)[0]
    info_file = next(iter(sorted(workdir.glob("*.info.json"))), None)
    if captions:
        landed = sorted(workdir.glob("*.vtt"))
    else:
        landed = [p for p in sorted(workdir.iterdir()) if p.suffix not in (".json", ".part", ".ytdl")]

    if not info_file or not landed or (result.returncode and not captions):
        if block:
            sys.exit(BLOCKED.format(url=url, said=block[:400]))
        if captions:
            # A video with no captions reads like a failed download; yt-dlp's stderr tells them apart.
            sys.exit(f"No English captions landed for this video. yt-dlp said:\n{said[-800:] or '(nothing)'}")
        sys.exit(f"yt-dlp could not fetch the audio for {url}:\n{said[-800:] or '(it said nothing)'}")

    info = json.loads(info_file.read_text(encoding="utf-8"))
    if captions:
        preferred = next((p for p in landed if p.name == f"{info['id']}.en.vtt"), landed[0])
        return info, preferred.read_text(encoding="utf-8"), block
    return info, landed[0], block


def transcribe(audio, workdir, language, spellings):
    command = [
        *MLX_WHISPER, str(audio), "--model", MODEL, "--language", language,
        "--word-timestamps", "True", "--hallucination-silence-threshold", "2",
        "--output-format", "json", "--output-dir", str(workdir), "--output-name", "whisper",
        "--verbose", "False",
    ]
    if spellings:
        # Whisper reads the prompt as the words spoken just before the talk, so it ends with a
        # full stop. Left hanging without one, the same talk opened in twenty-second segments
        # and kept lines invented over the closing applause, which the compression test let through.
        command.append(f"--initial-prompt={spellings}.")
    result = subprocess.run(command, capture_output=True, text=True)
    output = workdir / "whisper.json"
    # mlx_whisper skips a file it can't transcribe and still exits 0, so the output is the test.
    if result.returncode or not output.exists():
        said = (result.stderr or result.stdout).strip()[-800:]
        sys.exit(f"mlx-whisper could not transcribe the audio:\n{said or '(it said nothing)'}")
    return json.loads(output.read_text(encoding="utf-8"))["segments"]


# ---------------------------------------------------------------- slides

def capture_time(path):
    """When a screenshot was taken: the time in its name, else the file's modification time."""
    found = SCREENSHOT_TIME.search(path.stem)
    if found:
        year, month, day, hour, minute, second = (int(group) for group in found.groups()[:6])
        if found.group(7):
            hour = hour % 12 + (12 if found.group(7) in "Pp" else 0)
        try:
            return datetime.datetime(year, month, day, hour, minute, second)
        except ValueError:
            pass
    return datetime.datetime.fromtimestamp(path.stat().st_mtime)


def natural(name):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", name)]


def captured_slides(source):
    """The images in a folder of screenshots, in the order they were captured."""
    if not source.is_dir():
        sys.exit(f"No slides folder at {source}.")
    images = [
        p for p in source.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES and not p.name.startswith(".")
    ]
    if not images:
        sys.exit(f"No images in {source}.")
    return sorted(images, key=lambda p: (capture_time(p), natural(p.stem), p.suffix))


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def import_slides(images, talk_dir, force):
    """Copy the images into the talk folder as slide-01 onward. The originals stay in place."""
    if not talk_dir.is_dir():
        sys.exit(f"No talk folder at {talk_dir}.")
    if images[0].parent.resolve() == talk_dir.resolve():
        sys.exit(f"The screenshots are already inside {talk_dir}: pass the folder they were captured into.")
    existing = sorted(talk_dir.glob("slide-[0-9]*.*"))
    if existing and not force:
        sys.exit(f"{talk_dir} already holds {len(existing)} slides. Pass --force to replace them.")
    for old in existing:
        old.unlink()

    digits = max(2, len(str(len(images))))
    copies = []
    for number, image in enumerate(images, 1):
        copy = talk_dir / f"slide-{number:0{digits}d}{image.suffix.lower()}"
        shutil.copyfile(image, copy)
        if checksum(copy) != checksum(image):
            sys.exit(f"{copy} does not match {image}: the copy's checksum differs.")
        copies.append(f"{image.name} -> {copy.name}")
    print(f"slides    {len(copies)} copied into {talk_dir}, each checksum matching its original")
    for line in copies:
        print(f"          {line}")
    print(f"          originals left in {images[0].parent}")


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


def local_caveat(spellings):
    primed = f" It was given these spellings to start from: {spellings}." if spellings else ""
    return textwrap.fill(
        f"Transcribed locally from the video's audio with {SOURCE.replace('whisper-', 'Whisper ')}, "
        f"not taken from YouTube's captions.{primed} Speaker labels are not available. Paragraph "
        "breaks are inferred from pauses in the speech and from question boundaries — they "
        "approximate speaker changes but are not a reliable record of who said what.",
        width=CAVEAT_WIDTH, break_long_words=False, break_on_hyphens=False,
    ) + "\n"


def build_document(meta, body, source, caveat):
    front = "\n".join([
        "---",
        f"title: {yaml_scalar(meta['title'])}",
        f"channel: {yaml_scalar(meta['channel'])}",
        f"subject: {PENDING}",
        f"speakers: [{PENDING}]",
        f"url: {meta['url']}",
        f"published: {meta['published']}",
        f"duration: {meta['duration']}",
        f"source: {source}",
        f"topics: [{PENDING}]",
        "---",
    ])
    return (
        f"{front}\n\n"
        f"# {meta['title']}\n\n"
        f"{caveat}\n"
        "---\n\n"
        "## Summary\n\n"
        f"{PENDING}\n\n"
        "---\n\n"
        f"{body}\n"
    )


def save_build_copy(document, video_id):
    """Keep the file as written, outside the repo, to prove later that its body never changed."""
    path = pathlib.Path(tempfile.gettempdir()) / "add-transcript" / f"{video_id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(document, encoding="utf-8")
    return path


# ---------------------------------------------------------------- entry point

def parse_args():
    folder = lambda value: pathlib.Path(value).expanduser()
    parser = argparse.ArgumentParser(
        description="Fetch a YouTube talk into the reference corpus as a talk folder.",
        usage="%(prog)s <url> [options]\n"
              "       %(prog)s --slides DIR --into TALK_DIR [--force]\n"
              "       %(prog)s --check",
    )
    parser.add_argument("url", nargs="?", help="YouTube video URL")
    parser.add_argument("--prompt", help="proper nouns to start the transcription from, comma-separated")
    parser.add_argument("--slides", type=folder, metavar="DIR",
                        help="folder of screenshots to copy in as slide-01 onward, in capture order")
    parser.add_argument("--into", type=folder, metavar="TALK_DIR",
                        help="with --slides and no URL: the talk folder that gets the slides")
    parser.add_argument("--channel-slug", help="override the channel directory name")
    parser.add_argument("--title-slug", help="override the talk folder's name")
    parser.add_argument("--language", default="en", help="language spoken in the talk (default: en)")
    parser.add_argument("--captions", action="store_true",
                        help="take YouTube's captions instead of transcribing the audio locally")
    parser.add_argument("--out-dir", type=folder, default=DEFAULT_OUT_DIR)
    parser.add_argument("--force", action="store_true",
                        help="overwrite an existing transcript, and replace existing slides")
    parser.add_argument("--check", action="store_true",
                        help="name missing dependencies and what the first run downloads, then exit")
    args = parser.parse_args()
    if sum([bool(args.url), bool(args.into), args.check]) != 1:
        parser.error("pass a URL, or --slides DIR --into TALK_DIR, or --check")
    if args.into and not args.slides:
        parser.error("--into needs --slides DIR")
    if args.captions and args.prompt:
        parser.error("--prompt starts the local transcription; --captions runs none")
    return args


def main():
    args = parse_args()
    if args.check:
        sys.exit(check())
    if args.into:
        import_slides(captured_slides(args.slides), args.into, args.force)
        return

    slides = captured_slides(args.slides) if args.slides else None
    missing = missing_dependencies(local=not args.captions)
    if missing:
        sys.exit("\n".join(missing))

    with tempfile.TemporaryDirectory() as tmp:
        workdir = pathlib.Path(tmp)
        print(f"fetching  {args.url}", flush=True)
        info, media, block = fetch_media(args.url, workdir, args.captions)

        channel = info.get("channel") or info.get("uploader") or PENDING
        meta = {
            "title": info["title"],
            "channel": channel,
            "url": info.get("webpage_url") or args.url,
            "published": format_date(info.get("upload_date")),
            "duration": format_duration(info.get("duration")),
        }
        channel_slug = args.channel_slug or slugify(channel) or "unknown-channel"
        title_slug = args.title_slug or slugify(info["title"]) or info["id"]
        channel_dir, tier = resolve_channel_dir(args.out_dir, channel_slug)
        talk_dir = channel_dir / title_slug
        path = talk_dir / TRANSCRIPT
        if path.exists() and not args.force:
            sys.exit(f"{path} already exists. Pass --force to overwrite.")

        if args.captions:
            source = "youtube-captions" if info.get("subtitles", {}).get("en") else "youtube-auto-captions"
            caveat, segments, dropped = CAPTION_CAVEAT, None, None
            body = vtt_to_prose(media)
        else:
            print(f"audio     {media.name}, {media.stat().st_size / 1e6:.1f} MB", flush=True)
            for line in first_run_downloads():
                print(f"first run {line}", flush=True)
            print(f"whisper   transcribing locally with {SOURCE}", flush=True)
            spellings = (args.prompt or "").strip().rstrip(".").rstrip()
            source, caveat = SOURCE, local_caveat(spellings)
            segments, dropped = split_failed(transcribe(media, workdir, args.language, spellings))
            body = whisper_to_prose(segments)
    # The temporary directory is gone, and the audio with it.

    if not body.strip():
        sys.exit("The video's speech converted to an empty transcript: nothing was written.")

    document = build_document(meta, body, source, caveat)
    talk_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(document, encoding="utf-8")
    build_copy = save_build_copy(document, info["id"])

    siblings = sorted(
        p.name + ("/" if p.is_dir() else "") for p in channel_dir.iterdir()
        if p != talk_dir and not p.name.startswith(".") and (p.is_dir() or p.suffix == ".md")
    )
    print(f"\nwrote     {path}")
    print(f"build     {build_copy}")
    print(f"title     {meta['title']}")
    print(f"channel   {meta['channel']}  ({meta['published']}, {meta['duration']}, {source})")
    print(f"tier      {tier}" + ("" if tier == "promoted" else " — pass --channel-slug to reuse a promoted directory"))
    print(f"body      {len(body.split())} words, {body.count(chr(10) + chr(10)) + 1} paragraphs")
    print(f"siblings  {', '.join(siblings) if siblings else 'none — new channel directory'}")
    if slides:
        import_slides(slides, talk_dir, args.force)
    if block:
        print(f"pushback  the fetch finished, but YouTube turned part of it away: {block[:300]}")
        print("          Tell the user before fetching another URL.")
    if segments:
        quality_report(segments, dropped, body, info.get("duration"))
    print(f"\nStill {PENDING}: subject, speakers, topics, and the summary section.")


if __name__ == "__main__":
    main()
