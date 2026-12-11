"""What bowline's scripts share: where the repository and Claude Code's folders are, the configuration, and how a finding
is printed. Standard library only; Python 3.8 or later; Windows, Linux and macOS alike."""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

# When this run began, as close to Python's own start as a module can see it; a hook's budget is counted from here.
STARTED = time.monotonic()
STARTED_AT = time.time()
# What a hook's run notes of itself for the record of the hooks' own time (hooktimes.py): the repository it found
# first, the session and event its input named, the seconds of its slow parts, and whether its budget ran out.
RUN = {"repo": None, "session": None, "event": None, "parts": {}, "cut": False}
_RUN_LOCK = threading.Lock()
# The parts that have begun and not ended, as [name, when]: a hook stopped near its limit is stopped inside one.
_OPEN_PARTS = []


def note_hook(facts):
    """Notes the session and the event a hook's input names, for the record of the hooks' own time; never more."""
    if isinstance(facts, dict):
        RUN["session"] = RUN["session"] or (str(facts.get("session_id")) if facts.get("session_id") else None)
        RUN["event"] = RUN["event"] or (str(facts.get("hook_event_name")) if facts.get("hook_event_name") else None)
    return facts


def note_repo(folder):
    """Notes the first repository or folder of repositories a run finds, for the record of the hooks' own time."""
    if folder and not RUN["repo"]:
        RUN["repo"] = os.path.normpath(folder)


class part:
    """Adds the seconds of what runs inside the with block to the run's part of that name, for the record."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.entry = (self.name, time.monotonic())
        with _RUN_LOCK:
            _OPEN_PARTS.append(self.entry)
        return self

    def __exit__(self, *problem):
        with _RUN_LOCK:
            _OPEN_PARTS.remove(self.entry)
            RUN["parts"][self.name] = RUN["parts"].get(self.name, 0.0) + time.monotonic() - self.entry[1]
        return False


def parts_so_far():
    """The seconds of each part of the run, the parts still going on included up to this moment."""
    with _RUN_LOCK:
        parts = dict(RUN["parts"])
        for name, began in _OPEN_PARTS:
            parts[name] = parts.get(name, 0.0) + time.monotonic() - began
    return parts


PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = ".claude/bowline.json"
# Claude Code reads both of these as the project's instructions, whole, at a session's start (docs/facts.md).
ROOT_CLAUDE_MD = ("CLAUDE.md", ".claude/CLAUDE.md")


def is_root_claude_md(path):
    """Whether a CLAUDE.md, by its path relative to the repository or the folder, is a root file: one of the two places
    Claude Code reads whole at a session's start and again after a compaction, never cut on demand like a nested one."""
    return path.replace("\\", "/") in ROOT_CLAUDE_MD


def root_claude_md(root):
    """The root CLAUDE.md files that exist under a repository or a folder, by their path relative to it."""
    return [path for path in ROOT_CLAUDE_MD if os.path.isfile(os.path.join(root, path))]


# A hook's own time. Claude Code cancels a hook that runs past the timeout hooks.json gives it, ends its process and
# every process it started, and drops everything it printed. On the first user's machine, whose repositories are on a
# USB hard disk, the hooks after a reply, at a session's start and before an edit did so about 150 times between
# 2026-11-20 and 2026-12-06, each time a git command or a walk of folders waited on the disk. A hook that sets a budget
# ends its own work first: once the budget is spent, a git command still running is stopped, a walk of folders stops,
# and OutOfTime goes up to the hook, which says nothing more and leaves its records as they were, so that its next run
# does the work. Without a budget, as in every command a person runs, nothing here changes anything.
_DEADLINE = [None]


class OutOfTime(BaseException):
    """The budget of the run is spent. A BaseException, so that the code that catches Exception to go on without one
    fact does not go on past the budget on an answer it never got. The record of the hooks' own time notes it."""

    def __init__(self, *args):
        super().__init__(*args)
        RUN["cut"] = True


class budget:
    """Sets the run's budget for what runs inside the with block, counted from started (common.STARTED by default),
    and clears it at the end, so that a test that calls a hook in-process leaves no budget behind it."""

    def __init__(self, seconds, started=None):
        self.deadline = (STARTED if started is None else started) + seconds

    def __enter__(self):
        _DEADLINE[0] = self.deadline
        return self

    def __exit__(self, *problem):
        _DEADLINE[0] = None
        return False


