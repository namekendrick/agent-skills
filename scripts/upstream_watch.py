#!/usr/bin/env python3
"""Compare mattpocock/skills with the baseline recorded in UPSTREAM.md.

Keeps one open GitHub issue, labeled "upstream", listing what changed under
upstream's skills/ since the baseline: it opens the issue, refreshes its body
each run, and closes it once the baseline has caught up.

Usage:
  scripts/upstream_watch.py            # update the issue (needs gh with issue write access)
  scripts/upstream_watch.py --dry-run  # print the issue instead

Needs the GitHub CLI (`gh`), authenticated; in Actions, GH_TOKEN does that.
"""

import argparse
import json
import pathlib
import re
import subprocess
import sys

UPSTREAM = "mattpocock/skills"
UPSTREAM_REF = "main"
LABEL = "upstream"
ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMITS_SHOWN = 50
GITHUB_FILE_CAP = 300  # the compare API returns at most this many files


def gh(*args, stdin=None):
    result = subprocess.run(
        ["gh", *args], input=stdin, capture_output=True, text=True
    )
    if result.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout


def gh_json(*args):
    return json.loads(gh(*args))


def read_upstream_md():
    """Return the baseline commit and {upstream skill path: our skill}."""
    text = (ROOT / "UPSTREAM.md").read_text()
    marker = re.search(r"<!-- upstream-baseline: ([0-9a-f]{40}) -->", text)
    if not marker:
        sys.exit("UPSTREAM.md has no <!-- upstream-baseline: <sha> --> marker.")
    derived = {}
    for line in text.splitlines():
        row = re.match(r"\|\s*`([a-z0-9-]+)`\s*\|", line)
        if not row:
            continue
        for path in re.findall(r"`(skills/[^`]+)`", line):
            derived[path.rstrip("/")] = row.group(1)
    if not derived:
        sys.exit("UPSTREAM.md lists no derived skills.")
    return marker.group(1), derived


def owner(filename, derived):
    """The (upstream path, our skill) that a changed file belongs to, if any."""
    matches = [
        (path, ours)
        for path, ours in derived.items()
        if filename == path or filename.startswith(path + "/")
    ]
    return max(matches, key=lambda m: len(m[0])) if matches else None


def upstream_skill_dir(filename):
    """skills/<group>/<name> for a file under skills/, else the path itself."""
    parts = filename.split("/")
    return "/".join(parts[:3]) if len(parts) >= 3 else filename


def describe(change, head):
    name = change["filename"]
    link = f"[`{name}`](https://github.com/{UPSTREAM}/blob/{head}/{name})"
    if change["status"] == "removed":
        link = f"`{name}`"
    if change.get("previous_filename"):
        link += f" (was `{change['previous_filename']}`)"
    counts = f"+{change.get('additions', 0)} −{change.get('deletions', 0)}"
    return f"- {change['status']} {link} ({counts})"


def render(base, head, head_date, comparison, ours_changed, others_changed):
    compare_url = f"https://github.com/{UPSTREAM}/compare/{base}...{head}"
    lines = [
        f"`{UPSTREAM}` has changed under `skills/` since this pack's baseline, "
        f"`{base[:8]}` (recorded in `UPSTREAM.md`).",
        "",
        f"- **Upstream head:** `{head[:8]}` on `{UPSTREAM_REF}`, {head_date}",
        f"- **Full comparison:** {compare_url}",
    ]
    if comparison.get("status") not in ("ahead", "identical"):
        lines += [
            "",
            f"> **Warning:** the comparison's status is `{comparison.get('status')}`: "
            "the baseline isn't an ancestor of upstream's branch any more. "
            "Pick a new baseline by hand.",
        ]
    if len(comparison.get("files", [])) >= GITHUB_FILE_CAP:
        lines += [
            "",
            f"> **Warning:** GitHub lists at most {GITHUB_FILE_CAP} changed files. "
            "Use the full comparison for the rest.",
        ]

    lines += ["", "## Skills this pack derives from", ""]
    if ours_changed:
        for (path, ours), changes in sorted(ours_changed.items(), key=lambda i: i[0][1]):
            lines.append(f"### `{ours}` ← `{path}`")
            lines.append("")
            lines += [describe(c, head) for c in changes]
            lines.append("")
    else:
        lines += ["None changed.", ""]

    lines += ["## Elsewhere under upstream's `skills/`", ""]
    if others_changed:
        for directory, changes in sorted(others_changed.items()):
            statuses = sorted({c["status"] for c in changes})
            lines.append(
                f"- `{directory}`: {len(changes)} file(s), {', '.join(statuses)}"
            )
        lines.append("")
    else:
        lines += ["Nothing.", ""]

    commits = comparison.get("commits", [])
    lines += [f"## Commits ({comparison.get('ahead_by', len(commits))})", ""]
    for commit in commits[-COMMITS_SHOWN:][::-1]:
        subject = commit["commit"]["message"].splitlines()[0]
        lines.append(f"- [`{commit['sha'][:8]}`]({commit['html_url']}) {subject}")
    if len(commits) > COMMITS_SHOWN:
        lines.append(f"- … and {len(commits) - COMMITS_SHOWN} older; see the full comparison.")

    lines += [
        "",
        "## Next",
        "",
        "Port what you agree with by hand, as `UPSTREAM.md` describes under "
        "\"Porting a change\", then move the baseline. This issue refreshes "
        "every week and closes itself once the baseline has caught up.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="print the issue instead")
    args = parser.parse_args()

    base, derived = read_upstream_md()
    head_commit = gh_json("api", f"repos/{UPSTREAM}/commits/{UPSTREAM_REF}")
    head = head_commit["sha"]
    head_date = head_commit["commit"]["committer"]["date"][:10]
    comparison = gh_json("api", f"repos/{UPSTREAM}/compare/{base}...{head}")

    ours_changed, others_changed = {}, {}
    for change in comparison.get("files", []):
        paths = [change["filename"], change.get("previous_filename") or ""]
        if not any(p.startswith("skills/") for p in paths):
            continue
        hit = owner(change["filename"], derived) or owner(paths[1], derived)
        if hit:
            ours_changed.setdefault(hit, []).append(change)
        else:
            others_changed.setdefault(upstream_skill_dir(change["filename"]), []).append(change)

    open_issues = (
        []
        if args.dry_run
        else gh_json(
            "issue", "list", "--label", LABEL, "--state", "open",
            "--json", "number", "--limit", "20",
        )
    )

    if not ours_changed and not others_changed:
        print(f"No changes under skills/ between {base[:8]} and {head[:8]}.")
        for issue in open_issues:
            gh(
                "issue", "close", str(issue["number"]),
                "--comment", f"The baseline has caught up with upstream `{head[:8]}`.",
            )
        return

    title = (
        f"Upstream changes since {base[:8]}: "
        f"{len(ours_changed)} derived skill(s), {len(others_changed)} other(s)"
    )
    body = render(base, head, head_date, comparison, ours_changed, others_changed)

    if args.dry_run:
        print(f"# {title}\n\n{body}")
        return

    gh(
        "label", "create", LABEL, "--force", "--color", "5319E7",
        "--description", "Changes in mattpocock/skills to consider porting",
    )
    if open_issues:
        number = str(open_issues[0]["number"])
        gh("issue", "edit", number, "--title", title, "--body-file", "-", stdin=body)
        print(f"Updated issue #{number}.")
    else:
        url = gh(
            "issue", "create", "--title", title, "--label", LABEL,
            "--body-file", "-", stdin=body,
        ).strip()
        print(f"Opened {url}")


if __name__ == "__main__":
    main()
