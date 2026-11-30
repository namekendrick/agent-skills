---
name: add-transcript
description: Add YouTube talks to docs/reference/transcripts/ — transcribe each locally with Whisper, give it a folder holding its transcript and slides, write its summary, and record it in the manifest.
argument-hint: "<YouTube URL> [more URLs]"
disable-model-invocation: true
---

# Add a transcript

Takes one or more YouTube URLs and lands each as a finished **talk folder** in the repo's reference
corpus: `transcript.md` with its frontmatter filled, a verbatim body, and a summary comprehensive
enough that someone can decide whether to read the transcript without reading it; the talk's slides
beside it, when the user captured them; and its row in the corpus manifest.

`fetch-transcript.py`, beside this file, does everything deterministic — one request to YouTube for
the audio and the metadata, a local Whisper transcription, paragraphing, file placement, the slides.
Agents supply the four things it cannot: **subject**, **speakers**, **topics**, and the **summary**.
Each is written into the file as a `PENDING` marker, so the file is finished when no `PENDING`
survives.

**Never retype the transcript body.** It runs to tens of thousands of words; the script writes it and
you edit around it. Every change you make is a targeted edit to frontmatter or the summary section.

## Who runs which step

The **main agent** is the session the user invoked, and it alone talks to YouTube. A **summary
agent** is a subagent the main agent starts for one talk, once that talk is fetched.

| Step | Main agent | Summary agent |
| --- | --- | --- |
| 1. Conventions | reads them | reads them |
| 2. Channels | lists them | |
| 3. Fetch | every URL, one at a time | nothing: its talk is already fetched |
| 4. Place | every talk folder | |
| 5. Hand off | one summary agent per talk | |
| 6. Read | | its talk, and every slide |
| 7. Fields | | its talk's |
| 8. Summary | | its talk's |
| 9. Verify | every talk, once its summary agent reports | its own talk, before it reports |
| 10. Manifest | once, for all the talks | |

## 1. Read the corpus's conventions

The repo documents its reference corpus in `docs/reference/README.md`: its layout, its frontmatter,
and what git tracks. Read it. Where it, or the files already in the corpus, disagree with this
skill, they win. A transcript filed before talks had folders is a flat `<title>.md`, and it stays
where it is. A repo with no such README has no corpus for this skill to write to: stop and tell the
user.

The files already in the corpus show its form. One finished transcript's frontmatter and headings
are enough to see it:

```bash
head -12 <a finished transcript>; rg '^#' <a finished transcript>
```

Read no further into another talk: a summary is written from its own talk alone, and what a
neighbor says stays out of the context that writes it.

## 2. List the channels

```bash
find docs/reference/transcripts -mindepth 1 -maxdepth 2 -type d \
  \( -path '*/transcripts/_other/*' -o ! -path '*/transcripts/*/*' \) ! -name '_other'
```

The channel is the directory, and it sits in one of two tiers: promoted channels directly under
`transcripts/`, everything else under `transcripts/_other/`. The listing stops at channels in both
tiers, because inside a channel every talk has a folder of its own. The script resolves the tier
itself — an existing directory in either tier wins, and a channel it has never seen lands in
`_other/`.

What the script cannot fix is a slug that drifts from what's on disk: `The Knowledge Project Podcast`
derives `the-knowledge-project-podcast`, while the corpus says `the-knowledge-project`. So when a
video's channel already has a directory under either tier, pass its exact name as `--channel-slug`
in the next step. Letting the derived slug through splits one channel across two folders.

A channel with no directory yet gets a fresh one in `_other/`, holding a single talk. That is the
intended shape. Promotion out of `_other/` is the user's call, not yours — mention it if a channel is
accumulating, and leave the move to them.

## 3. Fetch, one URL at a time

The fetches are the main agent's alone. Run them from the repo root, since the script writes under
`docs/reference/transcripts/` relative to where it runs. Run one URL at a time, and finish them all
before any summary agent starts: YouTube then sees one request per video, one video at a time.

Before the first fetch, check the machine:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/add-transcript/fetch-transcript.py" --check
```

It names anything a fetch needs and the machine lacks, with how to get it: give the user those lines
and stop. It also names what the first run on this machine still has to download: tell the user
that, sizes included, before you fetch.

Then, for each URL in turn:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/add-transcript/fetch-transcript.py" "<url>" \
  --prompt "<Name, Company, product-term>"
```