def time_left():
    """The seconds of the budget that are left, or None when the run has no budget."""
    return None if _DEADLINE[0] is None else _DEADLINE[0] - time.monotonic()


def check_time():
    """Raises OutOfTime when the run's budget is spent; nothing when it has none."""
    left = time_left()
    if left is not None and left <= 0:
        raise OutOfTime()


def timeout_for(limit=None):
    """The timeout for a program started now: the budget's time left, or limit when it comes sooner or the run has no
    budget (None waits as long as the program takes). Raises OutOfTime when the budget is spent already."""
    left = time_left()
    if left is None:
        return limit
    if left <= 0:
        raise OutOfTime()
    return left if limit is None else min(limit, left)


def timed_out():
    """For a caller whose program was stopped by its timeout: raises OutOfTime when the budget stopped it, so that the
    caller never reads a stopped program's silence as its answer. Returns when the caller's own limit stopped it."""
    left = time_left()
    if left is not None and left <= 0.05:
        raise OutOfTime()


# What a hook says when its time is about to end, set by last_words: None when the hook ends with its work alone.
LAST_WORDS = [None]
# The lock files this run holds (crew.Lock), removed when a hook ends itself before its work does.
HELD = set()


class last_words:
    """For a hook that must end before Claude Code cancels it, whatever it waits on at that moment: say, a function
    that prints what the run has so far, or one that does nothing when what it has is printed already. A budget ends
    a hook between two steps of its work, and no step can be ended from inside: the reading of one large file, or one
    question to a busy disk, lasts as long as it lasts. So near the end of the hook's limit hooktimes.LastMoment calls
    say from a thread of its own, and then ends the process. A function that prints more than what stands in the
    output already must let only one caller print, since the run may reach its own end at the same moment."""

    def __init__(self, say):
        self.say = say

    def __enter__(self):
        LAST_WORDS[0] = self.say
        return self

    def __exit__(self, *problem):
        LAST_WORDS[0] = None
        return False


# Where Git for Windows keeps the real git, from the folder it is installed in: ucrt64 since its 2.56.0, mingw64 before,
# clangarm64 on an ARM machine and mingw32 on a 32-bit one. ucrt64 comes first, because Git for Windows can leave a
# program at the old place that only starts the new one. It promises that cmd/git.exe alone stays where it is, so the
# folder may change again: git is then started as it was before, and hooktimes.LastMoment still ends the hook in time.
REAL_GIT = ("ucrt64", "clangarm64", "mingw64", "mingw32")
_GIT_FOUND = {}


def git_program():
    """The git that a run starts. Without a budget it is "git", the one on the PATH. On Windows that is mostly a small
    program, <Git>/cmd/git.exe or <Git>/bin/git.exe, that sets up some of the environment, starts the real git and
    waits for it. A budget that ran out then stopped the small program alone: the real git went on reading the disk,
    and the hook waited for it, because it still held the pipe its output goes to. On 2026-12-10 a listing of the files
    ran 16.6 seconds in a hook whose budget is 10. So a run with a budget, which asks git only to read, starts the real
    one, which the timeout does stop and which needs one process less. A person's command, and whatever writes a commit
    or pushes, keeps the one on the PATH, because git's own hooks and its ssh may need that environment."""
    if os.name != "nt" or _DEADLINE[0] is None:
        return "git"
    path = os.environ.get("PATH") or ""
    if path not in _GIT_FOUND:
        found, top = shutil.which("git"), None
        if found:
            top = os.path.dirname(os.path.dirname(os.path.abspath(found)))
        real = [os.path.join(top, name, "bin", "git.exe") for name in REAL_GIT] if top else []
        _GIT_FOUND[path] = next((program for program in real if os.path.isfile(program)), "git")
    return _GIT_FOUND[path]


def run_git(args, cwd=None, check=True):
    """Runs git and returns its stdout as text. Exits with code 2 when git is missing or fails and check is set. Like
    every git a hook starts, it gets no standard input: while hook_facts still waits for the end of the hook's own, a
    program that inherits that pipe on Windows waits too, before it does anything, until the budget stops it."""
    try:
        result = subprocess.run([git_program(), *args], cwd=cwd, capture_output=True, check=False, stdin=subprocess.DEVNULL,
                                timeout=timeout_for())
    except subprocess.TimeoutExpired:
        raise OutOfTime()                   # only a budget gives this call a timeout
    except FileNotFoundError:
        print("bowline: git was not found on this machine.", file=sys.stderr)
        sys.exit(2)
    if check and result.returncode != 0:
        print("bowline: git failed: " + result.stderr.decode("utf-8", "replace").strip(), file=sys.stderr)
        sys.exit(2)
    return result.stdout.decode("utf-8", "replace")


