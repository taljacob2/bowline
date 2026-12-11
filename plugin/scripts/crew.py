"""The crew: working beside other Claude Code sessions in one repository, each in its own worktree.

    python -I scripts/bowline.py crew [--repo <path>] [--verbose] [--json] who is here, and what each has taken
    python -I scripts/bowline.py crew watch [--every <seconds>]            the same, drawn again until Ctrl+C
    python -I scripts/bowline.py crew queue [join [--why <words>] | leave] the order in which the worktrees push
    python -I scripts/bowline.py crew prune [--remove <name>...]           the worktrees safe to remove; remove some
    python -I scripts/bowline.py crew claim <key> [--why <words>]          take a note, a file or a number, or refuse
    python -I scripts/bowline.py crew claim <list> --new [--why <words>]   take the next free number of a numbered list
    python -I scripts/bowline.py crew release <key>... | --all             give back what this worktree took
    python -I scripts/bowline.py crew run [--small] [--timeout <minutes>] [--every <seconds>] -- <command> [<argument>...]
    python -I scripts/bowline.py crew after-rebase [--hook]                what a rebase changed: numbers and stamps
    python -I scripts/bowline.py crew after-push [--hook]                  who waits on this worktree's push
    python -I scripts/bowline.py crew after-commit [--hook]                who waits on this worktree's commit
    python -I scripts/bowline.py crew after-clear --hook                   a session goes on under its id after /clear
    python -I scripts/bowline.py crew refresh                              measure the worktrees again, for the record
    python -I scripts/bowline.py crew before-edit --file <path> | --hook   whether another worktree holds this file
    python -I scripts/bowline.py crew say [<words> | --clear]              what this session wants the others to know
    python -I scripts/bowline.py crew say --asks [<question> | --clear]    this session waits for the person's answer

Several sessions can work in one folder, a worktree or the main checkout, and are then told apart by the session id
Claude Code gives every command it runs (CLAUDE_CODE_SESSION_ID) and every hook (session_id): a claim, a place in the
push queue and what a session says of itself are its own, and each word below about "this worktree" means this
session in it. An entry that names no session, kept by an older bowline or written outside a session, belongs to its
whole folder, as every entry did before, and so does everything to a command run outside a session, such as the
person's own terminal. A /clear gives a conversation a new id in the same Claude Code process; the hooks around it
(after-clear) link the old id to the new one, so what the session held before the clear stays its own. Claude
Desktop clears a session in a new process, which those hooks never see; the app's own links are read instead: the
first records of the new id's transcript, and the earlier ids in the app's record of the session.

Several sessions in one repository share more than they see: one machine's processor, one memory folder, one roadmap
whose numbers each of them extends, and the ports a person's own servers listen on. This command gives each session
what the others would otherwise have to say by hand.

With no word after it, crew lists every worktree of the repository: its branch, how far it is from the branch every
session pushes to, its changed files, the last sign of work there, the sessions at work in it, its processes that
count as heavy or that listen on a port, the claims it holds, the files changed in more than one worktree, and who
holds the turn for a heavy check. The sessions are the ones `claude agents --json` lists, Claude Desktop's included,
each joined to the worktree its folder is in, with whether it is busy, idle or blocked, or offline: a background
session listed with no process, which neither works nor waits; what claude listed is kept in the repository's git
folder (sessions.json) for the hooks, which never start claude. Where claude cannot be asked, a
transcript written lately stands for a session, named by the title line at its end. Claude Desktop keeps a record of
each of its Code sessions (crew.desktop says where, or false for none); a session it records is named by the app's
full title and given the app's id, and the printout, run inside a Claude Code session, ends with those ids, by which a
reply in the app links each session. Of a record only the ids, the title, whether it is archived, its folders, its
last activity and what says whether it waits for the person (crew_waits) are read. A process belongs to the worktree
of its session, else to the one its command line names, else to that of its children when all of them agree, else to
that of its nearest parent with one. A worktree whose folder has no .git file of its own, as while it is being
removed, is named as broken and left out, because git asked there answers for the main checkout. Each session comes
with the memory its process and every process below it hold, and the look says how much of the machine's is in use.
A Claude Code process that no listed session owns is a session of its worktree when Claude Code's own record of the
running process (<config>/sessions/<pid>.json) names one there; every other one is named with its start, its memory,
its program and whether it runs as administrator, which hides its command line, and its memory is added to the line
about the machine's. bowline never stops one.

The printout puts what matters first, each worktree once: WAITS FOR YOU (a session asks the person a question, waits
in its own window for an answer or a permission, as Claude Code lists it, or is blocked, or Claude Code gives it a
state the look does not know; or a session that is not at work, an offline one too, waits for the person in a way
crew_waits reads: Claude Desktop marks it unread in its sidebar, as needing an answer, or as failed, its transcript's
last message asks a question, a question in Claude Code's dialog was never answered, it proposed a session that
nobody started, or the app's summary of its last turn says it is blocked on the person, each said with why under the
session; or its sessions are idle and it holds files not committed or
commits not on the pushed branch, untracked files that nobody has written for crew.oldUntrackedHours left out and
shown with their age instead, or git gave no answer about what it holds), AT WORK (a
session is busy, a heavy check runs, or a command a session started still runs after its turn ended, each such command
named under its session), IDLE (sessions idle, nothing held) a line each, and QUIET (no session, no sign
of work) folded into one line that says whether any of them holds work; a commit counts as held only when its change
is not on the pushed branch (git cherry), because a rebased commit reaches it under another hash. Then what concerns
more than one worktree. Every line is plain ASCII within 100 columns. --json prints the model the printout is drawn
from, for any other view; watch draws the printout again every crew.watchSeconds, measuring the worktrees in the
background, for a terminal kept beside the app. A question the person is waited on for is set by `crew say --asks`,
or by the Stop hook when one of a reply's last three lines asks one (crew.asksFromReply), and taken back at the
person's next prompt.

queue keeps the order in which the worktrees push, in the repository's git folder: a session joins before its full
checks and is told which worktrees ahead of it change a file it changes, so that it rebases onto their push first;
crew run says the same, and after a push that the pushed branch holds, the hook gives the place up and names who
comes next with the same files. prune names the worktrees that are safe to remove (every file committed, every
commit's change on the pushed branch, no session, process, claim, lock or place in the queue, and no sign of work
for crew.pruneHours) and why each other one is not; --remove removes the ones named, each checked again, with plain
`git worktree remove` and no time limit, which takes ignored files and refuses a change, so nothing is ever forced;
the branch stays. A Claude Desktop session in the person's sidebar, not archived, whose process has ended is offline
and still a session of its worktree: `claude agents` does not list it, the app's record does, and reopened after a
removal it would find its folder gone, so prune names it and keeps the worktree until it is archived. A session that
waits for the person comes first among prune's reasons, with why, and is never told to be archived, since archiving
it says its work is finished. The look lists such sessions whose worktree is already gone, for the person to
archive, apart from those that still wait for the person. Git for Windows' `git worktree remove`
follows a directory junction inside the worktree and deletes what it points to, so prune walks a worktree that could
go, without following any link, for every junction, symbolic link and mount point that points outside it, never calls
it safe while one stands, and --remove takes each away first, the link alone, checks that what it pointed to keeps
every entry, and runs git only on a worktree that holds none. A worktree can also be removed by something that never
asks bowline, such as Claude Desktop's own clean-up of worktrees, so the look names under each worktree but the main
checkout every link to a folder outside it, with the command that takes it away alone, and the doctor's line at a
session's start says the same. Both look only at a worktree's top level and one level down, where such a link stands
(node_modules, webui/node_modules): a scan that took 3 milliseconds for ten worktrees, where a walk of a real
node_modules takes seconds.
A sign of work is the newest of three times: when a transcript file in Claude Code's project folder for the worktree
was written (never what the file holds), when the worktree's own git folder was written (a commit, a staged file), and
when it took a claim. The last two matter because a session started in another folder can work in a worktree by its
path, and then leaves no transcript there. A write of HEAD that moved it to no other commit, with the index git
rewrites beside it, is not work, and neither is the transcript of an archived session: Claude Desktop does both when
it archives a session. The look names the archived sessions of a worktree no other session holds, and prune names
them beside a worktree that is safe to remove. Every git question is asked with --no-optional-locks, so that looking at
another session's worktree never takes the lock its own git commands need. What the look measured is kept in the
repository's git folder (changed.json), for a hook that must answer at once; `crew refresh` measures again and prints
nothing.

A claim is a name a worktree takes so that no other takes it: `roadmap:124`, `note:17`, `file:src/parser.py`. The
claims live in the repository's git folder, which every worktree shares, on this machine only, never committed. A
claim another worktree holds is refused with its holder's name, and so is one another session of the same folder
holds while that session is open; a claim is never dropped because its session ended, but falls to its folder, where
another session may take it, or give it back by name (release --all gives back only the caller's own). Whether a
session is still open is asked of claude then, only when such a claim is in the way. `claim <list> --new` takes one
past the highest number of a numbered list the repository names in .claude/bowline.json (crew.numbers): the highest
in the branch every session pushes to, in every worktree's copy of the file, committed or not, and in every claim. A
key that starts with `waits:`
says this worktree waits for another's push, named by its folder or its branch, and several may hold it:
`claim waits:live-logs --why "the parser fix"`.
A claim of a worktree that no longer exists is dropped, and so is a number that has reached the pushed branch.

run waits for a slot of the turn, takes it, runs the command with its output and its exit code passed through, and
gives the slot back. crew.slots (1) full checks run at a time; a process that matches the repository's heavy patterns
(crew.heavy, regular expressions over command lines) and that no `crew run` started takes a slot too, one for each
session that runs one, else one for each worktree it runs in, so with one slot run waits for a quiet machine. --small
is for a check of one file or a few: it runs beside the full checks, one small check at a time. run measures the memory its command and every process below
it take, every five seconds, and keeps the most of each command's last three runs in the repository's git folder
(peaks.json); a check that would start beside another waits until that much and a tenth more is free. It never stops
a process. After the timeout it names what still runs and exits with code 3 without running the command.

after-rebase says, and only when something is wrong, that a number appears twice in a numbered list, that a number this
worktree claimed has reached the pushed branch, or that a stamp (crew.stamps, a file whose text names a commit) names
a commit that is not in the branch's history any more. after-push says who waits on this worktree and what it still
holds; after-commit says only who waits, because a session on a branch of its own commits long before it pushes. With
--hook they read a Claude Code PostToolUse hook's JSON on standard input, speak only after a `git rebase`, `git pull`,
`git push` or `git commit`, answer as the hook's additionalContext, and always exit 0.

before-edit says whether another worktree holds a file: changed there and not committed, committed there and in
neither the pushed branch nor this one, or claimed there. With --hook it is a PreToolUse hook on Edit, Write and
NotebookEdit that tells Claude once per session and file and never blocks the edit. It is a module of its own,
crew_edit.py, which reads what the look measured and measures nothing itself.

say keeps a few sentences a session writes about itself: what it finished, with the commits, what it waits on, what
it asks of the others or offers them. The look shows each session's under its name, with its age. One per session,
replaced each time, no longer than crew.sayChars, kept beside the claims and never committed; over the limit it is refused with exit code 1 and nothing changes. A message between sessions arrives
when the other one next looks, and may cross the answer on its way; what a session said is there whenever anyone
looks, and it is the session itself that chooses the words, so nothing is read out of a transcript. With no words it
prints what this session last said; --clear takes it back. A worktree that is removed takes its words with it, and so
does a session that has ended: one that neither `claude agents` lists nor Claude Desktop's sidebar holds, and whose
transcript has not been written for crew.activeMinutes.
"""

import argparse
import concurrent.futures
import datetime
import fnmatch
import html
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import crew_waits  # noqa: E402

WINDOWS = os.name == "nt"
# How a numbered item starts when a repository names a list without a pattern: "12. ", "- **12. ", "#12:".
NUMBER_PATTERN = r"^\s*(?:[-*]\s+)?(?:\*\*)?#?(\d+)[.):]"
LOCK_WAIT_SECONDS = 10
# How long a hook waits for the lock. A hook has a time limit of its own, ten seconds for the one before a prompt, and
# Claude Code drops everything a hook said when it runs past it, so a hook never waits as long as a command may.
HOOK_LOCK_SECONDS = 2
LOCK_STALE_SECONDS = 30
TIMED_OUT = 3


def settings(config):
    return config.get("crew") or {}


def same(path):
    """A path as two spellings of it compare: the case folded where the system folds it, forward slashes."""
    return os.path.normcase(os.path.normpath(path)).replace("\\", "/")


def git(folder, *args):
    """Runs git in a folder and returns (exit code, its standard output as text); a failure is returned, never raised."""
    try:
        # --no-optional-locks: a look into another session's worktree must not refresh its index, which would take
        # the lock that session's own git command needs at that moment.
        result = subprocess.run([common.git_program(), "--no-optional-locks", "-c", "core.quotepath=false", "-C", folder, *args],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                timeout=common.timeout_for(120))
    except subprocess.TimeoutExpired:
        common.timed_out()                  # a hook's budget, spent: OutOfTime, never a silence taken for an answer
        return 1, ""
    except OSError:
        return 1, ""
    return result.returncode, result.stdout.decode("utf-8", "replace")


def state_dir(root):
    """Where the claims and the turn live: the repository's git folder, which every worktree shares, never committed."""
    folder = common.git_common_dir(root) or os.path.normpath(os.path.join(root, ".git"))
    return os.path.join(folder, "bowline", "crew")


# The worktrees.

def worktrees(root, unreachable=None):
    """Every worktree of the repository that is still on disk, the main checkout first: its path, branch and name. The
    name is how a person says it: the path from the main checkout, or the path itself when it lies elsewhere. A
    worktree git lists but this system cannot enter, such as one made from another system's view of the same disk, is
    left out and its path added to unreachable, so that the caller can say so."""
    code, out = git(root, "worktree", "list", "--porcelain")
    found = []
    for block in out.split("\n\n") if code == 0 else []:
        entry = {}
        for line in block.splitlines():
            word, _, rest = line.partition(" ")
            entry[word] = rest
        if "worktree" not in entry or "bare" in entry:
            continue
        if not os.path.isdir(entry["worktree"]):
            if unreachable is not None:
                unreachable.append(entry["worktree"])
            continue
        branch = entry.get("branch", "")
        found.append({"path": os.path.normpath(entry["worktree"]), "head": entry.get("HEAD") or None,
                      "branch": branch[len("refs/heads/"):] if branch.startswith("refs/heads/") else (branch or "no branch"),
                      # git keeps a worktree locked with `git worktree lock`, with a reason or none; None is not locked.
                      "locked": entry.get("locked") if "locked" in entry else None})
    if not found:
        found = [{"path": os.path.normpath(root), "branch": "no branch", "head": None}]
    main = found[0]["path"]
    for index, tree in enumerate(found):
        tree["main"] = index == 0
        # A worktree's folder holds a .git file that leads to its own git folder. Without it, as while the worktree is
        # being removed, git run in the folder walks up and answers for the main checkout: once, 5,781 files "not
        # committed" and twenty false overlaps, which were the main checkout's own diff.
        tree["broken"] = index > 0 and not os.path.exists(os.path.join(tree["path"], ".git"))
        inside = same(tree["path"]).startswith(same(main) + "/")
        tree["name"] = "the main checkout" if index == 0 else (
            os.path.relpath(tree["path"], main).replace("\\", "/") if inside else tree["path"].replace("\\", "/"))
        tree["short"] = os.path.basename(tree["path"])
    return found


def mine(trees, root):
    """The worktree a path is in, among the repository's."""
    for tree in trees:
        if same(tree["path"]) == same(root):
            return tree
    return trees[0]


def base_ref(root, config):
    """The branch every session pushes to, as this repository names it: crew.base, or what git says is origin's default
    branch, or origin/main or origin/master when one exists; None in a repository with no such branch."""
    named = settings(config).get("base")
    candidates = [named] if named else []
    code, out = git(root, "rev-parse", "--abbrev-ref", "origin/HEAD")
    if code == 0 and out.strip() and out.strip() != "origin/HEAD":
        candidates.append(out.strip())
    candidates += ["origin/main", "origin/master"]
    for name in candidates:
        if git(root, "rev-parse", "--verify", "-q", name + "^{commit}")[0] == 0:
            return name
    return None


def transcripts(tree_path):
    """The transcript files in Claude Code's project folder for a worktree, as (path, time last written). Only the
    folder's listing is read, never a transcript."""
    found = []
    try:
        entries = list(os.scandir(common.project_folder(tree_path)))
    except OSError:
        return found
    for entry in entries:
        if entry.name.endswith(".jsonl"):
            try:
                found.append((entry.path, entry.stat().st_mtime))
            except OSError:
                pass
    return found


def last_session(tree_path, skip=()):
    """When a session started in a worktree last worked: the time its newest transcript file was written, or None.
    skip names the sessions, by Claude Code's id, whose transcripts do not count, such as those of archived sessions:
    the app writes to a session's transcript as it archives it."""
    return max((stamp for path, stamp in transcripts(tree_path)
                if os.path.basename(path)[:-len(".jsonl")] not in skip), default=None)


REFLOG_LINE = re.compile(r"^([0-9a-f]{40,64}) ([0-9a-f]{40,64}) .*? (\d+) [+-]\d{4}(?:\t|$)")
REFLOG_TAIL = 16 * 1024
# How close to a HEAD write that moved no commit the index's own write must be to count as part of it. When Claude
# Desktop archived sessions on 2026-11-22, it wrote the index 2 seconds before the HEAD in a small repository and 12
# seconds before it in a large one. A wide margin costs nothing: a file staged in those minutes is still a change not
# committed, which the look and prune see on their own.
STILL_SECONDS = 120


def head_entries(folder):
    """The last entries of a git folder's log of HEAD, oldest first, as (time, whether HEAD moved to another commit),
    read from the end of the file only; None when there is no log."""
    try:
        with open(os.path.join(folder, "logs", "HEAD"), "rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(0, handle.tell() - REFLOG_TAIL))
            data = handle.read()
    except OSError:
        return None
    entries = []
    for line in data.decode("utf-8", "replace").splitlines():
        found = REFLOG_LINE.match(line)
        if found:
            entries.append((int(found.group(3)), found.group(1) != found.group(2)))
    return entries


def git_written(tree_path):
    """When a worktree's own git folder was last written for work: its index, its HEAD or its log, whichever is newest,
    or None. A commit, a staged file or a checkout of another commit writes one of them. Read from the file system,
    without starting git.

    A write of HEAD that moved it to no other commit is not work. When Claude Desktop archives a session, it detaches
    the HEAD of the session's worktree at the commit it was on, which writes HEAD, its log (an entry whose old and new
    commit are the same) and the index; on 2026-11-22 that put an archived session's worktree under AT WORK, "a sign of
    work less than a minute ago (its git folder)". When the newest entry of the log moved no commit, the sign is the
    newest entry that did, or the index when it was written apart from that entry."""
    dot = os.path.join(tree_path, ".git")
    folder = dot
    if os.path.isfile(dot):
        try:
            words = common.read_text(dot).strip()
        except OSError:
            return None
        if not words.startswith("gitdir:"):
            return None
        folder = words[len("gitdir:"):].strip()
        folder = folder if os.path.isabs(folder) else os.path.join(tree_path, folder)
    entries = head_entries(folder)
    if entries and not entries[-1][1]:
        still = entries[-1][0]
        signs = [stamp for stamp, moved in entries if moved]
        try:
            index = os.path.getmtime(os.path.join(folder, "index"))
        except OSError:
            index = None
        if index is not None and abs(index - still) > STILL_SECONDS:
            signs.append(index)
        return max(signs) if signs else None
    newest = None
    for name in ("index", "HEAD", os.path.join("logs", "HEAD")):
        try:
            stamp = os.path.getmtime(os.path.join(folder, name))
        except OSError:
            continue
        newest = stamp if newest is None or stamp > newest else newest
    return newest


def claimed_at(tree_path, claims):
    """When a worktree last took a claim, or None."""
    newest = None
    for claim in claims:
        if same(claim.get("worktree") or "") != same(tree_path):
            continue
        try:
            stamp = datetime.datetime.strptime(str(claim.get("since")), "%Y-%m-%d %H:%M").timestamp()
        except ValueError:
            continue
        newest = stamp if newest is None or stamp > newest else newest
    return newest


def last_sign(tree_path, claims, said=(), archived=()):
    """The last sign of work in a worktree, as (time, what it was), or (None, None): a session's transcript, the
    worktree's git folder, a claim, or what its session said of itself. A session started in another folder that
    works here by path leaves no transcript here. archived names the archived sessions, by Claude Code's id, whose
    transcripts are no sign of work."""
    spoke = newest_said(tree_path, said)
    signs = [(last_session(tree_path, archived), "a session's transcript"), (git_written(tree_path), "its git folder"),
             (claimed_at(tree_path, claims), "a claim"), (said_at(spoke) if spoke else None, "what it said")]
    signs = [sign for sign in signs if sign[0] is not None]
    return max(signs) if signs else (None, None)


# The sessions.

DAY = 24 * 3600
# How much of a transcript's end is read for its title. Claude Code writes the title again as the session goes on, so
# the end of the file holds it; the rest of the file, the session's own work, is never read.
TITLE_TAIL = 256 * 1024


def claude_command(config):
    """The program that lists Claude Code's sessions (crew.claude), as a list: a name on the path or a full path, or a
    list for a program with its arguments."""
    command = settings(config).get("claude") or "claude"
    return [str(word) for word in command] if isinstance(command, list) else [str(command)]


def sessions_path(root):
    return os.path.join(state_dir(root), "sessions.json")


def fetch_sessions(root, config, timeout=15):
    """Every session Claude Code knows on this machine, Claude Desktop's included, as `claude agents --json` lists them:
    each with its name, its folder (cwd), its kind, its process id and whether it is busy, idle or blocked. Kept in the
    repository's git folder for the hooks, which must answer at once and so never start claude themselves. None when
    the command is missing or fails."""
    command = claude_command(config)
    program = shutil.which(command[0])
    if not program:
        return None
    try:
        result = subprocess.run([program, *command[1:], "agents", "--json"], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=timeout)
        rows = json.loads(result.stdout.decode("utf-8", "replace") or "null")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not isinstance(rows, list):
        return None
    rows = [row for row in rows if isinstance(row, dict)]
    try:
        write_json(sessions_path(root), {"at": time.time(), "sessions": rows})
    except OSError:
        pass                # the record is a convenience; a look that cannot keep it still answers
    return rows


def cached_sessions(root, max_age=DAY):
    """The sessions the last look listed, when that was within max_age seconds; else None."""
    record = read_json(sessions_path(root), None)
    if not isinstance(record, dict) or not isinstance(record.get("sessions"), list):
        return None
    return record["sessions"] if time.time() - (record.get("at") or 0) <= max_age else None


def session_title(path):
    """A session's title as its transcript records it (the `custom-title` line), read from the file's end only, or
    None. The fallback where `claude agents` cannot be asked; nothing else in the transcript is read."""
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(0, handle.tell() - TITLE_TAIL))
            data = handle.read()
    except OSError:
        return None
    title = None
    for line in data.decode("utf-8", "replace").splitlines():
        if '"custom-title"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("type") == "custom-title" and entry.get("customTitle"):
            title = " ".join(str(entry["customTitle"]).split())
    return title


def worktree_of(folder, trees):
    """The worktree a folder is in, as tree_of finds it, but None for a folder among the repository's worktrees that is
    not one of them any more. tree_of gives such a folder to the main checkout, which holds it only as a path; on
    2026-11-22 a worktree was removed while a session still ran in it, and git left the folder that process held."""
    tree = tree_of(folder, trees)
    if tree is None or not tree["main"] or same(folder) == same(tree["path"]):
        return tree
    places = {same(os.path.dirname(t["path"])) for t in trees if not t["main"]}
    places.add(same(os.path.join(tree["path"], ".claude", "worktrees")))
    here = same(folder)
    return None if any(here.startswith(place + "/") for place in places) else tree


def tree_of(folder, trees):
    """The worktree a folder is in: the one that is the folder or holds it, the deepest when one holds another."""
    here = same(folder)
    best = None
    for tree in trees:
        top = same(tree["path"])
        if (here == top or here.startswith(top + "/")) and (best is None or len(top) > len(same(best["path"]))):
            best = tree
    return best


def desktop_folder(config):
    """Where Claude Desktop keeps its record of each of its Code sessions: the folder crew.desktop names, else the
    app's own folder on this system; None when crew.desktop is false, which turns the records off."""
    named = settings(config).get("desktop")
    if named is False:
        return None
    if named:
        return os.path.expanduser(str(named))
    home = os.path.expanduser("~")
    if WINDOWS:
        base = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return os.path.join(base, "Claude", "claude-code-sessions")


DESKTOP_RECORD_BYTES = 4 * 1024 * 1024


def app_stamp(value):
    """A time in the app's records, in milliseconds, as seconds; None when it is not one."""
    return value / 1000.0 if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def blocked_summary(record):
    """What the app's summary of a session's last turn says the person must do, when it says the session is blocked on
    the person (postTurnSummary, status_category "blocked", needs_action), as words; None when it says otherwise, when
    it is the summary of an earlier turn than the last (postTurnSummaryFor), or when the record has no summary."""
    summary = record.get("postTurnSummary")
    if not isinstance(summary, dict) or summary.get("status_category") != "blocked":
        return None
    of = record.get("postTurnSummaryFor") or summary.get("summarizes_uuid")
    if not of or of != record.get("lastAssistantUuid"):
        return None
    return " ".join(str(summary.get("needs_action") or summary.get("status_detail") or "").split()) or None