- **`--prompt`** gives Whisper the proper nouns the talk uses, spelled right: the speaker, their
  company, product names, terms of art. Gather them from the user's message, the video's title when
  you know it, and the slides, which you read first when the user captured any. Proper nouns only,
  comma-separated: Whisper treats the prompt as the words spoken just before the talk, and a
  sentence there can echo into the transcript's opening.
- **`--slides <folder>`** when the user captured the talk's slides. The script copies them into the
  talk folder as `slide-01.png` onward, in the order they were captured, and leaves the originals
  in place. When the user says they captured slides and names no folder, look in
  `~/Desktop/<video-id>/` first.
- **`--channel-slug <existing-dir>`** when step 2 found the channel's directory.
- **`--captions`**, only when the user asks for it, takes YouTube's own captions in place of the
  local transcription. It takes no prompt and prints no quality report.

It refuses to overwrite; `--force` is for when you're deliberately re-fetching one you already have.
Once step 4 has renamed a talk's folder, add `--title-slug <the folder's name>`, so the fetch lands
in that folder and not in a second one.

**A block ends the fetching.** yt-dlp goes out with its plain defaults, logged out. When YouTube
turns a request away (HTTP 429 or 403, a sign-in wall, a bot challenge), the script prints `BLOCKED`
and writes nothing for that URL. Fetch nothing more: carry the talks already fetched through the
remaining steps, then report the block and the URLs still waiting. When to try again is the user's
call, and a later attempt is the same plain command. Every known way past a block (cookies, browser
impersonation with `curl_cffi`, a proxy, a PO-token plugin) works by getting past YouTube's bot
checks, so all of them are out of bounds. A fetch that finishes but prints a `pushback` line met a
block on the way: stop before the next URL and ask the user.

**Read the quality report** each fetch prints before you move on. It is clean when:

- `words` sits between about 110 and 220 a minute;
- no gap in mid-talk runs past 10 s;
- `repeats` is empty;
- the two `opening` segments are the talk, not an echo of your prompt.

`dropped` lists what the script already cut: segments Whisper's own test marked as failed, usually
words it invented over applause. `doubtful` lists segments Whisper scored low, with their text, so
you can see whether each one is speech.

When the report isn't clean, look closer: read the passage it points at in `transcript.md`, and
settle whether speech is missing, looped or invented there. A pause while a demo plays, or a refrain
the speaker repeats on purpose, is the talk as it was given: note it for your report and go on. A
real fault holds that talk back from step 5: tell the user what the report shows, and let them
choose between fetching it again and keeping the transcript as it is.

## 4. Place the talk folder

The fetch prints the talk folder it wrote, `<channel>/<title>/`, and the path of a **build copy**:
the `transcript.md` exactly as the script wrote it, saved outside the repo. Keep that path. Step 9
proves against it that the body never changed.

**Fix the channel** when the fetch shows a channel that step 2 listed under another name: move the
talk folder into that directory.

**Then fix the folder's name.** The derived slug is the full video title, which is usually too long
and carries marketing framing —
`zynga-founder-consumer-is-not-investible-right-now-thats-why-you-should-build-it`. Rename the
folder to the claim the video actually makes, matching the length of its siblings:

```bash
mv docs/reference/transcripts/y-combinator/zynga-founder-consumer-is-not-investible-right-now-thats-why-you-should-build-it \
   docs/reference/transcripts/y-combinator/consumer-not-investible-build-it-anyway
```

Drop the guest's name, the channel's name, and clickbait scaffolding (`How I…`, `Why You Should…`) —
the frontmatter `title` keeps the original verbatim, so nothing is lost. Leave `title` untouched.

Slides the user hands over after the fetch go into the folder with the same script:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/add-transcript/fetch-transcript.py" \
  --slides <folder> --into <talk folder>
```

## 5. Hand each talk to a summary agent

Once every URL is fetched and placed, start one subagent per talk, all at once and in the
foreground, each with a fresh context window, so every summary is written from its own talk alone.
A single talk still gets one. Brief each with:

- its talk folder;
- its build copy's path;
- this file's path, `${CLAUDE_PLUGIN_ROOT}/skills/add-transcript/SKILL.md`: it reads the file, runs
  the steps in the summary agent's column, and reports as **Report** says.