def background_start():
    """The arguments to subprocess.Popen for a process that keeps running after the hook that starts it returns, and
    opens no window. On Windows it gets a console of its own that is never shown, and every git or Python it starts
    shares that console. DETACHED_PROCESS, used before, left it with no console at all, so Windows opened a new, visible
    console window for every console program it started, and each window took the focus from whatever the person was
    doing. Its own process group keeps a Ctrl+C meant for the session from reaching it. Elsewhere a new session does the
    same."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


# How long a file's replacement is tried again on Windows. A reader holds the file for milliseconds: the longest wait
# measured was 17 ms. Five seconds is far past that, and short enough for a hook that a reply waits on.
REPLACE_SECONDS = 5


def replace_file(temp, target, seconds=REPLACE_SECONDS):
    """Puts a file that was written beside its target in the target's place, in one step, so that a reader never sees
    half of it. On Windows that step is refused with "Access is denied" for as long as any other process has the
    target open: another session's hook that reads it, a test that polls it, a virus scanner that looks at a file
    just written. The reader is done within milliseconds, so the step is tried again until `seconds` have passed, and
    only then is the error raised. One refusal used to end the process that was writing: an autosplit worker stopped
    there and left its record saying "running" for good. Elsewhere an open file never stands in the way, so an error
    there is a real one and is raised at once."""
    deadline = time.monotonic() + seconds
    pause = 0.005
    while True:
        try:
            os.replace(temp, target)
            return
        except PermissionError:
            if os.name != "nt" or time.monotonic() >= deadline:
                raise
        time.sleep(pause)
        pause = min(pause * 2, 0.2)


def process_alive(pid):
    """Whether a process with this id exists on this machine now. A process of another user counts as existing. The id
    of a process that ended can be given to a new one, so True means only that some process has the id; False is
    certain. Nothing is started to find out: Windows is asked through kernel32, and elsewhere signal 0 is sent, which
    reaches no process. On Windows os.kill() is never used for this, because there it ends the process."""
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5                  # access is denied: it exists, and is not ours to ask
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259                             # STILL_ACTIVE; an ended process keeps its exit code
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


# What a run learns about the folders' layout, kept for the rest of the run: which folder is a repository's top, and which
# repositories a folder holds. A doctor over a folder of N repositories asked both for each repository, and each answer
# rescanned the folder and started git, about N squared calls, minutes on a slow mount. A run of bowline is short and
# creates no repository, so an answer stays true for it; file listings are never kept, since a run writes files.
_LAYOUT = {}
_LAYOUT_LOCK = threading.Lock()


def _remembered(kind, path, compute):
    key = (kind, os.path.normcase(os.path.normpath(os.path.abspath(path))))
    with _LAYOUT_LOCK:
        if key in _LAYOUT:
            return _LAYOUT[key]
    value = compute()
    with _LAYOUT_LOCK:
        _LAYOUT.setdefault(key, value)
        return _LAYOUT[key]


def forget_layout():
    """Drops what the run learned about the folders' layout, for a caller that changes it."""
    with _LAYOUT_LOCK:
        _LAYOUT.clear()


def repo_root(start=None):
    """The repository's top folder for the given path, or None when it is not inside a git repository."""
    start = start or os.getcwd()

    def compute():
        try:
            result = subprocess.run([git_program(), "-C", start, "rev-parse", "--show-toplevel"], capture_output=True, stdin=subprocess.DEVNULL,
                                    timeout=timeout_for())
        except subprocess.TimeoutExpired:
            raise OutOfTime()               # only a budget gives this call a timeout
        if result.returncode != 0:
            return None
        root = os.path.normpath(result.stdout.decode("utf-8", "replace").strip())
        note_repo(root)
        return root
    return _remembered("root", start, compute)


def git_common_dir(root):
    """The git folder that every worktree of a repository shares, or None when git cannot say. A main checkout's .git
    folder is that folder, found without starting git. A worktree's .git is a file, so git is asked, once per run: the
    hook before a prompt asked it five times on every prompt, and every program it starts costs more on a busy machine."""
    dot = os.path.join(root, ".git")
    if os.path.isdir(dot):
        return os.path.normpath(dot)

    def compute():
        try:
            result = subprocess.run([git_program(), "-c", "core.quotepath=false", "-C", root, "rev-parse",
                                     "--path-format=absolute", "--git-common-dir"], stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=timeout_for(120))
        except subprocess.TimeoutExpired:
            timed_out()
            return None
        except OSError:
            return None
        out = result.stdout.decode("utf-8", "replace").strip() if result.returncode == 0 else ""
        return os.path.normpath(out) if out else None
    return _remembered("common", root, compute)