def desktop_sessions(config):
    """Claude Desktop's own record of each of its Code sessions on this machine, every account's, as [{"desktop": the
    session's id in the app, which a reply in the app links as [its title](#<id>), "cli": the ids Claude Code gave
    it, "current": the one it has now, "title", "archived", "cwd", "worktree": the worktree the app made for it, "at":
    its last activity}]. The app writes one file per session, `<account>/<organization>/local_<id>.json` in
    desktop_folder; of each, only these fields are read, and the ids the session had before the app cleared it
    (priorCliSessionIds), which are noted as going on under its present id (see "A clear in Claude Desktop"); the rest
    (its settings, its tools) never.

    Then what says whether the session waits for the person (crew_waits.waits_of): "focused", when the person last
    opened it; "turnEnded", when its last turn ended; "ask", when the app marked a question of its as waiting for the
    person's answer (standingAsk); "error" and "errorAt", an error that ended a turn; "summary", what the app's summary
    of its last turn says the person must do, when it says the session is blocked on the person (blocked_summary);
    "resolved", the ids of the sessions it proposed that the person started or dismissed, or that ran out
    (resolvedBackgroundTaskSuggestions); and "spawnedTask", the id of the proposal it was started from (spawnedFrom).
    An empty list when the app is not installed, the setting turns it off, or the files are not what this reads."""
    folder = desktop_folder(config)
    found = []
    if not folder or not os.path.isdir(folder):
        return found
    for top, dirs, files in os.walk(folder):
        if len(os.path.relpath(top, folder).split(os.sep)) >= 2:
            dirs[:] = []                                    # the records lie two folders down; nothing deeper is read
        # By name, so that every system lists the sessions in one order: Windows lists a folder sorted, macOS and
        # Linux in the order the disk keeps.
        dirs.sort()
        for name in sorted(files):
            if not (name.startswith("local_") and name.endswith(".json")):
                continue
            path = os.path.join(top, name)
            try:
                if os.path.getsize(path) > DESKTOP_RECORD_BYTES:
                    continue
                with open(path, encoding="utf-8") as handle:
                    record = json.load(handle)
            except (OSError, ValueError):
                continue
            if not isinstance(record, dict) or not str(record.get("sessionId") or "").startswith("local_"):
                continue
            cli = [str(record[key]) for key in ("cliSessionId", "lastAssistantCliSessionId") if record.get(key)]
            present = str(record.get("cliSessionId") or "")
            prior = record.get("priorCliSessionIds")
            for old in prior if present and isinstance(prior, list) else []:
                if old and str(old) != present:
                    _APP_LINKS[str(old)] = present
            asked = record.get("standingAsk")
            resolved = record.get("resolvedBackgroundTaskSuggestions")
            spawned = record.get("spawnedFrom")
            found.append({"desktop": record["sessionId"], "cli": sorted(set(cli)), "current": present or None,
                          "title": " ".join(str(record.get("title") or "").split()) or None,
                          "archived": record.get("isArchived") is True, "cwd": str(record.get("cwd") or "") or None,
                          "worktree": str(record.get("worktreePath") or "") or None,
                          "at": app_stamp(record.get("lastActivityAt")),
                          "focused": app_stamp(record.get("lastFocusedAt")),
                          "turnEnded": app_stamp(record.get("lastTurnEdgeAt")),
                          "ask": app_stamp(asked.get("at")) if isinstance(asked, dict) else None,
                          "error": str(record.get("error") or "") or None, "errorAt": app_stamp(record.get("errorAt")),
                          "summary": blocked_summary(record),
                          "resolved": sorted(str(key) for key in resolved) if isinstance(resolved, dict) else [],
                          "spawnedTask": str(spawned.get("taskId") or "") or None if isinstance(spawned, dict) else None})
    return found


# What Claude Code says of a session, and what the look makes of it.
#
# `claude agents --json` gives a session's status as busy, idle or waiting: Claude Code 2.1.330 lists every other
# word of its own record as busy. With waiting, waitingFor says what the session waits on: "input needed" (a question
# in its own dialog, such as AskUserQuestion, or one an MCP server asks), "permission prompt" (a tool waits for the
# person's yes), "sandbox request" (a sandboxed command asks for the network), "worker request" (a worker asks for a
# permission), "goal proposal" (Claude proposed a goal for the session) or "dialog open" (another dialog). A
# background job's row also has a state: working, blocked, done, failed or stopped, and blocked when its process
# waits. On 2026-11-30 a session with a question open in its dialog for eleven hours was listed as waiting, and the
# look, which knew only busy, idle and blocked, put its worktree under IDLE, so the person was never told.
WAITS_FOR = {"input needed": "your answer", "permission prompt": "your permission",
             "sandbox request": "your permission", "worker request": "your permission",
             "goal proposal": "your permission", "dialog open": "you"}
# A background job's state, for a row that gives no status of its own process: working is at work, and the others have
# ended. blocked is kept as it is.
JOB_STATES = {"working": "busy", "done": "idle", "failed": "idle", "stopped": "idle"}
# The states the look knows. unknown is its own, for a session found by its transcript or listed with no status, and
# offline for one with no process. A word Claude Code gives that is none of these is shown as it is, and its worktree
# waits for the person, because the word may be a new way of waiting.
KNOWN_STATUSES = ("busy", "idle", "waiting", "blocked", "unknown", "offline")


def sessions_by_tree(trees, rows, minutes=30, now=None, desktop=()):
    """The sessions in each worktree, as {same(worktree's path): [session]}, newest first. A session is {"name", "id",
    "kind", "status", "waitingFor", "was", "pid", "started", "wrote", "cwd", "desktop"}: status is busy, idle, waiting
    or blocked as Claude Code says, or offline, or Claude Code's own word when the look does not know it; waitingFor is
    what a waiting session waits on, as Claude Code says it, or None; wrote is when its transcript was last written,
    and desktop is its id in Claude Desktop, or None. rows are what `claude agents --json` listed; None means it could
    not be asked, and then each transcript written in the last `minutes` stands for a session, named by its title,
    with the status unknown. desktop is what desktop_sessions read: a session the app records gets the app's id, by
    which a reply links it, and the app's title, which `claude agents` cuts at 50 characters.

    A background session listed without a process id is offline, and was is the state it last recorded. Claude Code
    builds such a row from the background job's own record when no process of the job runs, and keeps it in the list
    while that record says "working" or "blocked"; on 2026-11-22 the list held five, the oldest started 112 days
    before and none with a process, each shown as blocked and waiting for the person."""
    now = time.time() if now is None else now
    found = {}
    if rows is None:
        for tree in trees:
            for path, stamp in transcripts(tree["path"]):
                if now - stamp <= minutes * 60:
                    found.setdefault(same(tree["path"]), []).append({
                        "name": session_title(path), "id": os.path.basename(path)[:-len(".jsonl")], "kind": None,
                        "status": "unknown", "waitingFor": None, "was": None, "pid": None, "started": None,
                        "wrote": stamp, "cwd": tree["path"]})
    for row in rows or []:
        tree = tree_of(str(row.get("cwd") or ""), trees) if row.get("cwd") else None
        if tree is None or tree.get("broken"):
            continue
        sid = str(row.get("sessionId") or row.get("id") or "")
        try:
            wrote = os.path.getmtime(os.path.join(common.project_folder(row["cwd"]), sid + ".jsonl")) if sid else None
        except OSError:
            wrote = None
        started = row.get("startedAt")
        pid = row.get("pid") if isinstance(row.get("pid"), int) else None
        status = "blocked" if row.get("state") == "blocked" else str(row.get("status") or row.get("state") or "unknown")
        offline = row.get("kind") == "background" and pid is None
        waits = " ".join(str(row.get("waitingFor") or "").split()) or None
        found.setdefault(same(tree["path"]), []).append({
            "name": " ".join(str(row.get("name") or "").split()) or None, "id": sid, "kind": row.get("kind"),
            "status": "offline" if offline else JOB_STATES.get(status, status), "waitingFor": None if offline else waits,
            "was": status if offline else None, "pid": pid,
            "started": started / 1000.0 if isinstance(started, (int, float)) else None, "wrote": wrote, "cwd": row["cwd"]})
    by_cli = {cli: record for record in desktop for cli in record["cli"]}
    joined = set()
    for sessions in found.values():
        for session in sessions:
            record = by_cli.get(session["id"])
            session["desktop"] = record["desktop"] if record else None
            if record:
                joined.add(record["desktop"])
                session["name"] = record["title"] or session["name"]
    # A session in the app's sidebar whose process has ended: `claude agents` does not list it, though the person can
    # reopen it at any time, in its folder. On 2026-11-22 four such sessions were in worktrees the look called quiet,
    # with no session, and that prune called safe to remove.
    for record in desktop:
        folder = record["cwd"] or record["worktree"]
        if record["desktop"] in joined or record["archived"] or not folder or not os.path.isdir(folder):
            continue
        tree = worktree_of(folder, trees)
        if tree is None or tree.get("broken"):
            continue
        cli = record.get("current") or (record["cli"][0] if record["cli"] else "")
        try:
            wrote = os.path.getmtime(os.path.join(common.project_folder(folder), cli + ".jsonl")) if cli else None
        except OSError:
            wrote = None
        found.setdefault(same(tree["path"]), []).append({
            "name": record["title"], "id": cli, "kind": "desktop", "status": "offline", "waitingFor": None, "was": None,
            "pid": None, "started": None, "wrote": wrote or record["at"], "cwd": folder, "desktop": record["desktop"]})
    for sessions in found.values():
        sessions.sort(key=lambda s: (s["status"] == "offline", -(s["wrote"] or s["started"] or 0)))
    return found


def archived_by_tree(trees, desktop):
    """The archived sessions of the app in each worktree, as {same(worktree's path): [{"name", "desktop"}]}, the
    newest first: what explains a worktree that no session holds any more, such as one whose HEAD the app detached
    when it archived the session."""
    found = {}
    for record in sorted(desktop, key=lambda r: -(r["at"] or 0)):
        folder = record["cwd"] or record["worktree"]
        if not record["archived"] or not folder or not os.path.isdir(folder):
            continue
        tree = worktree_of(folder, trees)
        if tree is not None and not tree.get("broken"):
            found.setdefault(same(tree["path"]), []).append({"name": record["title"], "desktop": record["desktop"],
                                                             "cli": record["cli"]})
    return found


def gone_sessions(trees, desktop):
    """The sessions in the app's sidebar, not archived, whose folder was a worktree of this repository that is gone or
    is being removed: reopened, each would find its folder missing. As [{"name", "desktop", "folder"}], the folder
    named from the main checkout. A folder counts as a worktree when the app made it one for the session, or when it
    lay beside the repository's other worktrees; a deleted folder of the main checkout is not one."""
    main = trees[0]["path"]
    beside = {same(os.path.dirname(tree["path"])) for tree in trees if not tree["main"]}
    found = []
    for record in desktop:
        folder = record["worktree"] or record["cwd"]
        if record["archived"] or not folder:
            continue
        held = worktree_of(folder, trees) if os.path.isdir(folder) else None
        if held is not None and not held.get("broken"):
            continue
        if not record["worktree"] and same(os.path.dirname(folder)) not in beside:
            continue
        if same(folder).startswith(same(main) + "/"):
            found.append({"name": record["title"], "desktop": record["desktop"],
                          "folder": os.path.relpath(folder, main).replace("\\", "/")})
    return found


def repeated_summaries(items, gone):
    """The app's summaries that more than one session ends with in the same words (crew_waits, kind "summary"), as
    [{"words", "sessions": [{"name", "where"}]}], the most sessions first: where is the worktree, or the folder of a
    session whose worktree is gone. Words count as the same when they differ only in case, in spaces or in a final
    period; the words given are the spelling most of those sessions use, without its final period. On 2026-12-08 four
    sessions of the first user's repository ended with "waiting on you: #94, #85 and #95 v2.", one matter that the look
    said four times; each such wait is now marked with how many other sessions say it ("repeated"), so that its worktree
    points to the one line under ACROSS THE WORKTREES that says the words."""
    said = {}
    places = [(item["display"], session) for item in items for session in item["sessions"]]
    places += [(session["folder"], session) for session in gone]
    for where, session in places:
        for wait in session.get("waits") or []:
            if wait["kind"] == "summary" and wait.get("summary"):
                key = " ".join(wait["summary"].lower().split()).rstrip(".")
                said.setdefault(key, []).append((where, session, wait))
    found = []
    for key, saying in said.items():
        if len(saying) < 2:
            continue
        spellings = {}
        for _, _, wait in saying:
            wait["repeated"] = len(saying) - 1
            spelled = " ".join(wait["summary"].split()).rstrip(".")
            spellings[spelled] = spellings.get(spelled, 0) + 1
        found.append({"words": min(spellings, key=lambda spelled: (-spellings[spelled], spelled)),
                      "sessions": [{"name": session.get("name"), "where": where} for where, session, _ in saying]})
    found.sort(key=lambda entry: (-len(entry["sessions"]), entry["words"]))
    return found


def wait_words(wait):
    """A wait's words under its session: a summary that other sessions say too points to the line that says it once."""
    if wait.get("repeated"):
        return ("Claude Desktop's summary of its last turn says it is blocked on you, in the same words as "
                + common.count(wait["repeated"], "other session", "other sessions") + " (under ACROSS THE WORKTREES)")
    return wait["words"]


# Claude Code processes that no listed session owns.
#
# On 2026-11-22 ten claude.exe processes, 2.3 GB together, belonged to no session that `claude agents --json`, the
# app's list or ListAgents knew, and the look never named them, because it counts memory only below a session. They
# ran as administrator, so a program that is not, such as this one, was refused the access that reads a command line,
# and WMI and PowerShell gave an empty one. Seven of them had Claude Code's own record of a running session.

CLAUDE_NAMES = ("claude", "claude.exe")
# How Claude Desktop's own processes show: its installed folder, or the helper processes Electron starts.
DESKTOP_APP_MARKS = ("/windowsapps/claude_", "/anthropicclaude/", "/claude.app/", " --type=")
RECORD_BYTES = 1024 * 1024


def running_sessions():
    """Claude Code's own record of each session process it ran on this machine, as {pid: {"id", "name", "cwd",
    "kind", "status", "waitingFor", "started"}}: the files <config>/sessions/<pid>.json, which each Claude Code
    process writes for itself. A record outlives its process, so it is read only for a process that runs. The files
    beside them whose names end in .key are never opened."""
    folder = os.path.join(common.config_dir(), "sessions")
    found = {}
    try:
        names = os.listdir(folder)
    except OSError:
        return found
    for name in names:
        if not re.match(r"^\d+\.json$", name):
            continue
        path = os.path.join(folder, name)
        try:
            if os.path.getsize(path) > RECORD_BYTES:
                continue
            with open(path, encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, ValueError):
            continue
        if not isinstance(record, dict):
            continue
        pid = record.get("pid") if isinstance(record.get("pid"), int) else int(name[:-len(".json")])
        started = record.get("startedAt")
        found[pid] = {"id": str(record.get("sessionId") or ""), "name": " ".join(str(record.get("name") or "").split()) or None,
                      "cwd": str(record.get("cwd") or "") or None, "kind": record.get("kind"),
                      "status": record.get("status"),
                      "waitingFor": " ".join(str(record.get("waitingFor") or "").split()) or None,
                      "started": started / 1000.0 if isinstance(started, (int, float)) else None}
    return found


def process_details(pids):
    """What the least access tells about each process, as {pid: {"started", "image", "elevated"}}: when it started, in
    seconds since 1970, the full path of its program, and whether it runs as administrator. On Windows a program that
    is not elevated is refused the access that reads an elevated process's command line, so WMI and PowerShell give an
    empty one; these three come with the least access Windows grants for any process of the same user. Elsewhere only
    the start comes, from ps. A fact that cannot be had is None."""
    found = {pid: {"started": None, "image": None, "elevated": None} for pid in pids}
    if not pids:
        return found
    try:
        if WINDOWS:
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            advapi = ctypes.WinDLL("advapi32", use_last_error=True)
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                          ctypes.POINTER(wintypes.DWORD)]
            kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
            advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
            advapi.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                                   ctypes.POINTER(wintypes.DWORD)]
            for pid in pids:
                handle = kernel.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
                if not handle:
                    continue
                try:
                    size, path = wintypes.DWORD(32768), ctypes.create_unicode_buffer(32768)
                    if kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
                        found[pid]["image"] = path.value
                    times = [wintypes.FILETIME() for _ in range(4)]
                    if kernel.GetProcessTimes(handle, *[ctypes.byref(stamp) for stamp in times]):
                        ticks = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
                        found[pid]["started"] = ticks / 1e7 - 11644473600            # from 1601 to 1970
                    token = wintypes.HANDLE()
                    if advapi.OpenProcessToken(handle, 0x0008, ctypes.byref(token)):  # TOKEN_QUERY
                        elevated, size = wintypes.DWORD(), wintypes.DWORD()
                        if advapi.GetTokenInformation(token, 20, ctypes.byref(elevated), 4, ctypes.byref(size)):
                            found[pid]["elevated"] = bool(elevated.value)          # 20 is TokenElevation
                        kernel.CloseHandle(token)
                finally:
                    kernel.CloseHandle(handle)
        else:
            result = subprocess.run(["ps", "-o", "pid=,lstart=", "-p", ",".join(str(pid) for pid in pids)],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                    timeout=30, env=dict(os.environ, LC_ALL="C"))
            for line in result.stdout.decode("utf-8", "replace").splitlines():
                parts = line.split(None, 1)
                if len(parts) == 2 and parts[0].isdigit() and int(parts[0]) in found:
                    try:
                        found[int(parts[0])]["started"] = time.mktime(time.strptime(" ".join(parts[1].split()),
                                                                                    "%a %b %d %H:%M:%S %Y"))
                    except ValueError:
                        pass
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        pass
    return found


def desktop_app(process, image=None):
    """Whether a process is Claude Desktop itself or one of its helpers, rather than Claude Code."""
    text = ((process.get("command") or "") + " " + (image or "")).lower().replace("\\", "/")
    return any(mark in text for mark in DESKTOP_APP_MARKS)


def record_status(status):
    """The state Claude Code's record of a running process gives, in the look's words; the process writes it itself.
    busy, idle and waiting stand as they are; "shell", which the record says when the turn has ended but a background
    task of the session still runs, is busy, as `claude agents` lists it; a record with none is unknown; and any other
    word is kept, so that the look shows it rather than call it idle."""
    if not status:
        return "unknown"
    return "busy" if status == "shell" else str(status)


def claude_strays(snapshot, rows, records, trees, by_tree, desktop=()):
    """The Claude Code processes that no session Claude Code lists owns: none is a listed session's process, none was
    started below one or below Claude Desktop, and none names a listed session in its command line. A stray with
    Claude Code's own record of a running session in one of this repository's worktrees becomes that worktree's
    session in by_tree (kind "unlisted"), or gives a listed background session its process; the rest are returned, as
    [{"pid", "ppid", "started", "memory", "image", "elevated", "command", "record"}], record being Claude Code's
    record of it when one names another place. Nothing is said when the sessions could not be listed, since then
    every process would look unowned."""
    if rows is None:
        return []
    listed_ids = {str(row.get("sessionId")) for row in rows if row.get("sessionId")}
    owners = {row["pid"] for row in rows if isinstance(row.get("pid"), int)}
    owners |= {session["pid"] for sessions in by_tree.values() for session in sessions if session.get("pid")}
    claude = [p for p in snapshot if str(p.get("name") or "").lower() in CLAUDE_NAMES]
    hidden = [p["pid"] for p in claude if (p.get("command") or "").strip().lower() in CLAUDE_NAMES]
    details = process_details(hidden)
    owners |= {p["pid"] for p in claude if desktop_app(p, (details.get(p["pid"]) or {}).get("image"))}
    parents = {p["pid"]: p["ppid"] for p in snapshot}
    resumed = re.compile(r"--(?:resume|session-id)[= ]\"?(?:" + "|".join(map(re.escape, sorted(listed_ids))) + r")")
    found = []
    for process in claude:
        pid = process["pid"]
        if pid in owners or pid == os.getpid():
            continue
        chain, up = set(), parents.get(pid)
        while up and up not in chain and up not in owners:
            chain.add(up)
            up = parents.get(up)
        command = process.get("command") or ""
        if up and up in owners:
            continue                                        # started below a listed session, or below the app
        if listed_ids and resumed.search(command):
            continue                                        # a process of a listed session, resumed
        if re.search(r"(?:^|\s)agents(?:\s|$)", command):
            continue                                        # a list of the sessions, asked right now
        found.append(process)
    facts = process_details([p["pid"] for p in found if p["pid"] not in details])
    facts.update(details)
    joined = {session["id"]: session for sessions in by_tree.values() for session in sessions}
    strays = []
    for process in found:
        pid, fact = process["pid"], facts.get(process["pid"]) or {}
        record = records.get(pid)
        tree = worktree_of(record["cwd"], trees) if record and record.get("cwd") and os.path.isdir(record["cwd"]) else None
        if record and tree is not None and not tree.get("broken"):
            known = joined.get(record["id"])
            if known is not None and known.get("pid") is None:
                # A background session listed with no process, as offline, whose process does run.
                known.update(pid=pid, status=record_status(record["status"]), waitingFor=record.get("waitingFor"),
                             was=None, elevated=fact.get("elevated"), byRecord=True)
                continue
            try:
                wrote = os.path.getmtime(os.path.join(common.project_folder(record["cwd"]), record["id"] + ".jsonl"))
            except OSError:
                wrote = None
            app = next((d["desktop"] for d in desktop if record["id"] in d["cli"]), None)
            by_tree.setdefault(same(tree["path"]), []).append({
                "name": record["name"], "id": record["id"], "kind": "unlisted",
                "status": record_status(record["status"]), "waitingFor": record.get("waitingFor"), "was": None, "pid": pid,
                "started": record["started"], "wrote": wrote, "cwd": record["cwd"], "desktop": app,
                "elevated": fact.get("elevated"), "byRecord": True})
            continue
        command = process.get("command") or ""
        main = trees[0]["path"]
        # A record whose folder lies among this repository's worktrees but is none of them: its worktree was removed
        # while the session still ran there.
        removed = bool(record and record.get("cwd") and same(record["cwd"]).startswith(same(main) + "/")
                       and (worktree_of(record["cwd"], trees) is None or (tree or {}).get("broken")))
        strays.append({"pid": pid, "ppid": process.get("ppid"), "started": fact.get("started"),
                       "memory": process.get("memory"), "image": fact.get("image"), "elevated": fact.get("elevated"),
                       "command": None if command.strip().lower() in CLAUDE_NAMES else shown(command, 300),
                       "record": {"name": record["name"], "cwd": record["cwd"], "removed": removed} if record else None})
    return strays


def quoted(name):
    """A session's name in double quotes, which its own words never close."""
    return '"' + str(name).replace('"', "'") + '"'


def others_active(start, config, transcript=None, now=None):
    """The places where another session worked in the last crew.activeMinutes, as [{"name": the worktree's name,
    "own": whether it is this session's own folder, "sessions": the names of the sessions seen there}]: every other
    worktree of the repository with a sign of work that recent (a transcript, its git folder, a claim, what it said),
    and this worktree itself when a transcript other than this session's was written there. For the line at a
    session's start and the one before a prompt. transcript is this session's own transcript, or a function that gives
    it, asked only when this folder has a transcript written lately; without it, two such transcripts mean one is
    another session's. A session is named from what the last look listed, else from its transcript's title; claude
    itself is never started here, because a hook must answer at once."""
    minutes = settings(config).get("activeMinutes") or 0
    root = common.repo_root(start)
    if not minutes or not root:
        return []
    now = time.time() if now is None else now
    trees = worktrees(root)
    here = mine(trees, root)
    claims, said = load_claims(root), load_said(root)
    known = {str(row.get("sessionId")): row.get("name") for row in cached_sessions(root) or [] if row.get("sessionId")}

    def names(paths):
        found = []
        for path, _ in sorted(paths, key=lambda pair: -pair[1]):
            name = known.get(os.path.basename(path)[:-len(".jsonl")]) or session_title(path)
            if name and name not in found:
                found.append(" ".join(str(name).split()))
        return found

    places = []
    for tree in [tree for tree in trees if tree is not here] + [here]:          # this session's own folder last
        common.check_time()
        if tree.get("broken"):
            continue
        recent = [(path, stamp) for path, stamp in transcripts(tree["path"]) if now - stamp <= minutes * 60]
        if tree is not here:
            stamp, _ = last_sign(tree["path"], claims, said)
            if stamp is not None and now - stamp <= minutes * 60:
                places.append({"name": tree["name"], "own": False, "sessions": names(recent)})
            continue
        if not recent:
            continue
        own = transcript() if callable(transcript) else transcript
        others = [(path, stamp) for path, stamp in recent if not own or same(path) != same(own)]
        if others if own else len(recent) > 1:
            places.append({"name": tree["name"], "own": True, "sessions": names(others) if own else []})
    return places


def places_words(places):
    """The places of others_active in words, each on its own: which one is this session's own folder, and the sessions
    seen in each. With the number of sessions, counted as one for a place where none is named."""
    parts = []
    for place in places:
        where = f"in your own folder, {place['name']}" if place["own"] else f"in {place['name']}"
        parts.append(where + (", " + ", ".join(quoted(name) for name in place["sessions"]) if place["sessions"] else ""))
    return sum(max(1, len(place["sessions"])) for place in places), "; ".join(parts)


# What waits for the person, at a session's start. The look and prune say which sessions wait for the person
# (crew_waits); a session that starts was not told, and could archive one or remove its worktree before anyone looked.
# So the line at a session's start names them, from what a hook may read at once: Claude Desktop's records and its
# unread marks, the questions the hook after a reply recorded, what the last look listed of Claude Code's sessions, and
# each transcript, read only while WAITING_READ_SECONDS last unless the last look kept what it says.
WAITING_READ_SECONDS = 3
WAITING_SHOWN = 5
# The reasons in the words of a line Claude reads, not the person.
WAITING_WORDS = {"asks": "it asks the person a question", "failed": "its last turn failed",
                 "dialog": "it asked in Claude Code's dialog and got no answer",
                 "question": "its last message asks the person a question",
                 "needs-input": "Claude Desktop marks it as needing the person's answer",
                 "proposal": "it proposed a session the person has not started",
                 "unread": "unread in Claude Desktop's sidebar",
                 "summary": "Claude Desktop's summary of its last turn says it is blocked on the person"}


class _Place:
    def __init__(self, root, config):
        self.root, self.config = root, config


def waiting_now(start, config, own=None, now=None, read_seconds=WAITING_READ_SECONDS):
    """The sessions of the repository that wait for the person, as [{"name", "where", "why": [kinds]}]: each session
    the look would list that is not at work, or one in Claude Desktop's sidebar whose worktree is gone, with what
    crew_waits finds and a question the hook after a reply recorded ("asks"). own is this session's id, which is left
    out. For the line at a session's start: claude is never started, what the last look listed stands for it, and
    without a look in the last day each session in Claude Desktop's sidebar counts as not at work, as the app's own
    marks do; a session the app does not know is then not seen."""
    root = common.repo_root(start)
    if not root:
        return []
    now = time.time() if now is None else now
    trees = worktrees(root)
    desktop = desktop_sessions(config)
    by_tree = sessions_by_tree(trees, cached_sessions(root) or [], now=now, desktop=desktop)
    asks = load_asks(root)
    waiting = Waiting(_Place(root, config), desktop, now, deadline=time.monotonic() + read_seconds)
    found = []
    try:
        for tree in trees:
            if tree.get("broken"):
                continue
            for session in by_tree.get(same(tree["path"]), []):
                common.check_time()
                if own and session["id"] == own:
                    continue
                asked = any(question.get("session") and question["session"] == session["id"] for question in asks)
                session["asks"] = asked or None
                why = (["asks"] if asked else []) + [wait["kind"] for wait in waiting.of(session)]
                if why:
                    found.append({"name": session["name"], "where": tree["name"], "why": why})
        for session in gone_sessions(trees, desktop):
            common.check_time()
            why = [wait["kind"] for wait in waiting.of({"status": "offline", "desktop": session["desktop"], "id": None,
                                                        "cwd": None})]
            if why:
                found.append({"name": session["name"], "where": session["folder"], "why": why, "gone": True})
    finally:
        waiting.keep()
    return found


