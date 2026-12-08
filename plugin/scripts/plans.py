"""Plans and Claude's own notes, kept for good: every plan Claude shows the person, and the markdown Claude writes for
itself in its temporary places, copied where Claude Code's cleanup never reaches.

    python -I scripts/bowline.py plans [--repo <path>]                  where this repository's are kept, and how many
    python -I scripts/bowline.py plans rescue [--repo <path>] [--all] [--dry-run]
    python -I scripts/bowline.py plans shown --hook                     a PreToolUse hook on ExitPlanMode
    python -I scripts/bowline.py plans approved --hook                  a PostToolUse hook on ExitPlanMode
    python -I scripts/bowline.py plans written --hook                   a PostToolUse hook on Write and Edit

Why. Claude Code writes a plan made in plan mode to a file in ~/.claude/plans named by three random words, one file per
session, and each new plan of that session overwrites the one before. Its cleanup deletes that folder's files, the
session's scratchpad, and the transcripts of sessions started from a terminal, once they are older than
cleanupPeriodDays, 30 by default. The setting plansDirectory moves the plans only to a folder inside the project, where
the removal of a worktree takes them, or into the repository's history. So a plan the person approved a month ago is
gone, and a plan they sent back for a change is gone as soon as the next one is written.

What is kept, and where. Each project keeps them in the memory folder Claude Code gives it, which every worktree of a
repository shares, which the cleanup never deletes, and which bowline's memory backup pushes to a private remote when
the person set one up. When plans.folder names a folder, they go to a subfolder of it instead, named like the
project's folder in Claude Code's configuration. In that place:

    plans/<date>-<time>-<title>.md       every plan shown to the person through ExitPlanMode, approved or sent back
    scratch/<date>-<session>-<name>.md   the last state of each markdown file Claude wrote with Write or Edit in the
                                         system's temp folder (where the scratchpad is) or in Claude Code's plans
                                         folder, outside any git repository: a plan as it was drafted, or a note

Each kept file begins with a few lines of front matter: what it is, when, the session, the folder, the branch and the
file it came from. A string shaped like a token (gate.tokenPatterns) is replaced by a note that names its kind,
because the memory folder is pushed to a remote. A plan shown again unchanged in the same session is kept once.

shown is a PreToolUse hook on ExitPlanMode, to which Claude Code gives the plan's text and its file's path: it keeps
the plan as it is shown. approved is the PostToolUse hook of the same tool, which Claude Code runs only when the person
approves: it marks the kept plan approved. written is a PostToolUse hook on Write and Edit; the launcher answers it
without Python for every file that is not markdown in one of those two places. Every hook prints nothing and exits 0,
because keeping a copy must never stop Claude.

rescue reads the transcripts Claude Code still keeps for this repository, the main checkout's and every worktree's,
removed worktrees' too, and keeps every plan they hold that is not kept yet, with the time it was shown and whether
the person approved it or sent it back. A plan file those transcripts name that is still in the plans folder is kept
too, when it holds a text no kept plan has. --all does it for every project on this machine, each into its own
project's place. --dry-run says what it would keep and writes nothing.

plans.keep false turns all of it off for a repository, and plans.scratch false only the copies of notes.
"""

import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

PLAN_TOOL = "ExitPlanMode"
MARKDOWN = (".md", ".markdown")
# The words Claude Code puts at the start of the tool's answer when the person approved the plan (observed).
APPROVED_WORDS = "User has approved"
# The part of a project folder's name that a worktree in .claude/worktrees adds to its repository's.
WORKTREE_PART = "--claude-worktrees-"


# ---------------------------------------------------------------------------------------------------------------
# Where, and with what settings


def settings(config):
    return config.get("plans") or {}


def config_for(folder):
    """The settings where a session works: its repository's or its folder of repositories', else the plugin's."""
    workspace, roots = common.roots_for(folder or os.getcwd())
    return common.load_config(workspace or (roots[0] if roots else None))