def child_repositories(folder):
    """The git repositories directly under a folder: every child that holds a .git entry (a folder, or a worktree's file)."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    return [os.path.normpath(os.path.join(folder, name)) for name in names
            if not name.startswith(".") and os.path.isdir(os.path.join(folder, name))
            and os.path.exists(os.path.join(folder, name, ".git"))]


def untracked_child_repositories(root):
    """The git repositories directly under a repository's top folder that the repository does not track: repositories
    kept side by side inside one that holds only what they share. A submodule is tracked, so it is not one of them.
    One git call for all of them: the tracked paths under any child, by their first part."""
    children = child_repositories(root)
    if not children:
        return []
    names = [os.path.basename(child) for child in children]
    out = run_git(["-C", root, "ls-files", "-z", "--", *names], check=False)
    tracked = {path.replace("\\", "/").split("/")[0] for path in out.split("\0") if path}
    return [child for child, name in zip(children, names) if name not in tracked]


def count(number, one, many):
    """A number with its noun: 1 repository, 2 repositories."""
    return f"{number} {one if number == 1 else many}"


def names(items, verbose=False, limit=10):
    """A list of names as a reader takes it in: all of them up to the limit, else the first ones and how many more, so
    a folder of a hundred repositories is one line, not a page. verbose lists every one."""
    items = list(items)
    if verbose or len(items) <= limit:
        return ", ".join(items)
    return ", ".join(items[:limit]) + f" and {len(items) - limit} more"


def is_repository(folder):
    """Whether a folder is the top folder of a git repository."""
    return folder is not None and repo_root(folder) == os.path.normpath(os.path.abspath(folder))


def roots_for(start=None):
    """Where bowline works from a path, as (folder of repositories or None, repository roots). A folder of repositories
    holds repositories side by side, as with services cloned next to one another: either a plain folder, or a git
    repository of its own that holds what they share and does not track them. From one: (the folder, their roots).
    Inside any other repository: (None, [its root]). Anywhere else: (None, []). Worked out once per run and path."""
    workspace, roots = _remembered("roots", start or os.getcwd(), lambda: _roots_for(start))
    return workspace, list(roots)


def _roots_for(start):
    root = repo_root(start)
    if root:
        children = untracked_child_repositories(root)
        return (root, children) if children else (None, [root])
    folder = os.path.normpath(os.path.abspath(start or os.getcwd()))
    repos = child_repositories(folder)
    if repos:
        note_repo(folder)
    return (folder if repos else None), repos


def folder_of(root):
    """The folder of repositories a repository sits in directly, or None when it sits in none."""
    root = os.path.normpath(root)
    parent = os.path.dirname(root)
    if not parent or parent == root:
        return None
    workspace, roots = roots_for(parent)
    return workspace if workspace and root in roots else None


def writes_allowed(root):
    """Whether bowline may write into this repository. Always, unless it sits in a folder of repositories whose own
    .claude/bowline.json sets writeToRepositories to false, or to a list of names that leaves it out. A repository's own
    file cannot change this: the choice is the folder's, made by the person who works from it."""
    folder = folder_of(root)
    if folder is None:
        return True
    return allowed_by(load_config(folder).get("writeToRepositories", True), root)


def allowed_by(setting, root):
    """What a writeToRepositories value says about one repository: true, false, or a list of the names allowed."""
    if isinstance(setting, list):
        return os.path.basename(os.path.normpath(root)) in setting
    return bool(setting)


def left_alone(root, name=None):
    """Why bowline writes nothing into this repository, in one sentence, for every message that says so. name stands in
    for the repository's own when one sentence speaks for several (the doctor's grouped findings)."""
    name = name or os.path.basename(os.path.normpath(root))
    setting = load_config(folder_of(root) or root).get("writeToRepositories", True)
    if isinstance(setting, list):
        return (f"bowline leaves {name} untouched: the folder's {CONFIG_FILE} lists in writeToRepositories the "
                f"repositories bowline may write to, and {name} is not one of them")
    return f"bowline leaves {name} untouched: the folder's {CONFIG_FILE} sets writeToRepositories to false"


