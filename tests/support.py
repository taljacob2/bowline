"""What the tests share: a scratch git repository, a scratch Claude Code configuration folder, and the path to the
scripts. Every test writes only under the system's temp folder and removes it afterwards."""

import atexit
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugin", "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)


# The process id of a made-up session, for a test whose look lists the machine's real processes; add a small number
# for each further session. It is far above what Linux (4,194,304) and macOS (99,999) hand out, and Windows names no
# limit but gives small ids, so no real process stands in for the session. With 1000 to 1003, GitHub's macOS machine
# once had real processes of those ids, and the look printed their memory: 'done: "the done session" (20 MB), ...'.
NO_PROCESS = 2000000000


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def stamp_log(log, stamp):
    """Gives every entry of one of git's logs of a HEAD or a branch the time stamp, in seconds; a log that is not
    there is left alone."""
    if not os.path.exists(log):
        return
    with open(log, encoding="utf-8", newline="") as handle:
        lines = handle.read().split("\n")
    # An entry is "<old> <new> <who> <seconds> <zone>\t<message>"; the seconds are the second word from the end of the
    # part before the tab.
    for index, line in enumerate(lines):
        head, tab, message = line.partition("\t")
        words = head.split(" ")
        if len(words) >= 4 and words[-2].isdigit():
            words[-2] = str(int(stamp))
            lines[index] = " ".join(words) + tab + message
    with open(log, "w", encoding="utf-8", newline="") as handle:
        handle.write("\n".join(lines))


def age_git_folder(repo, tree, seconds):
    """Makes a worktree's own git folder look last written some seconds ago, as one nobody has worked in since: its
    index, its HEAD and the log of its HEAD are given that time, and so is every entry of the log, which bowline reads
    when the newest entry moved no commit (`git worktree add` ends the log with such an entry, "reset: moving to
    HEAD"). tree is the main checkout's path or a worktree's."""
    folder = os.path.join(repo, ".git") if os.path.normcase(tree) == os.path.normcase(repo) else \
        os.path.join(repo, ".git", "worktrees", os.path.basename(tree))
    stamp = time.time() - seconds
    stamp_log(os.path.join(folder, "logs", "HEAD"), stamp)
    for name in ("index", "HEAD", os.path.join("logs", "HEAD")):
        if os.path.exists(os.path.join(folder, name)):
            os.utime(os.path.join(folder, name), (stamp, stamp))


def wait_for_split(test, state_file, seconds=120):
    """Waits until autosplit's background worker has recorded how the split ended, and returns that record. The worker
    needs about a second with the stand-in for claude, so a wait of two minutes that runs out is a worker that stalled
    or died, never a slow machine. The test then fails with the record as it stands and the end of the worker's log,
    which is the only place where a worker that died says why."""
    deadline = time.time() + seconds
    state = None
    while time.time() < deadline:
        try:
            state = load_json(state_file)
            if state.get("state") in ("ready", "failed"):
                return state
        except (OSError, ValueError):
            pass
        time.sleep(0.2)
    log = os.path.splitext(state_file)[0] + ".log"
    try:
        with open(log, encoding="utf-8", errors="replace") as handle:
            said = handle.read()[-3000:]
    except OSError as problem:
        said = f"(the log could not be read: {problem})"
    test.fail(f"the worker recorded no end of the split within {seconds} seconds.\nIts record as it stands: "
              f"{json.dumps(state, indent=1)}\nThe end of its log, {log}:\n{said}")