def waiting_line(start, config, own=None, now=None):
    """The line at a session's start that names the sessions waiting for the person (waiting_now), or None."""
    found = waiting_now(start, config, own=own, now=now)
    if not found:
        return None
    parts = []
    for entry in found[:WAITING_SHOWN]:
        name = quoted(entry["name"]) if entry["name"] else "a session with no title"
        where = f"whose worktree {entry['where']} is gone" if entry.get("gone") else f"in {entry['where']}"
        parts.append(f"{name} {where} ({', '.join(WAITING_WORDS.get(kind, kind) for kind in entry['why'])})")
    more = f"; and {len(found) - WAITING_SHOWN} more" if len(found) > WAITING_SHOWN else ""
    return (f"bowline: {common.count(len(found), 'session of this repository waits', 'sessions of this repository wait')}"
            f" for the person, though git may show nothing open in them: {'; '.join(parts)}{more}. Tell the person when "
            "it fits, and never archive such a session or remove its worktree before the person has taken it up; "
            "`bowline crew` says why each one waits, and `bowline crew prune` keeps their worktrees.")


# The processes and the ports.

def processes():
    """Every process on the machine as {pid, ppid, name, command, memory}, or [] when the system would not say. The
    memory is the process's working set in bytes, the memory it has in RAM as Task Manager and ps report it, or None."""
    try:
        if WINDOWS and shutil.which("wmic"):
            # wmic answers in about a third of the time PowerShell takes to start, which matters on the busy machine
            # this command is for; newer Windows no longer installs it, and PowerShell below is the way there. Its
            # table has the columns in the alphabet's order, the command line first, so a comma inside one is kept.
            result = subprocess.run(["wmic", "process", "get", "CommandLine,Name,ParentProcessId,ProcessId,WorkingSetSize",
                                     "/format:csv"],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=60)
            found, pending = [], ""
            node = (os.environ.get("COMPUTERNAME") or "").lower() + ","
            for line in result.stdout.decode("oem", "replace").splitlines():
                # A command line can hold a line break, as `python -c` with a script of several lines does, and wmic
                # writes it as it is: the row goes on until a line ends with the process's numbers. A row is begun
                # by the machine's name, so a row that never ended is let go when the next one begins.
                if not pending and (not line.strip() or line.startswith("Node,")):
                    continue
                if pending and node != "," and line.lower().startswith(node):
                    pending = ""
                pending = pending + "\n" + line if pending else line.strip()
                parts = pending.rstrip().split(",", 1)[-1].rsplit(",", 4)
                memory = parts[-1].strip()
                if len(parts) == 5 and parts[2].isdigit() and parts[3].isdigit() and (memory.isdigit() or not memory):
                    pending, parts[4] = "", memory
                    # wmic's table is made by a style sheet that writes &, < and > as &amp;, &lt; and &gt;: a build
                    # showed as "tsc -b &amp;&amp; vite build", and a heavy pattern was matched against that text.
                    command, name = html.unescape(parts[0]), html.unescape(parts[1])
                    found.append({"pid": int(parts[3]), "ppid": int(parts[2]), "name": name, "command": command or name,
                                  "memory": int(parts[4]) if parts[4].isdigit() else None})
            if found:
                return found
        if WINDOWS:
            script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process | "
                      "Select-Object ProcessId,ParentProcessId,Name,CommandLine,WorkingSetSize | ConvertTo-Json -Compress")
            result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=60)
            rows = json.loads(result.stdout.decode("utf-8", "replace") or "[]")
            rows = [rows] if isinstance(rows, dict) else rows
            return [{"pid": int(row.get("ProcessId") or 0), "ppid": int(row.get("ParentProcessId") or 0),
                     "name": row.get("Name") or "", "command": row.get("CommandLine") or row.get("Name") or "",
                     "memory": int(row["WorkingSetSize"]) if str(row.get("WorkingSetSize") or "").isdigit() else None}
                    for row in rows]
        result = subprocess.run(["ps", "-e", "-ww", "-o", "pid=,ppid=,rss=,args="], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=60)
        found = []
        for line in result.stdout.decode("utf-8", "replace").splitlines():
            parts = line.split(None, 3)
            if len(parts) == 4 and parts[0].isdigit() and parts[1].isdigit():
                found.append({"pid": int(parts[0]), "ppid": int(parts[1]),
                              "name": os.path.basename(parts[3].split(" ")[0]), "command": parts[3],
                              "memory": int(parts[2]) * 1024 if parts[2].isdigit() else None})    # ps counts in KB
        return found
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []


def children_of(snapshot):
    """Each process's children, as {pid: [child pids]}."""
    children = {}
    for process in snapshot:
        if process["ppid"] != process["pid"]:
            children.setdefault(process["ppid"], []).append(process["pid"])
    return children


def below(pids, snapshot, children=None):
    """The processes given and every process below them, as a set of pids."""
    children = children_of(snapshot) if children is None else children
    found, todo = set(), list(pids)
    while todo:
        pid = todo.pop()
        if pid not in found:
            found.add(pid)
            todo.extend(children.get(pid, []))
    return found


def memory_of(pids, snapshot):
    """The memory of the processes named, in bytes, each counted once; None when none of them is listed with it."""
    by_pid = {p["pid"]: p.get("memory") for p in snapshot}
    known = [by_pid[pid] for pid in pids if by_pid.get(pid) is not None]
    return sum(known) if known else None


def machine_memory():
    """The machine's memory as {"total", "available"} in bytes, or None where the system would not say. Available is
    what a new program can have without anything being written out to disk: on Linux MemAvailable, on macOS the pages
    free, inactive and speculative."""
    try:
        if WINDOWS:
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile",
                                                           "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual",
                                                           "ullAvailExtendedVirtual")]

            status = Status()
            status.dwLength = ctypes.sizeof(Status)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return {"total": int(status.ullTotalPhys), "available": int(status.ullAvailPhys)}
        if os.path.exists("/proc/meminfo"):
            values = {}
            with open("/proc/meminfo", encoding="ascii", errors="replace") as handle:
                for line in handle:
                    name, _, rest = line.partition(":")
                    words = rest.split()
                    if words and words[0].isdigit():
                        values[name] = int(words[0]) * 1024
            if "MemTotal" in values and "MemAvailable" in values:
                return {"total": values["MemTotal"], "available": values["MemAvailable"]}
            return None
        if sys.platform == "darwin":
            def run(*command):
                return subprocess.run(list(command), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      stdin=subprocess.DEVNULL, timeout=10).stdout.decode("ascii", "replace")
            total, stat = run("sysctl", "-n", "hw.memsize").strip(), run("vm_stat")
            page = re.search(r"page size of (\d+) bytes", stat)
            pages = re.findall(r"^Pages (?:free|inactive|speculative):\s+(\d+)", stat, re.MULTILINE)
            if total.isdigit() and page and pages:
                return {"total": int(total), "available": sum(int(n) for n in pages) * int(page.group(1))}
        return None
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        return None


def size(amount):
    """A number of bytes as the person reads it: 1.2 GB, or 350 MB below a gigabyte."""
    if amount >= 1024 ** 3:
        return f"{amount / 1024 ** 3:.1f} GB"
    return f"{max(1, int(round(amount / 1024 ** 2)))} MB"


