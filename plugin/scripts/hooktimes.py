"""The record of the hooks' own time: one line per run of a bowline hook, on this machine, so that the next slow
stretch shows what was slow and what bowline had running beside it.

    python -I scripts/bowline.py hooks [--days <n>]      each hook's runs and times, and the slow stretches

Claude Code cancels a hook that runs past the timeout hooks.json gives it, and its transcripts keep a hook's time only
when the hook printed something or was cancelled. On the first user's machine the hooks ran past their limits 158
times in two weeks, and what made the machine busy could not be found from that record (plugin/docs/decisions.md,
2026-12-06). So every hook that bowline.py runs adds one line to <Claude Code's configuration folder>/bowline/
hooks.jsonl when it ends, whatever it did:

- at: when Python began, in UTC; hook: the command's words, such as "doctor --watch"; event: the hook's event;
- repo: the repository's or the folder's top folder, the first one the run found; session: the session's id, as
  Claude Code gave it to the hook, when the hook read it;
- seconds: the run's own time, from Python's first line to its end; node and python: the seconds node took to start
  and the seconds from node starting Python to Python's first line, which run.mjs passes as BOWLINE_NODE and
  BOWLINE_LAUNCHED; parts: the seconds of its slowest parts (the listing of a repository's files, the doctor's
  survey, a wait for the crew's lock, a wait for the worktrees to be measured);
- programs and git: how many programs it started and how many of them were git, and gitSeconds, how long those took;
- cut: whether its budget ran out (common.budget); exit: its exit code;
- beside: what bowline itself had running in that repository at the end, read from its own records: a measuring of
  the worktrees and how long ago it started, an autosplit worker, a check holding the turn.

Never a prompt, a reply, a file's content or another program's command line. The file stays on this machine and is
read only by `bowline hooks`. Lines older than KEEP_DAYS are dropped by the run that finds the first line older than a
day more than that. A repository's .claude/bowline.json turns the record off for its hooks with hookTimes.record
false.
"""

import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

KEEP_DAYS = 14
# A line is a few hundred bytes; a file past this size is trimmed whatever its first line says.
TRIM_BYTES = 16 * 1024 * 1024
# Two slow runs this close together belong to one stretch.
STRETCH_SECONDS = 300
# A lock for the trim, taken over when it is older than this.
LOCK_STALE_SECONDS = 60
HOOK_MODES = ("--hook", "--watch", "--pending", "--brief")

_PROGRAMS = {"programs": 0, "git": 0, "gitSeconds": 0.0}
_PROGRAMS_LOCK = threading.Lock()


def record_path():
    return os.path.join(common.config_dir(), "bowline", "hooks.jsonl")


def is_hook(name, words):
    """Whether bowline.py runs a hook: every hook in hooks.json passes --hook, but the doctor's, which pass the mode."""
    return any(word in HOOK_MODES for word in words) if name in ("doctor",) else "--hook" in words


def watch_programs():
    """Counts every program the run starts with subprocess.run, and how long the git ones took. Done here, around
    subprocess.run itself, so that every module's own helper for git is counted without a change of its own."""
    original = subprocess.run
    if getattr(original, "_bowline_counted", False):
        return

    def counted(command, *args, **kwargs):
        began = time.monotonic()
        try:
            return original(command, *args, **kwargs)
        finally:
            words = command if isinstance(command, (list, tuple)) else [command]
            program = os.path.basename(str(words[0] if words else "")).lower()
            with _PROGRAMS_LOCK:
                _PROGRAMS["programs"] += 1
                if program in ("git", "git.exe"):
                    _PROGRAMS["git"] += 1
                    _PROGRAMS["gitSeconds"] += time.monotonic() - began
    counted._bowline_counted = True
    subprocess.run = counted


# A start the launcher passed that is older than this was passed to another process: a command started from a hook,
# or a test run started through the launcher, inherits the variable, and no Python takes two minutes to start.
LAUNCHED_SECONDS = 120


def started_seconds(name):
    """A start time the launcher passed in the environment, in milliseconds, as seconds, or None."""
    value = os.environ.get(name)
    try:
        return int(value) / 1000.0 if value else None
    except ValueError:
        return None


def known_common_dir(root):
    """The repository's shared git folder without starting git: a main checkout's .git folder, what this run already
    asked git, or what a worktree's .git file names. None when none of those says."""
    dot = os.path.join(root, ".git")
    if os.path.isdir(dot):
        return os.path.normpath(dot)
    try:
        with open(dot, encoding="utf-8") as handle:
            text = handle.read().strip()
    except OSError:
        return None
    if not text.startswith("gitdir:"):
        return None
    folder = os.path.dirname(os.path.normpath(os.path.join(root, text[len("gitdir:"):].strip())))
    return os.path.dirname(folder) if os.path.basename(folder) == "worktrees" else None