def remove_tree(path, seconds=10):
    """Removes a folder with everything in it, and returns what refused: an empty list when the folder is gone.

    On Windows git writes its object files read-only, and Windows does not remove a read-only file, so a plain
    shutil.rmtree() stops at the first object of a scratch repository; with ignore_errors it stops in silence, and
    every test left its folder in the temp folder. Here a file or a folder that is refused is made writable and removed
    again. What still refuses after that is most often a file that a process the test started has not closed yet, which
    is a matter of moments, so the removal is tried again for a few seconds before it is reported."""
    refused = []

    def make_writable_and_retry(function, target, problem):
        # Python 3.12 and later pass the exception itself (onexc); earlier ones pass the three values of
        # sys.exc_info() (onerror). Only a refused removal is tried again: a folder that could not be listed is not
        # something a second try would change.
        if isinstance(problem, tuple):
            problem = problem[1]
        try:
            if function not in (os.unlink, os.remove, os.rmdir) or not isinstance(problem, PermissionError):
                raise problem
            os.chmod(target, stat.S_IWRITE)
            function(target)
        except OSError as still:
            refused.append(f"{target}: {still}")

    # onerror is deprecated since Python 3.12, which has onexc in its place; Python 3.8 to 3.11 know only onerror.
    handler = {"onexc" if sys.version_info >= (3, 12) else "onerror": make_writable_and_retry}
    deadline = time.time() + seconds
    while True:
        del refused[:]
        shutil.rmtree(path, **handler)
        if not os.path.lexists(path):
            return []
        if time.time() >= deadline:
            return list(refused) or [f"{path}: it is still there, and nothing said why"]
        time.sleep(0.2)


def assert_starts_hidden(test, kwargs):
    """Checks the arguments a process was started with in the background: it must open no window. On Windows that means
    a console of its own that is never shown, which every program it starts shares. It never means DETACHED_PROCESS,
    which leaves the process no console at all, so that every git it starts opens a window of its own. Elsewhere it
    means a session of its own."""
    if os.name == "nt":
        flags = kwargs.get("creationflags", 0)
        test.assertTrue(flags & subprocess.CREATE_NO_WINDOW, "a console of its own that is never shown")
        test.assertFalse(flags & subprocess.DETACHED_PROCESS, "never no console at all")
        test.assertTrue(flags & subprocess.CREATE_NEW_PROCESS_GROUP, "a process group of its own")
    else:
        test.assertTrue(kwargs.get("start_new_session"), "a session of its own")


def make_link(link, target):
    """A link to a folder, as a worktree's node_modules often is: a directory junction on Windows, which needs no
    administrator, and a symbolic link elsewhere."""
    link, target = os.path.normpath(link), os.path.normpath(target)        # mklink takes no forward slash
    os.makedirs(os.path.dirname(link), exist_ok=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", link, target], check=True, capture_output=True)
    else:
        os.symlink(target, link, target_is_directory=True)


def contents(folder):
    """Every file under a folder, by its path from the folder, with what it holds."""
    found = {}
    for top, _, files in os.walk(folder):
        for name in files:
            with open(os.path.join(top, name), encoding="utf-8") as handle:
                found[os.path.relpath(os.path.join(top, name), folder)] = handle.read()
    return found


def assert_lines_fit(test, text, width=100):
    """Checks that every line of a printout fits in width columns. The one line allowed to be longer holds a single
    word, such as a long path, which the crew keeps whole so that a person who copies it gets the path itself."""
    for line in text.splitlines():
        if len(line) > width:
            test.assertEqual(len(line.split()), 1, "a line over %d columns holds more than one word: %s" % (width, line))


# The day the one commit of the first repository says it was made: 2020-01-01, the same in every run. The repository
# is made once and copied, so a commit dated "now" would be seconds old for the first test and minutes old for the
# last, and a test that came to lean on its age would fail only on a slow machine. With a date long past, such a test
# fails everywhere, the first time it is run.
FIRST_COMMIT_DATE = "1577836800 +0000"
_first_repository = None


def first_repository():
    """The repository every test starts from, made by git the first time a test asks and removed when the run ends:
    one branch, main, and one committed file. A test gets a copy of it (copy_first_repository).

    Until 2026-12-11 every test made its own with six git commands. Counted on 2026-12-10, the suite started about
    8,500 git processes, 2,000 of them here, and starting a process costs Windows far more than Linux: about 7 ms
    against half a millisecond on one machine, and about 38 ms on GitHub's Windows runner, where the tests took 579
    seconds against 94 on Linux."""
    global _first_repository
    if _first_repository is None:
        root = os.path.realpath(tempfile.mkdtemp(prefix="bowline-test-first-"))
        repo = os.path.join(root, "repo")
        os.makedirs(repo)
        git(repo, "init", "-q", "-b", "main")
        git(repo, "config", "user.email", "t@example.invalid")
        git(repo, "config", "user.name", "Test")
        git(repo, "config", "core.autocrlf", "false")
        write(os.path.join(repo, "README.md"), "# A scratch repository\n")
        git(repo, "add", "README.md")
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True, capture_output=True,
                       env=dict(os.environ, GIT_AUTHOR_DATE=FIRST_COMMIT_DATE, GIT_COMMITTER_DATE=FIRST_COMMIT_DATE))
        _first_repository = repo
    return _first_repository