def listening():
    """The TCP ports each process listens on, as {pid: [ports]}, or None when the system has no tool that says."""
    def run(*command):
        try:
            result = subprocess.run(list(command), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.decode("utf-8", "replace") if result.returncode == 0 else None

    ports = {}

    def add(pid, port):
        if str(port).isdigit() and int(port) not in ports.setdefault(int(pid), []):
            ports[int(pid)].append(int(port))

    if WINDOWS:
        out = run("netstat", "-ano")
        if out is None:
            return None
        for line in out.splitlines():
            parts = line.split()
            # A listening row is the one whose far end is port 0; the word for "listening" depends on the language.
            if len(parts) == 5 and parts[0] == "TCP" and parts[2].endswith(":0") and parts[4].isdigit():
                add(parts[4], parts[1].rsplit(":", 1)[-1])
        return ports
    out = run("ss", "-ltnpH")
    if out is not None:
        for line in out.splitlines():
            parts = line.split()
            found = re.search(r"pid=(\d+)", line)
            if len(parts) >= 4 and found:
                add(found.group(1), parts[3].rsplit(":", 1)[-1])
        return ports
    out = run("lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-F", "pn")
    if out is None:
        return None
    pid = None
    for line in out.splitlines():
        if line.startswith("p") and line[1:].isdigit():
            pid = line[1:]
        elif line.startswith("n") and pid:
            add(pid, line.rsplit(":", 1)[-1])
    return ports


# Claude Desktop starts every session's claude.exe with the main checkout as --project-config-root, a session in a
# worktree too, so that path says where the project's settings are, not where the session works.
CONFIG_ROOT = re.compile(r"--project-config-root(?:=|\s+)(?:\"[^\"]*\"|'[^']*'|\S+)")


def owner(command, trees):
    """The worktree whose path a command line names, the longest when one path lies inside another, as a worktree
    under the main checkout does. None when it names none."""
    command = CONFIG_ROOT.sub(" ", command)
    text = same(command) if WINDOWS else command.replace("\\", "/")
    best = None
    for tree in trees:
        path = same(tree["path"])
        if re.search(re.escape(path) + r"(?![A-Za-z0-9._-])", text) and (best is None or len(path) > len(same(best["path"]))):
            best = tree
    return best


def owners(snapshot, trees, session_pids=None):
    """The worktree each process belongs to, as {pid: worktree or None}. A session's own process (session_pids, from
    the sessions Claude Code lists) belongs to the session's worktree; any other process to the worktree its command
    line names. A process that names none, such as `cmd.exe /d /s /c tsc -b && vite build`, takes the worktree of its
    children when every one of them belongs to the same, each judged the same way, and otherwise that of its nearest
    parent that belongs to one: a session's shell, the session itself. The children count only when all of them
    agree, because a system process such as services.exe has a hundred children and belongs to none of them."""
    session_pids = session_pids or {}
    direct = {p["pid"]: session_pids.get(p["pid"]) or owner(p["command"], trees) for p in snapshot}
    parent = {p["pid"]: p["ppid"] for p in snapshot}
    children = children_of(snapshot)
    judged = {}

    def from_below(pid, seen):
        # Judged from the bottom up, so that a chain of processes that name no path, such as Git Bash's
        # `bash -> npx -> cmd /c vitest -> node .../vitest.mjs`, takes the worktree its last one names. Git Bash's
        # processes report a parent that has already exited, so from them only the way down is open.
        if pid in judged:
            return judged[pid]
        if pid in seen:
            return None
        seen.add(pid)
        tree = direct.get(pid)
        if tree is None:
            kids = [from_below(kid, seen) for kid in children.get(pid, [])]
            if kids and all(kid is not None and kid is kids[0] for kid in kids):
                tree = kids[0]
        judged[pid] = tree
        return tree

    found = {}
    for process in snapshot:
        pid = process["pid"]
        tree = from_below(pid, set())
        if tree is not None and tree.get("main") and pid not in session_pids:
            # A path in the main checkout is a weak sign: worktrees share folders with it through links, such as
            # node_modules, and a test runner in a worktree starts its workers from there. The nearest parent that
            # belongs to a worktree decides.
            seen, up = {pid}, parent.get(pid)
            while up and up not in seen and direct.get(up) is None:
                seen.add(up)
                up = parent.get(up)
            if direct.get(up) is not None:
                tree = direct[up]
        seen, up = {pid}, parent.get(pid)
        while tree is None and up and up not in seen:
            seen.add(up)
            tree = direct.get(up)
            up = parent.get(up)
        found[pid] = tree
    return found


def heavy_patterns(config):
    """The repository's heavy patterns, compiled; one that is not a regular expression is named and left out."""
    compiled = []
    for words in settings(config).get("heavy") or []:
        try:
            compiled.append(re.compile(str(words), re.IGNORECASE))
        except re.error as problem:
            print(f"bowline crew: the heavy pattern {words!r} in {common.CONFIG_FILE} is not a regular expression ({problem}); left out.",
                  file=sys.stderr)
    return compiled


CREW_PROCESS = re.compile(r"(?:bowline\.py|run\.mjs|crew\.py)\S*[\"']?\s+(?:crew\b|run\b)")


def ancestors(starts, snapshot):
    """The processes given and every parent of each, up to the first that is not listed, as a set of pids."""
    parents = {process["pid"]: process["ppid"] for process in snapshot}
    chain = set()
    for pid in starts:
        while pid and pid not in chain:
            chain.add(pid)
            pid = parents.get(pid)
    return chain


def crew_chain(snapshot):
    """The processes that are a bowline crew command or one of its parents, this one included. A waiting
    `crew run -- <a heavy command>` names the heavy command in its own command line, and so does the shell that started
    it; neither is the heavy process, and two waiting sessions must not wait for each other."""
    return ancestors([os.getpid()] + [p["pid"] for p in snapshot
                                      if CREW_PROCESS.search(p["command"]) and re.search(r"\bcrew\b", p["command"])],
                     snapshot)


def heavy_now(snapshot, patterns):
    """The processes that match a heavy pattern, leaving out the crew commands and their parents."""
    if not patterns:
        return []
    skip = crew_chain(snapshot)
    return [p for p in snapshot if p["pid"] not in skip and any(pattern.search(p["command"]) for pattern in patterns)]


def shown(command, width=100):
    command = " ".join(command.split())
    return command if len(command) <= width else command[:width - 3] + "..."


# A session's own commands. Claude Code runs a command of its Bash tool in a shell that sources the session's shell
# snapshot and then runs `eval '<the command>' < /dev/null && pwd -P >| <a file>`, the file being where the shell's
# folder is kept for the next command; a command of its PowerShell tool runs in cmd.exe or PowerShell started with its
# script in the variable below, so the command line never shows the script. Its MCP servers, its hooks, its console
# host and the shell's startup, which writes the snapshot, are started otherwise. So a shell of that shape below a
# session's claude process is a command the session runs, and one that runs after the session's turn has ended is a
# background command: on 2026-11-21 a background `git push` of 21 MB ran for 45 minutes after its session went idle.
SHELL_EVAL = re.compile(r"\beval '((?:[^']|'\\'')*)'")
POWERSHELL_TOOL = "CLAUDE_CODE_SHELL_LAUNCHER_SCRIPT"
WRAPPERS = {"cmd.exe", "conhost.exe", "chcp.com", "powershell.exe", "pwsh.exe", "pwsh"}


def tool_shell(command):
    """Whether a command line is a shell Claude Code started for a command of its Bash or PowerShell tool."""
    return "pwd -P >|" in command or POWERSHELL_TOOL in command


def tool_command(process, by_pid, children, tree_path=None):
    """What a tool's shell runs, as a person reads it: the Bash tool's command as the shell evaluates it; for the
    PowerShell tool, the first process below its shell that is not a shell or a console, else only that a PowerShell
    command runs."""
    found = SHELL_EVAL.search(process["command"])
    if found:
        return plain_command(found.group(1).replace("'\\''", "'").replace('\\"', '"'), tree_path)
    todo, seen = list(children.get(process["pid"], [])), set()
    while todo:
        pid = todo.pop(0)
        if pid in seen or pid not in by_pid:
            continue
        seen.add(pid)
        if by_pid[pid]["name"].lower() not in WRAPPERS:
            return plain_command(by_pid[pid]["command"], tree_path)
        todo.extend(children.get(pid, []))
    return "a PowerShell command" if POWERSHELL_TOOL in process["command"] else "a shell command"


def live_commands(pid, by_pid, children, skip=(), tree_path=None):
    """The commands a session's own Bash and PowerShell tools run now, as [{"pid", "command"}]: each tool's shell below
    the session's claude process, the outermost of a chain, since Git Bash starts a second bash below the first. A
    shell in skip, such as the one that runs this look, is left out."""
    found, todo, seen = [], list(children.get(pid, [])), {pid}
    while todo:
        kid = todo.pop(0)
        if kid in seen or kid not in by_pid:
            continue
        seen.add(kid)
        if tool_shell(by_pid[kid]["command"]):
            if kid not in skip:
                found.append({"pid": kid, "command": tool_command(by_pid[kid], by_pid, children, tree_path)})
            continue                                # what runs below it is the command itself
        todo.extend(children.get(kid, []))
    return found


# The claims.

class Lock:
    """One writer of the crew's records at a time, across sessions: a file made only when it does not exist. A lock a
    stopped command left behind is taken over once it is older than any honest use of it. wait is how long to try
    before giving up with SystemExit; a hook gives HOOK_LOCK_SECONDS."""

    def __init__(self, folder, wait=LOCK_WAIT_SECONDS):
        self.path = os.path.join(folder, "lock")
        self.wait = wait

    def __enter__(self):
        with common.part("lock"):
            return self.take()

    def take(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        deadline = time.time() + self.wait
        while True:
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                common.HELD.add(self.path)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.path) > LOCK_STALE_SECONDS:
                        os.remove(self.path)
                        continue
                except OSError:
                    continue
                if time.time() > deadline:
                    raise SystemExit("bowline crew: another session is writing the crew's records and did not finish; try again.")
                time.sleep(0.1)

    def __exit__(self, *exc):
        common.HELD.discard(self.path)
        try:
            os.remove(self.path)
        except OSError:
            pass
        return False


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = f"{path}.{os.getpid()}.tmp"
    with open(temp, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, indent=2)
        handle.write("\n")
    common.replace_file(temp, path)


def claims_path(root):
    return os.path.join(state_dir(root), "claims.json")


def load_claims(root):
    return [c for c in read_json(claims_path(root), {}).get("claims") or [] if isinstance(c, dict) and c.get("key")]


def fold(key):
    """A key as two spellings of it compare. A claim keeps the spelling it was typed in, because a file's name is
    shown as its holder wrote it; File:README.md and file:readme.md are still one claim."""
    return str(key).strip().lower()


def exclusive(key):
    """Whether only one worktree may hold a key. Several may wait on the same push."""
    return not fold(key).startswith("waits:")


def number_lists(config):
    """The numbered lists the repository names, as {name: (file, compiled pattern)}."""
    lists = {}
    for name, entry in (settings(config).get("numbers") or {}).items():
        if not isinstance(entry, dict) or not entry.get("file"):
            continue
        try:
            lists[str(name).lower()] = (entry["file"], re.compile(entry.get("pattern") or NUMBER_PATTERN, re.MULTILINE))
        except re.error as problem:
            print(f"bowline crew: the pattern of the numbered list {name!r} in {common.CONFIG_FILE} is not a regular "
                  f"expression ({problem}); left out.", file=sys.stderr)
    return lists


def numbers_in(text, pattern):
    """The numbers a numbered list holds, as (number, line) pairs in the order they appear."""
    found = []
    for match in pattern.finditer(text or ""):
        digits = next((group for group in match.groups() if group and group.isdigit()), None)
        if digits:
            found.append((int(digits), text.count("\n", 0, match.start(match.lastindex or 0)) + 1))
    return found


def file_at(root, ref, path):
    """A file's text as a commit holds it, or '' when the commit has none."""
    code, out = git(root, "show", f"{ref}:{path.replace(os.sep, '/')}")
    return out if code == 0 else ""


def file_here(tree_path, path):
    try:
        return common.read_text(os.path.join(tree_path, path))
    except OSError:
        return ""


def number_of(key, lists):
    """(list name, number) when a key is a number of one of the repository's lists, else None."""
    name, _, digits = fold(key).partition(":")
    return (name, int(digits)) if name in lists and digits.isdigit() else None


def settle(claims, trees, here, lists, base, root, unreachable=()):
    """The claims that still stand, and why each of the others was dropped. A claim of a worktree that no longer exists
    is dropped by whoever looks. A number that has reached the pushed branch is dropped only from the worktree that
    holds it, so that its holder is the one told."""
    # A worktree this system cannot enter is still one git lists, and a session on the system that made it may hold
    # claims there; only a worktree git no longer lists has given its claims up.
    alive = {same(tree["path"]) for tree in trees} | {same(path) for path in unreachable}
    landed = {}
    kept, dropped = [], []
    for claim in claims:
        if same(claim.get("worktree") or "") not in alive:
            dropped.append((claim, "its worktree is gone"))
            continue
        numbered = number_of(claim["key"], lists)
        if numbered and base and same(claim["worktree"]) == same(here["path"]):
            name = numbered[0]
            if name not in landed:
                landed[name] = {n for n, _ in numbers_in(file_at(root, base, lists[name][0]), lists[name][1])}
            if numbered[1] in landed[name]:
                dropped.append((claim, f"{base} now holds it"))
                continue
        kept.append(claim)
    return kept, dropped


def holder_name(claim, trees):
    for tree in trees:
        if same(tree["path"]) == same(claim.get("worktree") or ""):
            return tree["name"]
    return claim.get("worktree") or "a worktree that is gone"


def now_stamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


# Whose an entry is.
#
# Several sessions can work in one folder, such as a repository's main checkout with no worktrees at all: on 2026-12-04
# thirteen did, and each one's `crew say` replaced the others', `crew claim` told the second session that the first's
# claim was its own, and `crew release --all` gave back every session's claims. So a claim, a place in the push queue
# and what a session says of itself carry the session that wrote them, the id Claude Code gives every command it runs
# as CLAUDE_CODE_SESSION_ID and every hook as session_id, and an entry is a session's own only when both the folder
# and the session match.

def this_session():
    """The id of the Claude Code session this command runs in, or None outside one, as in a person's own terminal. A
    conversation that was cleared and then resumed under its old id acts as the session the clear made of it, and a
    session the desktop app cleared holds what its earlier ids held (own_session)."""
    return own_session(os.environ.get("CLAUDE_CODE_SESSION_ID") or None)


def entry_session(entry):
    """The session an entry is of: the one that wrote it, or the id that session goes on under after a /clear."""
    return current_session(str(entry.get("session") or "") or None)


# A clear.
#
# /clear starts a conversation again under a new session id in the same Claude Code process (observed with Claude Code
# 2.1.333 on 2026-12-04; --resume, --continue and /compact keep the id, --fork-session gives a new one to a session
# that goes on beside the first). Read by id alone, what the session held before the clear became another session's:
# `crew claim` refused it its own claim, and `release --all` left it, until the old id had been quiet for
# crew.activeMinutes. The hook at the end of the old session gets reason "clear", the hook at the start of the new one
# source "clear", and both run with the process's id in CLAUDE_PID, which nothing else in their input links. So the
# two hooks pair up by that process id, whichever runs first, and the link from the old id to the new one is kept for
# every repository on this machine, since a session can work in a repository other than the folder it started in.
# Every entry's session is read through it.

CLEAR_PAIR_SECONDS = 120
CLEAR_LINK_DAYS = 30
_LINKS = {}


def clears_path():
    """Where the links between a session's ids before and after a clear are kept: Claude Code's configuration folder,
    because a process id means something only on its own machine."""
    return os.path.join(common.config_dir(), "bowline", "crew", "cleared.json")


def session_links():
    """{an id before a clear: the id after it}, for the clears of the last CLEAR_LINK_DAYS on this machine. Read again
    whenever the file changed, since a look drawn again and again outlives a clear."""
    path = clears_path()
    try:
        stamp = os.path.getmtime(path)
    except OSError:
        return {}
    cached = _LINKS.get(path)
    if cached and cached[0] == stamp:
        return cached[1]
    links = {}
    for old, link in (read_json(path, {}).get("links") or {}).items():
        if isinstance(link, dict) and link.get("to"):
            links[str(old)] = str(link["to"])
    _LINKS[path] = (stamp, links)
    return links


def current_session(session):
    """The id a session goes on under now: its own, or the one a clear gave it, through as many clears as it had. The
    links the hooks around /clear wrote come first, then the ones this process read of Claude Desktop (_APP_LINKS)."""
    links = session_links() if session else {}
    seen = set()
    while session and session not in seen and (session in links or session in _APP_LINKS):
        seen.add(session)
        session = links.get(session) or _APP_LINKS[session]
    return session


def note_clear(facts):
    """For the hooks around /clear: the end of the old session (reason "clear") and the start of the new one (source
    "clear") each leave their id under the process's; the second to run links the two. The question the old id waited
    on the person for is taken back, since a clear answers nothing and the new conversation asks nothing; for that the
    repository's lock is waited for only HOOK_LOCK_SECONDS, after the link is written under its own lock, and a
    question left by a lock still held is taken back at the new id's next prompt (clear_asks reads it through the
    link). Nothing happens without CLAUDE_PID, or for any other end or start."""
    event, session, pid = facts.get("hook_event_name"), str(facts.get("session_id") or ""), os.environ.get("CLAUDE_PID")
    if event == "SessionEnd" and facts.get("reason") == "clear":
        side, other = "ended", "started"
    elif event == "SessionStart" and facts.get("source") == "clear":
        side, other = "started", "ended"
    else:
        return None
    if not session or not pid:
        return None
    now, path, old = time.time(), clears_path(), None
    with Lock(os.path.dirname(path)):
        record = read_json(path, {})
        pending = [p for p in record.get("pending") or []
                   if isinstance(p, dict) and now - (p.get("seconds") or 0) <= CLEAR_PAIR_SECONDS]
        links = {k: v for k, v in (record.get("links") or {}).items()
                 if isinstance(v, dict) and now - (v.get("seconds") or 0) <= CLEAR_LINK_DAYS * DAY}
        match = next((p for p in pending if str(p.get("pid")) == pid and p.get(other)), None)
        if match:
            pending.remove(match)
            old, new = (session, str(match[other])) if side == "ended" else (str(match[other]), session)
            if old == new:
                old = None
            else:
                links[old] = {"to": new, "seconds": now}
        else:
            pending.append({"pid": pid, side: session, "seconds": now})
        write_json(path, {"pending": pending, "links": links})
    root = common.repo_root(facts.get("cwd") or os.getcwd()) if old else None
    if root and any(str(a.get("session") or "") == old for a in load_asks(root)):
        change_asks(root, lambda asks: [a for a in asks if str(a.get("session") or "") != old], HOOK_LOCK_SECONDS)
    return old


# A clear in Claude Desktop.
#
# The desktop app clears a session its own way: it ends the session's Claude Code process and starts a new one under a
# new id, whose hook at the start is given source "startup", not "clear", so the hooks above never pair. Observed with
# Claude Desktop and Claude Code 2.1.335 on 2026-12-06, in three clears of one session: each new id was refused the
# claim the first id had taken, as another session's, and cleared.json was not written. The app keeps the link itself,
# in two places, neither documented, and both are read. The new id's transcript begins with a record
# {"type": "derived-from", "sessions": [{"id": <the id before the clear>, "via": "clear"}]}, which the session reads of
# itself through own_session, whatever it runs. The app's record of the session lists every earlier id as
# priorCliSessionIds, which desktop_sessions reads of every session, as a look does. A "via" other than "clear", such
# as the "launch" found in other transcripts, is not taken for a clear and links nothing. These links are kept in the
# process that read them and are never written: the app's record and the transcripts already keep them.

_APP_LINKS = {}
DERIVED_LINES = 8
DERIVED_LINE_BYTES = 64 * 1024
CLEARS_TRACED = 64


def transcript_of(session, near=None):
    """The transcript of a session on this machine, or None: <Claude config>/projects/<a project's folder>/<id>.jsonl,
    looked for first in the folder of the transcript `near`, since a clear keeps the conversation's folder."""
    if not session or not re.fullmatch(r"[A-Za-z0-9_-]+", session):
        return None
    name = session + ".jsonl"
    if near and os.path.isfile(os.path.join(os.path.dirname(near), name)):
        return os.path.join(os.path.dirname(near), name)
    projects = os.path.join(common.config_dir(), "projects")
    try:
        folders = os.listdir(projects)
    except OSError:
        return None
    for folder in folders:
        path = os.path.join(projects, folder, name)
        if os.path.isfile(path):
            return path
    return None


def cleared_from(transcript):
    """The id a conversation had before Claude Desktop cleared it, read from the first records of its transcript, or
    None for one that no clear started."""
    try:
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            for _ in range(DERIVED_LINES):
                line = handle.readline(DERIVED_LINE_BYTES)
                if not line:
                    return None
                if '"derived-from"' not in line:
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(record, dict) or record.get("type") != "derived-from":
                    continue
                for source in record.get("sessions") or []:
                    if isinstance(source, dict) and source.get("via") == "clear" and source.get("id"):
                        return str(source["id"])
                return None
    except (OSError, TypeError, ValueError):
        return None
    return None


def own_session(session, transcript=None):
    """The id a command or a hook's session goes on under (current_session), after reading back through its
    transcript, and the transcripts before it, the ids it had before Claude Desktop cleared it: what those ids held is
    this session's, in this process. transcript is the hook's transcript_path; a command looks the session's up."""
    if not session:
        return session
    path = transcript if isinstance(transcript, str) and transcript else transcript_of(session)
    seen = {session}
    newer = session
    for _ in range(CLEARS_TRACED):
        older = cleared_from(path) if path else None
        if not older or older in seen:
            break
        _APP_LINKS[older] = newer
        seen.add(older)
        path, newer = transcript_of(older, near=path), older
    return current_session(session)


def entry_seconds(entry):
    """When an entry was written, in seconds since 1970, or None: its seconds, else its minute ("since" or "at")."""
    if isinstance(entry.get("seconds"), (int, float)):
        return float(entry["seconds"])
    for key in ("since", "at"):
        try:
            return datetime.datetime.strptime(str(entry.get(key)), "%Y-%m-%d %H:%M").timestamp()
        except ValueError:
            continue
    return None


def owned(entry, here_path, session):
    """Whether an entry of the crew's records is the caller's own: written in the caller's folder, by the same session.
    An entry that names no session, kept by an older bowline or written from a shell outside Claude Code, belongs to
    its whole folder, as every entry did before; so does everything to a caller that is no session, such as the
    person in a terminal, who can so give back a claim that a closed session left."""
    if same(entry.get("worktree") or "") != same(here_path):
        return False
    theirs, session = entry_session(entry), current_session(session)
    return not theirs or not session or theirs == session


class OpenSessions:
    """Which Claude Code sessions are still open, for deciding what an entry of a session that has ended is worth. A
    session is open while `claude agents` lists it, in any state, while it is in Claude Desktop's sidebar and not
    archived, or while its transcript was written within crew.activeMinutes, which covers a session the list leaves
    out, such as one started from a terminal run as administrator; an entry written after the list was made counts as
    open too. rows are what `claude agents --json` listed and at when; without them, fresh asks claude now (a second or
    so, so only where a decision needs it) and otherwise the last look's record (sessions.json) is read. When no list
    can be had, every session counts as open. A session that ended is the one that wrote an entry and is in none of
    these: closed, archived, or one whose id changed while its conversation went on."""

    def __init__(self, root, config, rows=None, at=None, fresh=False, desktop=None, extra=()):
        if rows is None and fresh:
            at = time.time()
            rows = fetch_sessions(root, config)
        if rows is None:
            record = read_json(sessions_path(root), None)
            if isinstance(record, dict) and isinstance(record.get("sessions"), list) and time.time() - (record.get("at") or 0) <= DAY:
                rows, at = record["sessions"], record.get("at")
        self.at = at
        self.titles = {}
        self.listed = None if rows is None else set(extra)
        for row in rows or []:
            if isinstance(row, dict) and row.get("sessionId"):
                sid = str(row["sessionId"])
                self.listed.add(sid)
                name = " ".join(str(row.get("name") or "").split())
                if name:
                    self.titles[sid] = name
        self.sidebar = set()
        for record in desktop_sessions(config) if desktop is None else desktop:
            for cli in record["cli"]:
                if record["title"]:
                    self.titles[cli] = record["title"]          # the app's full title; `claude agents` cuts it
                if not record["archived"]:
                    self.sidebar.add(cli)
        self.minutes = settings(config).get("activeMinutes") or 30

    def title(self, session):
        return self.titles.get(session)

    def gone(self, entry, now=None):
        """Whether the session an entry names has ended. An entry that names none never has."""
        session = entry_session(entry)
        if not session or self.listed is None or session in self.listed or session in self.sidebar:
            return False
        stamp = entry_seconds(entry)
        if stamp is not None and self.at is not None and stamp >= self.at:
            return False
        try:
            wrote = os.path.getmtime(os.path.join(common.project_folder(entry["worktree"]), session + ".jsonl"))
        except (OSError, KeyError, TypeError, ValueError):
            wrote = None
        now = time.time() if now is None else now
        return not (wrote and now - wrote <= self.minutes * 60)


def session_words(session, sessions=None):
    """A session named for a person: its title in quotation marks and the start of its id, or the id alone."""
    title = sessions.title(session) if sessions else None
    return (quoted(title) + f" (session {session[:8]})") if title else f"session {session[:8]}"


class Place:
    """Where a crew command runs: the repository, its worktrees, this worktree, the configuration and the base; and
    the session it runs in, or None."""

    def __init__(self, start):
        self.root = common.repo_root(start)
        if not self.root:
            raise SystemExit("bowline crew: not inside a git repository. Run it from a repository, or name one with --repo.")
        self.config = common.load_config(self.root)
        self.unreachable = []
        self.trees = worktrees(self.root, self.unreachable)
        self.here = mine(self.trees, self.root)
        self.lists = number_lists(self.config)
        self.base = base_ref(self.root, self.config)
        self.session = this_session()

    def mine(self, entry):
        """Whether an entry is this session's own; see owned."""
        return owned(entry, self.here["path"], self.session)

    def whose(self):
        """What owns what this command takes, in words: this session, or this worktree outside a session."""
        return "this session" if self.session else "this worktree"

    def settled(self, write=True):
        """The standing claims, after dropping the ones that no longer hold; call with the lock held to write."""
        kept, dropped = settle(load_claims(self.root), self.trees, self.here, self.lists, self.base, self.root,
                               self.unreachable)
        if dropped and write:
            write_json(claims_path(self.root), {"claims": kept})
        return kept, dropped


def beside(place, claims, keys=None):
    """The claims another session holds in this worktree, of the keys given or of any: the ones whose holder may have
    ended, which only a list of the sessions asked now can tell."""
    return [c for c in claims if same(c.get("worktree") or "") == same(place.here["path"]) and not place.mine(c)
            and (keys is None or fold(c["key"]) in keys)]


def do_claim(options):
    place = Place(options.repo)
    key = options.key.strip()
    # A claim another session of this worktree holds is refused while that session is open, and is this session's to
    # take when it has ended, so the sessions are asked first, outside the lock, and only when that can happen.
    sessions = None
    if place.session and not options.new and beside(place, load_claims(place.root), {fold(key)}):
        sessions = OpenSessions(place.root, place.config, fresh=True)
    with Lock(state_dir(place.root)):
        claims, _ = place.settled()
        if options.new:
            key = fold(key)
            if key not in place.lists:
                known = ", ".join(sorted(place.lists)) or "none"
                print(f"bowline crew: {common.CONFIG_FILE} names no numbered list called {key!r} (crew.numbers names: {known}).",
                      file=sys.stderr)
                return 2
            path, pattern = place.lists[key]
            seen = [n for n, _ in numbers_in(file_at(place.root, place.base, path), pattern)] if place.base else []
            for tree in place.trees:
                seen += [n for n, _ in numbers_in(file_here(tree["path"], path), pattern)]
            for claim in claims:
                numbered = number_of(claim["key"], place.lists)
                if numbered and numbered[0] == key:
                    seen.append(numbered[1])
            key = f"{key}:{max(seen or [0]) + 1}"
        elif not re.fullmatch(r"[^\s:]+:\S.*", key):
            print("bowline crew: a claim is a kind and a name with a colon between them, such as roadmap:124, note:17 "
                  "or file:src/parser.py.", file=sys.stderr)
            return 2
        taken_over = None
        for claim in claims:
            if fold(claim["key"]) != fold(key) or not exclusive(key):
                continue
            if place.mine(claim):
                claim["why"] = options.why or claim.get("why") or ""
                if place.session:
                    claim["session"] = place.session        # a claim that named no session is now this one's
                write_json(claims_path(place.root), {"claims": claims})
                print(f"bowline crew: {key} was already {place.whose()}'s.")
                return 0
            why = f": {claim['why']}" if claim.get("why") else ""
            if same(claim["worktree"]) == same(place.here["path"]):
                holder = entry_session(claim)
                if sessions is not None and sessions.gone(claim):
                    taken_over = holder
                    continue
                print(f"bowline crew: {key} is taken by another session in this worktree, "
                      f"{session_words(holder, sessions)}, since {claim.get('since')}{why}. Sessions that share one "
                      "folder are told apart by their session id. Take another, or ask that session with SendMessage.")
                return 1
            print(f"bowline crew: {key} is taken by {holder_name(claim, place.trees)} since {claim.get('since')}{why}. "
                  "Take another, or ask that session with SendMessage.")
            return 1
        claims = [c for c in claims if not (fold(c["key"]) == fold(key) and same(c["worktree"]) == same(place.here["path"])
                                            and (place.mine(c) or entry_session(c) == taken_over))]
        claims.append({"key": key, "worktree": place.here["path"], "session": place.session, "why": options.why or "",
                       "since": now_stamp(), "seconds": time.time()})
        write_json(claims_path(place.root), {"claims": claims})
    if taken_over:
        print(f"bowline crew: {key} was held by {session_words(taken_over, sessions)} in this worktree, which is no "
              f"longer open; it is {place.whose()}'s now.")
    if options.new:
        print(f"bowline crew: {key} is {place.whose()}'s: no copy of {place.lists[key.split(':')[0]][0]} in any worktree, "
              f"{place.base or 'no pushed branch'}, or claim holds a number that high. Tell the other sessions with SendMessage.")
    else:
        print(f"bowline crew: {key} is {place.whose()}'s. Tell the other sessions with SendMessage.")
    return 0


def do_release(options):
    place = Place(options.repo)
    wanted = {fold(key) for key in options.keys}
    if not wanted and not options.all:
        print("bowline crew: name the claims to give back, or --all for every claim of this worktree.", file=sys.stderr)
        return 2
    # A claim another session of this worktree holds is given back by name once that session has ended, never by --all.
    sessions = None
    if place.session and wanted and beside(place, load_claims(place.root), wanted):
        sessions = OpenSessions(place.root, place.config, fresh=True)
    with Lock(state_dir(place.root)):
        claims, _ = place.settled()
        own = [c for c in claims if place.mine(c)]
        ended = [c for c in beside(place, claims, wanted) if sessions is not None and sessions.gone(c)] if wanted else []
        gone = [c for c in own if options.all or fold(c["key"]) in wanted] + ended
        kept = [c for c in claims if c not in gone]
        if gone:
            write_json(claims_path(place.root), {"claims": kept})
    others = sorted(wanted - {fold(c["key"]) for c in gone})
    if gone:
        print("bowline crew: given back: " + ", ".join(c["key"] for c in gone) + ".")
    for claim in ended:
        print(f"bowline crew: {claim['key']} was held by {session_words(entry_session(claim), sessions)} in this "
              "worktree, which is no longer open.")
    for key in others:
        held = [c for c in claims if fold(c["key"]) == key]
        if held and same(held[0]["worktree"]) == same(place.here["path"]):
            print(f"bowline crew: {key} is held by another session in this worktree, "
                  f"{session_words(entry_session(held[0]), sessions)}, not by this one; it was left.")
        elif held:
            print(f"bowline crew: {key} is {holder_name(held[0], place.trees)}'s, not {place.whose()}'s; it was left.")
        else:
            print(f"bowline crew: nothing holds {key}.")
    if options.all:
        left = beside(place, kept)
        if left:
            print(f"bowline crew: left the claims of other sessions in this worktree: {', '.join(c['key'] for c in left)}. "
                  "Each session gives back its own.")
    if not gone and not others:
        print(f"bowline crew: {place.whose()} holds no claim.")
    return 0


# What a session says of itself.

def said_path(root):
    return os.path.join(state_dir(root), "said.json")


def load_said(root):
    """What each session last said of itself: a list of {worktree, session, words, at, seconds}, one per session, and
    one per worktree for an entry that names no session."""
    return [s for s in read_json(said_path(root), {}).get("said") or [] if isinstance(s, dict) and s.get("worktree")]


def said_by(tree_path, said):
    """What the sessions of one worktree last said, the newest first: one entry per session."""
    found = [entry for entry in said if same(entry.get("worktree") or "") == same(tree_path)]
    return sorted(found, key=lambda entry: -(said_at(entry) or 0))


def newest_said(tree_path, said):
    """What a session of one worktree said last, or None."""
    found = said_by(tree_path, said)
    return found[0] if found else None


def said_at(entry):
    """When something was said, in seconds since 1970, or None."""
    if isinstance(entry.get("seconds"), (int, float)):
        return float(entry["seconds"])
    try:
        return datetime.datetime.strptime(str(entry.get("at")), "%Y-%m-%d %H:%M").timestamp()
    except ValueError:
        return None


def do_say(options):
    place = Place(options.repo)
    limit = int(settings(place.config).get("sayChars") or 0)
    words = " ".join(" ".join(options.words).split())
    here = place.here["path"]
    if options.asks:
        return say_asks(place, words, options.clear, limit)
    who = place.whose()
    # The last look's list of the sessions, never asked here: the words of a session that has ended are dropped as
    # those of a removed worktree are, and an entry written since that list is never taken for one.
    sessions = OpenSessions(place.root, place.config)
    with Lock(state_dir(place.root)):
        # A worktree git no longer lists has nobody left to speak for it, and neither has a session that has ended.
        alive = {same(tree["path"]) for tree in place.trees} | {same(path) for path in place.unreachable}
        said = [entry for entry in load_said(place.root) if same(entry["worktree"]) in alive and not sessions.gone(entry)]

        def own(entry):
            # This session's words, and words that name no session, which the first session to speak replaces. From
            # a shell outside a session, only the latter: a person's status never takes a session's away.
            return same(entry["worktree"]) == same(here) and entry_session(entry) in (None, place.session)
        mine_now = next((entry for entry in said_by(here, said) if own(entry)), None)
        others = [entry for entry in said if not own(entry)]
        if options.clear:
            write_json(said_path(place.root), {"said": others})
            print(f"bowline crew: taken back; {who} says nothing now." if mine_now
                  else f"bowline crew: {who} had said nothing.")
            return 0
        if not words:
            if mine_now:
                print(f"bowline crew: {who} said, at {mine_now.get('at')}: \"{mine_now.get('words')}\"")
            else:
                print(f"bowline crew: {who} has said nothing. Say what you finished, what you wait on and what "
                      "you ask: crew say \"<a few sentences>\"")
            return 0
        if limit and len(words) > limit:
            print(f"bowline crew: that is {len(words)} characters, and what a session says of itself may hold {limit} "
                  f"({common.CONFIG_FILE}, crew.sayChars), so that every session can read every other's in one look. "
                  "Say what is done, what you wait on and what you ask; the rest belongs in a commit message or a "
                  "note. Nothing was changed.", file=sys.stderr)
            return 1                # refused, as a claim another worktree holds is: 2 is for a command that could not run
        write_json(said_path(place.root), {"said": others + [
            {"worktree": here, "session": place.session, "words": words, "at": now_stamp(), "seconds": time.time()}]})
    print(f"bowline crew: said, for every session that looks with `bowline crew`: {words}")
    return 0


# A question for the person.
#
# `claude agents` shows a session that ended its reply with a question to the person as plain "idle", the same as one
# that is done, and on the day this was built three such sessions were in fact waiting for the person. A session says
# so with `crew say --asks`, and the Stop hook says so for it when one of its last reply's last three lines asks one
# (question_in); the person's next prompt in that session takes it back.

QUESTION_CHARS = 300


def asks_path(root):
    return os.path.join(state_dir(root), "asks.json")


def load_asks(root):
    """The questions sessions wait on the person for, as [{"worktree", "session", "words", "seconds", "by"}]: by "say"
    when a session said so itself, by "reply" when its last reply asked one in its last three lines (question_in).
    session is Claude Code's id for the session, or None when it was not known."""
    return [a for a in read_json(asks_path(root), {}).get("asks") or [] if isinstance(a, dict) and a.get("worktree")]


def change_asks(root, change, wait=LOCK_WAIT_SECONDS):
    """Changes the questions under the crew's lock: change takes the list and returns the new one."""
    with Lock(state_dir(root), wait):
        asks = change(load_asks(root))
        write_json(asks_path(root), {"asks": asks})
    return asks


QUESTION_LINES = 3
HEADING = re.compile(r"#{1,6}\s")


def question_in(text):
    """The question a reply asks the person at its end, or None: of the reply's last three lines that hold words, the
    last that ends with a question mark, without the marks Markdown puts around a line, and of that line its last
    sentence. A question is often followed by a line or two that ask nothing: its choices, a remark, a link, or a line
    the person asked every reply to end with. A heading is never the question, because a reply that asks itself a
    question in a heading answers it below. A question in the middle of a line that goes on to say something else, or
    further up the reply, is not one the person is waited on for. The decisions entry of 2026-12-01 has the
    measurements this rests on."""
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    for line in reversed(lines[-QUESTION_LINES:]):
        bare = line.strip("*_`>#- \t").strip()
        if HEADING.match(line) or not bare.endswith("?"):
            continue
        words = " ".join(re.split(r"(?<=[.!?])\s+", bare)[-1].split())
        return words if len(words) <= QUESTION_CHARS else "..." + words[-(QUESTION_CHARS - 3):]
    return None


def note_reply(facts):
    """For the Stop hook: when the reply that just ended asks the person a question, record that its session waits for
    them; when it does not, take back what an earlier reply of the same session recorded. Claude Code gives the reply's
    text as last_assistant_message, and nothing else of it is kept. crew.asksFromReply false turns this off. The lock is
    waited for only HOOK_LOCK_SECONDS; past that, SystemExit, and the record is left as it was until the next reply.
    An entry's session is read through the link a /clear made, as everywhere."""
    root = common.repo_root(facts.get("cwd") or os.getcwd())
    session = str(facts.get("session_id") or "")
    message = facts.get("last_assistant_message")
    if not root or not session or not isinstance(message, str):
        return
    if not settings(common.load_config(root)).get("asksFromReply", True):
        return
    words = question_in(message)
    current = own_session(session, facts.get("transcript_path"))
    earlier = any(entry_session(a) == current and a.get("by") == "reply" for a in load_asks(root))
    if not words and not earlier:
        return

    def change(asks):
        kept = [a for a in asks if not (entry_session(a) == current and a.get("by") == "reply")]
        if words:
            kept.append({"worktree": root, "session": session, "words": words, "seconds": time.time(), "by": "reply"})
        return kept
    change_asks(root, change, HOOK_LOCK_SECONDS)


def clear_asks(facts):
    """For the hook before a prompt: the person has answered, so this session's questions are taken back, and any in
    its worktree that name no session. The lock is waited for only HOOK_LOCK_SECONDS; past that, SystemExit, and the
    question stays listed until the session's next reply, which records anew whether it asks one. An entry's session is
    read through the link a /clear made, so a question the clear's hook could not take back goes at the next prompt;
    so does the question of an id Claude Desktop's clear left behind, which no hook sees, at the first prompt after it."""
    root = common.repo_root(facts.get("cwd") or os.getcwd())
    session = own_session(str(facts.get("session_id") or "") or None, facts.get("transcript_path"))
    if not root:
        return

    def answered(entry):
        return (session and entry_session(entry) == session) or (not entry.get("session") and same(entry["worktree"]) == same(root))
    if any(answered(entry) for entry in load_asks(root)):
        change_asks(root, lambda asks: [entry for entry in asks if not answered(entry)], HOOK_LOCK_SECONDS)


def say_asks(place, words, clear, limit):
    """`crew say --asks`: this session waits for the person's answer to a question, shown first in every look until the
    person's next prompt. The session is the one Claude Code names in CLAUDE_CODE_SESSION_ID."""
    here = place.here["path"]
    session = os.environ.get("CLAUDE_CODE_SESSION_ID") or None

    def mine(entry):
        return same(entry["worktree"]) == same(here) and (entry.get("session") or None) == session
    current = [entry for entry in load_asks(place.root) if mine(entry)]
    if clear:
        change_asks(place.root, lambda asks: [entry for entry in asks if not mine(entry)])
        print("bowline crew: taken back; this session asks nothing now." if current else "bowline crew: this session had asked nothing.")
        return 0
    if not words:
        print(f"bowline crew: this session asks: \"{current[-1]['words']}\"" if current else
              "bowline crew: this session asks nothing. When you wait for the person's answer: crew say --asks \"<the question>\"")
        return 0
    if limit and len(words) > limit:
        print(f"bowline crew: that is {len(words)} characters, and a question may hold {limit} ({common.CONFIG_FILE}, "
              "crew.sayChars). Nothing was changed.", file=sys.stderr)
        return 1
    change_asks(place.root, lambda asks: [entry for entry in asks if not mine(entry)] + [
        {"worktree": here, "session": session, "words": words, "seconds": time.time(), "by": "say"}])
    print(f"bowline crew: asked; every look shows it first, until the person's next prompt here: {words}")
    return 0


# What a rebase and a push change.

def repeated_numbers(tree_path, lists):
    """The numbers a numbered list holds more than once in a worktree's copy, as (list, file, number, lines)."""
    found = []
    for name, (path, pattern) in sorted(lists.items()):
        lines = {}
        for number, line in numbers_in(file_here(tree_path, path), pattern):
            lines.setdefault(number, []).append(line)
        found += [(name, path, number, where) for number, where in sorted(lines.items()) if len(where) > 1]
    return found


def stale_stamps(tree_path, config):
    """The stamps that name a commit this branch does not hold, as (file, commit, how to remake it). A stamp is a file
    a build writes with the commit it was built from; a rebase gives every commit a new name, so the old name points at
    nothing. A stamp that is not there yet, or names no commit, is nobody's finding."""
    found, held = [], {}
    for entry in settings(config).get("stamps") or []:
        if not isinstance(entry, dict) or not entry.get("file"):
            continue
        match = common.COMMIT.search(file_here(tree_path, entry["file"]))
        if not match:
            continue
        commit = match.group(0)
        if commit not in held:              # git asked once per commit: a build often stamps several files with one
            held[commit] = (git(tree_path, "cat-file", "-e", commit + "^{commit}")[0] == 0
                            and git(tree_path, "merge-base", "--is-ancestor", commit, "HEAD")[0] == 0)
        if not held[commit]:
            found.append((entry["file"], commit, entry.get("remake") or ""))
    return found


def findings(root, config):
    """What the doctor says about a repository's numbered lists and stamps. Both are silent in a repository that names
    none in its .claude/bowline.json."""
    out = []
    for name, path, number, lines in repeated_numbers(root, number_lists(config)):
        out.append(common.Finding(
            "warning", f"{path} holds the number {number} {len(lines)} times, at lines {', '.join(str(n) for n in lines)}.",
            "Two sessions that each add an item to a numbered list take the same number unless one of them knows about the "
            "other, and a rebase joins both without a conflict; everything that names the number then names two items.",
            f"Give one of the items the next free number: bowline crew claim {name} --new. /bowline:crew says how sessions take numbers."))
    for path, commit, remake in stale_stamps(root, config):
        out.append(common.Finding(
            "warning", f"The stamp {path} names the commit {commit[:12]}, which is not in this branch's history.",
            "A stamp records the commit a build was made from; after a rebase that commit has a new name, so the stamp "
            "points at nothing and whatever reads it reports a build from a commit nobody can find.",
            ("Remake it: " + remake + ".") if remake else f"Remake the stamp, and name the command in {common.CONFIG_FILE} (crew.stamps)."))
    return out


def git_folder(command, word, start):
    """The folder a `git ... <word>` command works in: every `cd <path>` and `git -C <path>` before the word moves the
    folder on from the hook's working folder."""
    where = start
    before = re.split(r"\b" + word + r"\b", command, maxsplit=1)[0]
    for match in re.finditer(r"(?:\b(?:cd|pushd|Set-Location|sl)\s+|\bgit\s+-C\s*)(\"[^\"]+\"|'[^']+'|[^\s;&|]+)", before):
        path = match.group(1).strip("\"'")
        where = path if os.path.isabs(path) else os.path.join(where, path)
    return where


def hook_place(words):
    """For a hook: the place the git command worked in, when the command is one of the given git commands; else None."""
    try:
        facts = common.note_hook(json.load(sys.stdin))
    except Exception:
        return None
    command = str((facts.get("tool_input") or {}).get("command") or "")
    for word in words:
        if re.search(r"\bgit\b[^;&|]*\b" + word + r"\b", command):
            start = git_folder(command, word, facts.get("cwd") or os.getcwd())
            if not common.repo_root(start):
                return None
            place = Place(start)
            place.session = own_session(str(facts.get("session_id") or "") or None,
                                        facts.get("transcript_path")) or place.session
            return place
    return None


def say(lines, hook):
    """Prints what a check found: as a PostToolUse hook's additionalContext, which Claude Code puts next to the
    command's result, or as plain lines for a person."""
    if not lines:
        return
    if hook:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                 "additionalContext": "bowline crew, after this command:\n" + "\n".join(lines)}}))
    else:
        for line in lines:
            print(line)


