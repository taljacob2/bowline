"""The memory backup: Claude Code's memory folder for a repository becomes a git repository pushed to a private remote.

    python -I scripts/bowline.py memory setup <remote> [--branch <name>] [--repo <path>] [--no-hook] [--python <exe>] [--dry-run]
    python -I scripts/bowline.py memory restore <remote> [--branch <name>] [--repo <path>]   the same, in a new machine's words
    python -I scripts/bowline.py memory move <remote> [--branch <name>] [--repo <path>] [--dry-run]   the backup to another place
    python -I scripts/bowline.py memory status [--repo <path>]
    python -I scripts/bowline.py memory push [--repo <path>] [--hook]        what the hook runs after every reply
    python -I scripts/bowline.py memory losses [--repo <path>] [--meant <commit>]   lines one session added and another removed

Claude Code keeps notes between sessions in <config>/projects/<project>/memory/, one folder per person per machine,
outside the repository; a lost machine loses them. setup ties that folder to a private remote: when the folder is
missing or empty it clones the remote (a new machine); when it holds notes and the remote is empty it initializes git
and pushes a first backup; when both hold content it stops and says how to merge by hand. Then, unless --no-hook, it
installs a hook for this machine in <config>/settings.json that runs `memory push --hook` after every reply (Stop) and
when a session ends (SessionEnd), with the absolute path of the interpreter that ran setup, so the name of Python on
this machine does not matter. The bowline plugin's own hooks.json does the same for every project once the plugin is
installed; pass --no-hook then.

The remote is a repository of the person's own, or, with --branch, any remote and the repository's own among them: the
backup is then a branch that only the notes use, which shares no commit with the code. The memory folder stays where
Claude Code keeps it, outside the working tree, with its own git folder; only where it pushes to changes, so no
checkout, no pull request and no branch of the code holds a note. Everyone who can read that remote can read the
notes there. Without --branch the repository's own remote is refused: a clone of it would put the project into the
memory folder, and the next backup would commit the notes onto the project's branch. A branch that holds the code is
refused too, and a clone that turns out to hold the repository's own history is removed again.

move sends the backup, with its whole history, to another place and ties the folder to it: out of the repository's
remote into a repository of its own, or into the repository's remote with --branch. The history of the notes stands
alone, so one push carries all of it. move commits what waits, pushes to the new place first, and changes the
folder's remote and branch only when that push went through; it never writes over a branch that holds other commits,
and it never deletes the old place, which keeps the notes as they were until the person removes it.

push commits what changed as "Memory as of <date>" and pushes when the branch is ahead; with --hook it prints nothing
and always exits 0, so a failed push never interrupts a session. A project whose memory folder is not a git
repository is left alone. As a hook, it backs up the notes beside the session's transcript, and when none are backed
up there, as for a session in a worktree, the notes of the main checkout of the folder the session works in. The
commit's message also names the session whose reply it follows, in a line "Session: <id>", the identifier Claude Code
gives the hook. Without --hook it says what it did, and when the push fails what git said, with exit code 1.

status says what waits for the backup and since when: the notes not committed and the commits not pushed. The doctor
warns when the oldest of them has waited longer than limits.memoryBackupHours.

losses reads that line. Every worktree of a repository shares one memory folder, so a session that writes a note whole
from the copy it read earlier erases what another session added in between. losses lists, from the backup's history
of the last crew.memoryLossDays days, every commit after one session's reply that removed lines another session's
commit had added less than crew.memoryLossHours hours before, when those lines are in no note today; the doctor warns
about each. A line of a note's front matter that the commit gave a new value in place, such as the `modified:` time
Claude Code writes again on every save, is not a loss. --meant <commit> records that a removal was meant, so that it
is not reported again.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import stat
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

HOOK_MARKS = ("bowline", "push-memory")
SESSION_LINE = "Session: "
BRANCH_HINT = "bowline-memory/<your name>"
READERS = "Everyone who can read that repository can read the notes there, and the plans kept beside them."


def git(folder, *args, capture=False, seconds=60):
    try:
        result = subprocess.run([common.git_program(), "-C", folder, *args], stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                                stderr=subprocess.PIPE if capture else subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                timeout=common.timeout_for(seconds))
    except subprocess.TimeoutExpired:
        common.timed_out()                  # the doctor's hooks read the backup's state within their budget
        raise
    return (result.returncode, result.stdout.decode("utf-8", "replace") if capture else "")


def git_said(folder, *args, seconds=60):
    """Runs git and returns its exit code and what it said on standard error, for a failure a person has to understand.
    seconds is None for a clone or a first push, which take as long as the notes are many."""
    result = subprocess.run(["git", "-C", folder, *args], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            stdin=subprocess.DEVNULL, timeout=seconds)
    return result.returncode, result.stderr.decode("utf-8", "replace").strip()


def folder_has_files(folder):
    return os.path.isdir(folder) and any(os.scandir(folder))


def remote_heads(remote):
    """The branches a remote holds, each with the commit it stands on. Stops when the remote cannot be reached."""
    code, out = git(".", "ls-remote", "--heads", remote, capture=True)
    if code != 0:
        raise SystemExit(f"bowline memory: the remote {remote} could not be reached.")
    heads = {}
    for line in out.splitlines():
        commit, _, ref = line.partition("\t")
        if ref.startswith("refs/heads/"):
            heads[ref[len("refs/heads/"):].strip()] = commit.strip()
    return heads


def default_branch(remote):
    """The branch a repository of its own keeps the notes on when the person names none: the one the remote's HEAD
    names, and main for a remote that says nothing, as an empty one does."""
    code, out = git(".", "ls-remote", "--symref", remote, "HEAD", capture=True)
    for line in out.splitlines() if code == 0 else []:
        if line.startswith("ref: refs/heads/"):
            return line.split("\t")[0][len("ref: refs/heads/"):].strip() or "main"
    return "main"


def check_branch(branch):
    if branch is not None and (branch.startswith("-") or git(".", "check-ref-format", "--branch", branch)[0] != 0):
        raise SystemExit(f"bowline memory: \"{branch}\" is not a name git takes for a branch.")


def memory_for(repo_path):
    checkout = common.main_checkout(repo_path)
    return checkout, common.memory_folder(checkout)


def place(address):
    """One spelling for a remote's address, so that two spellings of one place compare equal: a folder as its real
    path, and a URL as host/path in small letters, without the scheme, the user, the port, a closing slash and a
    closing .git. git@github.com:me/notes.git and https://github.com/me/notes are then the same place."""
    text = (address or "").strip()
    if not text:
        return ""
    local = bool(re.match(r"^([A-Za-z]:[\\/]|[\\/.~])", text)) or os.path.exists(text)
    if text.lower().startswith("file://"):
        text, local = text[7:], True
        if re.match(r"^/[A-Za-z]:[\\/]", text):
            text = text[1:]                             # file:///C:/notes.git names C:/notes.git
    if local:
        return os.path.normcase(os.path.realpath(os.path.expanduser(text)))
    found = (re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://(?:[^@/]*@)?([^/:]+)(?::\d+)?/(.*)$", text)
             or re.match(r"^(?:[^@/:]*@)?([^/:]+):(.*)$", text))
    if not found:
        return text
    path = found.group(2).strip("/")
    path = path[:-4] if path.lower().endswith(".git") else path
    return (found.group(1) + "/" + path.strip("/")).lower()