def place_for(project_name, config):
    """The folder that keeps a project's plans and notes: its memory folder, or a subfolder of plans.folder."""
    chosen = settings(config).get("folder")
    if chosen:
        return os.path.join(common.expand_path(chosen), project_name)
    return os.path.join(common.config_dir(), "projects", project_name, "memory")


def place_at(folder, config):
    """The place for a session that works in a folder: that of the main checkout of its repository, which Claude Code
    keys the memory folder on, so that every worktree's plans meet in one place."""
    return place_for(common.project_folder_name(common.main_checkout(folder)), config)


def temporary_places():
    """The folders whose markdown is Claude's own, kept by written: Claude Code's plans folder and the system's temp
    folder, where Claude Code puts a session's scratchpad. Each as its real path, in the case the system compares in."""
    places = [os.path.join(common.config_dir(), "plans")]
    places += [os.environ[name] for name in ("TMPDIR", "TEMP", "TMP") if os.environ.get(name)]
    places.append(tempfile.gettempdir())
    if os.name != "nt":
        places.append("/tmp")
    seen = []
    for place in places:
        real = os.path.normcase(os.path.realpath(place))
        if real not in seen:
            seen.append(real)
    return seen


def place_of(path):
    """The temporary place a file is in, or None. A file inside a git repository there, such as a test's scratch
    repository, is that repository's and not Claude's own note."""
    real = os.path.normcase(os.path.realpath(path))
    for place in temporary_places():
        try:
            if os.path.commonpath([real, place]) != place:
                continue
        except ValueError:                      # another drive
            continue
        folder = os.path.dirname(real)
        while len(folder) > len(place):
            if os.path.exists(os.path.join(folder, ".git")):
                return None
            parent = os.path.dirname(folder)
            if parent == folder:
                break
            folder = parent
        return place
    return None


def is_plans_folder(place):
    return place == os.path.normcase(os.path.realpath(os.path.join(common.config_dir(), "plans")))


# ---------------------------------------------------------------------------------------------------------------
# What a kept file holds


def without_tokens(text, config):
    """The text with every string shaped like a token replaced by a note naming its kind (gate.tokenPatterns)."""
    for name, pattern in ((config.get("gate") or {}).get("tokenPatterns") or {}).items():
        try:
            text = re.sub(pattern, f"[bowline left out {name} here]", text)
        except re.error:
            continue
    return text


def body_of(text, config):
    """What a kept file holds below its front matter: the text with line feeds only, ending in one."""
    text = without_tokens(text.replace("\r\n", "\n").replace("\r", "\n"), config)
    return text.rstrip("\n") + "\n"