def background_work(root, now=None):
    """What bowline had running in a repository, from its own records only: a measuring of the worktrees that the check
    before an edit started, an autosplit worker, a check holding the turn. Words, never a command line."""
    now = time.time() if now is None else now
    common_dir = known_common_dir(root) if root else None
    if not common_dir:
        return []
    found = []
    folder = os.path.join(common_dir, "bowline")
    try:
        age = now - os.path.getmtime(os.path.join(folder, "crew", "changed.measuring"))
        if age < 300:                       # crew_edit.MEASURING_SECONDS: one older is taken for stopped
            found.append(f"a measuring of the worktrees, started {int(age)} seconds before")
    except OSError:
        pass
    try:
        names = sorted(os.listdir(os.path.join(folder, "crew")))
    except OSError:
        names = []
    for name in names:
        match = re.match(r"^turn(?:-(\d+|small))?\.json$", name)
        if not match:
            continue
        try:
            with open(os.path.join(folder, "crew", name), encoding="utf-8") as handle:
                turn = json.load(handle)
        except (OSError, ValueError):
            continue
        if isinstance(turn, dict) and common.process_alive(turn.get("pid")):
            found.append("a small check holding the turn" if match.group(1) == "small" else "a full check holding the turn")
    try:
        splits = sorted(os.listdir(os.path.join(folder, "autosplit")))
    except OSError:
        splits = []
    for name in splits:
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(folder, "autosplit", name), encoding="utf-8") as handle:
                state = json.load(handle)
        except (OSError, ValueError):
            continue
        if isinstance(state, dict) and (state.get("state") == "starting" or
                                        (state.get("state") == "running" and common.process_alive(state.get("pid")))):
            found.append(f"an autosplit worker on {state.get('file')}")
    return found


def wanted(root):
    """Whether this run's repository keeps the record: hookTimes.record, true unless its .claude/bowline.json says."""
    try:
        return (common.load_config(root).get("hookTimes") or {}).get("record", True) is not False
    except Exception:  # noqa: BLE001
        return True


def line_for(words, code, now=None):
    """The record's line for this run, as a dict."""
    now = time.time() if now is None else now
    run = common.RUN
    launched, node = started_seconds("BOWLINE_LAUNCHED"), started_seconds("BOWLINE_NODE")
    if launched is not None and not 0 <= common.STARTED_AT - launched <= LAUNCHED_SECONDS:
        launched = node = None              # passed to another process, not to this one
    parts = {name: round(seconds, 2) for name, seconds in sorted(run["parts"].items()) if seconds >= 0.05}
    with _PROGRAMS_LOCK:
        programs = dict(_PROGRAMS)
    return {
        "at": datetime.datetime.fromtimestamp(common.STARTED_AT, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hook": " ".join(words), "event": run.get("event"), "repo": run.get("repo"), "session": run.get("session"),
        "seconds": round(time.monotonic() - common.STARTED, 2),
        "node": round(node, 2) if node is not None else None,
        "python": round(max(0.0, common.STARTED_AT - launched), 2) if launched is not None else None,
        "parts": parts, "programs": programs["programs"], "git": programs["git"],
        "gitSeconds": round(programs["gitSeconds"], 2), "cut": bool(run.get("cut")),
        "exit": code if isinstance(code, int) else None,
        "beside": background_work(run.get("repo"), now),
    }


def write(words, code):
    """Adds this run's line to the record, and trims the record when its first line is old. Never raises: the record
    must cost a hook nothing but its few milliseconds."""
    try:
        root = common.RUN.get("repo")
        if root and not wanted(root):
            return
        path = record_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(line_for(words, code), separators=(",", ":")) + "\n")
        trim(path)
    except BaseException:  # noqa: BLE001 - a record that cannot be kept costs the hook nothing
        pass


def seconds_of(stamp):
    try:
        return datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def trim(path, now=None, keep_days=KEEP_DAYS):
    """Drops the lines older than keep_days, once the first line is older than a day more than that, or the file is
    past TRIM_BYTES. One run trims at a time, under a lock of its own; a line another hook adds while the file is
    rewritten may be lost, which happens at most once a day."""
    now = time.time() if now is None else now
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            first = handle.readline()
        size = os.path.getsize(path)
    except OSError:
        return False
    try:
        oldest = seconds_of(json.loads(first).get("at"))
    except (ValueError, AttributeError):
        oldest = None
    if size < TRIM_BYTES and oldest is not None and now - oldest <= (keep_days + 1) * 86400:
        return False
    lock = path + ".lock"
    try:
        if now - os.path.getmtime(lock) > LOCK_STALE_SECONDS:
            os.remove(lock)
    except OSError:
        pass
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except OSError:
        return False
    try:
        kept = [line for line in read(path) if (seconds_of(line.get("at")) or 0) >= now - keep_days * 86400]
        temp = path + ".tmp"
        with open(temp, "w", encoding="utf-8", newline="\n") as handle:
            for line in kept:
                handle.write(json.dumps(line, separators=(",", ":")) + "\n")
        common.replace_file(temp, path)
        return True
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


def read(path):
    """The record's lines as dicts, a line that is not whole left out."""
    lines = []
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for text in handle:
                try:
                    line = json.loads(text)
                except ValueError:
                    continue
                if isinstance(line, dict):
                    lines.append(line)
    except OSError:
        pass
    return lines