def own_remotes(checkout):
    """The addresses of the repository's own remotes, for fetching and for pushing, as git itself would use them; none
    for a folder that is no repository."""
    code, out = git(checkout, "remote", "-v", capture=True)
    found = []
    for line in out.splitlines() if code == 0 else []:
        address = line.partition("\t")[2].rsplit(" (", 1)[0].strip()
        if address and address not in found:
            found.append(address)
    return found


def is_own_remote(checkout, remote):
    return place(remote) in [place(address) for address in own_remotes(checkout)]


def related(checkout, commit):
    """Whether a commit shares history with what the repository has checked out: True or False, and None when the
    repository does not hold the commit, when the folder is no repository, or when git did not answer in time. A
    branch of notes shares no commit with the code, although a fetch of the repository's remote brings it along; so
    holding the commit says nothing, and sharing history with the code says it is the code."""
    try:
        if not commit or git(checkout, "cat-file", "-e", commit + "^{commit}")[0] != 0:
            return None
        code = git(checkout, "merge-base", commit, "HEAD", seconds=600)[0]
    except subprocess.TimeoutExpired:
        return None
    return True if code == 0 else False if code == 1 else None


def the_projects_own(checkout, remote, branch, heads):
    """Whether the place named for the backup holds the repository's own code: True, False, or None when only a clone
    can tell. Without a branch, the place is the repository's own when the address is one of its remotes. With one,
    it is the code's when the commit the branch stands on there, or a branch of that name the repository itself has,
    shares history with what is checked out; a branch that is not there yet holds nothing."""
    if not branch:
        return True if is_own_remote(checkout, remote) else None
    tip = heads.get(branch)
    code, out = git(checkout, "for-each-ref", "--format=%(objectname)", "refs/heads/" + branch, "refs/remotes/*/" + branch, capture=True)
    verdicts = [related(checkout, commit) for commit in ([tip] if tip else []) + (out.split() if code == 0 else [])]
    if True in verdicts:
        return True
    return False if not tip or verdicts[0] is False else None