def left_alone_fix(root, name=None):
    """What a person can do about a finding in a repository bowline leaves untouched."""
    name = name or os.path.basename(os.path.normpath(root))
    return (f"{left_alone(root, name)}. Ask the repository's owners to change it, or put what this folder needs about {name} "
            f"in the folder's .claude/rules/{name}/, with paths: [\"{name}/**\"] in each rule's front matter.")


def main_checkout(start=None):
    """The repository's main checkout, even from a worktree: Claude Code keys the memory folder on it. Outside a
    repository, the folder itself: Claude Code keys the memory of a session started there on that folder."""
    root = repo_root(start)
    if root is None:
        return os.path.normpath(os.path.abspath(start or os.getcwd()))
    common = git_common_dir(root)               # asked of git once per run, and not at all from a main checkout
    if common and os.path.basename(common) == ".git":
        return os.path.dirname(common)
    return root


def config_dir():
    """Claude Code's configuration folder: CLAUDE_CONFIG_DIR, or ~/.claude."""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def project_folder_name(checkout):
    """Claude Code's name for a project's folder: the checkout's path with every character other than a letter or a digit
    replaced by a dash. Observed, not documented; the doctor says so when the folder is missing."""
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.normpath(checkout))


def project_folder(checkout):
    return os.path.join(config_dir(), "projects", project_folder_name(checkout))


def memory_folder(checkout):
    return os.path.join(project_folder(checkout), "memory")


def expand_path(path):
    """Expands ~ and environment variables, so the configuration can name a file under the home folder."""
    return os.path.expandvars(os.path.expanduser(path))


def deep_merge(base, over):
    out = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def defaults_path():
    """defaults.json beside the plugin, or beside the scripts when they are a repository-local copy."""
    for folder in (PLUGIN_ROOT, os.path.dirname(os.path.abspath(__file__))):
        path = os.path.join(folder, "defaults.json")
        if os.path.isfile(path):
            return path
    print("bowline: defaults.json was not found beside the scripts.", file=sys.stderr)
    sys.exit(2)


def hook_facts(wait=0.5):
    """What a hook's JSON on standard input says, or {} when there is none within a moment. Read from the descriptor in
    a thread of its own, so that a standard input nobody closes cannot hold a session's start or a compaction."""
    box = []

    def read():
        try:
            data = b""
            while True:
                piece = os.read(0, 65536)
                if not piece:
                    break
                data += piece
            box.append(json.loads(data.decode("utf-8", "replace")))
        except Exception:  # noqa: BLE001 - no JSON, no facts
            pass

    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
    except Exception:  # noqa: BLE001
        return {}
    thread = threading.Thread(target=read, daemon=True)
    thread.start()
    thread.join(wait)
    return note_hook(box[0] if box and isinstance(box[0], dict) else {})


def load_config(root):
    """The plugin's defaults, with the repository's .claude/bowline.json laid over them when it exists. A repository that
    sits in a folder of repositories gets that folder's .claude/bowline.json laid in between, as the layer they share."""
    with open(defaults_path(), encoding="utf-8") as handle:
        config = json.load(handle)
    if not root:
        return config
    layers = []
    parent = os.path.dirname(os.path.normpath(root))
    if parent and parent != os.path.normpath(root) and os.path.isfile(os.path.join(parent, CONFIG_FILE)) and folder_of(root):
        layers.append(os.path.join(parent, CONFIG_FILE))
    layers.append(os.path.join(root, CONFIG_FILE))
    for path in layers:
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as handle:
                try:
                    config = deep_merge(config, json.load(handle))
                except json.JSONDecodeError as problem:
                    print(f"bowline: {path} is not valid JSON ({problem}); using what is below it.", file=sys.stderr)
    return config


def tracked_files(root, pattern):
    """Files matching the pattern that git tracks or would add: committed, staged and untracked, ignored ones left out.
    In a folder that is not a repository, the files on disk under it, leaving out its child repositories (each is
    measured on its own), .git folders and node_modules."""
    if repo_root(root) is None:
        return walk_files(root, pattern)
    out = run_git(["-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", pattern])
    return sorted({p for p in out.split("\0") if p})