def do_after_rebase(options):
    place = hook_place(("rebase", "pull")) if options.hook else Place(options.repo)
    if place is None:
        return 0
    lines = []
    for name, path, number, where in repeated_numbers(place.here["path"], place.lists):
        lines.append(f"- {path} now holds the number {number} {len(where)} times (lines {', '.join(str(n) for n in where)}). "
                     f"Give this session's item the next free number with `crew claim {name} --new`, and correct every mention of it.")
    with Lock(state_dir(place.root)):
        _, dropped = place.settled()
    for claim, reason in dropped:
        numbered = number_of(claim["key"], place.lists)
        if numbered and same(claim["worktree"]) == same(place.here["path"]):
            lines.append(f"- {claim['key']}, which this worktree claimed, is dropped: {reason}. If the item with that "
                         f"number there is not this session's, take a new one with `crew claim {numbered[0]} --new`.")
    for path, commit, remake in stale_stamps(place.here["path"], place.config):
        lines.append(f"- The stamp {path} names the commit {commit[:12]}, which is not in this branch's history any more."
                     + (f" Remake it: {remake}." if remake else " Remake it before anything reads it."))
    say(lines, options.hook)
    return 0 if options.hook or not lines else 1


def do_after_push(options, word="push"):
    """After a push, and after a commit: who waits on this worktree. A session on a branch of its own commits long
    before it pushes, and whoever waits on it would otherwise hear nothing until then. After a push only, what this
    worktree still holds, since a push is when a piece of work ends."""
    place = hook_place((word,)) if options.hook else Place(options.repo)
    if place is None:
        return 0
    with Lock(state_dir(place.root)):
        claims, _ = place.settled()
    here = place.here
    # A session that waits names the worktree as it knows it: by its folder, its path from the main checkout, or its branch.
    names = {here["short"].lower(), here["name"].lower(), here["branch"].lower()} | ({"main-checkout"} if here["main"] else set())
    waiting = [c for c in claims if fold(c["key"]).startswith("waits:") and fold(c["key"])[len("waits:"):] in names
               and same(c["worktree"]) != same(here["path"])]
    lines = []
    if waiting:
        code, head = git(here["path"], "rev-parse", "--short", "HEAD")
        lines.append(f"- {common.count(len(waiting), 'session waits', 'sessions wait')} on this worktree; after this {word} "
                     f"its HEAD is {head.strip() or 'unknown'} on {here['branch']}. If this {word} holds what one waits for, "
                     "send it the hash with SendMessage:")
        for claim in waiting:
            why = f", for: {claim['why']}" if claim.get("why") else ""
            lines.append(f"  - {holder_name(claim, place.trees)}{why} (since {claim.get('since')})")
    held = [c["key"] for c in claims if place.mine(c)] if word == "push" else []
    if held:
        lines.append(f"- {place.whose().capitalize()} still holds: {', '.join(held)}. Give back what this push finished "
                     "with `crew release <key>`.")
    if word == "push":
        lines += queue_after_push(place)
    say(lines, options.hook)
    return 0


# The turn for a heavy check.

# The first slot is the file every version of bowline knows, so that an older one waits for a newer one's check; the
# other slots are turn-2.json and on, and the small check's is turn-small.json.
TURN_FILE = re.compile(r"^turn(?:-(\d+|small))?\.json$")
SMALL = "small"
SAMPLE_SECONDS = 5
PEAK_RUNS = 3
PEAKS_KEPT = 40
ROOM = 1.1                      # a check beside another one waits for its peak and a tenth more to be free


def turn_path(root, slot=1):
    return os.path.join(state_dir(root), "turn.json" if slot == 1 else f"turn-{slot}.json")


def live_turn(path, live):
    """The turn a file holds, or None. A turn whose process is gone was left by a command that was stopped, and is
    removed; so is a file nobody finished writing. live is the set of pids running now, or None when not known."""
    turn = read_json(path, None)
    if not isinstance(turn, dict):
        if turn is not None or os.path.exists(path):
            try:
                if time.time() - os.path.getmtime(path) > LOCK_STALE_SECONDS:
                    os.remove(path)
            except OSError:
                pass
        return None
    if live and turn.get("pid") not in live:
        try:
            os.remove(path)
        except OSError:
            pass
        return None
    return turn


def turn_holders(root, snapshot):
    """Every turn held now, the oldest first, each with its slot: 1, 2 and on for a full check, "small" for the small
    one."""
    folder = state_dir(root)
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    live = {p["pid"] for p in snapshot} if snapshot else None
    found = []
    for name in names:
        match = TURN_FILE.match(name)
        turn = live_turn(os.path.join(folder, name), live) if match else None
        if turn:
            slot = match.group(1) or "1"
            found.append(dict(turn, slot=int(slot) if slot.isdigit() else slot))
    return sorted(found, key=lambda turn: str(turn.get("since") or ""))


def take_turn(root, here, command, slot=1):
    """Takes a slot of the turn when nobody holds it; only one of two sessions that try at the same moment succeeds."""
    path = turn_path(root, slot)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
        json.dump({"pid": os.getpid(), "worktree": here["path"], "command": shown(" ".join(command)), "since": now_stamp()}, out)
        out.write("\n")
    return True


def give_turn(root, slot=1):
    turn = read_json(turn_path(root, slot), None)
    if isinstance(turn, dict) and turn.get("pid") == os.getpid():
        try:
            os.remove(turn_path(root, slot))
        except OSError:
            pass


def turn_words(turn, trees):
    kind = "the small check's turn" if turn.get("slot") == SMALL else "the turn"
    return f"{kind}, held since {turn.get('since')} by {holder_name(turn, trees)} for: {turn.get('command')}"


def peaks_path(root):
    return os.path.join(state_dir(root), "peaks.json")


def load_peaks(root):
    """The memory the checks run through the turn took, newest first, as [{"command", "recent": [bytes of each of the
    last runs, newest first], "runs", "seconds", "at", "time", "small", "worktree"}]."""
    return [p for p in read_json(peaks_path(root), {}).get("peaks") or [] if isinstance(p, dict) and p.get("command")]


def peak(entry):
    """The most a command took in its last runs, in bytes, or None."""
    recent = [int(n) for n in (entry or {}).get("recent") or [] if isinstance(n, (int, float)) and n > 0]
    return max(recent) if recent else None


def record_peak(root, here, words, held, seconds, small):
    def change(peaks):
        entry = next((p for p in peaks if p["command"] == words), {"command": words})
        entry = dict(entry, recent=([held] + list(entry.get("recent") or []))[:PEAK_RUNS], runs=int(entry.get("runs") or 0) + 1,
                     seconds=int(round(seconds)), at=now_stamp(), time=time.time(), small=small, worktree=here["path"])
        rest = [p for p in peaks if p["command"] != words]
        return ([entry] + sorted(rest, key=lambda p: -float(p.get("time") or 0)))[:PEAKS_KEPT]
    with Lock(state_dir(root)):
        write_json(peaks_path(root), {"peaks": change(load_peaks(root))})


class Sampler(threading.Thread):
    """Measures the memory of a process and of every process below it, every few seconds, and keeps the most."""

    def __init__(self, pid, every):
        super().__init__(daemon=True)
        self.pid, self.every, self.peak = pid, every, None
        self.done = threading.Event()

    def run(self):
        wait = min(1.0, self.every)
        while not self.done.wait(wait):
            snapshot = processes()
            held = memory_of(below([self.pid], snapshot), snapshot) if any(p["pid"] == self.pid for p in snapshot) else None
            if held is not None and (self.peak is None or held > self.peak):
                self.peak = held
            wait = self.every


def heavy_owners(busy, snapshot, found, by_tree):
    """How many slots the heavy processes outside the turn take: one for each session that runs one below its own
    process, one for each worktree of the rest, and one for all those that belong to none. Two sessions in one folder
    that each run a full check are two checks, though they are one worktree. found is owners(); by_tree is
    sessions_by_tree()."""
    session_of = {s["pid"]: s["id"] for sessions in by_tree.values() for s in sessions if s.get("pid")}
    parents = {p["pid"]: p["ppid"] for p in snapshot}
    keys = set()
    for process in busy:
        pid, seen, owner = process["pid"], set(), None
        while pid and pid not in seen:
            if pid in session_of:
                owner = ("session", session_of[pid])
                break
            seen.add(pid)
            pid = parents.get(pid)
        if owner is None and found.get(process["pid"]):
            owner = ("worktree", same(found[process["pid"]]["path"]))
        keys.add(owner)
    return len(keys)


def room_for(small, slots, holders, outside):
    """Whether a check may start now, as far as the slots go. A full check needs a slot that neither a turn nor a heavy
    process outside the turn takes (each worktree that runs one takes a slot); the small check runs beside them, one at
    a time, while they do not already take more than the slots."""
    full = sum(1 for turn in holders if turn.get("slot") != SMALL) + outside
    if small:
        return not any(turn.get("slot") == SMALL for turn in holders) and full <= slots
    return full < slots


def run_measured(command, every):
    """Runs the command with its output passed through; returns (exit code, peak memory in bytes or None)."""
    try:
        if len(command) == 1:
            child = subprocess.Popen(command[0], shell=True)
        else:
            child = subprocess.Popen([shutil.which(command[0]) or command[0]] + command[1:])
    except OSError as problem:
        print(f"bowline crew: {command[0]} could not be started: {problem}", file=sys.stderr)
        return 2, None
    sampler = Sampler(child.pid, every)
    sampler.start()
    with child:
        try:
            code = child.wait()
        except BaseException:
            child.kill()            # as subprocess.call does when it is stopped
            raise
        finally:
            sampler.done.set()
    sampler.join(timeout=2 * every + 1)
    return code, sampler.peak


def do_run(options):
    command = [word for word in options.command if word != "--"] if options.command[:1] == ["--"] else list(options.command)
    if not command:
        print("bowline crew: name the command after two dashes: crew run -- <command> [<argument>...]", file=sys.stderr)
        return 2
    place = Place(options.repo)
    patterns = heavy_patterns(place.config)
    crew = settings(place.config)
    behind = queue_warning(place)
    if behind:
        print("\n".join(lines_of(behind, "", "  ")), file=sys.stderr, flush=True)
    minutes = options.timeout if options.timeout is not None else (crew.get("waitMinutes") or 30)
    every = max(1, options.every if options.every is not None else (crew.get("waitEverySeconds") or 15))
    sample = max(0.1, options.sample if options.sample is not None else SAMPLE_SECONDS)
    slots = max(1, int(crew.get("slots") or 1)) if str(crew.get("slots") or 1).isdigit() else 1
    small = bool(options.small)
    words = shown(" ".join(command))
    if not patterns:
        print(f"bowline crew: {common.CONFIG_FILE} names no heavy processes (crew.heavy), so only the turn is waited for.",
              file=sys.stderr)
    entry = next((p for p in load_peaks(place.root) if p["command"] == words), None)
    needs = peak(entry)
    deadline = time.time() + minutes * 60
    said, slot = None, None
    while True:
        snapshot = processes()
        holders = turn_holders(place.root, snapshot)
        managed = below([turn["pid"] for turn in holders if isinstance(turn.get("pid"), int)], snapshot)
        busy = [p for p in heavy_now(snapshot, patterns) if p["pid"] not in managed]
        by_tree = sessions_by_tree(place.trees, cached_sessions(place.root) or []) if busy else {}
        found = owners(snapshot, place.trees, session_pids(place.trees, by_tree)) if busy else {}
        outside = heavy_owners(busy, snapshot, found, by_tree)
        room = room_for(small, slots, holders, outside)
        free = machine_memory() if room and needs and (holders or busy) else None
        short = free is not None and free["available"] < needs * ROOM
        if room and not short:
            choices = [SMALL] if small else [n for n in range(1, slots + 1)
                                             if n not in {turn.get("slot") for turn in holders}]
            slot = next((n for n in choices if take_turn(place.root, place.here, command, n)), None)
            if slot is not None:
                break
        waits = []
        for process in busy[:5]:
            whose = found.get(process["pid"])
            waits.append(f"pid {process['pid']} {shown(process['command'], 70)}" + (f" ({whose['name']})" if whose else ""))
        if len(busy) > 5:
            waits.append(f"and {len(busy) - 5} more")
        waits += [turn_words(turn, place.trees) for turn in holders]
        if short:
            waits.append(f"too little memory beside them: this command took at most about {size(needs)} in its last "
                         f"runs, and {size(free['available'])} is free")
        reason = "; ".join(waits) or "another session that took the turn at the same moment"
        if reason != said:
            print(f"bowline crew: waiting for a quiet machine, up to {minutes:g} minute(s), looking every {every:g} "
                  f"second(s). Running now: {reason}." + (f" crew.slots lets {slots} full checks run at once." if slots > 1 else ""),
                  file=sys.stderr, flush=True)
            said = reason
        if time.time() >= deadline:
            print(f"bowline crew: the machine was not quiet within {minutes:g} minute(s), so the command did not run. "
                  f"Still running: {reason}. Nothing was stopped; ask that session, or try again later.", file=sys.stderr)
            return TIMED_OUT
        time.sleep(min(every, max(0.1, deadline - time.time())))
    try:
        others = [turn for turn in holders if turn.get("slot") != slot]
        if not others and not busy:
            print(f"bowline crew: the machine is quiet and the turn is this worktree's; running: {words}",
                  file=sys.stderr, flush=True)
        else:
            beside = common.count(len(others) + outside, "other check", "other checks")
            print(f"bowline crew: {'the small check' if small else 'a turn'} is this worktree's, beside {beside}"
                  + (f", with {size(free['available'])} free and at most {size(needs)} taken by this command before"
                     if free and needs else "") + f"; running: {words}", file=sys.stderr, flush=True)
        started = time.time()
        code, held = run_measured(command, sample)
        if held:
            seconds = time.time() - started
            try:
                record_peak(place.root, place.here, words, held, seconds, small)
            except (OSError, SystemExit):           # the lock was not had: the command's exit code still counts
                pass
            print(f"bowline crew: the command ended after {how_long(seconds)}, with exit code {code}; it and the processes "
                  f"it started held at most about {size(held)} of memory, measured every {sample:g} second(s).",
                  file=sys.stderr, flush=True)
        return code
    finally:
        give_turn(place.root, slot)


# Who is here.