## 6. Read the talk

Read the transcript body **end to end**, and every slide in the talk folder, before you fill a field
or write a word. A summary built from the first quarter is the failure mode this step exists to
prevent — the back half of a long interview is usually where the specific claims live, after the
host has finished setting up.

The slides are a second source. They often carry figures the speaker never says aloud, and they
spell the names: take the spelling of every name from the slides, in the frontmatter and the summary
alike (`turbopuffer`, where the body heard `Turbo Puffer`). The body is no witness to a spelling,
since Whisper was handed the spellings listed in the note under the title.

## 7. Fill subject, speakers, and topics

**`subject`** — who the episode is _about_, usually the guest. When no one person is the subject (a
panel, a roundtable), delete the line rather than stretching it to fit.

**`speakers`** — everyone who talks, subject first. The transcript carries no speaker labels, so
confirm each name against the transcript text, the slides or the video's own title before listing
it. An interviewer who is never named stays off the list; a channel named after its host is not
evidence the host is in this episode. Grep the body, which is everything below the summary, before
you commit to a name:

```bash
sed '1,/^## Summary$/d' <file> | rg -io "\b(lenny|shane|altucher)\b" | sort -u
```

Watch for speech-to-text mangling — it renders `Shaan` as `Sean`, and mangles surnames badly
(`Pincus` → `Pinkinis`, `Zynga` → `Zingga`). Spell names correctly in frontmatter even though the
body misspells them; the body is evidence, the frontmatter is an index.

**`topics`** — reuse the vocabulary already in the corpus before minting anything. `--no-ignore`
matters: a corpus kept out of git is invisible to `rg` without it.

```bash
rg --no-ignore -o --no-filename 'topics: \[[^]]*\]' docs/reference | sed 's/topics: \[//; s/\]//' | tr ',' '\n' | sed 's/^ *//' | sort | uniq -c | sort -rn
```

Three to five tags. Prefer an existing tag over a near-synonym — `virality` and `going-viral` are one
idea filed twice, and a tag matching one file indexes nothing.

## 8. Write the summary

Replace the `PENDING` under `## Summary` with:

**Orientation** — two to four sentences. What this conversation is, who is in it, what it keeps
circling back to.

**Through-line** — the central argument in a short paragraph that opens with the label
`**Through-line:**`. Not the topic; the _claim_. "Consumer investing is cold, which is exactly the
argument for building consumer now" is a through-line. "Discusses consumer startups" is a topic.

**`### ` thematic sections** — the substance, in the order the conversation moves through it. Each
section carries the claim, the reasoning behind it, and the examples used to support it. This is the
bulk of the summary and the part that has to be comprehensive: every major segment of the transcript
gets a section.

**`### Named ideas`** — coinages and frameworks with their definitions (`Proven Better New`, `The
Failure Machine`, `founder mode`). These are the highest-value lines in the file: they are how you
find the transcript again, and they are candidates for the project's own vocabulary.

**`### Examples and stories`** — the concrete anecdotes, companies, products, and numbers. Specifics
are what a summary usually loses and what you actually come back for.

**`### Caveats and open threads`** — where the speaker hedges, contradicts themselves, disagrees with
the host, or leaves something unresolved. A summary that reads as one confident position when the
conversation was tentative has distorted it.

Aim for roughly **1,500–3,000 words per conversation hour**, which is where the existing corpus sits.
Comprehensive means every segment represented and every framework captured with the detail that makes
it usable — the specific number, the worked example, the counter-case — not every sentence compressed.
A dense interview lands at the top of that range; a discursive one at the bottom. Material that only
the slides carry may push a summary past the range; it still stays as tight as the content allows.
Wrap the summary at 100 columns, as the body is.

The bar to write against: someone who reads only the summary should be able to decide whether the
transcript is worth opening, and should come away with the actual arguments rather than the topics.

**Summarize this video and nothing else.** Every sentence describes what happens in this
conversation. Keep comparisons inside it — one speaker against another, a claim against its
counter-example, an early position against a later one — and leave out anything that only makes
sense next to a different file: no "the fullest account in the corpus," no "he says this differently
elsewhere," no pointing a reader at another transcript for the part this one skips. A summary that
depends on its neighbors breaks the moment one is added, renamed, or read on its own, and every one
of them is read on its own.