def holds_the_projects_history(memory, checkout):
    """Whether what a clone brought into the memory folder is the repository's own history: one of its first commits
    is an ancestor of what the repository has checked out. The first commit of a backup of notes never is."""
    try:
        code, out = git(memory, "rev-list", "--max-parents=0", "HEAD", capture=True, seconds=600)
        return any(git(checkout, "merge-base", "--is-ancestor", root, "HEAD", seconds=600)[0] == 0
                   for root in (out.split() if code == 0 else [])[:10])
    except subprocess.TimeoutExpired:
        return False


def no_place_for_notes(command, checkout, remote, branch):
    """What a person is told when the place they named holds the repository's own code."""
    if branch:
        return (f"bowline memory: the branch {branch} of {remote}\n"
                f"holds the commits of this repository itself, {checkout}, so it is no place for the notes.\n"
                f"Name a branch that only the notes use, such as {BRANCH_HINT}.")
    return (f"bowline memory: {remote}\n"
            f"holds this repository itself, {checkout}.\n"
            "Without a branch of their own there, the notes would go onto the project's own branch. For a backup\n"
            "inside this repository's remote, name a branch that only the notes use:\n"
            f"  bowline memory {command} {remote} --branch {BRANCH_HINT}\n"
            f"{READERS}\n"
            "To keep the notes to yourself, name a private repository of your own instead.")


def remove_folder(path):
    """Removes a folder bowline made a moment ago, with everything in it, and returns whether it is gone. git writes
    its object files read-only and Windows does not remove a read-only file, so a file that is refused is made
    writable and removed again."""
    def writable_and_again(function, target, problem):
        try:
            os.chmod(target, stat.S_IWRITE)
            function(target)
        except OSError:
            pass
    # onerror is deprecated since Python 3.12, which has onexc in its place; Python 3.8 to 3.11 know only onerror.
    shutil.rmtree(path, **{"onexc" if sys.version_info >= (3, 12) else "onerror": writable_and_again})
    return not os.path.lexists(path)


def tie(memory, remote, dry_run, branch=None, checkout=None, command="setup"):
    if os.path.isdir(os.path.join(memory, ".git")):
        print(f"memory: {memory} is already a git repository; left alone. To send its backup to another place: "
              "bowline memory move <remote> [--branch <name>].")
        return
    check_branch(branch)
    heads = remote_heads(remote)
    own = the_projects_own(checkout, remote, branch, heads) if checkout else False
    if own:
        raise SystemExit(no_place_for_notes(command, checkout, remote, branch))
    where = f"the branch {branch} of {remote}" if branch else remote
    there = branch in heads if branch else bool(heads)
    if checkout and is_own_remote(checkout, remote):
        print(f"memory: {remote} is this repository's own remote. {READERS}")
    if not folder_has_files(memory):
        if branch and not there:
            if command == "restore":
                raise SystemExit(f"bowline memory: {remote} has no branch {branch}, so there are no notes to bring back from it.")
            print(f"memory: {memory} holds no notes yet and {remote} has no branch {branch}; initializing git, and the "
                  "first backup makes the branch")
            if not dry_run:
                os.makedirs(memory, exist_ok=True)
                for args in (("init", "-q", "-b", branch), ("remote", "add", "-t", branch, "origin", remote)):
                    code, said = git_said(memory, *args)
                    if code != 0:
                        raise SystemExit(f"bowline memory: git {' '.join(args)} failed: {said}")
            return
        print(f"memory: cloning {where} into {memory}")
        if not dry_run:
            os.makedirs(os.path.dirname(memory), exist_ok=True)
            if os.path.isdir(memory):
                os.rmdir(memory)
            code, said = git_said(".", "clone", "-q", *(("--single-branch", "--branch", branch) if branch else ()), remote, memory,
                                  seconds=None)
            if code != 0:
                raise SystemExit("bowline memory: the clone failed: " + said)
            # The folder was missing or empty a moment ago, so removing what the clone made puts it back as it was.
            if own is None and checkout and holds_the_projects_history(memory, checkout):
                gone = remove_folder(memory)
                raise SystemExit(no_place_for_notes(command, checkout, remote, branch) + "\n"
                                 + ("The clone was removed again; nothing else was changed." if gone else
                                    f"The clone could not be removed: delete {memory} yourself before you go on."))
        return
    if there:
        raise SystemExit(
            f"bowline memory: {memory} already holds notes and {where} already holds commits. Merge them by hand: move the\n"
            "notes aside, run this again so that the folder is cloned, copy the notes back, then: bowline memory push.")
    print(f"memory: {memory} holds notes and " + (f"{remote} has no branch {branch} yet" if branch else "the remote is empty")
          + "; initializing git and pushing the first backup")
    if dry_run:
        return
    name = branch or "main"
    for args in (("init", "-q", "-b", name), ("add", "-A"), ("commit", "-q", "-m", "The memory folder, first backup"),
                 ("remote", "add", *(("-t", name) if branch else ()), "origin", remote), ("push", "-q", "-u", "origin", name)):
        code, said = git_said(memory, *args, seconds=None)
        if code != 0:
            raise SystemExit(f"bowline memory: git {' '.join(args)} failed: {said}")