def listed_files(root):
    """Every file under a repository that git tracks or would add (committed, staged and untracked, ignored ones left
    out), or under a folder that is not one every file on disk but its child repositories': one listing, which a caller
    filters with matching(), so measuring a repository asks git once rather than once per pattern."""
    with part("listing"):
        if repo_root(root) is None:
            return walk_files(root, ".")
        out = run_git(["-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
        return sorted({p for p in out.split("\0") if p})


def matching(files, pattern):
    """The paths of a listing that a git-style pattern matches, as tracked_files would give them: '*' crosses folders."""
    return [path for path in files if pattern == "." or fnmatch.fnmatchcase(path, pattern)]


def walk_files(root, pattern):
    """The files under a folder whose path, relative to it, matches a git-style pattern ('.' means every file); child
    repositories, .git folders and node_modules are not entered."""
    found = []
    for folder, dirs, files in os.walk(root):
        check_time()                            # a hook's budget ends a walk of a large folder between two folders
        dirs[:] = sorted(d for d in dirs if d not in (".git", "node_modules") and not os.path.exists(os.path.join(folder, d, ".git")))
        rel_folder = os.path.relpath(folder, root).replace("\\", "/")
        for name in files:
            rel = name if rel_folder == "." else rel_folder + "/" + name
            if pattern == "." or fnmatch.fnmatchcase(rel, pattern):
                found.append(rel)
    return sorted(found)


def read_text(path):
    check_time()                                # a file read on a busy disk can wait as long as a git command
    with open(path, encoding="utf-8", errors="replace", newline="") as handle:
        return handle.read()


def count_lines(text):
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


# A commit as a note names it: 7 to 40 lowercase hexadecimal digits, standing alone. A hyphen, an underscore or a slash
# next to it means part of a longer id or of a path, such as a session's UUID or a job's folder, so it does not count.
COMMIT = re.compile(r"(?<![0-9A-Za-z_/\\-])[0-9a-f]{7,40}(?![0-9A-Za-z_/\\-])")


def commits_named(text):
    """The distinct commits a memory note names in its body. The front matter is skipped: it holds ids, not commits.
    A run of hex digits counts only with a letter and a digit in it, so a plain number or a word is never a commit."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    return {found for found in COMMIT.findall(text) if re.search(r"[a-f]", found) and re.search(r"[0-9]", found)}


def accepted_characters(values):
    """The configuration's accepted characters, given as the characters themselves or as U+XXXX."""
    out = set()
    for value in values or []:
        text = str(value)
        if re.fullmatch(r"U\+[0-9A-Fa-f]{4,6}", text):
            out.add(int(text[2:], 16))
        else:
            for ch in text:
                out.add(ord(ch))
    return out


class Finding:
    """One thing the doctor or a check found: what it is, why it matters, what to do. level is problem, warning or note."""

    def __init__(self, level, what, why, fix=None, many=None):
        self.level = level
        self.what = what
        self.why = why
        self.fix = fix
        # How the finding reads for several repositories at once, with {count}: "{count} repositories have no root
        # CLAUDE.md." The doctor groups identical findings in a folder of repositories; without one it says "In N
        # repositories: <what>".
        self.many = many
        self.where = None       # the repository's name, in a folder of repositories (doctor.label)
        self.bare = what        # what it found, without the repository's name in front
        self.fix_many = None    # the fix with <repository> for the name, when the fix names the repository
        self.names = None       # for a grouped finding: the repositories it is found in, as a reader takes them in
        self.topic = None       # "links" for a link inside a worktree, which a session's start gives on its own line
        # For a finding that holds several things of one kind, each thing's own words: the reminders during a session
        # (doctor --watch) then speak when one of them is new, and stay quiet when one of them is gone.
        self.keys = None

    def lines(self):
        head = {"problem": "PROBLEM", "warning": "WARNING", "note": "NOTE"}[self.level]
        out = [f"{head}  {self.what}"]
        if self.names:
            out.append(f"         in: {self.names}")
        out.append(f"         why: {self.why}")
        if self.fix:
            out.append(f"         fix: {self.fix}")
        return out


def print_findings(findings, prefix="bowline", counted=None):
    """Prints each finding and the totals; counted, when given, is the list the totals are taken from (the findings one
    by one when those printed are grouped), so the totals and the exit code never depend on the grouping."""
    for finding in findings:
        for line in finding.lines():
            print(line)
        print()
    counted = findings if counted is None else counted
    problems = sum(1 for f in counted if f.level == "problem")
    warnings = sum(1 for f in counted if f.level == "warning")
    notes = sum(1 for f in counted if f.level == "note")
    print(f"{prefix}: {problems} problem(s), {warnings} warning(s), {notes} note(s).")
    return problems