Handling the source:

- **Attribution.** With no speaker labels, attribute a claim to a named person only where the
  transcript makes the speaker unambiguous. Otherwise write "the conversation argues" or "the guest's
  position is". Confident misattribution is the one error that makes a summary worse than nothing.
- **Quotes.** Anything in quotation marks must be copied verbatim from the body — check it by
  grepping the file. Keep them short and rare; they carry speech-to-text errors with them, which is
  fine for flavor and unsafe for citation. Quotation marks are for spoken words alone: give a
  slide's wording in paraphrase, or tagged `(slide)`.
- **Shown, not said.** A figure that appears only on a slide is marked as shown: "a slide puts it at
  90.8%", "the slide's funnel runs from 200 candidates to 10". A reader must be able to tell what
  the speaker said aloud from what the audience could only read.
- **Disagreements.** Where the talk and its slides disagree, on a figure, a definition, an item in a
  list or a claim, the summary gives both, and every such place gets a line under Caveats: "He says
  80%; the slide shows 88%."

## 9. Verify

```bash
F=<the talk folder>/transcript.md
B=<its build copy>
rg -n 'PENDING' "$F"                        # expect no matches
head -12 "$F"                               # frontmatter reads correctly
awk '/^---$/{n++} END{print n}' "$F"        # expect 4: frontmatter pair, then two rules
rg -c '^\*\*Through-line:\*\*' "$F"         # expect 1
python3 - "$F" "$B" <<'EOF'                 # expect "body unchanged", and no line named
import sys
new, built = (open(path, "rb").read() for path in sys.argv[1:3])
body = lambda text: text.rpartition(b"\n---\n")[2]
print("body unchanged" if body(new) == body(built) else "BODY CHANGED")
for number, line in enumerate(new.decode("utf-8").split("\n"), 1):
    if len(line) > 100:
        print(f"line {number} is {len(line)} characters wide")
EOF
```

The last check compares everything after the summary with the build copy, byte for byte, and
measures each line in characters. Count widths this way only: a byte count reads an en dash as
three, and flags lines that fit.

Check every sentence in quotation marks against the body alone, since the whole file would find the
quote in the summary that makes it. The body wraps at 100 characters, so a quote can straddle a
newline and a naive `grep -F` will miss it:

```bash
python3 -c "import re,sys;b=re.sub(r'\s+',' ',open(sys.argv[1]).read().rpartition('\n---\n')[2]);print(sys.argv[2] in b)" "$F" "the exact quote"
```

The main agent adds one check of its own to each talk that has slides: open one slide that carries
figures. Each of its figures that the summary uses reads as the slide has it, and is marked as shown
wherever the body never says it.

Done when `PENDING` returns nothing, the body is unchanged, no line runs past 100 characters,
`speakers` holds only names you verified, `topics` reuses corpus vocabulary, and every major segment
of the conversation appears in the summary. A check that fails is fixed in the frontmatter or the
summary, never in the body, and then every check runs again.

## 10. Record it in the manifest

`docs/reference/MANIFEST.md` holds one row per source: path, title, channel, date, and URL. A row is
the source's address and outlives the file, so this step adds a row for each new transcript and
leaves every other row as it stands. A talk's row carries the path of its `transcript.md`, so it
ends in `<title>/transcript.md`.

The table's generator lives in the manifest under **Regenerating this table**. Run it from the repo
root exactly as written there, with its output redirected to a scratch file, then diff that against
the table's current rows:

```bash
sed -n '/^| --- |/,$p' docs/reference/MANIFEST.md | tail -n +2 | grep '^|' | diff - <scratch-file>
```

Insert each new transcript's row where the diff places it, then diff again: done when it prints
nothing. Any difference left is a row the generator would drop or rewrite — a rebuild still in
progress, or a file renamed or deleted since the table was generated. Keep those rows as they are and
report the difference; resolving it is the user's call.

## Report

A summary agent reports its talk folder, the summary's headings, any name it left out because it
could not confirm it, and how many places it found the talk and its slides disagreeing.

The main agent reports each talk's folder and what its summary agent reported, then whatever applies
of: the slides it copied in, what a quality report raised and what looking closer found, a block and
the URLs it left waiting, and any manifest difference left for the user.
