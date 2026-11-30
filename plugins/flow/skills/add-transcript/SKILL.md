---
name: add-transcript
description: Add YouTube transcripts to docs/reference/transcripts/ — fetch each, file it by channel, write its summary, and record it in the manifest.
argument-hint: "<YouTube URL> [more URLs]"
disable-model-invocation: true
---

# Add a transcript

Takes one or more YouTube URLs and lands each as a finished transcript in the repo's reference
corpus: frontmatter filled, filed under its channel, verbatim body, a summary comprehensive enough
that someone can decide whether to read the transcript without reading it, and its row in the
corpus manifest.

`fetch-transcript.py` does everything deterministic — metadata, captions, rolling-cue dedup, prose
wrapping, file placement. You supply the four things it cannot: **subject**, **speakers**,
**topics**, and the **summary**. Each is written into the file as a `PENDING` marker, so the file is
finished when no `PENDING` survives.

**Never retype the transcript body.** It runs to tens of thousands of words; the script writes it and
you edit around it. Every change you make is a targeted edit to frontmatter or the summary section.

## Several URLs

Given more than one URL, run step 1 yourself, then start one subagent per URL, each with a fresh
context window, so every summary is written from its own transcript alone. Brief each with its URL
and this skill's directory, `${CLAUDE_PLUGIN_ROOT}/skills/add-transcript/`, which holds this file,
`SKILL.md`, and the script; have it read the file, run steps 1–6, and report as **Report** says. Once
every subagent has reported, run step 7 once for all of their transcripts, then report each
subagent's results along with your own.

## 1. Read the corpus's conventions

The repo documents its reference corpus in `docs/reference/README.md`: its layout, its frontmatter,
and what git tracks. Read it. Where it, or the files already in the corpus, disagree with this
skill, they win. A repo with no such README has no corpus for this skill to write to: stop and tell
the user.

## 2. Find the channel's directory

```bash
find docs/reference/transcripts -mindepth 1 -maxdepth 2 -type d ! -name '_other'
```

The channel is the directory, and it sits in one of two tiers: promoted channels directly under
`transcripts/`, everything else under `transcripts/_other/`. The script resolves this itself — an
existing directory in either tier wins, and a channel it has never seen lands in `_other/`.

What the script cannot fix is a slug that drifts from what's on disk: `The Knowledge Project Podcast`
derives `the-knowledge-project-podcast`, while the corpus says `the-knowledge-project`. So when this
video's channel already has a directory under either tier, pass its exact name as `--channel-slug` in
the next step. Letting the derived slug through splits one channel across two folders.

A channel with no directory yet gets a fresh one in `_other/`, holding a single file. That is the
intended shape. Promotion out of `_other/` is the user's call, not yours — mention it if a channel is
accumulating, and leave the move to them.

## 3. Fetch

Run `fetch-transcript.py`, which sits beside this file, from the repo root, since it writes under
`docs/reference/transcripts/` relative to where it runs:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/add-transcript/fetch-transcript.py" "<url>"
```

Add `--channel-slug <existing-dir>` when step 2 found a match. The script prints the title, channel,
date, duration, word count, and the channel directory's existing files.

It refuses to overwrite; `--force` is for when you're deliberately re-fetching one you already have.

**Then fix the filename.** The derived slug is the full video title, which is usually too long and
carries marketing framing — `zynga-founder-consumer-is-not-investible-right-now-thats-why-you-should-build-it.md`.
Rename it to the claim the video actually makes, matching the length of its siblings:

```bash
mv docs/reference/transcripts/y-combinator/zynga-founder-consumer-is-not-investible-right-now-thats-why-you-should-build-it.md \
   docs/reference/transcripts/y-combinator/consumer-not-investible-build-it-anyway.md
```

Drop the guest's name, the channel's name, and clickbait scaffolding (`How I…`, `Why You Should…`) —
the frontmatter `title` keeps the original verbatim, so nothing is lost. Leave `title` untouched.

## 4. Fill subject, speakers, and topics

**`subject`** — who the episode is _about_, usually the guest. When no one person is the subject (a
panel, a roundtable), delete the line rather than stretching it to fit.

**`speakers`** — everyone who talks, subject first. The captions carry no speaker labels, so confirm
each name against the transcript text or the video page before listing it. An interviewer who is
never named stays off the list; a channel named after its host is not evidence the host is in this
episode. Grep the body before you commit to a name:

```bash
rg -io "\b(lenny|shane|altucher)\b" <file> | sort -u
```

Watch for ASR mangling — it renders `Shaan` as `Sean`, and mangles surnames badly (`Pincus` →
`Pinkinis`, `Zynga` → `Zingga`). Spell names correctly in frontmatter even though the body misspells
them; the body is evidence, the frontmatter is an index.

**`topics`** — reuse the vocabulary already in the corpus before minting anything. `--no-ignore`
matters: a corpus kept out of git is invisible to `rg` without it.

```bash
rg --no-ignore -o --no-filename 'topics: \[[^]]*\]' docs/reference | sed 's/topics: \[//; s/\]//' | tr ',' '\n' | sed 's/^ *//' | sort | uniq -c | sort -rn
```

Three to five tags. Prefer an existing tag over a near-synonym — `virality` and `going-viral` are one
idea filed twice, and a tag matching one file indexes nothing.

## 5. Write the summary

Read the transcript body **end to end** before writing a word of it. A summary built from the first
quarter is the failure mode this step exists to prevent — the back half of a long interview is
usually where the specific claims live, after the host has finished setting up.

Replace the `PENDING` under `## Summary` with:

**Orientation** — two to four sentences. What this conversation is, who is in it, what it keeps
circling back to.

**Through-line** — the central argument in a short paragraph. Not the topic; the _claim_. "Consumer
investing is cold, which is exactly the argument for building consumer now" is a through-line.
"Discusses consumer startups" is a topic.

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
A dense interview lands at the top of that range; a discursive one at the bottom.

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
  grepping the file. Keep them short and rare; they carry ASR errors with them, which is fine for
  flavor and unsafe for citation.

## 6. Verify

```bash
F=<the path the script printed, after any rename>
rg -n 'PENDING' "$F"                        # expect no matches
head -12 "$F"                               # frontmatter reads correctly
awk '/^---$/{n++} END{print n}' "$F"        # expect 4: frontmatter pair, then two rules
tail -5 "$F"                                # expect transcript prose, not summary
```

Spot-check any sentence you put in quotation marks, remembering the body wraps at 100 characters, so
a quote can straddle a newline and a naive `grep -F` will miss it:

```bash
python3 -c "import re,sys;b=re.sub(r'\s+',' ',open(sys.argv[1]).read());print(sys.argv[2] in b)" "$F" "the exact quote"
```

Done when `PENDING` returns nothing, `speakers` holds only names you verified, `topics` reuses corpus
vocabulary, and every major segment of the conversation appears in the summary.

## 7. Record it in the manifest

`docs/reference/MANIFEST.md` holds one row per source: path, title, channel, date, and URL. A row is
the source's address and outlives the file, so this step adds a row for each new transcript and
leaves every other row as it stands.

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

Report the file path, the summary's headings, any name you left out because you could not confirm
it, and any manifest difference you left for the user.