def hook_entry(python, bowline_py):
    return {"type": "command", "command": python, "args": ["-I", bowline_py.replace("\\", "/"), "memory", "push", "--hook"], "timeout": 60}


def hook_present(groups):
    for group in groups:
        for hook in group.get("hooks", []) or []:
            text = str(hook.get("command", "")) + " " + " ".join(str(a) for a in hook.get("args", []) or [])
            if any(mark in text for mark in HOOK_MARKS):
                return True
    return False


def install_hook(python, dry_run):
    path = os.path.join(common.config_dir(), "settings.json")
    settings = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            settings = json.load(handle)
    hooks = settings.setdefault("hooks", {})
    bowline_py = os.path.join(common.PLUGIN_ROOT, "scripts", "bowline.py")
    changed = False
    for event in ("Stop", "SessionEnd"):
        groups = hooks.setdefault(event, [])
        if hook_present(groups):
            print(f"hook: the {event} hook is already there.")
            continue
        groups.append({"hooks": [hook_entry(python, bowline_py)]})
        changed = True
        print(f"hook: adding the {event} hook to {path}")
    if changed and not dry_run:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(settings, handle, indent=2)
            handle.write("\n")


def hook_installed():
    path = os.path.join(common.config_dir(), "settings.json")
    if not os.path.isfile(path):
        return False
    try:
        with open(path, encoding="utf-8") as handle:
            settings = json.load(handle)
    except Exception:
        return False
    return any(hook_present((settings.get("hooks") or {}).get(event, []) or []) for event in ("Stop", "SessionEnd"))


def do_setup(options, words):
    repo = options.repo or os.getcwd()
    checkout, memory = memory_for(repo)
    project = os.path.dirname(memory)
    if not os.path.isdir(project):
        raise SystemExit(
            f"bowline memory: Claude Code has not made a project folder for {checkout} yet (expected {project}).\n"
            "Start Claude Code once inside the repository, then run this again.")
    print(f"{'repository' if common.repo_root(checkout) else 'folder'}: {checkout}")
    print(f"memory folder: {memory}")
    tie(memory, options.remote, options.dry_run, branch=options.branch, checkout=checkout if common.repo_root(checkout) else None,
        command=options.command)
    if options.no_hook:
        print("hook: not installed (--no-hook); the bowline plugin's own hook pushes when it is installed.")
    else:
        install_hook(options.python or sys.executable, options.dry_run)
    print("dry run: nothing was changed." if options.dry_run else f"done. {words}")
    return 0


def written(memory, note):
    """When a changed note was last written, in seconds; for a note that was removed, when the folder it was in was."""
    path = os.path.join(memory, note)
    while not os.path.lexists(path) and len(path) > len(memory):
        path = os.path.dirname(path)
    return os.path.getmtime(path)