def how_long(seconds):
    minutes = int(max(0, seconds) // 60)
    if minutes < 1:
        return "less than a minute"
    if minutes < 120:
        return common.count(minutes, "minute", "minutes")
    if minutes < 48 * 60:
        return common.count(minutes // 60, "hour", "hours")
    return common.count(minutes // (24 * 60), "day", "days")


def ago(stamp, now):
    return how_long(now - stamp) + " ago"


def survey_tree(tree, base):
    """One worktree's distance from the base and the files it changed, committed or not, as a record."""
    path = tree["path"]
    ahead = behind = not_on_base = None
    blobs = {}
    if tree.get("broken"):
        # git asked there would answer for the main checkout; nothing it said would be this worktree's.
        return {"path": path, "name": tree["name"], "branch": tree["branch"], "main": False, "head": tree.get("head"),
                "ahead": None, "behind": None, "notOnBase": None, "uncommitted": 0, "untracked": 0, "untrackedAt": None,
                "files": [], "blobs": {}, "dirty": [], "broken": True, "unanswered": []}
    # The git commands that gave no answer: a failure, or one crew.git stopped at its two minutes, which returns the
    # same. Their silence is never read as "nothing": a `git status` stopped that way once made a worktree that held
    # files not committed look as if it held none.
    unanswered = []
    if base:
        code, out = git(path, "rev-list", "--left-right", "--count", f"{base}...HEAD")
        if code == 0 and len(out.split()) == 2:
            behind, ahead = (int(n) for n in out.split())
            not_on_base = ahead
        else:
            unanswered.append("rev-list")
        if ahead:
            # A rebased commit reaches the pushed branch under another hash. git cherry compares the changes
            # themselves, and marks with + each commit whose change the pushed branch does not hold.
            code, out = git(path, "cherry", base, "HEAD")
            if code == 0:
                not_on_base = sum(1 for line in out.splitlines() if line.startswith("+"))
            else:
                unanswered.append("cherry")
        # Each committed change with the id of the content it ends in, so that two worktrees whose branches hold the
        # same commit are seen to hold the same file, not two changes of it.
        code, out = git(path, "diff", "--raw", "--no-abbrev", "--no-renames", f"{base}...HEAD")
        if code != 0:
            unanswered.append("diff")
        for line in out.splitlines() if code == 0 else []:
            facts, _, name = line.partition("\t")
            if line.startswith(":") and name and len(facts.split()) >= 4:
                blobs[name.strip('"')] = facts.split()[3]
    code, out = git(path, "status", "--porcelain", "--untracked-files=all")
    if code != 0:
        unanswered.append("status")
    dirty, untracked = [], []
    for line in out.splitlines() if code == 0 else []:
        if len(line) > 3:
            dirty.append(line[3:].split(" -> ")[-1].strip('"'))
            blobs.setdefault(dirty[-1], None)                           # changed here, in no commit yet
            if line.startswith("??"):
                untracked.append(dirty[-1])
    return {"path": path, "name": tree["name"], "branch": tree["branch"], "main": tree["main"],
            "head": tree.get("head"), "ahead": ahead, "behind": behind, "notOnBase": not_on_base,
            "uncommitted": len(dirty), "untracked": len(untracked), "untrackedAt": newest_written(path, untracked),
            "files": sorted(blobs), "blobs": blobs, "dirty": sorted(dirty), "broken": False, "unanswered": unanswered}


UNTRACKED_STATS = 2000


def newest_written(folder, paths):
    """When the newest of some files in a folder was last written, or None. Only the first UNTRACKED_STATS are asked,
    because a folder of thousands that git does not ignore, such as a dependency cache, would make every look slow."""
    newest = None
    for path in paths[:UNTRACKED_STATS]:
        try:
            stamp = os.path.getmtime(os.path.join(folder, path))
        except OSError:
            continue
        newest = stamp if newest is None or stamp > newest else newest
    return newest


def collisions(trees):
    """The files that more than one worktree changed differently, as {path: [the worktrees' names]}, from the records
    of a survey. Two worktrees whose commits end in the same content of a file, because one branch was cut from the
    other or both took the same commit, did not change it differently, and neither did one of them that goes on from
    there without a commit yet. It is a collision when their commits end in different content, or when two of them
    each hold a change that is not committed."""
    holders = {}
    for tree in trees:
        if tree.get("broken"):
            continue
        dirty = set(tree.get("dirty") or [])
        for path, blob in (tree.get("blobs") or {}).items():
            holders.setdefault(path, []).append((tree["name"], blob, path in dirty))
    return {path: [name for name, _, _ in held] for path, held in holders.items()
            if len({blob for _, blob, _ in held}) > 1 or sum(1 for _, _, dirty in held if dirty) > 1}


def survey_path(root):
    return os.path.join(state_dir(root), "changed.json")


# How many worktrees are measured at a time. Measured cold on a USB hard disk, 28 worktrees of 4,039 files each
# (plugin/docs/decisions.md, 2026-12-06): eight at a time took 228 seconds, kept 27 reads waiting at the disk on
# average, made a `git log -1` in another repository wait up to 18 seconds, and ran two git commands past their two
# minutes; two at a time took 182 seconds, 12 reads waiting, 3.3 seconds at most, none past; one at a time took 312,
# since one `git status` alone keeps about seven reads waiting.
# Warm, as on a solid-state disk, eight took 0.6 seconds and two 1.4.
SURVEY_AT_ONCE = 2


def survey(place):
    """Measures every worktree, SURVEY_AT_ONCE at a time, and keeps the result in the repository's git folder for
    whoever must answer at once. A worktree that a git command gave no answer about is measured once more when the
    others are done, alone, since what most often keeps git from answering in time is a disk busy with the rest; what
    still gets no answer is named in the worktree's "unanswered". The record is what cached_survey returns."""
    began = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=SURVEY_AT_ONCE) as pool:
        trees = list(pool.map(lambda tree: survey_tree(tree, place.base), place.trees))
    trees = [survey_tree(tree, place.base) if measured.get("unanswered") else measured
             for tree, measured in zip(place.trees, trees)]
    # "took" is how long the measuring took, which tells the check before an edit whether waiting for the next one is
    # worth it, and how long to leave the disk alone before it starts another (crew_edit.measured).
    record = {"at": time.time(), "took": round(time.monotonic() - began, 1), "base": place.base, "trees": trees}
    try:
        write_json(survey_path(place.root), record)
    except OSError:
        pass                # the record is a convenience; a look that cannot keep it still answers
    return record


def cached_survey(root):
    """What the last look or `crew refresh` measured, without starting git, or None when nothing was measured yet:
    {"at": seconds since 1970, "took": the seconds the measuring took, "base": the pushed branch or None, "trees": [{"path", "name", "branch", "main", "head":
    the commit the worktree is at, "ahead", "behind", "notOnBase": how many of the commits ahead hold a change the
    pushed branch does not (git cherry), "broken": its folder has no .git file and nothing was measured, "uncommitted":
    how many files hold a change not committed, "untracked": how many of those git does not track yet, "untrackedAt":
    when the newest of those was last written, "files": every file the worktree changed, committed or not, by its path from the
    repository's top, "blobs": {each of those files: the id of the content its commits end in, or None when no commit
    of the worktree changed it}, "dirty": the files with a change that is not committed, "unanswered": the git commands
    ("rev-list", "cherry", "diff", "status") that gave no answer, twice, so that what they would have said is not
    known; empty when every one answered}]}. collisions(record["trees"]) gives the files two worktrees changed differently. Measuring a large repository's worktrees cold took over two minutes on the first one that
    was tried, so a hook that runs before every edit reads this and lets `crew refresh` measure in the background."""
    record = read_json(survey_path(root), None)
    return record if isinstance(record, dict) and isinstance(record.get("trees"), list) else None


def shared_record(path, config):
    """Whether a file is one the repository says every session adds to (crew.shared, paths or patterns): a roadmap, a
    design document, a changelog. Two worktrees that both changed one is how the work is meant to go."""
    return any(fnmatch.fnmatchcase(path, str(pattern)) for pattern in settings(config).get("shared") or [])


def do_refresh(options):
    survey(Place(options.repo))
    return 0


def session_pids(trees, by_tree):
    """{pid: worktree} for every session whose process id is known."""
    return {session["pid"]: tree for tree in trees for session in by_tree.get(same(tree["path"]), []) if session["pid"]}


def session_state(session, now):
    """How a session stands, in a few words: busy, idle for how long, blocked, or when it last wrote. A session whose
    process was found only by Claude Code's own record of it says so."""
    words = plain_state(session, now)
    if session.get("byRecord"):
        words += ("; Claude Code's list of sessions leaves it out" if session.get("kind") == "unlisted" else
                  "; Claude Code lists it with no process") + ", and its own record of the running process names it"
        if session.get("elevated"):
            words += "; it runs as administrator"
    return words


def said_waits(session):
    """What Claude Code says a session waits on, as the end of a line: ' (Claude Code says "input needed")', or empty."""
    return f' (Claude Code says "{session["waitingFor"]}")' if session.get("waitingFor") else ""


def plain_state(session, now):
    status = session["status"]
    if status == "busy":
        return "busy"
    if status == "waiting":
        return (f"waits for {WAITS_FOR.get(session.get('waitingFor'), 'you')} in its own window"
                + (f", for {how_long(now - session['wrote'])}" if session.get("wrote") else "") + said_waits(session))
    if status == "blocked":
        return ("blocked in the background" if session.get("kind") == "background" else "blocked") + said_waits(session)
    if status not in KNOWN_STATUSES:
        return (f"Claude Code lists it as \"{status}\", a state this look does not know, so it is counted as waiting "
                "for you" + (f"; it last wrote {ago(session['wrote'], now)}" if session.get("wrote") else "")
                + said_waits(session))
    if status == "idle":
        return "idle" + (f" for {how_long(now - session['wrote'])}" if session.get("wrote") else "")
    if status == "offline" and session.get("kind") == "desktop" and session.get("waits"):
        # Its work is not finished, so the advice to archive it, which suits a finished session, would lose it.
        return ("offline: it is in Claude Desktop's sidebar, not archived, and no process of it runs. It waits for "
                "you, as below: open it in the sidebar and take it up; do not archive it before")
    if status == "offline" and session.get("kind") == "desktop":
        return ("offline: it is in Claude Desktop's sidebar, not archived, and no process of it runs. Archive it before "
                "this worktree is removed: reopened after, it would find its folder gone")
    if status == "offline":
        return (f"offline: Claude Code lists it as {session.get('was') or 'blocked'} from when it last ran, and no "
                "process of it runs now")
    return f"last wrote {ago(session['wrote'], now)}" if session.get("wrote") else f"{status}"


def session_name(session):
    return quoted(session["name"]) if session.get("name") else f"{session.get('id', '')[:8] or 'with no id'} (no title)"


# The push queue.
#
# Two worktrees that change one file meet at the second one's rebase. When the second runs its full checks first and
# rebases after, the checks ran on code that changed under them, and a full check of the first repository that used
# this takes twenty minutes or more. So the sessions take places in one queue, and the one behind another that
# changes the same file rebases onto that push before its full checks.

def queue_path(root):
    return os.path.join(state_dir(root), "queue.json")


def load_queue(root, trees=None, sessions=None):
    """The places in the push queue, first first, as [{"worktree", "session", "why", "since", "seconds"}], one per
    session, and one per worktree for a place that names no session; with trees given, only those of worktrees that
    still exist, and with sessions (OpenSessions), only those of sessions that have not ended."""
    places = [p for p in read_json(queue_path(root), {}).get("queue") or [] if isinstance(p, dict) and p.get("worktree")]
    if trees is not None:
        alive = {same(tree["path"]) for tree in trees}
        places = [p for p in places if same(p["worktree"]) in alive]
    if sessions is not None:
        places = [p for p in places if not sessions.gone(p)]
    return places


def change_queue(root, change):
    with Lock(state_dir(root)):
        places = change(load_queue(root))
        write_json(queue_path(root), {"queue": places})
    return places


def shared_files(record, one, other):
    """The files two worktrees changed differently, from a survey's record, by their paths."""
    trees = [t for t in (record or {}).get("trees") or [] if same(t["path"]) in (same(one), same(other))]
    return sorted(collisions(trees)) if len(trees) == 2 else []


def queue_rows(place, record, sessions=None):
    """The queue as the views show it: [{"place", "worktree", "path", "session", "this", "since", "why", "shares":
    [{"with", "files", "folder"}]}], where shares names the places ahead that change a file this one changes too, and
    those of other sessions in the same folder (folder true, files empty): they share one working tree, so no list of
    files can tell their changes apart. A place in a folder that holds several is named with its session."""
    names = display_names(place.trees)
    sessions = OpenSessions(place.root, place.config) if sessions is None else sessions
    places = load_queue(place.root, place.trees, sessions)
    count = {}
    for entry in places:
        count[same(entry["worktree"])] = count.get(same(entry["worktree"]), 0) + 1

    def name(entry):
        folder = names.get(same(entry["worktree"]), entry["worktree"])
        if count[same(entry["worktree"])] > 1:
            folder += ", " + (session_words(entry_session(entry), sessions) if entry_session(entry) else "no session named")
        return folder
    rows = []
    for index, entry in enumerate(places):
        shares = []
        for ahead in places[:index]:
            if same(ahead["worktree"]) == same(entry["worktree"]):
                shares.append({"with": name(ahead), "files": [], "folder": True})
                continue
            files = shared_files(record, ahead["worktree"], entry["worktree"])
            if files:
                shares.append({"with": name(ahead), "files": files, "folder": False})
        rows.append({"place": index + 1, "worktree": name(entry), "path": entry["worktree"],
                     "session": entry_session(entry), "this": place.mine(entry), "since": entry.get("since"),
                     "why": entry.get("why") or "", "shares": shares})
    return rows


SAME_FOLDER = "these sessions share one working tree; agree on the files with each other"


def shares_words(shares, before="your full checks"):
    return " ".join((f"{share['with']} is ahead of you in this same folder: {SAME_FOLDER}." if share.get("folder") else
                     f"{share['with']} is ahead of you and changes {', '.join(share['files'])} too: rebase onto its push "
                     f"before {before}.") for share in shares)


def do_queue(options):
    place = Place(options.repo)
    here = place.here["path"]
    names = display_names(place.trees)
    mine = names[same(here)] + (" (this session)" if place.session else "")
    # Asked now, a second or so beside the measuring of every worktree: the places of the sessions that have ended
    # are dropped, and the others are named by their titles.
    sessions = OpenSessions(place.root, place.config, fresh=True)
    if options.step == "leave":
        before = load_queue(place.root)
        change_queue(place.root, lambda places: [p for p in places if not place.mine(p)])
        held = any(place.mine(p) for p in before)
        print(f"bowline crew: {mine} left the push queue." if held else f"bowline crew: {mine} had no place in the push queue.")
        return 0
    if options.step == "join":
        def join(places):
            places = [p for p in places if same(p["worktree"]) in {same(t["path"]) for t in place.trees}
                      and not sessions.gone(p)]
            for entry in places:
                if place.mine(entry):
                    entry["why"] = options.why or entry.get("why") or ""
                    if place.session:
                        entry["session"] = place.session    # a place that named no session is now this one's
                    return places
            return places + [{"worktree": here, "session": place.session, "why": options.why or "", "since": now_stamp(),
                              "seconds": time.time()}]
        change_queue(place.root, join)
    record = survey(place)
    rows = queue_rows(place, record, sessions)
    if options.step == "join":
        row = next(r for r in rows if r["this"])
        words = f"bowline crew: {mine} has place {row['place']} in the push queue."
        words += (" " + shares_words(row["shares"])) if row["shares"] else (
            " Nobody ahead of you changes a file you change." if row["place"] > 1 else " Nobody is ahead of you.")
        print("\n".join(lines_of(words, "", "  ")))
        return 0
    if not rows:
        print("bowline crew: the push queue is empty. Take a place with `crew queue join` before your full checks.")
        return 0
    print(f"bowline crew: the push queue of {place.trees[0]['path']}, first first:")
    for line in queue_lines(rows, mark=True):
        print(line)
    return 0


def queue_lines(rows, mark=False):
    """The queue's lines; mark names the caller's own place "this one"."""
    out = []
    for row in rows:
        words = f"{row['place']}. {row['worktree']}" + (" (this one)" if mark and row.get("this") else "")
        words += f", since {row['since']}" + (f": {row['why']}" if row["why"] else "")
        out += lines_of(words, "      ", "         ")
        for share in row["shares"]:
            out += lines_of(f"shares this working tree with {share['with']}: {SAME_FOLDER}" if share.get("folder") else
                            f"shares {', '.join(share['files'])} with {share['with']}: rebase onto its push before the "
                            "full checks", "         ", "           ")
    return out


def pushed(tree_path, base):
    """Whether everything this worktree's HEAD holds is on the pushed branch: its commit is there, or every change of
    its commits is (git cherry), as after a rebase."""
    if not base:
        return False
    if git(tree_path, "merge-base", "--is-ancestor", "HEAD", base)[0] == 0:
        return True
    code, out = git(tree_path, "cherry", base, "HEAD")
    return code == 0 and not any(line.startswith("+") for line in out.splitlines())


def queue_after_push(place):
    """After a push: when the pushed branch holds this worktree's work, its place in the queue is given up, and the
    lines say who comes next and changes the same files, for the session to tell."""
    here = place.here["path"]
    sessions = OpenSessions(place.root, place.config)
    places = load_queue(place.root, place.trees, sessions)
    index = next((i for i, p in enumerate(places) if place.mine(p)), None)
    if index is None or not pushed(here, place.base):
        return []
    change_queue(place.root, lambda current: [p for p in current if not place.mine(p)])
    names = display_names(place.trees)
    record = cached_survey(place.root)
    whose = f"{names[same(here)]}'s" if not place.session else "This session's"
    lines = [f"- {whose} place in the push queue is given up, since {place.base} holds this push."]
    # A session in this same folder keeps its place: the push took every commit of the folder's HEAD, its own too,
    # but what it has not committed is still to push. It is told nothing unless this session tells it.
    for entry in places:
        if same(entry["worktree"]) == same(here) and not place.mine(entry):
            lines.append(f"- {session_words(entry_session(entry), sessions) if entry_session(entry) else 'Another session'}"
                         " shares this working tree and keeps its place in the push queue. This push took every commit "
                         "of the folder's HEAD, that session's too: tell it with SendMessage what went out.")
    for position, entry in enumerate(places[index + 1:]):
        if same(entry["worktree"]) == same(here):
            continue
        files = shared_files(record, here, entry["worktree"])
        if files:
            who = names.get(same(entry["worktree"]), entry["worktree"])
            lines.append(f"- {who} {'comes next' if position == 0 else 'waits in the push queue'} and changes "
                         f"{', '.join(files)} too: tell it to rebase onto this push now, before its full checks, with "
                         "SendMessage.")
    return lines


def queue_warning(place):
    """For crew run: the worktrees ahead of this one in the queue that change a file it changes, in words, or ''."""
    record = cached_survey(place.root)
    for row in queue_rows(place, record):
        if row["this"] and row["shares"]:
            return " ".join((f"bowline crew: {share['with']} is ahead of you in the push queue, in this same folder: "
                             f"{SAME_FOLDER}; the check runs on both sessions' files." if share.get("folder") else
                             f"bowline crew: {share['with']} is ahead of you in the push queue and changes "
                             f"{', '.join(share['files'])} too. Rebase onto its push before this check, or the check runs "
                             "on code that will change; it runs now all the same.") for share in row["shares"])
    return ""


# Worktrees that are safe to remove.

def prune_reasons(item, model, hours, queued):
    """Why a worktree is not safe to remove, as a list of reasons; empty when it is. Safe means: nothing in it is not
    committed (ignored files aside, which `git worktree remove` takes with it), every commit's change is on the pushed
    branch, no session, process, claim, lock or place in the push queue holds it, and it showed no sign of work for
    crew.pruneHours. A session that waits for the person (crew_waits) comes first, with why, and is never told to be
    archived: archiving is the person's word that its work is finished."""
    base, now = model["base"], model["at"]
    reasons = []
    # First, a session that waits for the person: its work is not finished, so neither archiving it nor removing its
    # worktree is the next step. On 2026-12-07 prune's only reason to keep two such worktrees was "archive it first".
    for session in item["sessions"]:
        words = ([f"it asks: {quoted(session['asks']['words'])}"] if session.get("asks") else []) + [
            wait["words"] for wait in session.get("waits") or []]
        if words:
            reasons.append(f"its session {session_name(session)} waits for you: " + ", and ".join(words) + (
                "; take it up in the sidebar, and archive it only once nothing of it is left open" if session.get("desktop")
                else "; take it up before this worktree goes"))
    for asked in item["asks"]:
        reasons.append(f"a session asks you: {quoted(asked['words'])}")
    if item["this"]:
        reasons.append("it is the worktree this command runs in")
    if item["broken"]:
        reasons.append("it is broken or being removed; `git worktree prune` clears what git keeps of it")
    if item.get("locked") is not None:
        reasons.append("git keeps it locked" + (f" ({item['locked']})" if item["locked"] else ""))
    live = [s for s in item["sessions"] if s["status"] != "offline"]
    parked = [s for s in item["sessions"] if s["status"] == "offline" and s.get("kind") == "desktop" and not s.get("waits")]
    listed = [s for s in item["sessions"] if s["status"] == "offline" and s.get("kind") != "desktop"]
    if live:
        reasons.append("a session is open in it, " + ", ".join(session_name(s) for s in live))
    if parked:
        # The session still belongs to the worktree: the person can reopen it at any time, and it would then find its
        # folder gone. Only the person can say it is finished, by archiving it.
        reasons.append(("its session " if len(parked) == 1 else "its sessions ") + ", ".join(session_name(s) for s in parked)
                       + (" is" if len(parked) == 1 else " are") + " offline in Claude Desktop's sidebar, not archived: "
                       "reopened after a removal, " + ("it" if len(parked) == 1 else "each") + " would find its folder "
                       "gone, so archive " + ("it" if len(parked) == 1 else "them") + " first")
    if listed:
        reasons.append("Claude Code still lists its background " + ("session " if len(listed) == 1 else "sessions ")
                       + ", ".join(session_name(s) for s in listed) + ", offline: opened again after a removal, "
                       + ("it" if len(listed) == 1 else "each") + " would find its folder gone")
    if item["processes"]:
        pids = ", ".join(str(process["pid"]) for process in item["processes"][:3])
        reasons.append(f"{common.count(len(item['processes']), 'process runs', 'processes run')} in it (pid {pids})")
    if item["claims"]:
        reasons.append(("it holds the claim " if len(item["claims"]) == 1 else "it holds the claims ")
                       + ", ".join(claim["key"] for claim in item["claims"]))
    if same(item["path"]) in queued:
        reasons.append("it has a place in the push queue")
    if item.get("unanswered"):
        reasons.append(unanswered_words(item))
    if item["uncommitted"]:
        words = changed_words(item, now)
        if item.get("untracked"):
            # git worktree remove refuses an untracked file as it refuses a change, so the person decides first.
            words += " (git worktree remove refuses untracked files too: commit or delete them first)"
        reasons.append(words)
    if not base:
        reasons.append("there is no pushed branch to compare its commits with")
    elif item["notOnBase"]:
        reasons.append(common.count(item["notOnBase"], "commit", "commits") + f" not on {base}")
    sign = item["lastSign"]
    if sign and now - sign["at"] < hours * 3600:
        reasons.append(f"a sign of work {ago(sign['at'], now)} ({sign['what']})")
    return reasons


def prune_safe_words(item, model):
    sign, now, base = item["lastSign"], model["at"], model["base"]
    words = f"quiet for {how_long(now - sign['at'])}" if sign else "no sign of work on this machine"
    if item["ahead"]:
        words += f"; its {common.count(item['ahead'], 'commit is', 'commits are')} on {base} by content"
    if item.get("archived"):
        words += "; " + archived_words(item["archived"])
    return words


def archived_words(archived):
    """The archived sessions of a worktree, in words: 'its session "X" is archived'."""
    return (("its session " if len(archived) == 1 else "its sessions ") + ", ".join(session_name(s) for s in archived)
            + (" is archived" if len(archived) == 1 else " are archived"))


# Links inside a worktree.
#
# Git for Windows' `git worktree remove` follows a directory junction inside the worktree and deletes what it points
# to. On 2026-11-22 a worktree held webui/node_modules and docs-site/node_modules as junctions to the main checkout's
# real folders; prune called it safe, because git ignores both, and its removal deleted 97 of the main checkout's
# packages and every file of the second folder, until a file the person's running dev server held stopped it.

REPARSE_POINT = 0x400                                   # FILE_ATTRIBUTE_REPARSE_POINT
LINK_TAGS = (0xA0000003, 0xA000000C)                    # a junction or a mount point; a symbolic link


def is_link(path):
    """Whether a path is a link a recursive delete could follow: a symbolic link, or on Windows a junction or a mount
    point. Another kind of reparse point, such as a file kept in the cloud, is not one."""
    try:
        if os.path.islink(path):
            return True
        if WINDOWS:
            info = os.lstat(path)
            return bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT) and \
                getattr(info, "st_reparse_tag", 0) in LINK_TAGS
    except OSError:
        return False
    return False


def link_target(path):
    """Where a link points, as an absolute path, or None when it cannot be read."""
    try:
        target = os.readlink(path)
    except (OSError, ValueError, NotImplementedError):
        try:
            return os.path.realpath(path)
        except OSError:
            return None
    for prefix in ("\\\\?\\", "\\??\\"):
        if target.startswith(prefix):
            target = target[len(prefix):]
    return os.path.normpath(target if os.path.isabs(target) else os.path.join(os.path.dirname(path), target))


# How deep the warnings look for a link: the worktree's top level and one level down, where a link to another
# checkout's packages stands (node_modules, webui/node_modules). A walk of a real node_modules takes seconds, too slow
# for every session's start and for `crew watch`, which draws the look every ten seconds; prune walks the whole tree.
LINK_DEPTH = 2


def links_out(tree_path, depth=None):
    """Every link inside a worktree that points outside it, as [{"link": its path from the worktree's top, "path",
    "target"}], the worktree walked without following any link, and its .git skipped. A link that points inside the
    worktree is left out: what it points to goes with the worktree in any case. depth limits the walk to that many
    levels of folders, 1 for the top level alone and LINK_DEPTH for the top level and one level down; None walks the
    whole worktree."""
    found, todo, top = [], [(tree_path, 1)], same(tree_path)
    while todo:
        common.check_time()                 # a hook's budget ends the walk between two folders
        folder, level = todo.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for entry in entries:
            if entry.name == ".git" and same(folder) == top:
                continue
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            reparse = bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT)
            if entry.is_symlink() or (reparse and is_link(entry.path)):
                target = link_target(entry.path)
                if not target or not (same(target) == top or same(target).startswith(top + "/")):
                    found.append({"link": os.path.relpath(entry.path, tree_path).replace("\\", "/"), "path": entry.path,
                                  "target": target})
                continue
            if not reparse and entry.is_dir(follow_symlinks=False) and (depth is None or level < depth):
                todo.append((entry.path, level + 1))
    return sorted(found, key=lambda link: link["link"])


def entries_of(folder):
    """How many entries a folder holds, or None when it cannot be listed."""
    try:
        return len(os.listdir(folder))
    except OSError:
        return None


def unlink_link(link):
    """Takes a link away, the link alone, never what it points to: rmdir for a junction or a link to a folder, which
    removes only the link, and unlink for a link to a file or, outside Windows, to a folder. Returns what went wrong,
    or None."""
    path = link["path"]
    try:
        if WINDOWS:
            try:
                os.rmdir(path)
            except OSError:
                os.unlink(path)
        else:
            os.unlink(path)
    except OSError as problem:
        return str(problem)
    return "it is still there" if os.path.lexists(path) else None


def links_words(links):
    return ", ".join(f"{link['link']} -> {link['target'] or 'a target that cannot be read'}" for link in links)


LINK_NEVER = ("Never delete a folder that holds a link with a command that goes into every folder, such as "
              "Remove-Item -Recurse in Windows PowerShell, which follows a junction.")
LINK_ADVICE = ("To take a link away by hand, remove the link alone: on Windows with cmd /c rmdir \"<the link>\", with "
               "no /s, and elsewhere with rm \"<the link>\", with no -r. " + LINK_NEVER)


# The warnings before a removal. prune guards only a removal that goes through bowline; a worktree can also be removed
# by Claude Desktop's own clean-up of worktrees, by git run by hand, or by a delete in a file manager. So the doctor's
# line at every session's start and every look name a link to a folder outside a worktree, found with a scan cheap
# enough for both (LINK_DEPTH), with the command that takes it away alone. The words are made here, once, for both.

def link_kind(path):
    """What kind of link a path is, in words: a symbolic link, or on Windows a directory junction or a mount point,
    which share one reparse tag and differ in what they point to: a mount point points to a volume."""
    if os.path.islink(path):
        return "a symbolic link"
    try:
        raw = os.readlink(path)
    except (OSError, ValueError, NotImplementedError):
        raw = ""
    return "a mount point" if "Volume{" in raw[:16] else "a directory junction"


def folder_links(tree_path):
    """The links a removal of a worktree could delete through, found by a scan of its top level and one level down
    (LINK_DEPTH): each link there that points to a folder outside the worktree, with its kind. A link to a file, or
    to nothing, is left out, because a delete removes it as a link."""
    return [dict(link, kind=link_kind(link["path"])) for link in links_out(tree_path, depth=LINK_DEPTH)
            if link["target"] and os.path.isdir(link["path"])]


def linked_worktrees(root):
    """Every worktree of the repository that holds such a link, as [(worktree, links)]. The main checkout is left out:
    git never removes it, and neither does Claude Desktop's clean-up."""
    found = []
    for tree in worktrees(root)[1:]:
        links = folder_links(tree["path"])
        if links:
            found.append((tree, links))
    return found


def remove_link_command(path):
    """The command that takes one link away on this system, the link alone: rmdir with no /s on Windows, which removes a
    junction or a link to a folder without going into it, and rm with no -r elsewhere."""
    return f'cmd /c rmdir "{path}"' if WINDOWS else f'rm "{path}"'


def links_held_words(links):
    """What a worktree holds, in words: "holds a link to a folder outside it: webui/node_modules, a directory junction
    to <its target>"."""
    one = len(links) == 1
    return (("holds a link to a folder outside it: " if one else f"holds {len(links)} links to folders outside it: ")
            + "; ".join(f"{link['link']}, {link['kind']} to {link['target']}" for link in links))


def take_away_words(links):
    """How to take the links away, in words, with this system's command for each."""
    return ((("take the link away alone: " if len(links) == 1 else "take each link away alone: ")
             + " and ".join(remove_link_command(link["path"]) for link in links))
            + (", with no /s" if WINDOWS else ", with no -r"))


def link_why(links):
    """Why a link inside a worktree matters, for the kinds of link it names."""
    if any(link["kind"] != "a symbolic link" for link in links):
        first = ("Git for Windows' git worktree remove follows a directory junction and deletes the files it points to; "
                 "on 2026-11-22 that deleted the packages of a main checkout through a worktree's junction.")
    else:
        first = "git removes a symbolic link as a link, but not every way of removing a folder does."
    return (first + " A worktree can also be removed by something that never asks bowline, such as Claude Desktop's own "
            "clean-up of worktrees or a delete by hand, so bowline cannot take the link away for you first.")


def link_fix(links):
    """What the person does about a link inside a worktree: take it away alone before anything removes the worktree."""
    return ("Before anything removes the worktree, " + take_away_words(links) + ". That removes the link and never "
            "what it points to. " + LINK_NEVER + " If the worktree needs what the link gave it, give it its own copy, "
            "such as its own packages from npm ci, never a link to another checkout's folder. crew prune --remove also "
            "takes such a link away before it removes a worktree (/bowline:crew).")


def link_findings(root):
    """The doctor's warning for each worktree that holds a link to a folder outside it. Its topic sets it apart, so
    that the line at a session's start gives it whole, before the findings about instructions and memory."""
    out = []
    for tree, links in linked_worktrees(root):
        finding = common.Finding("warning", f"The worktree {tree['name']} {links_held_words(links)}.", link_why(links),
                                 link_fix(links))
        finding.topic = "links"
        out.append(finding)
    return out


def link_warning(item, who="this worktree"):
    """The look's warning about a worktree's links, as a sentence, or None when it holds none."""
    links = item.get("links") or []
    if not links:
        return None
    return (f"warning: {who} {links_held_words(links)}. A removal of the worktree can delete what "
            + ("it points" if len(links) == 1 else "they point") + " to; before any removal, " + take_away_words(links)
            + ".")


def left_behind_words(path):
    """What the person does with a folder a removal left behind: take its links away first when it still holds any,
    because a delete that goes into every folder follows them."""
    left = links_out(path)
    if not left:
        return "Close what holds the files git names, then delete the folder."
    return ("It still holds a link to a folder outside it, " + links_words(left) + ": take each link away alone first, "
            "and only then delete the folder. " + LINK_ADVICE)


def take_links_away(item):
    """Before a removal: takes away every link inside the worktree that points outside it, each as a link alone, and
    checks that what each pointed to keeps every entry it had. Returns (lines that say what was done, a problem or
    None); with a problem nothing further may be done to the worktree."""
    said = []
    for link in links_out(item["path"]):
        before = entries_of(link["target"]) if link["target"] else None
        problem = unlink_link(link)
        if problem:
            return said, f"the link {link['link']} could not be taken away ({problem})"
        after = entries_of(link["target"]) if link["target"] else None
        if before != after:
            return said, (f"after the link {link['link']} was taken away, {link['target']} held {after} entries where it "
                          f"held {before}")
        said.append(f"took away the link {link['link']}, the link alone; {link['target']} keeps its "
                    + (common.count(after, "entry", "entries") if after is not None else "files"))
    left = links_out(item["path"])
    if left:
        return said, "it still holds a link to a folder outside it: " + links_words(left)
    return said, None