def digest(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def title_of(text, fallback):
    """The plan's first heading, without a leading "Plan:", or fallback when it has none."""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            words = re.sub(r"^(?:the\s+)?plan\s*[:\-]\s*", "", line.lstrip("#").strip(), flags=re.IGNORECASE)
            if words:
                return words
    return fallback


def slug(words, length=60):
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")[:length].rstrip("-")


def one_line(value):
    return " ".join(str(value).split())


def front_matter(fields):
    lines = ["---"] + [f"{key}: {one_line(value)}" for key, value in fields if value not in (None, "")]
    return "\n".join(lines + ["---"]) + "\n\n"


def split_kept(text):
    """A kept file's front matter as a list of (key, value) and its body; ([], text) when it has none."""
    if not text.startswith("---\n"):
        return [], text
    end = text.find("\n---\n", 3)
    if end < 0:
        return [], text
    fields = []
    for line in text[4:end].split("\n"):
        key, colon, value = line.partition(":")
        if colon:
            fields.append((key.strip(), value.strip()))
    body = text[end + 5:]
    return fields, body[1:] if body.startswith("\n") else body


def now():
    return datetime.datetime.now().astimezone()


def when(moment):
    return moment.replace(microsecond=0).isoformat()


def read_file(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as handle:
        return handle.read()


def write_new(folder, base, text):
    """Writes a new file named base.md in folder, or base-2.md and on when that is taken, and returns its path."""
    os.makedirs(folder, exist_ok=True)
    number = 1
    while True:
        path = os.path.join(folder, (base if number == 1 else f"{base}-{number}") + ".md")
        try:
            with open(path, "x", encoding="utf-8", newline="") as handle:
                handle.write(text)
            return path
        except FileExistsError:
            number += 1


def write_over(path, text):
    """Replaces a file's text in one step, so that a backup that runs at that moment never reads half of it."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".bowline-new"
    with open(temp, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    common.replace_file(temp, path)


def branch_at(folder):
    if not folder or not os.path.isdir(folder):
        return ""
    return common.run_git(["-C", folder, "rev-parse", "--abbrev-ref", "HEAD"], check=False).strip()


# ---------------------------------------------------------------------------------------------------------------
# What the hooks remember of a session, so that a plan shown twice is kept once and an approval finds its plan


def state_path(session):
    return os.path.join(common.config_dir(), "bowline", "plans", re.sub(r"[^A-Za-z0-9-]", "-", str(session))[:80] + ".json")


def read_state(session):
    try:
        with open(state_path(session), encoding="utf-8") as handle:
            state = json.load(handle)
    except (OSError, ValueError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    state.setdefault("shown", [])
    state.setdefault("written", {})
    return state


def write_state(session, state, config):
    path = state_path(session)
    if not os.path.exists(path):
        forget_old_states(os.path.dirname(path), settings(config).get("stateDays") or 60)
    write_over(path, json.dumps(state, indent=1) + "\n")


def forget_old_states(folder, days):
    """Removes what the hooks remembered of sessions that last kept something more than days ago."""
    cutoff = now().timestamp() - days * 86400
    for path in glob.glob(os.path.join(folder, "*.json")):
        try:
            if os.path.getmtime(path) < cutoff:
                os.remove(path)
        except OSError:
            pass


# ---------------------------------------------------------------------------------------------------------------
# Keeping


def plan_text(text, fields, config, kept_by):
    return front_matter([("kind", "plan")] + fields + [("kept-by", kept_by)]) + body_of(text, config)


def keep_plan(place, text, fields, moment, config, kept_by="bowline plans"):
    """Writes a plan into place/plans, named by its time and its title, and returns the path."""
    fallback = os.path.splitext(os.path.basename(dict(fields).get("plan-file") or ""))[0] or "plan"
    name = moment.strftime("%Y-%m-%d-%H%M") + "-" + (slug(title_of(text, fallback)) or "plan")
    return write_new(os.path.join(place, "plans"), name, plan_text(text, fields, config, kept_by))


def mark_approved(path, moment):
    """Marks a kept plan approved, in place: its status, and the time of the approval below it."""
    fields, body = split_kept(read_file(path))
    if dict(fields).get("status") == "approved":
        return
    out = [(key, "approved" if key == "status" else value) for key, value in fields if key != "approved"]
    keys = [key for key, _ in out]
    at = keys.index("shown") + 1 if "shown" in keys else keys.index("status") + 1 if "status" in keys else len(out)
    out.insert(at, ("approved", when(moment)))
    write_over(path, front_matter(out) + body)


def plan_shown(facts, config, moment, approved):
    """shown and approved: keeps the plan the hook's input gives, or marks the one kept when it was shown."""
    tool = facts.get("tool_input") if isinstance(facts.get("tool_input"), dict) else {}
    answer = facts.get("tool_response") if isinstance(facts.get("tool_response"), dict) else {}
    plan_file = answer.get("filePath") or tool.get("planFilePath") or ""
    text = answer.get("plan") or tool.get("plan") or ""
    if not text and plan_file and os.path.isfile(plan_file):
        text = read_file(plan_file)
    if not text.strip():
        return None
    session = facts.get("session_id") or "unknown"
    state = read_state(session)
    sha = digest(body_of(text, config))
    for entry in state["shown"]:
        if entry.get("sha") == sha and os.path.isfile(entry.get("file") or ""):
            if approved:
                mark_approved(entry["file"], moment)
            return entry["file"]
    folder = facts.get("cwd") or os.getcwd()
    fields = [("status", "approved" if approved else "shown"), ("shown", when(moment)),
              ("approved", when(moment) if approved else None), ("session", session), ("folder", folder),
              ("branch", branch_at(folder)), ("plan-file", plan_file)]
    path = keep_plan(place_at(folder, config), text, fields, moment, config)
    state["shown"].append({"sha": sha, "file": path})
    write_state(session, state, config)
    return path


def note_written(facts, config, moment):
    """written: keeps the last state of a markdown file Claude wrote in one of its temporary places."""
    tool = facts.get("tool_input") if isinstance(facts.get("tool_input"), dict) else {}
    path = tool.get("file_path")
    if not isinstance(path, str) or not os.path.isabs(path) or not path.lower().endswith(MARKDOWN):
        return None
    place = place_of(path)
    if place is None or not os.path.isfile(path):
        return None
    if os.path.getsize(path) > int(settings(config).get("scratchMaxBytes") or 1048576):
        return None
    session = facts.get("session_id") or "unknown"
    folder = facts.get("cwd") or os.getcwd()
    state = read_state(session)
    key = os.path.normcase(os.path.realpath(path))
    kept = state["written"].get(key)
    kind = "draft of a plan" if is_plans_folder(place) else "note"
    fields = [("kind", kind), ("file", path), ("written", when(moment)), ("session", session), ("folder", folder),
              ("kept-by", "bowline plans")]
    text = front_matter(fields) + body_of(read_file(path), config)
    if kept and os.path.isfile(kept):
        write_over(kept, text)
        return kept
    name = moment.strftime("%Y-%m-%d") + "-" + str(session)[:8] + "-" + (slug(os.path.splitext(os.path.basename(path))[0]) or "note")
    kept = write_new(os.path.join(place_at(folder, config), "scratch"), name, text)
    state["written"][key] = kept
    write_state(session, state, config)
    return kept


# Each hook has 15 seconds in hooks.json; about half, as for bowline's other hooks.
HOOK_BUDGET_SECONDS = 7


def hook(command):
    """A hook's run: reads its input, keeps what it gives, prints nothing, and exits 0 whatever happens."""
    try:
        with common.budget(HOOK_BUDGET_SECONDS):
            facts = common.hook_facts()
            folder = facts.get("cwd") or os.getcwd()
            config = config_for(folder)
            chosen = settings(config)
            if not chosen.get("keep", True):
                return 0
            if command in ("shown", "approved") and facts.get("tool_name") == PLAN_TOOL:
                plan_shown(facts, config, now(), command == "approved")
            elif command == "written" and chosen.get("scratch", True):
                note_written(facts, config, now())
    except (Exception, common.OutOfTime):  # noqa: BLE001 - keeping a copy must never stop Claude or fail its tool
        pass
    return 0


# ---------------------------------------------------------------------------------------------------------------
# Rescue: the plans the transcripts still hold


def result_words(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


def plans_in(transcript):
    """Every plan a transcript shows through ExitPlanMode, as a dict with its time, session, folder, branch, file,
    text and what the person answered; and the plan files the transcript names. Only the lines that name the tool,
    one of its calls or a plan file are read as JSON, because a transcript can hold many megabytes."""
    found, files, waiting = [], set(), {}
    try:
        handle = open(transcript, encoding="utf-8", errors="replace")
    except OSError:
        return found, files
    with handle:
        for line in handle:
            if PLAN_TOOL not in line and "planFilePath" not in line and not any(key in line for key in waiting):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            for match in re.finditer(r'"planFilePath"\s*:\s*"((?:[^"\\]|\\.)*)"', line):
                try:
                    files.add(json.loads('"' + match.group(1) + '"'))
                except ValueError:
                    pass
            content = (record.get("message") or {}).get("content") if isinstance(record.get("message"), dict) else None
            for part in content if isinstance(content, list) else []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("name") == PLAN_TOOL:
                    given = part.get("input") if isinstance(part.get("input"), dict) else {}
                    if not (given.get("plan") or "").strip():
                        continue
                    entry = {"time": record.get("timestamp"), "session": record.get("sessionId"),
                             "folder": record.get("cwd"), "branch": record.get("gitBranch"),
                             "file": given.get("planFilePath"), "text": given["plan"], "status": "shown"}
                    found.append(entry)
                    if part.get("id"):
                        waiting[part["id"]] = entry
                elif part.get("type") == "tool_result" and part.get("tool_use_id") in waiting:
                    entry = waiting.pop(part["tool_use_id"])
                    approved = not part.get("is_error") and result_words(part.get("content")).startswith(APPROVED_WORDS)
                    entry["status"] = "approved" if approved else "sent back"
    return found, files


def moment_of(stamp_text, fallback):
    try:
        return datetime.datetime.fromisoformat(str(stamp_text).replace("Z", "+00:00")).astimezone()
    except ValueError:
        return fallback


def kept_digests(place):
    """The digests of the plans a place keeps, from their bodies, so that a rescue never keeps one twice."""
    digests = set()
    for path in glob.glob(os.path.join(place, "plans", "*.md")):
        try:
            digests.add(digest(split_kept(read_file(path))[1]))
        except OSError:
            pass
    return digests


def same_project(name, own_names):
    fold = (lambda text: text.lower()) if os.name == "nt" else (lambda text: text)
    name = fold(name)
    return any(name == fold(own) or name.startswith(fold(own) + WORKTREE_PART) for own in own_names)


def project_names(checkout):
    """The project folder names of a repository: its main checkout's and each worktree's that git still lists."""
    names = [common.project_folder_name(checkout)]
    if common.repo_root(checkout):
        for line in common.run_git(["-C", checkout, "worktree", "list", "--porcelain"], check=False).splitlines():
            if line.startswith("worktree "):
                names.append(common.project_folder_name(os.path.normpath(line[len("worktree "):])))
    return names


class Rescue:
    def __init__(self, dry_run):
        self.dry_run = dry_run
        self.kept, self.already, self.transcripts = [], 0, 0
        self.digests = {}
        self.files = set()                      # the plan files read already: several transcripts name one

    def keep(self, place, text, fields, moment, config):
        known = self.digests.setdefault(place, kept_digests(place))
        sha = digest(body_of(text, config))
        if sha in known:
            self.already += 1
            return
        known.add(sha)
        path = None if self.dry_run else keep_plan(place, text, fields, moment, config, "bowline plans rescue")
        self.kept.append((place, title_of(text, "a plan without a title"), dict(fields).get("status"), path))


def project_of(name, entries, own_place, config):
    """Where a transcript's plans go with --all: the place of the main checkout of the folder it worked in, when that
    folder is still here, else the place named by its project folder, a worktree's being its repository's."""
    if own_place:
        return own_place, config
    for entry in entries:
        folder = entry.get("folder")
        if folder and os.path.isdir(folder):
            chosen = config_for(folder)
            return place_at(folder, chosen), chosen
    return place_for(name.split(WORKTREE_PART)[0], config), config


def rescue(checkout, everything, dry_run, config):
    projects = os.path.join(common.config_dir(), "projects")
    try:
        names = sorted(n for n in os.listdir(projects) if os.path.isdir(os.path.join(projects, n)))
    except OSError:
        names = []
    own_place = None if everything else place_at(checkout, config)
    if not everything:
        own = project_names(checkout)
        names = [n for n in names if same_project(n, own)]
    work = Rescue(dry_run)
    for name in names:
        for transcript in sorted(glob.glob(os.path.join(projects, name, "*.jsonl"))):
            found, files = plans_in(transcript)
            work.transcripts += 1
            if not found and not files:
                continue
            place, chosen = project_of(name, found, own_place, config)
            for entry in found:
                moment = moment_of(entry["time"], now())
                fields = [("status", entry["status"]), ("shown", when(moment)), ("session", entry["session"]),
                          ("folder", entry["folder"]), ("branch", entry["branch"]), ("plan-file", entry["file"])]
                work.keep(place, entry["text"], fields, moment, chosen)
            for path in sorted(files):
                if os.path.normcase(path) not in work.files and os.path.isfile(path):
                    work.files.add(os.path.normcase(path))
                    moment = datetime.datetime.fromtimestamp(os.path.getmtime(path)).astimezone()
                    fields = [("status", "as left in the plans folder"), ("written", when(moment)), ("plan-file", path)]
                    work.keep(place, read_file(path), fields, moment, chosen)
    return work


# ---------------------------------------------------------------------------------------------------------------
# The commands a person runs


def show_status(checkout, config):
    place = place_at(checkout, config)
    plans = glob.glob(os.path.join(place, "plans", "*.md"))
    notes = glob.glob(os.path.join(place, "scratch", "*.md"))
    on = settings(config).get("keep", True)
    print(f"bowline plans: the plans and notes of {checkout} are kept in {place}"
          + ("." if on else ", but plans.keep is false here, so nothing new is kept."))
    print(f"  {common.count(len(plans), 'plan', 'plans')} in plans/, {common.count(len(notes), 'note', 'notes')} in scratch/.")
    print("  `bowline plans rescue --dry-run` lists the plans the transcripts still hold that are not kept yet.")
    return 0


def show_rescue(work, everything):
    verb = "would keep" if work.dry_run else "kept"
    where = "every project on this machine" if everything else "this repository"
    print(f"bowline plans rescue: read {common.count(work.transcripts, 'transcript', 'transcripts')} of {where}; "
          f"{verb} {common.count(len(work.kept), 'plan', 'plans')}, and {work.already} "
          f"{'was' if work.already == 1 else 'were'} kept already.")
    for place, title, status, path in work.kept:
        print(f"  {status}: {title}")
        print(f"      {path or os.path.join(place, 'plans')}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Keeps every plan Claude shows and the notes it writes for itself.")
    parser.add_argument("--repo", help="a path inside the repository (default: the current folder)")
    commands = parser.add_subparsers(dest="command")
    save = commands.add_parser("rescue", help="keep the plans the transcripts still hold")
    save.add_argument("--repo", dest="repo_in", help="a path inside the repository (default: the current folder)")
    save.add_argument("--all", action="store_true", help="every project on this machine, each into its own place")
    save.add_argument("--dry-run", action="store_true", help="say what would be kept and write nothing")
    for name, words in (("shown", "keep the plan ExitPlanMode shows (a PreToolUse hook)"),
                        ("approved", "mark the kept plan approved (a PostToolUse hook on ExitPlanMode)"),
                        ("written", "keep a markdown file Claude wrote in its temp or plans folder (a PostToolUse hook)")):
        one = commands.add_parser(name, help=words)
        one.add_argument("--hook", action="store_true", help="read the hook's JSON on standard input; never fail")
    options = parser.parse_args(argv)
    if options.command in ("shown", "approved", "written"):
        return hook(options.command) if options.hook else 0
    start = getattr(options, "repo_in", None) or options.repo or os.getcwd()
    checkout = common.main_checkout(start)
    config = config_for(start)
    if options.command == "rescue":
        return show_rescue(rescue(checkout, options.all, options.dry_run, config), options.all)
    return show_status(checkout, config)


if __name__ == "__main__":
    sys.exit(main())