def limits():
    """The time limit hooks.json gives each hook, by the hook's words, such as {"doctor --watch": 20}."""
    found = {}
    try:
        with open(os.path.join(common.PLUGIN_ROOT, "hooks", "hooks.json"), encoding="utf-8") as handle:
            hooks = json.load(handle).get("hooks") or {}
    except (OSError, ValueError):
        return found
    for groups in hooks.values():
        for group in groups:
            for hook in group.get("hooks") or []:
                args = [str(arg) for arg in hook.get("args") or []]
                if args and args[0].endswith("run.mjs") and hook.get("timeout"):
                    found[" ".join(args[1:])] = hook["timeout"]
    return found


def hook_of(line):
    """A line's hook, in the words hooks.json gives after run.mjs, such as "doctor --watch" or "crew before-edit --hook"."""
    return str(line.get("hook") or "")


def total(line):
    """A run's time as Claude Code saw it, as near as the record knows: node's start, Python's, and its own."""
    return sum(value for value in (line.get("node"), line.get("python"), line.get("seconds")) if isinstance(value, (int, float)))


def slow(line, limit):
    return bool(line.get("cut")) or (limit is not None and total(line) > limit / 2)


def stretches(lines, limit_of):
    """The slow runs, grouped: a run within STRETCH_SECONDS of the one before joins its stretch."""
    groups = []
    for line in sorted((line for line in lines if slow(line, limit_of(line))), key=lambda line: line.get("at") or ""):
        at = seconds_of(line.get("at")) or 0
        if groups and at - groups[-1]["end"] <= STRETCH_SECONDS:
            groups[-1]["runs"].append(line)
            groups[-1]["end"] = max(groups[-1]["end"], at + total(line))
        else:
            groups.append({"start": at, "end": at + total(line), "runs": [line]})
    return groups


def clock(seconds):
    return datetime.datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M")


def report(days, now=None):
    """The record in words: each hook's runs, and the slow stretches with what bowline had running beside them."""
    now = time.time() if now is None else now
    path = record_path()
    lines = [line for line in read(path) if (seconds_of(line.get("at")) or 0) >= now - days * 86400]
    out = [f"bowline hooks: the hooks' own time on this machine over the last {common.count(days, 'day', 'days')}, "
           f"from {path}."]
    if not lines:
        out.append("No hook ran in that time, or the record is turned off (hookTimes.record).")
        return out
    table = limits()

    def limit_of(line):
        return table.get(hook_of(line))
    by_hook = {}
    for line in lines:
        by_hook.setdefault(hook_of(line), []).append(line)
    out.append("Each hook: its runs, the median and the slowest as Claude Code saw them (node, Python and its own "
               "work), and how many ran out of their budget.")
    for hook, runs in sorted(by_hook.items(), key=lambda item: -len(item[1])):
        times = [total(line) for line in runs]
        slowest = max(runs, key=total)
        cut = sum(1 for line in runs if line.get("cut"))
        limit = table.get(hook)
        out.append(f"  {hook}: {common.count(len(runs), 'run', 'runs')}, median {statistics.median(times):.1f} s, slowest {total(slowest):.1f} s "
                   f"({clock(seconds_of(slowest.get('at')) or 0)}, in {slowest.get('repo') or 'no repository'})"
                   + (f", of the {limit} seconds it may take" if limit else "") + (f"; {cut} ran out of their budget" if cut else ""))
    groups = stretches(lines, limit_of)
    if not groups:
        out.append("No run took more than half its limit.")
        return out
    out.append(f"Slow stretches: runs past half their limit, or out of their budget, within {STRETCH_SECONDS // 60} "
               "minutes of each other.")
    for group in groups:
        runs = group["runs"]
        hooks = {}
        for line in runs:
            hooks[hook_of(line)] = hooks.get(hook_of(line), 0) + 1
        repos = sorted({str(line.get("repo")) for line in runs if line.get("repo")})
        beside = sorted({f"{text} (in {line.get('repo')})" for line in runs for text in line.get("beside") or []})
        cut = sum(1 for line in runs if line.get("cut"))
        git = sum(line.get("gitSeconds") or 0 for line in runs)
        out.append(f"  {clock(group['start'])} to {clock(group['end'])[-5:]}: {common.count(len(runs), 'run', 'runs')} in "
                   f"{common.count(len(repos), 'place', 'places')} (" + ", ".join(f"{hook} {count}" for hook, count in
                                                                          sorted(hooks.items())) + ")"
                   + (f", {cut} out of their budget" if cut else "") + f"; git took {git:.1f} s of it.")
        out.append("      beside them: " + ("; ".join(beside) if beside else "nothing of bowline's own; what else ran "
                                            "on the machine is not recorded."))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="The hooks' own time on this machine, and the slow stretches.")
    parser.add_argument("--days", type=int, default=2, help="how many days back to read (default 2)")
    options = parser.parse_args(argv)
    for text in report(max(1, options.days)):
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