def remove_worktree(main, path):
    """Runs `git worktree remove` from the main checkout and returns (exit code, what git said, its errors included).
    It has no time limit: git deletes the folder file by file, which on Windows took more than two minutes for a
    worktree with its own node_modules, and a git stopped halfway leaves a folder with no .git file and part of its
    files."""
    try:
        result = subprocess.run(["git", "-C", main, "worktree", "remove", path], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    except OSError as problem:
        return 1, str(problem)
    return result.returncode, result.stdout.decode("utf-8", "replace")


def do_prune(options):
    place = Place(options.repo)
    hours = settings(place.config).get("pruneHours") or 6
    record = survey(place)
    model = look(place, verbose=True, record=record)
    queued = {same(p["worktree"]) for p in load_queue(place.root, place.trees)}
    items = [item for item in model["worktrees"] if not item["main"]]
    if options.remove:
        wanted = []
        for name in options.remove:
            folded = name.strip().lower().replace("\\", "/").rstrip("/")
            match = [item for item in items if folded in {item["display"].lower(), item["name"].lower(),
                     os.path.basename(item["path"]).lower(), item["branch"].lower(), same(item["path"]).lower()}]
            if not match:
                print(f"bowline crew: no worktree of this repository is called {name}; nothing was removed. "
                      "`crew prune` lists them.", file=sys.stderr)
                return 2
            wanted.append(match[0])
        code = 0
        for index, item in enumerate(wanted):
            if index:
                # A removal can take minutes, so whether a session, a process or a claim came to this worktree since
                # is measured again; the files it changed are not, because git refuses a change on its own.
                model = look(place, verbose=True, record=record)
                item = next((i for i in model["worktrees"] if same(i["path"]) == same(item["path"])), item)
                queued = {same(p["worktree"]) for p in load_queue(place.root, place.trees)}
            reasons = prune_reasons(item, model, hours, queued)
            if reasons:
                print("\n".join(lines_of(f"bowline crew: {item['display']} is not removed: {'; '.join(reasons)}.", "", "  ")),
                      flush=True)
                code = 1
                continue
            # git worktree remove on Windows deletes what a junction inside the worktree points to, so every link that
            # points outside goes first, as a link alone, and git runs only on a worktree that holds none.
            said, problem = take_links_away(item)
            for words in said:
                print("\n".join(lines_of(f"bowline crew: {item['display']}: {words}.", "", "  ")), flush=True)
            if problem:
                print("\n".join(lines_of(f"bowline crew: {item['display']} is not removed: {problem}. git was not run, "
                                         "so nothing it points to was touched. " + LINK_ADVICE, "", "  ")), flush=True)
                code = 1
                continue
            print(f"bowline crew: removing {item['display']}; a worktree with its own node_modules takes minutes.", flush=True)
            status, out = remove_worktree(place.trees[0]["path"], item["path"])
            if status == 0:
                print(f"bowline crew: removed {item['display']} ({item['path']}); its branch {item['branch']} stays.",
                      flush=True)
                continue
            words = f"bowline crew: git did not remove {item['display']}: {' '.join(out.split()) or 'it gave no reason'}."
            if os.path.isdir(item["path"]) and not os.path.exists(os.path.join(item["path"], ".git")):
                words += (" git stopped partway, so the folder is left with no .git file and part of its files. Everything "
                          f"in it was committed and is on {model['base']}, so nothing is lost. " + left_behind_words(item["path"]))
            print("\n".join(lines_of(words + " Nothing was forced.", "", "  ")), flush=True)
            code = 1
        return code
    print("\n".join(lines_of(f"bowline crew prune: {model['repository']}, " + (f"measured against {model['base']}"
                                                                             if model["base"] else "with no pushed branch"), "", "  ")))
    ready = [item for item in items if not prune_reasons(item, model, hours, queued)]
    rest = [(item, prune_reasons(item, model, hours, queued)) for item in items if item not in ready]
    # Only a worktree that could go is walked for links, since a walk of one with its own node_modules takes seconds.
    for item in ready:
        item["links"] = links_out(item["path"])
    safe = [item for item in ready if not item["links"]]
    linked = [item for item in ready if item["links"]]
    if safe:
        out = lines_of(f"Safe to remove: {common.count(len(safe), 'worktree', 'worktrees')}. Each has every file "
                       f"committed and every commit on {model['base']} by content; no session (an offline one in Claude "
                       "Desktop's sidebar counts until it is archived), process, claim, lock, place in the push queue or "
                       f"link to a folder outside it holds it, and it showed no sign of work for {hours} hours:")
        for item in safe:
            out += lines_of(f"{item['display']}: {prune_safe_words(item, model)}", "      ", "        ")
    else:
        out = lines_of("Safe to remove: none.")
    if linked:
        out += lines_of(f"Not safe while its links stand: {common.count(len(linked), 'worktree', 'worktrees')}. All "
                        "else is as for a safe one, but each holds a link to a folder outside it, and Git for Windows' "
                        "git worktree remove deletes what such a link points to. crew prune --remove takes each link "
                        "away first, the link alone, checks that what it pointed to keeps every entry, and only then "
                        "removes the worktree:")
        for item in linked:
            out += lines_of(f"{item['display']}: {prune_safe_words(item, model)}; links: {links_words(item['links'])}",
                            "      ", "        ")
    if rest:
        out += lines_of(f"Not safe: {common.count(len(rest), 'worktree', 'worktrees')}.")
        for item, reasons in rest:
            out += lines_of(f"{item['display']}: {'; '.join(reasons)}", "      ", "        ")
    if model["unreachable"]:
        out += lines_of(f"Left out: {common.count(len(model['unreachable']), 'worktree', 'worktrees')} that git lists and "
                        "this system cannot enter, never offered here, since the system that made them may use them: "
                        + common.names([os.path.basename(path) for path in model["unreachable"]]) + ".")
    if safe or linked:
        out += lines_of("To remove them, with the person's yes: crew prune --remove <name> [<name>...]. Each is checked "
                        "again first, its links to folders outside it are taken away, and it is removed with git "
                        "worktree remove, which never removes a change; its branch stays.")
    if wants_links():
        linked = link_lines([session for item in items for session in item["sessions"]]
                            + [session for item in safe + linked for session in item.get("archived", [])])
        out += [""] + linked if linked else []
    print("\n".join(out))
    return 0


# Who is here: the model every view draws from, and the views.
#
# `crew --json` prints the model; the printout, `crew watch` and anything later (a page, a status line) draw from it,
# so that every view says the same thing. The printout is plain ASCII, needs no colour for its meaning, and keeps every
# line within WIDTH columns, because Claude Desktop shows a command's output in a narrow pane.

WIDTH = 100
GROUPS = ("waits", "work", "idle", "quiet", "broken")


def display_names(trees):
    """How the printout names each worktree: "the main checkout", else its folder's name, or its path from the main
    checkout when two worktrees' folders have one name."""
    seen = {}
    for tree in trees:
        seen[tree["short"].lower()] = seen.get(tree["short"].lower(), 0) + 1
    return {same(tree["path"]): "the main checkout" if tree["main"] else
            (tree["short"] if seen[tree["short"].lower()] == 1 else tree["name"]) for tree in trees}


def plain_command(command, tree_path=None):
    """What a process runs, as a person reads it: a Claude Code shell by the command it evaluates, the worktree's own
    path left out, a first `cd` into it dropped, quotation marks dropped, and node_modules/.bin/.. folded into
    node_modules."""
    found = SHELL_EVAL.search(command)
    if found and "shell-snapshots" in command:
        command = "a shell: " + found.group(1).replace("'\\''", "'").replace('\\"', '"')
    text = " ".join(command.replace('"', "").split())
    for path in sorted({tree_path, tree_path.replace("\\", "/")} if tree_path else (), key=len, reverse=True):
        text = re.sub(r"^(a shell: )?cd " + re.escape(path) + r"[\\/]*\s*&&\s*", r"\1", text, flags=re.IGNORECASE)
        text = re.sub(re.escape(path) + r"[\\/]+", "", text, flags=re.IGNORECASE)
    return re.sub(r"node_modules([\\/])\.bin[\\/]+\.\.[\\/]+", r"node_modules\1", text)


def standing(item, minutes, now):
    """The group a worktree goes in and why, as (group, reason). The first that fits: a session asks the person a
    question, waits in its own window for an answer or a permission, is blocked, or has a state the look does not know
    (waits); a session that is not at work, offline ones too, waits for the person by what crew_waits finds: Claude
    Desktop marks it unread, needing an answer or failed, its last message asks a question, it proposed a session nobody
    started, or the app's summary of its last turn says it is blocked on the person (waits, "attention"); a session is
    busy, or a heavy check runs (work); a session's state is not known but its transcript was written lately (work); a
    session's own command runs, though Claude Code calls the session idle because its turn has ended (work); its
    sessions are idle and it holds files not committed or commits not on the pushed branch, or git gave no answer about
    what it holds (waits); its sessions are idle and it holds nothing (idle); no session, but a sign of work lately, as
    from a session that works here by path (work); nothing (quiet). An offline session neither asks in its window, works
    nor is blocked, since no process of it runs; it counts as a session that is not at work, and waits for the person
    only by what crew_waits finds. Untracked files that none of has been written for crew.oldUntrackedHours, such as a
    tool's old cache, are not work that waits for the person: they are shown with their age, and the worktree is idle."""
    if item["broken"]:
        return "broken", "broken"
    sessions = item["sessions"]
    live = [session for session in sessions if session["status"] != "offline"]
    if item["asks"] or any(session.get("asks") for session in live):
        return "waits", "asks"
    if any(session["status"] == "waiting" for session in live):
        return "waits", "waiting"
    if any(session["status"] == "blocked" for session in live):
        return "waits", "blocked"
    if any(session["status"] not in KNOWN_STATUSES for session in live):
        return "waits", "status"
    if any(session.get("waits") for session in sessions):
        return "waits", "attention"
    if any(session["status"] == "busy" for session in live):
        return "work", "busy"
    if item["turn"] or any(process["heavy"] for process in item["processes"]):
        return "work", "heavy"
    if any(session["status"] == "unknown" for session in live):
        return "work", "wrote"
    if any(session.get("commands") for session in live):
        return "work", "command"
    fresh = item["uncommitted"] - (item.get("untracked") or 0) or (item.get("untracked") and not item.get("untrackedOld"))
    if sessions and (fresh or item["notOnBase"]):
        return "waits", "idle-uncommitted" if fresh else "idle-unpushed"
    if sessions and item.get("unanswered"):
        return "waits", "idle-unknown"             # it may hold work: never among the worktrees that hold nothing
    if sessions:
        return "idle", "idle"
    if item["lastSign"] and now - item["lastSign"]["at"] <= minutes * 60:
        return "work", "sign"
    return "quiet", "quiet"


def newest(item):
    """When a worktree last showed anything: its newest session's transcript or start, or its last sign of work."""
    stamps = [session.get("wrote") or session.get("started") or 0 for session in item["sessions"]]
    stamps += [(session.get("asks") or {}).get("at") or 0 for session in item["sessions"]]
    stamps += [wait.get("at") or 0 for session in item["sessions"] for wait in session.get("waits") or []]
    stamps += [question.get("at") or 0 for question in item["asks"]] + [(item["lastSign"] or {}).get("at") or 0]
    return max(stamps)


def holder_words(entry, sessions, cli_of, open_now):
    """The session an entry of a worktree names, as its look shows it: by the name the look gives that session, else by
    its title and id, followed by "no longer open" when it has ended."""
    sid = entry_session(entry)
    match = next((s for s in sessions if sid in {s["id"]} | cli_of.get(s.get("desktop"), set())), None)
    if match is not None:
        return session_name(match)
    return session_words(sid, open_now) + (", no longer open" if open_now.gone(entry) else "")


def transcripts_path(root):
    return os.path.join(state_dir(root), "transcripts.json")


class Waiting:
    """Whether each session of a look waits for the person though nothing else says so (crew_waits): Claude Desktop's
    marks in its sidebar, read once per look, and what each session's transcript says, kept between looks in the
    repository's git folder by each file's size and time of writing. A session at work, or one whose state is not
    known, is not asked: while a session works the app shows no mark, and what it last asked has been answered."""

    def __init__(self, place, desktop, now, deadline=None):
        self.root, self.now = place.root, now
        self.deadline = deadline        # time.monotonic() past which a transcript is read only when it is kept
        self.projects = None            # Claude Code's project folders, listed when a transcript is not in its own
        crew = settings(place.config)
        self.records = {record["desktop"]: record for record in desktop}
        self.taken = {record["spawnedTask"] for record in desktop if record.get("spawnedTask")}
        self.marks = crew_waits.unread_marks(desktop_folder(place.config)) if desktop else None
        self.read = crew.get("waitsFromTranscripts", True) is not False
        self.cache = crew_waits.load_cache(transcripts_path(place.root)) if self.read else {}
        self.loaded = dict(self.cache)          # as it was read: transcript_facts puts what it reads anew in the cache
        self.used = {}

    def transcript(self, session, record):
        """The session's transcript in Claude Code's project folder for its folder, by its present id first; else in
        any other project folder, by the same ids. A session keeps its transcript in the project folder of the folder it
        started in, so one whose folder changed afterwards, or that was started in another folder, has it there. On
        2026-12-08 none of the 62 sessions in Claude Desktop's sidebar did, so the other folders are listed only when a
        transcript is missing from its own."""
        folder = session.get("cwd") or (record or {}).get("cwd")
        ids = [sid for sid in [session.get("id")] + ([record.get("current")] + record["cli"] if record else []) if sid]
        for sid in ids:
            path = os.path.join(common.project_folder(folder), sid + ".jsonl") if folder else None
            if path and os.path.isfile(path):
                return path
        if self.projects is None:
            top = os.path.dirname(common.project_folder(self.root))
            try:
                self.projects = [os.path.join(top, name) for name in sorted(os.listdir(top))]
            except OSError:
                self.projects = []
        for sid in ids:
            for project in self.projects:
                path = os.path.join(project, sid + ".jsonl")
                if os.path.isfile(path):
                    return path
        return None

    def of(self, session):
        if session["status"] in ("busy", "unknown"):
            return []
        record = self.records.get(session.get("desktop") or "")
        facts = None
        path = self.transcript(session, record) if self.read else None
        if path and self.deadline is not None and time.monotonic() >= self.deadline \
                and not crew_waits.kept_facts(path, self.cache):
            path = None                 # out of time: the app's marks still count, the transcript waits for a look
        if path:
            # The deadline holds inside a transcript too, and one it stops says nothing, as one past it: the largest
            # of the first user's is 216 MB, and on 2026-12-10 two starts spent 15.5 seconds on this line alone.
            late = None if self.deadline is None else (lambda: time.monotonic() >= self.deadline)
            facts = crew_waits.transcript_facts(path, question_in, self.cache, late)
            if path in self.cache:
                self.used[path] = self.cache[path]
        return crew_waits.waits_of(session, record, facts, self.marks, self.taken, self.now, MONTHS, quoted)

    def keep(self):
        """Keeps what the transcripts said for the next look, when anything changed: only those this look read, since it
        goes through every session. A hook's line may end before it reached them all, so it keeps the others too;
        until 2026-12-11 it dropped them, and the next start on a busy disk had to read them again."""
        files = self.used if self.deadline is None else dict(self.loaded, **self.used)
        if self.read and files != self.loaded:
            try:
                write_json(transcripts_path(self.root), {"version": crew_waits.FACTS_VERSION, "files": files})
            except OSError:
                pass                # a record for speed only; the next look reads the transcripts again


def gather(place, record, rows, snapshot, ports, claims, dropped, spoken, asks, now, verbose=False, desktop=()):
    """The model of a look, from what was measured: the worktrees in the order the printout shows them, each with its
    group, its sessions, its processes, its claims and what it said; then what concerns more than one worktree.
    desktop is Claude Desktop's record of its sessions (desktop_sessions)."""
    crew = settings(place.config)
    minutes = crew.get("activeMinutes") or 30
    old_hours = crew.get("oldUntrackedHours") or 24
    by_tree = sessions_by_tree(place.trees, rows, minutes, now, desktop)
    archived = archived_by_tree(place.trees, desktop)
    strays = claude_strays(snapshot, rows, running_sessions(), place.trees, by_tree, desktop)
    patterns = heavy_patterns(place.config)
    heavy = {p["pid"] for p in heavy_now(snapshot, patterns)}
    whose = owners(snapshot, place.trees, session_pids(place.trees, by_tree))
    holders = turn_holders(place.root, snapshot)
    turn = holders[0] if holders else None
    children = children_of(snapshot)
    listed_pids = {p["pid"] for p in snapshot}
    by_pid = {p["pid"]: p for p in snapshot}
    this_look = ancestors([os.getpid()], snapshot)        # the shell that runs this look is not a command to report
    names = display_names(place.trees)
    measured = {same(tree["path"]): tree for tree in record["trees"]}
    keep = [int(p) for p in crew.get("keepPorts") or [] if str(p).isdigit()]
    listed = {str(row.get("sessionId")) for row in rows or [] if row.get("sessionId")}
    # Which sessions are open, for what a session that has ended said and the places it took in the queue: those of
    # the list just asked, the app's sidebar, and the sessions found by Claude Code's record of a running process.
    open_now = OpenSessions(place.root, place.config, rows=rows, at=now, desktop=desktop,
                            extra={s["id"] for found in by_tree.values() for s in found if s.get("id")})
    if rows is None:
        open_now.listed = None                              # not asked: no session counts as ended
    cli_of = {record["desktop"]: set(record["cli"]) for record in desktop}
    waiting = Waiting(place, desktop, now)
    items = []
    for tree in place.trees:
        key = same(tree["path"])
        m = measured.get(key) or {}
        sessions = [dict(session) for session in by_tree.get(key, [])]
        # What each session said of itself goes under its own name; what names no session, or a session this look
        # does not list (when the list could not be asked), stays with the worktree; a session that ended says nothing.
        spoke = []
        for entry in said_by(tree["path"], spoken):
            words = {"words": entry.get("words"), "at": said_at(entry)}
            sid = entry_session(entry)
            match = next((s for s in sessions if sid and sid in {s["id"]} | cli_of.get(s.get("desktop"), set())), None)
            if match is not None:
                match.setdefault("said", words)              # the newest, since said_by gives the newest first
            elif not open_now.gone(entry):
                spoke.append(words)
        for session in sessions:
            # The session's own process and every process below it: what closing the session gives back.
            pid = session.get("pid")
            session["memory"] = memory_of(below([pid], snapshot, children), snapshot) if pid in listed_pids else None
            session["commands"] = (live_commands(pid, by_pid, children, this_look, tree["path"])
                                   if pid in listed_pids else [])
        loose = []
        for question in asks:
            if same(question["worktree"]) != key:
                continue
            entry = {"words": question.get("words"), "at": question.get("seconds"), "by": question.get("by")}
            match = next((s for s in sessions if question.get("session") and s["id"] == question["session"]), None)
            if match:
                match["asks"] = entry
            elif question.get("session") and rows is not None and question["session"] not in listed:
                continue                                    # its session is closed: nobody waits any more
            else:
                loose.append(entry)
        for session in sessions:
            session["waits"] = waiting.of(session)
        own = [p for p in snapshot if whose.get(p["pid"]) is tree and p["pid"] != os.getpid()]
        named = []
        for process in own:
            listens = sorted((ports or {}).get(process["pid"], []))
            if verbose or process["pid"] in heavy or listens:
                named.append({"pid": process["pid"], "command": shown(process["command"], 300),
                              "shown": plain_command(process["command"], tree["path"]), "heavy": process["pid"] in heavy,
                              "ports": listens, "keep": [port for port in listens if port in keep]})
        stamp, what = last_sign(tree["path"], claims, spoken,
                                {cli for session in archived.get(key, []) for cli in session["cli"]})
        # Who holds each claim, named when more than one session could: the sessions here, or the claims' own.
        here_claims = [c for c in claims if same(c.get("worktree") or "") == key]
        several = len(sessions) > 1 or len({entry_session(c) for c in here_claims if entry_session(c)}) > 1
        ahead = m.get("ahead")
        untracked, untracked_at = m.get("untracked") or 0, m.get("untrackedAt")
        item = {"name": tree["name"], "display": names[key], "path": tree["path"], "branch": tree["branch"],
                "main": tree["main"], "this": tree is place.here, "broken": bool(tree.get("broken")),
                "locked": tree.get("locked"), "ahead": ahead, "behind": m.get("behind"),
                "notOnBase": m.get("notOnBase") if m.get("notOnBase") is not None else ahead,
                "uncommitted": m.get("uncommitted") or 0, "untracked": untracked, "untrackedAt": untracked_at,
                # Untracked files that nobody has written for a while, such as a tool's cache, are not work in hand.
                "untrackedOld": bool(untracked and untracked_at and now - untracked_at > old_hours * 3600),
                "unanswered": m.get("unanswered") or [],
                "lastSign": {"at": stamp, "what": what} if stamp else None,
                "sessions": sessions, "asks": loose, "processes": named, "otherProcesses": len(own) - len(named),
                "claims": [{"key": c["key"], "since": c.get("since"), "why": c.get("why") or "",
                            "session": entry_session(c),
                            "by": holder_words(c, sessions, cli_of, open_now) if several and entry_session(c) else None}
                           for c in here_claims],
                "said": spoke,
                "turn": any(same(held.get("worktree") or "") == key for held in holders),
                "archived": archived.get(key, []),
                # The cheap scan of two levels, for every look; prune walks a worktree that could go whole.
                "links": [] if tree["main"] else folder_links(tree["path"])}
        item["group"], item["reason"] = standing(item, minutes, now)
        items.append(item)
    # A session whose worktree is gone can still wait for the person: its transcript and the app's record stay.
    gone = gone_sessions(place.trees, desktop)
    for session in gone:
        session["waits"] = waiting.of({"status": "offline", "desktop": session["desktop"], "id": None, "cwd": None})
    waiting.keep()
    repeated = repeated_summaries(items, gone)
    order = {"asks": 0, "waiting": 1, "blocked": 1, "attention": 2, "status": 2}
    items.sort(key=lambda item: (GROUPS.index(item["group"]), order.get(item["reason"], 3), -newest(item)))
    by_name = {tree["name"]: names[same(tree["path"])] for tree in place.trees}
    quiet = {item["display"] for item in items if item["group"] == "quiet"}
    both = sorted(collisions(record["trees"]).items())
    shared = [(path, held) for path, held in both if shared_record(path, place.config)]
    groups = {}
    for path, held in both:
        if (path, held) not in shared:
            groups.setdefault(tuple(by_name.get(name, name) for name in held), []).append(path)
    port_owner = {port: pid for pid, found in (ports or {}).items() for port in found}
    keep_rows = []
    for port in keep:
        pid = port_owner.get(port)
        tree = whose.get(pid) if pid else None
        keep_rows.append({"port": port, "pid": pid, "worktree": names[same(tree["path"])] if tree else None,
                          "command": shown(by_pid[pid]["command"], 300) if pid in by_pid else None})
    counts = {group: sum(1 for item in items if item["group"] == group) for group in GROUPS}
    counts["worktrees"] = len(items) - counts["broken"]
    counts["sessions"] = sum(1 for item in items for s in item["sessions"] if s["status"] != "offline")
    counts["offline"] = sum(1 for item in items for s in item["sessions"] if s["status"] == "offline")
    trees_folder = {os.path.dirname(tree["name"]) for tree in place.trees if not tree["main"]}
    session_pids_listed = [s["pid"] for item in items for s in item["sessions"] if s.get("pid") in listed_pids]
    machine = machine_memory()
    slots = crew.get("slots")
    turns = [{"worktree": by_name.get(holder_name(held, place.trees), holder_name(held, place.trees)),
              "path": held.get("worktree"), "since": held.get("since"), "command": held.get("command"),
              "small": held.get("slot") == SMALL, "pid": held.get("pid")} for held in holders]
    peaks = sorted(((peak(entry), entry) for entry in load_peaks(place.root) if peak(entry)), key=lambda pair: -pair[0])
    return {
        "repository": place.trees[0]["path"], "base": place.base, "at": now, "measuredAt": record.get("at"),
        "activeMinutes": minutes, "sessionsListed": rows is not None, "claude": claude_command(place.config),
        "processesListed": bool(snapshot), "portsListed": ports is not None, "heavyPatterns": bool(patterns),
        "worktreesFolder": trees_folder.pop() if len(trees_folder) == 1 and "" not in trees_folder else None,
        "oldUntrackedHours": old_hours, "counts": counts, "worktrees": items,
        "overlaps": [{"worktrees": list(held), "quiet": [name for name in held if name in quiet], "files": paths}
                     for held, paths in sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0]))],
        "shared": [{"file": path, "worktrees": [by_name.get(name, name) for name in held],
                    "quiet": [by_name.get(name, name) for name in held if by_name.get(name, name) in quiet]}
                   for path, held in shared],
        "keepPorts": keep_rows,
        "queue": queue_rows(place, record, open_now),
        "outside": [{"pid": p["pid"], "command": shown(p["command"], 300)} for p in snapshot
                    if p["pid"] in heavy and whose.get(p["pid"]) is None],
        "turn": {"worktree": by_name.get(holder_name(turn, place.trees), holder_name(turn, place.trees)),
                 "since": turn.get("since"), "command": turn.get("command")} if turn else None,
        "turns": turns,
        "slots": max(1, int(slots)) if str(slots or "").isdigit() else 1,
        "memory": dict(machine, sessions=memory_of(below(session_pids_listed, snapshot, children), snapshot)
                       if session_pids_listed else None,
                       strays=memory_of(below([s["pid"] for s in strays], snapshot, children), snapshot)
                       if strays else None) if machine else None,
        "peaks": [{"command": entry["command"], "peak": most, "seconds": entry.get("seconds"), "runs": entry.get("runs"),
                   "at": entry.get("at"), "small": bool(entry.get("small"))} for most, entry in peaks[:3]],
        "unreachable": list(place.unreachable),
        "gone": gone,
        "repeated": repeated,
        "strays": strays,
        "dropped": [{"key": claim["key"], "holder": holder_name(claim, place.trees), "reason": reason} for claim, reason in dropped],
    }


def look(place, verbose=False, record=None, write=True):
    """Measures what a look needs and returns its model. record is a survey already made, as `crew watch` keeps one;
    write False reads the claims without dropping the ones that no longer hold."""
    now = time.time()
    if write:
        with Lock(state_dir(place.root)):
            claims, dropped = place.settled()
    else:
        claims, dropped = place.settled(write=False)
    spoken = load_said(place.root)
    record = survey(place) if record is None else record
    rows = fetch_sessions(place.root, place.config)
    snapshot = processes()
    ports = listening()
    return gather(place, record, rows, snapshot, ports, claims, dropped, spoken, load_asks(place.root), now, verbose,
                  desktop_sessions(place.config))


def lines_of(text, first="  ", rest=None):
    """A sentence as lines of at most WIDTH columns; the lines after the first are indented by rest. A word longer
    than a line, such as a long path, stays whole on a line of its own, longer than WIDTH, so that a person who copies
    it gets the path itself."""
    rest = first + "    " if rest is None else rest
    return textwrap.wrap(text, WIDTH, initial_indent=first, subsequent_indent=rest, break_long_words=False,
                         break_on_hyphens=False) or [first.rstrip()]


def clock(stamp, now):
    """A claim's time as the person reads it: the hour alone today, the date and the hour before."""
    text = str(stamp or "")
    return text[11:] if text[:10] == time.strftime("%Y-%m-%d", time.localtime(now)) else text


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def written_words(stamp, now):
    """When a file was last written, as a person reads it: "written 5 hours ago" within two days, else "from 24
    October", with the year when it is not this year's."""
    if now - stamp < 48 * 3600:
        return "written " + ago(stamp, now)
    day, today = time.localtime(stamp), time.localtime(now)
    return f"from {day.tm_mday} {MONTHS[day.tm_mon - 1]}" + (f" {day.tm_year}" if day.tm_year != today.tm_year else "")


def changed_words(item, now):
    """The files of a worktree not committed, in words, the untracked ones apart with the age of the newest: "2 files
    not committed, 3 untracked files, the newest from 24 October"; empty when there are none."""
    untracked = item.get("untracked") or 0
    parts = []
    if item["uncommitted"] - untracked:
        parts.append(common.count(item["uncommitted"] - untracked, "file", "files") + " not committed")
    if untracked:
        words = common.count(untracked, "untracked file", "untracked files")
        if item.get("untrackedAt"):
            words += (", " if untracked == 1 else ", the newest ") + written_words(item["untrackedAt"], now)
        parts.append(words)
    return ", ".join(parts)


def unanswered_words(item):
    """The git commands that gave no answer about a worktree, in words, or empty: "git status gave no answer, so what
    it holds is not known"."""
    names = ["git " + command for command in item.get("unanswered") or []]
    if not names:
        return ""
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f"{listed} gave no answer, so what it holds is not known"


def holds(item, base, short=False, now=None):
    """What a worktree holds that is not on the pushed branch, in words; short leaves out how far behind it is."""
    parts = [unanswered_words(item)] if item.get("unanswered") else []
    if item["uncommitted"]:
        parts.append(changed_words(item, time.time() if now is None else now))
    if item["notOnBase"]:
        parts.append(common.count(item["notOnBase"], "commit", "commits") + f" not on {base}")
    elif item["ahead"] and not short:
        parts.append(common.count(item["ahead"], "commit", "commits") + f" ahead, on {base} by content")
    if item["behind"] and not short:
        parts.append(f"{item['behind']} behind")
    return ", ".join(parts) or (f"nothing that is not on {base}" if base else "nothing not committed")


def reason_words(item, model):
    """Why a worktree is in its group, in a few words."""
    reason, sessions, now = item["reason"], item["sessions"], model["at"]
    if reason == "asks":
        return "a session asks you a question"
    if reason == "waiting":
        waiting = [session for session in sessions if session["status"] == "waiting"]
        if len(waiting) > 1:
            return f"{len(waiting)} sessions wait for you, each in its own window"
        return f"a session waits for {WAITS_FOR.get(waiting[0].get('waitingFor'), 'you')} in its own window"
    if reason == "status":
        odd = sorted({session["status"] for session in sessions if session["status"] not in KNOWN_STATUSES})
        return ("Claude Code lists a session as " + " and ".join(f'"{word}"' for word in odd)
                + ", which this look does not know")
    if reason == "blocked":
        blocked = sum(1 for session in sessions if session["status"] == "blocked")
        return "a session is blocked" if blocked == 1 else f"{blocked} sessions are blocked"
    if reason == "attention":
        waiting = [session for session in sessions if session.get("waits")]
        shorts = []
        for session in waiting:
            shorts += [wait["short"] for wait in session["waits"] if wait["short"] not in shorts]
        return ("a session waits for you: " if len(waiting) == 1 else f"{len(waiting)} sessions wait for you: ") + (
            ", ".join(shorts[:-1]) + " and " + shorts[-1] if len(shorts) > 1 else shorts[0])
    idle = "offline" if sessions and all(session["status"] == "offline" for session in sessions) else "idle"
    if reason == "idle-uncommitted":
        return f"{idle}, with work not committed"
    if reason == "idle-unpushed":
        return f"{idle}, with work not on {model['base']}"
    if reason == "idle-unknown":
        return f"{idle}, and {unanswered_words(item)}"
    if reason == "busy":
        return common.count(sum(1 for session in sessions if session["status"] == "busy"), "session", "sessions") + " busy"
    if reason == "heavy":
        return "a heavy check runs" + (", its sessions idle" if sessions else "")
    if reason == "command":
        running = sum(len(session.get("commands") or []) for session in sessions)
        live = sum(1 for session in sessions if session["status"] != "offline")
        return ("a background command runs" if running == 1 else f"{running} background commands run") + (
            ", its session idle" if live == 1 else ", its sessions idle")
    if reason == "wrote":
        wrote = max([session.get("wrote") or 0 for session in sessions] or [0])
        return "a session wrote " + ago(wrote, now) if wrote else "a session at work"
    if reason == "sign" and item["lastSign"]:
        return f"a sign of work {ago(item['lastSign']['at'], now)} ({item['lastSign']['what']}), and no session listed here"
    return reason