def waiting(memory):
    """What the backup has not taken yet: (the notes not committed, the commits not pushed, when the oldest of them was
    written or made, in seconds, or None when nothing waits). A note that is written again and again is as old as its
    last write, so the time is never earlier than the change that has waited longest."""
    times = []
    # --no-optional-locks: a look must not hold the index that the backup of another session's reply needs.
    code, out = git(memory, "--no-optional-locks", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", capture=True)
    notes = [entry[3:] for entry in out.split("\0") if len(entry) > 3] if code == 0 else []
    for note in notes:
        try:
            times.append(written(memory, note))
        except OSError:
            pass
    code, out = git(memory, "log", "--no-show-signature", "--format=%ct", "HEAD", "--not", "--remotes", capture=True)
    commits = [int(line) for line in out.split() if line.isdigit()] if code == 0 else []
    times += commits
    return len(notes), len(commits), min(times) if times else None


def stamp(seconds):
    return datetime.datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M")


def do_status(options):
    repo = options.repo or os.getcwd()
    checkout, memory = memory_for(repo)
    print(f"{'repository' if common.repo_root(checkout) else 'folder'}: {checkout}")
    print(f"memory folder: {memory}")
    if not os.path.isdir(memory):
        print("state: the folder does not exist yet; Claude Code makes it at the first memory it keeps.")
        return 0
    index = os.path.join(memory, "MEMORY.md")
    if os.path.isfile(index):
        text = common.read_text(index)
        print(f"index: {common.count_lines(text)} lines, {len(text.encode('utf-8')):,} bytes (only the first 200 lines or 25 KB load)")
    notes = [f for f in os.listdir(memory) if f.endswith(".md") and f != "MEMORY.md"]
    print(f"notes: {len(notes)}, the largest first")
    # Each note's size and the commits it names: a note that names many keeps finished work like a log, and is the
    # first one curate-memory trims (the doctor warns at memoryNoteCommits).
    for name in sorted(notes, key=lambda n: (-os.path.getsize(os.path.join(memory, n)), n)):
        text = common.read_text(os.path.join(memory, name))
        print(f"  {name}: {common.count_lines(text)} lines, {len(text.encode('utf-8')):,} bytes, "
              f"{len(common.commits_named(text))} commit(s) named")
    if not os.path.isdir(os.path.join(memory, ".git")):
        print("backup: none. Run: bowline memory setup <private remote>")
        return 1
    _, remote = git(memory, "remote", "get-url", "origin", capture=True)
    _, branch = git(memory, "symbolic-ref", "--short", "-q", "HEAD", capture=True)
    _, last = git(memory, "log", "-1", "--no-show-signature", "--format=%ci %s", capture=True)
    notes, commits, since = waiting(memory)
    print(f"remote: {remote.strip() or 'none'}")
    # Where the backup goes says who can read it: a branch in the repository's own remote is read by all who read the code.
    print(f"branch: {branch.strip() or 'none'}"
          + (f", in this repository's own remote. {READERS}" if remote.strip() and is_own_remote(checkout, remote) else ""))
    print(f"last commit: {last.strip() or 'none'}")
    print(f"not yet pushed: {commits} commit(s); uncommitted changes: {notes} file(s)"
          + (f"; the oldest change waits since {stamp(since)}" if since is not None else ""))
    print(f"hook on this machine: {'installed' if hook_installed() else 'not installed (the plugin hook may cover it)'}")
    return 0


def commit_notes(memory, session=""):
    """Commits what the notes changed since the last backup, under the time of now, and returns whether anything had.
    The message names the session whose reply the commit follows, when there is one."""
    git(memory, "add", "-A")
    if git(memory, "diff", "--cached", "--quiet")[0] == 0:
        return False
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    git(memory, "commit", "-q", "-m", "Memory as of " + now, *(["-m", SESSION_LINE + session] if session else []))
    return True


def do_move(options):
    repo = options.repo or os.getcwd()
    checkout, memory = memory_for(repo)
    if not os.path.isdir(os.path.join(memory, ".git")):
        raise SystemExit(f"bowline memory: {memory} has no backup to move. Set one up first: "
                         "bowline memory setup <remote> [--branch <name>].")
    remote = options.remote
    check_branch(options.branch)
    heads = remote_heads(remote)
    project = checkout if common.repo_root(checkout) else None
    target = options.branch or default_branch(remote)
    # A push never writes over a branch, so the code is safe either way; the words here say why the place is wrong.
    own = the_projects_own(project, remote, options.branch, heads) if project else False
    if own is None and not options.branch:
        own = related(project, heads.get(target))       # a mirror of the repository under another address
    if own:
        raise SystemExit(no_place_for_notes("move", checkout, remote, options.branch))
    _, old_remote = git(memory, "remote", "get-url", "origin", capture=True)
    _, old_branch = git(memory, "symbolic-ref", "--short", "-q", "HEAD", capture=True)
    old_remote, old_branch = old_remote.strip(), old_branch.strip()
    if not old_branch:
        raise SystemExit(f"bowline memory: the memory folder {memory} is on no branch, so there is no history to move. "
                         f"Put it on one first: git -C \"{memory}\" switch <branch>.")
    print(f"memory folder: {memory}")
    print(f"from: {old_remote or 'no remote'}, the branch {old_branch}")
    print(f"to: {remote}, the branch {target}")
    if old_remote and place(old_remote) == place(remote) and old_branch == target:
        print("bowline memory: the backup goes there already; nothing to move.")
        return 0
    has_commits = git(memory, "rev-parse", "--verify", "-q", "HEAD")[0] == 0
    tip = heads.get(target)
    if tip and (not has_commits or git(memory, "merge-base", "--is-ancestor", tip, "HEAD")[0] != 0):
        raise SystemExit(f"bowline memory: the branch {target} of {remote} already holds other commits, and bowline never writes\n"
                         "over a branch. Name a branch that holds nothing with --branch, or merge the two by hand.")
    if old_branch != target and git(memory, "rev-parse", "--verify", "-q", "refs/heads/" + target)[0] == 0:
        raise SystemExit(f"bowline memory: the memory folder already has a branch {target} of its own beside {old_branch}; "
                         f"remove or rename it first: git -C \"{memory}\" branch -m {target} <another name>.")
    if options.dry_run:
        print("dry run: nothing was changed. The move commits what waits, pushes the whole history to the new place, and "
              "only then ties the folder to it.")
        return 0
    commit_notes(memory)
    has_commits = git(memory, "rev-parse", "--verify", "-q", "HEAD")[0] == 0
    if has_commits:
        code, said = git_said(memory, "push", "-q", remote, "HEAD:refs/heads/" + target, seconds=None)
        if code != 0:
            raise SystemExit(f"bowline memory: the push to {remote} failed, so nothing was moved and the backup still goes to "
                             f"{old_remote or 'no remote'}. git said: {said or 'nothing'}")
    # Only now the folder's own settings: its branch carries the name it has in the new place, because a plain
    # `git push` refuses a branch whose name differs from its upstream's, and its remote fetches that one branch, so
    # that a fetch in the memory folder never brings the code of a repository the notes are a branch of.
    steps = [("branch", "-m", target) if has_commits else ("symbolic-ref", "HEAD", "refs/heads/" + target)] if old_branch != target else []
    steps.append(("remote", "set-url", "origin", remote) if old_remote else ("remote", "add", "origin", remote))
    steps.append(("config", "--replace-all", "remote.origin.fetch", f"+refs/heads/{target}:refs/remotes/origin/{target}"))
    steps.append(("config", f"branch.{target}.remote", "origin"))
    steps.append(("config", f"branch.{target}.merge", "refs/heads/" + target))
    for args in steps:
        code, said = git_said(memory, *args)
        if code != 0:
            raise SystemExit(f"bowline memory: the notes are in the new place, but git {' '.join(args)} failed in {memory}, so the "
                             f"folder is not tied to it yet. git said: {said or 'nothing'}")
    git(memory, "config", "--unset-all", "remote.origin.pushurl")           # a push address of the old place would win
    _, stale = git(memory, "for-each-ref", "--format=%(refname)", "refs/remotes/origin", capture=True)
    for ref in stale.split():
        git(memory, "update-ref", "-d", ref)                                # what the old place held is not what this one holds
    count = 0
    if has_commits:
        git(memory, "update-ref", f"refs/remotes/origin/{target}", "HEAD")   # what the push above put there
        _, said = git(memory, "rev-list", "--count", "HEAD", capture=True)
        count = int(said.strip() or 0)
    print(f"moved: the backup now goes to {remote}, the branch {target}, with its whole history: "
          f"{common.count(count, 'commit', 'commits')}.")
    if is_own_remote(checkout, remote):
        print(f"That is this repository's own remote. {READERS}")
    if old_remote:
        print(f"The old place keeps the notes as they were: {old_remote}, the branch {old_branch}. bowline never deletes it; "
              "when the notes should no longer be there, remove that branch or that repository yourself.")
    return 0


def do_push(options):
    memory = None
    session = ""
    folder = ""
    if options.hook:
        try:
            facts = common.note_hook(json.load(sys.stdin))
            transcript = facts.get("transcript_path") or ""
            # The notes beside the transcript, when they are backed up: those of the project the session started in,
            # wherever its folder has changed to since. A session in a worktree has its transcript in the worktree's
            # own project folder, and its notes in the main checkout's, which every worktree shares; so without a
            # backup beside the transcript, the folder the session works in says which repository's notes these are.
            beside = os.path.join(os.path.dirname(transcript), "memory") if transcript else ""
            if beside and os.path.isdir(os.path.join(beside, ".git")):
                memory = beside
            folder = str(facts.get("cwd") or "")
            # The session whose reply this commit follows, so that `memory losses` can tell one session's lines from
            # another's. Only an identifier made of letters, digits and dashes is written into a commit message.
            session = str(facts.get("session_id") or "")
            session = session if re.fullmatch(r"[A-Za-z0-9_-]{1,80}", session) else ""
        except Exception:
            memory = None
    if memory is None:
        try:
            _, memory = memory_for(options.repo or folder or os.getcwd())
        except SystemExit:
            return 0 if options.hook else 2
    if not os.path.isdir(os.path.join(memory, ".git")):
        if not options.hook:
            print(f"bowline memory: {memory} is not a git repository; nothing to push.")
        return 0
    committed = commit_notes(memory, session)
    if git(memory, "rev-parse", "--verify", "-q", "HEAD")[0] != 0:
        return 0
    push = None
    if git(memory, "rev-parse", "--abbrev-ref", "@{u}")[0] != 0:
        if git(memory, "remote", "get-url", "origin")[0] == 0:
            push = ("push", "-q", "-u", "origin", "HEAD")
    else:
        _, ahead = git(memory, "rev-list", "--count", "@{u}..HEAD", capture=True)
        if (ahead.strip() or "0") != "0":
            push = ("push", "-q")
    code, said = git_said(memory, *push) if push else (0, "")
    if not options.hook:
        outcome = "nothing to push." if push is None else "pushed."
        if code != 0:
            waits = waiting(memory)[1]
            outcome = (f"the push failed, so {common.count(waits, 'commit waits', 'commits wait')} for the backup. "
                       f"git said: {said or 'nothing'}")
        print(f"bowline memory: {'committed' if committed else 'nothing new'}; {outcome}")
    return 0 if options.hook or code == 0 else 1


def meant_path(memory):
    """Where the removals a person said were meant are recorded: beside the memory folder, in Claude Code's project
    folder, outside the backup."""
    return os.path.join(os.path.dirname(os.path.normpath(memory)), "bowline", "memory-meant.json")


def meant(memory):
    try:
        with open(meant_path(memory), encoding="utf-8") as handle:
            return [str(c) for c in json.load(handle).get("meant") or []]
    except (OSError, ValueError, AttributeError):
        return []


def lines_today(memory):
    """Every line the notes hold now, without its surrounding spaces, so that a line moved to another note or put
    back is not a loss."""
    held = set()
    for folder, dirs, files in os.walk(memory):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            if name.endswith(".md"):
                held.update(line.strip() for line in common.read_text(os.path.join(folder, name)).splitlines())
    return held


FIELD = re.compile(r"^(\s*)([A-Za-z_][\w.-]*)\s*:")


def front_matter(text):
    """The lines of a note's front matter: those between a first line `---` and the next `---`, as written. A note
    without one, or whose front matter is never closed, has none."""
    lines = (text or "").splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return lines[1:index]
    return []


def given_new_values(memory, commit, note):
    """The front-matter lines of a note that a commit gave a new value in place, without their surrounding spaces: a
    line `modified: <time>` of the note before the commit, where the note after it holds the same field, at the same
    depth, with another value. Claude Code writes a note's front matter again on every save, so such a line is
    bookkeeping that changed, not a line that was lost."""
    fields = {}
    code, after = git(memory, "show", f"{commit}:{note}", capture=True)
    for line in front_matter(after) if code == 0 else []:
        found = FIELD.match(line)
        if found:
            fields.setdefault((found.group(1), found.group(2)), set()).add(line.strip())
    code, before = git(memory, "show", f"{commit}^:{note}", capture=True)
    replaced = set()
    for line in front_matter(before) if code == 0 else []:
        found = FIELD.match(line)
        if found and fields.get((found.group(1), found.group(2)), set()) - {line.strip()}:
            replaced.add(line.strip())
    return replaced


def losses(memory, config, now=None):
    """The lines one session added to a note and another session removed soon after, that no note holds today: a list
    of {commit, note, lines, when}, the oldest first. Read from the backup's history; a commit made before bowline
    wrote the session into its message names no session and is never part of a finding. A front-matter field that the
    commit gave a new value in place, such as `modified:`, is not a loss."""
    crew = config.get("crew") or {}
    days, hours = crew.get("memoryLossDays") or 0, crew.get("memoryLossHours") or 0
    if not days or not hours or not os.path.isdir(os.path.join(memory, ".git")):
        return []
    # --no-show-signature: a person whose git shows signatures (log.showSignature) would otherwise get a line of
    # words before every commit, inside the text read here, and a check of every signature in the week's history.
    code, out = git(memory, "-c", "core.quotepath=false", "log", "--no-show-signature", f"--since={int(days)}.days.ago",
                    "--max-count=2000", "--no-color", "--no-renames", "-p", "--unified=0",
                    "--format=%x1e%H%x1f%ct%x1f%B%x1f", "--", "*.md", capture=True)
    if code != 0:
        return []
    commits = []
    for block in out.split("\x1e")[1:]:
        parts = block.split("\x1f")
        if len(parts) < 4:
            continue
        found = re.search(r"^" + re.escape(SESSION_LINE) + r"(\S+)\s*$", parts[2], re.MULTILINE)
        changes, note, in_header = [], None, True
        for line in parts[3].splitlines():
            if line.startswith("diff --git "):
                note, in_header = None, True
            elif in_header:
                if line.startswith("+++ b/") or (line.startswith("--- a/") and note is None):
                    note = line[6:]
                elif line.startswith("@@"):
                    in_header = False
            elif note and line[:1] in ("+", "-") and line[1:].strip():
                changes.append((line[0], note, line[1:].strip()))
        commits.append((parts[0], int(parts[1] or 0), found.group(1) if found else "", changes))
    commits.reverse()                                   # the oldest first, as the notes were written
    added, candidates = {}, {}
    for commit, when, session, changes in commits:
        for sign, note, line in changes:
            if sign == "-":
                first = added.get((note, line))
                if session and first and first[1] and first[1] != session and when - first[0] <= hours * 3600:
                    candidates.setdefault((commit, note), {"commit": commit, "note": note, "lines": [], "when": when})["lines"].append(line)
        for sign, note, line in changes:
            if sign == "+":
                added[(note, line)] = (when, session)
    if not candidates:
        return []
    held, said = lines_today(memory), meant(memory)
    found = []
    for loss in candidates.values():
        loss["lines"] = [line for line in loss["lines"] if line not in held]
        if loss["lines"] and any(FIELD.match(line) for line in loss["lines"]):
            renewed = given_new_values(memory, loss["commit"], loss["note"])
            loss["lines"] = [line for line in loss["lines"] if line not in renewed]
        if loss["lines"] and not any(loss["commit"].startswith(c) for c in said if len(c) >= 7):
            found.append(loss)
    return found


def do_losses(options):
    repo = options.repo or os.getcwd()
    checkout, memory = memory_for(repo)
    if options.meant:
        code, out = git(memory, "rev-parse", "--verify", "-q", options.meant + "^{commit}", capture=True)
        if code != 0:
            print(f"bowline memory: {options.meant} is not a commit of the memory folder {memory}.", file=sys.stderr)
            return 2
        path = meant_path(memory)
        said = meant(memory)
        if out.strip() not in said:
            said.append(out.strip())
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"meant": said}, handle, indent=2)
            handle.write("\n")
        print(f"bowline memory: recorded that what the commit {out.strip()[:12]} removed was meant; it is not reported again.")
        return 0
    found = losses(memory, common.load_config(checkout))
    print(f"memory folder: {memory}")
    if not found:
        print("losses: none. No commit of the last days removed lines that another session had just added.")
        return 0
    for loss in found:
        stamp = datetime.datetime.fromtimestamp(loss["when"]).strftime("%Y-%m-%d %H:%M")
        print(f"{loss['note']}: {len(loss['lines'])} line(s) that another session had added were removed by the commit "
              f"{loss['commit'][:12]} ({stamp}) and are in no note now:")
        for line in loss["lines"]:
            print(f"  {line}")
        print(f"  the whole change: git -C \"{memory}\" show {loss['commit'][:12]} -- \"{loss['note']}\"")
    print("Put back what was lost with the Edit tool, one addition at a time; for a removal that was meant: "
          "bowline memory losses --meant <commit>.")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Backs up Claude Code's memory folder to a private remote.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("setup", "restore"):
        p = sub.add_parser(name)
        p.add_argument("remote")
        p.add_argument("--branch", metavar="NAME")
        p.add_argument("--repo")
        p.add_argument("--no-hook", action="store_true")
        p.add_argument("--python")
        p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("move")
    p.add_argument("remote")
    p.add_argument("--branch", metavar="NAME")
    p.add_argument("--repo")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("status")
    p.add_argument("--repo")
    p = sub.add_parser("push")
    p.add_argument("--repo")
    p.add_argument("--hook", action="store_true")
    p = sub.add_parser("losses")
    p.add_argument("--repo")
    p.add_argument("--meant", metavar="COMMIT")
    options = parser.parse_args(argv)
    if options.command == "push":
        try:
            return do_push(options)
        except Exception:
            return 0 if options.hook else 2
    if options.command == "status":
        return do_status(options)
    if options.command == "move":
        return do_move(options)
    if options.command == "losses":
        return do_losses(options)
    words = "The notes are backed up." if options.command == "setup" else "The notes are back on this machine; start a session and type /memory to see them read."
    return do_setup(options, words)


if __name__ == "__main__":
    sys.exit(main())