def remove_first_repository():
    """Removes the first repository's folder, and returns what refused; the next test that asks makes a new one."""
    global _first_repository
    if _first_repository is None:
        return []
    root, _first_repository = os.path.dirname(_first_repository), None
    return remove_tree(root)


# Registered here and not where the folder is made: a test that stands in for remove_tree may be the one that makes
# the folder, and the end of the run would then call what stood in, which removes nothing.
atexit.register(remove_first_repository)


def copy_first_repository(repo):
    """Makes repo, a folder that is not there yet, a copy of the first repository that looks made this moment, as one
    that git had just made would.

    Every folder and file is written now, so none carries the time the first repository was made; bowline reads the
    times of the index, of HEAD and of HEAD's log as signs of work. A file keeps whether it can be written, because
    git's object files are read-only and the tests of the scratch folder's removal need them so. The entries of the
    two logs are given this moment too: they hold the commit's date, and bowline reads them for when HEAD last
    moved."""
    first = first_repository()
    for folder, _, files in os.walk(first):
        target = os.path.join(repo, os.path.relpath(folder, first))
        os.makedirs(target, exist_ok=True)
        for name in files:
            shutil.copy(os.path.join(folder, name), os.path.join(target, name))
    for log in ("HEAD", os.path.join("refs", "heads", "main")):
        stamp_log(os.path.join(repo, ".git", "logs", log), time.time())


class ScratchRepo(unittest.TestCase):
    """A test case with a fresh git repository (one committed file) and a fresh CLAUDE_CONFIG_DIR."""

    def setUp(self):
        # The real path, because git reports real paths: on macOS the temp folder is behind a symlink (/var is
        # /private/var) and on Windows it may be a short name (RUNNER~1), and the scripts name the memory folder from
        # what git says.
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="bowline-test-"))
        # A cleanup, registered before anything else can fail, and not a tearDown: unittest skips tearDown when setUp
        # fails, here or in a test's own setUp, and the folder would stay in the temp folder.
        self.addCleanup(self.remove_scratch_folder)
        self.repo = os.path.join(self.root, "repo")
        copy_first_repository(self.repo)
        self.config_dir = os.path.join(self.root, "claude-config")
        os.makedirs(self.config_dir)
        self._old_env = dict(os.environ)
        self.addCleanup(self.restore_environment)
        os.environ["CLAUDE_CONFIG_DIR"] = self.config_dir
        os.environ.pop("HOME", None)
        os.environ["HOME"] = self.root
        os.environ["USERPROFILE"] = self.root
        # Claude Desktop's records of its sessions are found under these on Windows and Linux (under HOME on macOS),
        # so a test never reads the sessions of the machine it runs on.
        os.environ["APPDATA"] = os.path.join(self.root, "AppData", "Roaming")
        os.environ["XDG_CONFIG_HOME"] = os.path.join(self.root, ".config")
        # A test run from inside a Claude Code session inherits its CLAUDECODE and its session's id; each test starts
        # without them, as in CI, and a test that plays a session sets the id itself.
        os.environ.pop("CLAUDECODE", None)
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)

    def restore_environment(self):
        os.environ.clear()
        os.environ.update(self._old_env)

    def remove_scratch_folder(self):
        """Runs when the test has ended, however it ended, and fails the test when its folder cannot be removed: a
        folder that stays in silence is how thousands of them once piled up in a temp folder."""
        left = remove_tree(self.root)
        if left:
            self.fail(f"the test's scratch folder {self.root} could not be removed, so it stays in the temp folder. "
                      "What refused: " + "; ".join(left[:5]))

    def run_script(self, module, *args):
        """Runs a script as a separate process, the way a hook or a person would, and returns (exit code, stdout, stderr)."""
        result = subprocess.run(
            [sys.executable, "-I", os.path.join(SCRIPTS, module + ".py"), *args],
            cwd=self.repo, capture_output=True, text=True, encoding="utf-8", env=dict(os.environ),
        )
        return result.returncode, result.stdout, result.stderr