def head_of(item, model):
    head = item["display"]
    plain = {"claude/" + os.path.basename(item["path"]), "worktree-" + os.path.basename(item["path"]),
             os.path.basename(item["path"]), (model["base"] or "/").split("/", 1)[-1], "main", "master"}
    if item["branch"] not in plain:
        head += f" (branch {item['branch']})"
    return head + (" (this one)" if item["this"] else "")


def block(item, model, verbose=False):
    """One worktree's lines in the printout."""
    now, base = model["at"], model["base"]
    out = lines_of(f"{head_of(item, model)}: {reason_words(item, model)}")
    out += lines_of("holds: " + holds(item, base, now=now), "      ", "        ")
    if link_warning(item):
        out += lines_of(link_warning(item), "      ", "        ")
    for session in item["sessions"]:
        held = f", {size(session['memory'])} of memory" if session.get("memory") else ""
        out += lines_of(f"session {session_name(session)}: {session_state(session, now)}{held}", "      ", "        ")
        for command in session.get("commands") or []:
            # The session's turn may have ended long ago: Claude Code calls it idle while its command still runs.
            where = "runs" if session["status"] == "busy" else "runs in the background"
            out += lines_of(f"{where}: {shown(command['command'], 170)}", "        ", "          ")
        if session.get("asks"):
            asked = session["asks"]
            out += lines_of(f"asks, {ago(asked['at'], now) if asked.get('at') else 'lately'}: {quoted(asked['words'])}",
                            "        ", "          ")
        for wait in session.get("waits") or []:
            out += lines_of("waits for you: " + wait_words(wait), "        ", "          ")
        if session.get("said"):
            out += said_lines(session["said"], now, "        ")
    for asked in item["asks"]:
        out += lines_of(f"asks, {ago(asked['at'], now) if asked.get('at') else 'lately'}: {quoted(asked['words'])}",
                        "      ", "        ")
    if sum(1 for session in item["sessions"] if session["status"] == "busy") > 1:
        out += lines_of("warning: more than one session is busy in this one worktree, and they may change the same files",
                        "      ", "        ")
    if not item["sessions"] and item["reason"] != "sign":              # a "sign" worktree's heading names it already
        sign = item["lastSign"]
        out += lines_of("last sign of work: " + (f"{ago(sign['at'], now)}, {sign['what']}" if sign else "none on this machine"),
                        "      ", "        ")
    if not item["sessions"] and item.get("archived"):
        out += lines_of(archived_words(item["archived"]) + " in Claude Desktop, so no session is open here", "      ",
                        "        ")
    for process in item["processes"]:
        marks = (["heavy"] if process["heavy"] else []) + [
            f"listens on {port}" + (", the person's own" if port in process["keep"] else "") for port in process["ports"]]
        out += lines_of(f"pid {process['pid']} {shown(process['shown'], 170)}" + (f" ({', '.join(marks)})" if marks else ""),
                        "      process: ", "        ")
    for turn in model["turns"]:
        if same(turn["path"] or "") == same(item["path"]):
            kind = "a small check" if turn["small"] else "a heavy check"
            out += lines_of(f"holds the turn for {kind} since {clock(turn['since'], now)}, for: {turn['command']}",
                            "      ", "        ")
    for claim in item["claims"]:
        out += lines_of(f"{claim['key']}, since {clock(claim['since'], now)}" + (f", by {claim['by']}" if claim.get("by") else "")
                        + (f": {claim['why']}" if claim["why"] else ""), "      claim: ", "        ")
    for spoke in item["said"] or []:
        out += said_lines(spoke, now, "      ")
    return out


def said_lines(spoke, now, indent):
    """What a session said of itself, as the look's lines. In quotation marks: the words are the session's own, and a
    status that holds "claim:" or "process:" must not read as one of the look's own lines."""
    when = ago(spoke["at"], now) if spoke.get("at") else "lately"
    return lines_of(f"said, {when}: \"{spoke['words']}\"", indent, indent + "  ")


def idle_line(item, model):
    extra = [f"listens on {port}" for process in item["processes"] for port in process["ports"]]
    if item["claims"]:
        extra.append("still claims " + ", ".join(claim["key"] for claim in item["claims"]))
    names = "; ".join(session_name(session) + (f" ({size(session['memory'])})" if session.get("memory") else "")
                      + ((" (offline in Claude Desktop's sidebar: archive it before this worktree is removed)"
                          if session.get("kind") == "desktop" else " (offline: no process of it runs)")
                         if session["status"] == "offline" else "")
                      + ((" (" + ("not in Claude Code's list" if session.get("kind") == "unlisted" else
                                  "listed with no process, found by its record")
                          + ("; runs as administrator)" if session.get("elevated") else ")")) if session.get("byRecord") else "")
                      for session in item["sessions"])
    if item.get("untrackedOld"):
        extra.append(f"and {changed_words(item, model['at'])}, none written in "
                     f"{common.count(model['oldUntrackedHours'], 'hour', 'hours')}")
    out = lines_of(f"{head_of(item, model)}: {names}" + (", " + ", ".join(extra) if extra else ""), "  ", "      ")
    return out + (lines_of(link_warning(item), "      ", "        ") if link_warning(item) else [])


def quiet_line(quiet, model):
    base, n = model["base"], len(quiet)
    words = (f"QUIET: {common.count(n, 'worktree', 'worktrees')} with no session and no sign of work in "
             f"{model['activeMinutes']} minutes. ")
    unknown = [item for item in quiet if item.get("unanswered")]
    for item in unknown:
        words += f"{item['display']}: {unanswered_words(item)}. "
    held = [item for item in quiet if (item["uncommitted"] or item["notOnBase"]) and not item.get("unanswered")]
    others = " of the others" if unknown else ""
    if held:
        words += (f"{len(held)}{others} {'holds' if len(held) == 1 else 'hold'} work that is not on "
                  f"{base or 'a pushed branch'}: "
                  + ", ".join(f"{item['display']} ({holds(item, base, short=True, now=model['at'])})" for item in held) + ". ")
    else:
        words += f"None{others} holds work that is not on {base}. " if base else f"None{others} holds files not committed. "
    content = [item for item in quiet if item["ahead"] and not item["notOnBase"]]
    for item in content[:3]:
        words += f"{item['display']}'s {common.count(item['ahead'], 'commit is', 'commits are')} on {base} by content. "
    if len(content) > 3:
        words += f"So are those of {len(content) - 3} more. "
    for item in quiet:
        for process in item["processes"]:
            for port in process["ports"]:
                words += f"A process listens on {port} in {item['display']}. "
    return lines_of(words + "--verbose lists them.", "", "  ")


def started_words(stamp, now):
    """When a process started, as a person reads it: "today at 04:59", or "16 November 04:59", with the year when it is
    not this year."""
    day, today = time.localtime(stamp), time.localtime(now)
    hour = time.strftime("%H:%M", day)
    if day[:3] == today[:3]:
        return "today at " + hour
    return f"{day.tm_mday} {MONTHS[day.tm_mon - 1]}" + (f" {day.tm_year}" if day.tm_year != today.tm_year else "") + " " + hour


def stray_lines(model):
    """The Claude Code processes that no listed session owns, in words: what each is, as far as can be found, and how
    the person ends one, since bowline never does."""
    strays, now = model.get("strays") or [], model["at"]
    if not strays:
        return []
    where = ("in Task Manager's Details tab, by its process id" if WINDOWS else
             "in Activity Monitor, by its process id" if sys.platform == "darwin" else "with kill and its process id")
    out = lines_of(f"Claude processes that no listed session owns: {len(strays)}. No session that Claude Code or Claude "
                   "Desktop lists is one of them or started them. bowline never stops them; if you do not recognize "
                   f"one, end it {where}.")
    pids = {stray["pid"] for stray in strays}
    for stray in strays:
        facts = [f"pid {stray['pid']}"]
        if stray.get("started"):
            facts.append("started " + started_words(stray["started"], now))
        if stray.get("memory"):
            facts.append(size(stray["memory"]))
        words = ", ".join(facts) + ": " + shown(stray.get("command") or stray.get("image") or "claude", 170) + "."
        if stray.get("ppid") in pids:
            words += f" It was started by pid {stray['ppid']}, above."
        if stray.get("record"):
            words += (f" Claude Code's own record names it {quoted(stray['record']['name'] or 'with no title')}, in "
                      f"{stray['record']['cwd']}, though its list of sessions leaves it out.")
            if stray["record"].get("removed"):
                words += (" That folder's worktree was removed while this session still ran in it, so git left the "
                          "folder behind.")
        elif stray.get("ppid") not in pids:
            words += " Its owner could not be found."
        if stray.get("elevated") and not stray.get("command"):
            words += " It runs as administrator, so its command line cannot be read from here."
        out += lines_of(words, "      ", "        ")
    return out


def link_lines(sessions):
    """The lines that give each session's id in Claude Desktop, for a reply there to link it as [its title](#<id>):
    one line per session, the id first; nothing when no session has one."""
    out, seen = [], set()
    for session in sessions:
        if session.get("desktop") and session["desktop"] not in seen:
            seen.add(session["desktop"])
            out += lines_of(f"#{session['desktop']} {session_name(session)}", "  ", "      ")
    return ["SESSION LINKS: in a reply in Claude Desktop, link a session as [its title](#<its id>)"] + out if out else []


def wants_links():
    """Whether the printout gives the sessions' links: when it runs inside a Claude Code session, which sets CLAUDECODE
    for its tools' shells, because only a reply in Claude Desktop turns them into links; a person's own terminal and
    crew watch go without them."""
    return os.environ.get("CLAUDECODE") == "1"


def render(model, verbose=False, links=False):
    """The printout of a look, as lines: what waits for the person first, then the worktrees at work, the idle ones a
    line each, the quiet ones in one line, and then what concerns more than one worktree. links adds each session's
    id in Claude Desktop at the end."""
    now, base, counts = model["at"], model["base"], model["counts"]
    out = lines_of(f"bowline crew: {model['repository']}, " + (f"measured against {base}" if base else
                   "with no pushed branch to measure against") + time.strftime(", %H:%M", time.localtime(now)), "", "  ")
    offline = f" ({counts['offline']} more listed, offline)" if counts.get("offline") else ""
    out += lines_of(f"{common.count(counts['worktrees'], 'worktree', 'worktrees')} and "
                    f"{common.count(counts['sessions'], 'session', 'sessions')}{offline}: {counts['waits']} wait for you, "
                    f"{counts['work']} at work, {counts['idle']} idle, {counts['quiet']} quiet"
                    + (f", {counts['broken']} broken" if counts["broken"] else "") + "."
                    + (f" A worktree is named by its folder in {model['worktreesFolder']}." if model["worktreesFolder"] else ""))
    if not model["sessionsListed"]:
        out += lines_of(f"Claude Code's list of sessions could not be asked ({' '.join(model['claude'])} agents --json), so "
                        "a session is named from its transcript's title, and whether it is busy is not known.")
    if model["unreachable"]:
        out += lines_of(f"Left out: {common.count(len(model['unreachable']), 'worktree', 'worktrees')} that git lists and "
                        "this system cannot enter (made from another system's view of the disk, or removed by hand): "
                        + common.names([os.path.basename(path) for path in model["unreachable"]], verbose) + ".")
    if not model["processesListed"]:
        out += lines_of("The system would not list its processes, so none are shown.")
    if not model["portsListed"]:
        out += lines_of("The system has no tool that lists listening ports (netstat, ss or lsof), so none are shown.")
    out.append("")
    group = {name: [item for item in model["worktrees"] if item["group"] == name] for name in GROUPS}
    out.append("WAITS FOR YOU" if group["waits"] else "WAITS FOR YOU: nothing.")
    for item in group["waits"]:
        out += block(item, model, verbose) + [""]
    if not group["waits"]:
        out.append("")
    out.append("AT WORK" if group["work"] else "AT WORK: no session is busy, and no heavy check runs.")
    for item in group["work"]:
        out += block(item, model, verbose) + [""]
    if not group["work"]:
        out.append("")
    if group["idle"]:
        old = any(item.get("untrackedOld") for item in group["idle"])
        out += lines_of("IDLE, HOLDING NOTHING: nothing to commit" + (" but untracked files nobody has written in "
                        f"{common.count(model['oldUntrackedHours'], 'hour', 'hours')}" if old else "")
                        + (f", and every commit is on {base}" if base else ""), "", "  ")
        for item in group["idle"]:
            out += idle_line(item, model)
        out.append("")
    if group["quiet"] and verbose:
        out.append(f"QUIET: no session and no sign of work in {model['activeMinutes']} minutes")
        for item in group["quiet"]:
            out += block(item, model, verbose) + [""]
    elif group["quiet"]:
        out += quiet_line(group["quiet"], model)
        # A quiet worktree is the one most likely to be removed next, so its links are named though it is folded.
        for item in group["quiet"]:
            if link_warning(item):
                out += lines_of(link_warning(item, f"the quiet worktree {item['display']}"), "  ", "      ")
        out.append("")
    for item in group["broken"]:
        out += lines_of(f"BROKEN OR BEING REMOVED: {head_of(item, model)}. Its folder has no .git file of its own, so git "
                        "asked there answers for the main checkout; it is left out of the counts and of the files "
                        "changed in more than one worktree.", "", "  ")
        if link_warning(item):
            out += lines_of(link_warning(item, "it"), "  ", "      ")
        out.append("")
    out.append("ACROSS THE WORKTREES")
    for entry in model.get("repeated") or []:
        # One matter that several sessions end with: said once here, and each of them points here.
        out += lines_of(f"Claude Desktop's summary of the last turn of {len(entry['sessions'])} sessions says, in the same "
                        f"words, that each is blocked on you: {quoted(entry['words'])}. The sessions: "
                        + "; ".join((quoted(s["name"]) if s["name"] else "a session with no title") + " in " + s["where"]
                                    for s in entry["sessions"]) + ".")
    if model["overlaps"]:
        out.append("  Changed differently in more than one worktree, so a rebase will meet both changes:")
        for overlap in model["overlaps"] if verbose else model["overlaps"][:20]:
            names = " and ".join(name + (" (quiet)" if name in overlap["quiet"] else "") for name in overlap["worktrees"])
            out += lines_of(names + ":", "      ", "      ")
            out += lines_of(", ".join(overlap["files"]), "          ", "          ")
        if len(model["overlaps"]) > 20 and not verbose:
            out.append(f"      and {len(model['overlaps']) - 20} more (--verbose lists them)")
    if model["shared"]:
        out.append("  Shared records (crew.shared), changed in more than one worktree as they are meant to be:")
        for entry in model["shared"]:
            out += lines_of(f"{entry['file']}: " + ", ".join(name + (" (quiet)" if name in entry["quiet"] else "")
                                                            for name in entry["worktrees"]), "      ", "          ")
    if model["keepPorts"]:
        out.append(f"  The person's own ports ({common.CONFIG_FILE}, crew.keepPorts). Never stop what listens on them:")
        for row in model["keepPorts"]:
            who = ("nothing listens now" if not row["pid"] else f"pid {row['pid']}, in {row['worktree']}" if row["worktree"]
                   else f"pid {row['pid']} {shown(row['command'] or '', 70)}")
            out.append(f"      {row['port']}: {who}")
    if model["queue"]:
        out.append("  The push queue (crew queue): rebase onto the push of a worktree ahead that changes your files")
        out += queue_lines(model["queue"])
    for process in model["outside"]:
        out += lines_of(f"A heavy process in no worktree: pid {process['pid']} {shown(process['command'], 170)}")
    for claim in model["dropped"]:
        out += lines_of(f"Dropped the claim {claim['key']} of {claim['holder']}: {claim['reason']}.")
    if model.get("gone"):
        done = [s for s in model["gone"] if not s.get("waits")]
        open_ = [s for s in model["gone"] if s.get("waits")]
        out += lines_of(f"In Claude Desktop's sidebar, not archived, {common.count(len(model['gone']), 'session', 'sessions')}"
                        " whose worktree is gone or being removed: "
                        + "; ".join(f"{session_name(s)} ({s['folder']})" for s in model["gone"])
                        + ". Reopened, " + ("it" if len(model["gone"]) == 1 else "each") + " finds its folder missing"
                        + ("; archive " + ("it" if len(done) == 1 else "them") + " in the sidebar." if not open_ else
                           "; archive " + common.names([session_name(s) for s in done], True) + " in the sidebar."
                           if done else "."))
        for session in open_:
            # Its folder is gone, but its work is not finished: archiving it would lose what it waits on.
            out += lines_of(f"{session_name(session)} waits for you: " + ", and ".join(wait_words(w) for w in session["waits"])
                            + ". Take it up first, in a session that has the work, and archive it only after.", "      ",
                            "        ")
    for turn in model["turns"]:
        out += lines_of(f"The turn for {'a small check' if turn['small'] else 'a heavy check'} is held since "
                        f"{turn['since']} by {turn['worktree']}, for: {turn['command']}")
    if not model["turns"]:
        out += lines_of("The turn for a heavy check is free." + ("" if model["heavyPatterns"] else
                        f" {common.CONFIG_FILE} names no heavy processes (crew.heavy)."))
    if model["turns"] or model["slots"] > 1:
        out += lines_of(f"crew.slots lets {common.count(model['slots'], 'full check', 'full checks')} run at a time, and "
                        "a small one (crew run --small) beside them.")
    if model["peaks"]:
        out += lines_of("The most memory the checks run through the turn took: " + "; ".join(
            f"{shown(entry['command'], 60)}, {size(entry['peak'])}" + (f" in {how_long(entry['seconds'])}" if entry.get("seconds") else "")
            + (" (small)" if entry["small"] else "") for entry in model["peaks"]) + ".")
    out += stray_lines(model)
    memory = model["memory"]
    if memory:
        words = f"Memory: {size(memory['total'] - memory['available'])} of {size(memory['total'])} in use"
        if memory.get("sessions"):
            words += (f"; the sessions listed and the processes they started hold {size(memory['sessions'])} of it, "
                      "each one's beside its name")
        if memory.get("strays"):
            words += (f"; the Claude processes that no listed session owns, above, hold {size(memory['strays'])} "
                      "more")
        out += lines_of(words + ".")
    out.append("  To tell a session what you take: SendMessage." if model["sessionsListed"] else
               "  The sessions themselves, and which are busy: ListAgents. To tell one what you take: SendMessage.")
    if links:
        shown_items = [item for item in model["worktrees"] if item["group"] != "quiet" or verbose]
        linked = link_lines([session for item in shown_items for session in item["sessions"]]
                            + [session for item in shown_items if not item["sessions"] for session in item.get("archived", [])]
                            + model.get("gone", []))
        out += [""] + linked if linked else []
    return out


def do_look(options):
    model = look(Place(options.repo), verbose=options.verbose)
    if options.json:
        print(json.dumps(model, indent=2))
    else:
        print("\n".join(render(model, options.verbose, links=wants_links())))
    return 0


def terminal_codes():
    """Whether the terminal reads the codes that clear it. A Windows console is told to; elsewhere a terminal does."""
    if not WINDOWS:
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))     # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:  # noqa: BLE001 - without the codes the printouts follow one another
        return False


def do_watch(options):
    """The printout, drawn again every few seconds until Ctrl+C, for a terminal kept beside Claude Code or Claude
    Desktop. The sessions, the processes and the claims are asked again at every drawing; the worktrees are measured
    in the background, one measuring after another, because a large repository's take minutes."""
    place = Place(options.repo)
    every = options.every if options.every is not None else (settings(place.config).get("watchSeconds") or 10)
    every = max(0.2, float(every))
    latest = {"record": None}
    stop = threading.Event()

    def measure():
        while not stop.is_set():
            try:
                latest["record"] = survey(Place(options.repo))
            except Exception:  # noqa: BLE001 - a measuring that fails is tried again; the last one stays shown
                pass
            stop.wait(every)
    clear = sys.stdout.isatty() and terminal_codes()
    print(f"Measuring the worktrees of {place.trees[0]['path']}; the first drawing follows.", flush=True)
    threading.Thread(target=measure, daemon=True).start()
    drawn = 0
    try:
        while latest["record"] is None:
            time.sleep(0.1)
        while True:
            model = look(Place(options.repo), record=latest["record"], write=False)
            lines = render(model)
            lines += lines_of(f"Redrawn every {every:g} seconds; the worktrees were measured "
                              f"{ago(latest['record'].get('at') or time.time(), time.time())}, the sessions and the "
                              "processes now. Ctrl+C stops it.")
            sys.stdout.write(("\x1b[H\x1b[2J" if clear else "") + "\n".join(lines) + ("\n" if clear else "\n\n"))
            sys.stdout.flush()
            drawn += 1
            if options.times and drawn >= options.times:
                return 0
            time.sleep(every)
    except KeyboardInterrupt:
        print()
        return 0
    finally:
        stop.set()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # What follows two dashes is the command crew run starts, with its own flags; argparse must not read them.
    command = []
    if "--" in argv:
        cut = argv.index("--")
        argv, command = argv[:cut], argv[cut + 1:]
    parser = argparse.ArgumentParser(prog="bowline crew",
                                     description="Working beside other Claude Code sessions in one repository.")
    parser.add_argument("--repo", help="a path inside the repository (default: the current folder)")
    parser.add_argument("--verbose", action="store_true",
                        help="every process of a worktree, every quiet worktree and every file changed twice")
    parser.add_argument("--json", action="store_true", help="the look's model as JSON, which every view draws from")
    sub = parser.add_subparsers(dest="action")
    p = sub.add_parser("queue", help="the push queue: take a place before your full checks, or give it up")
    p.add_argument("step", nargs="?", choices=("join", "leave"), help="join or leave; none lists the queue")
    p.add_argument("--why", help="what this worktree will push, in a few words")
    p = sub.add_parser("prune", help="the worktrees that are safe to remove, and why the others are not")
    p.add_argument("--remove", nargs="+", metavar="NAME", help="remove these, each checked again first; only on the person's yes")
    p = sub.add_parser("watch", help="the look, drawn again every few seconds until Ctrl+C, for a terminal beside the app")
    p.add_argument("--every", type=float, help="seconds between two drawings (default: crew.watchSeconds)")
    p.add_argument("--times", type=int, help="stop after this many drawings")
    p = sub.add_parser("claim", help="take a note, a file or a number, or the next free number of a list with --new")
    p.add_argument("key")
    p.add_argument("--why", help="what it is taken for, in a few words the other sessions read")
    p.add_argument("--new", action="store_true", help="the key is a numbered list's name; take its next free number")
    p = sub.add_parser("release", help="give back what this worktree took")
    p.add_argument("keys", nargs="*")
    p.add_argument("--all", action="store_true")
    p = sub.add_parser("run", help="wait for a quiet machine and the turn, then run the command after two dashes")
    p.add_argument("--timeout", type=float, help="minutes to wait before giving up (default: crew.waitMinutes)")
    p.add_argument("--every", type=float, help="seconds between two looks (default: crew.waitEverySeconds)")
    p.add_argument("--small", action="store_true",
                   help="a check of one file or a few: it runs beside the full checks, one small check at a time")
    p.add_argument("--sample", type=float, help=f"seconds between two measures of the command's memory (default: {SAMPLE_SECONDS})")
    for name in ("after-rebase", "after-push", "after-commit"):
        p = sub.add_parser(name)
        p.add_argument("--hook", action="store_true", help="read a PostToolUse hook's JSON on standard input; always exit 0")
    p = sub.add_parser("after-clear", help="for the hooks around /clear: the session goes on under its new id")
    p.add_argument("--hook", action="store_true", help="read a SessionEnd or SessionStart hook's JSON on standard input; always exit 0")
    sub.add_parser("refresh", help="measure the worktrees again and keep the result, printing nothing")
    p = sub.add_parser("before-edit", help="whether another worktree holds a file: changed, committed or claimed there")
    p.add_argument("--file", help="the file to ask about")
    p.add_argument("--hook", action="store_true", help="read a PreToolUse hook's JSON on standard input; always exit 0")
    p = sub.add_parser("say", help="a few sentences about this worktree's work, for the other sessions' look")
    p.add_argument("words", nargs="*", help="what is done, what you wait on, what you ask; none prints what was said")
    p.add_argument("--clear", action="store_true", help="take back what this worktree said, or with --asks the question")
    p.add_argument("--asks", action="store_true",
                   help="the words are a question this session waits for the person to answer; shown first until their next prompt")
    for p in sub.choices.values():
        p.add_argument("--repo", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    options.command = command
    if options.action == "before-edit":
        import crew_edit                    # imported here, because crew_edit imports this module
        return crew_edit.do_before_edit(options)
    if options.action == "after-clear":
        try:
            if options.hook:
                note_clear(common.note_hook(json.load(sys.stdin)))
        except BaseException:  # noqa: BLE001 - a hook must never stop a clear
            pass
        return 0
    after = {"after-rebase": do_after_rebase, "after-push": lambda o: do_after_push(o, "push"),
             "after-commit": lambda o: do_after_push(o, "commit")}
    if getattr(options, "hook", False):
        try:
            return after[options.action](options)
        except BaseException:  # noqa: BLE001 - a hook must never fail the command it follows
            return 0
    if options.action in after:
        return after[options.action](options)
    if options.action == "claim":
        return do_claim(options)
    if options.action == "release":
        return do_release(options)
    if options.action == "run":
        return do_run(options)
    if options.action == "refresh":
        return do_refresh(options)
    if options.action == "say":
        return do_say(options)
    if options.action == "watch":
        return do_watch(options)
    if options.action == "queue":
        return do_queue(options)
    if options.action == "prune":
        return do_prune(options)
    if command:
        print("bowline crew: a command after two dashes belongs to crew run: crew run -- <command>", file=sys.stderr)
        return 2
    return do_look(options)


if __name__ == "__main__":
    sys.exit(main())
