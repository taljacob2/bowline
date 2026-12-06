"""The hooks after a reply, at a session's start and before an edit fit their time limits, on scratch repositories.
Claude Code cancels a hook that runs past the timeout hooks.json gives it, ends its processes and drops everything it
printed. On the first user's machine, whose repositories are on a USB hard disk, that happened 158 times to these hooks
between 2026-11-20 and 2026-12-06. Each test plays one way a hook ran long there: a budget spent before the work is
done, a listing of every file made twice in one run, a walk of a whole folder of repositories, a working tree walked
where git's index would do, a wait for a measuring that takes minutes, a measuring started again while the last one
had just ended, and git asked twice about one commit."""

import contextlib
import io
import json
import os
import subprocess
import sys
import time
import unittest
from unittest import mock

from support import ScratchRepo, git, read, write

import autosplit  # noqa: E402 - support puts the scripts on the path
import budget  # noqa: E402
import common  # noqa: E402
import crew  # noqa: E402
import crew_edit  # noqa: E402
import doctor  # noqa: E402

ROOT = "# Root\n\n## Compact Instructions\n\nKeep.\n\n## Memory between sessions\n\nShort.\n"
LONG = "# Sub\n\n" + "A line.\n" * 205


@contextlib.contextmanager
def programs_started():
    """Records the command of every program subprocess.run starts inside the block."""
    started = []
    run = subprocess.run

    def counted(command, *args, **kwargs):
        started.append([str(word) for word in command])
        return run(command, *args, **kwargs)
    with mock.patch.object(subprocess, "run", counted):
        yield started


def started_ago(seconds):
    """Starts the run's clock seconds ago, as a hook's own process starts with the hook; in a run of every test it
    started when the tests did. 0.22.2's scripts have no such clock, and there this changes nothing."""
    if not hasattr(common, "STARTED"):
        return contextlib.nullcontext()
    return mock.patch.object(common, "STARTED", time.monotonic() - seconds)


def listings(started, flag=None):
    """The `git ls-files` among the programs started, those with flag only when it is given."""
    return [command for command in started if "ls-files" in command and (flag is None or flag in command)]


class DoctorHookTests(ScratchRepo):
    """The doctor's hooks after a reply (--watch) and at a session's start (--brief), each within a budget of its own."""

    def setUp(self):
        super().setUp()
        common.forget_layout()
        write(os.path.join(self.repo, "CLAUDE.md"), ROOT)
        write(os.path.join(self.repo, "docs", "decisions.md"), "# Decisions\n\n## One\n\nWe chose the short way.\n")
        git(self.repo, "add", "CLAUDE.md", "docs/decisions.md")
        git(self.repo, "commit", "-q", "-m", "root and a record")
        self.sub = os.path.join(self.repo, "sub", "CLAUDE.md")
        self.watch_record = os.path.join(self.repo, ".git", "bowline", "watch.json")

    def hook(self, mode, seconds_ago=0, repo=None):
        """Runs a doctor hook in this process, its clock started seconds_ago, and returns what it printed."""
        facts = {"cwd": repo or self.repo, "hook_event_name": "Stop" if mode == "--watch" else "SessionStart",
                 "session_id": "the-session", "last_assistant_message": "Done."}
        out = io.StringIO()
        with mock.patch.object(doctor, "hook_input", return_value=dict(facts)), \
                mock.patch.object(doctor, "hook_facts", return_value=dict(facts)), \
                mock.patch.object(doctor, "STARTED", time.monotonic() - seconds_ago), contextlib.redirect_stdout(out):
            self.assertEqual(doctor.main([mode, "--no-memory", "--repo", repo or self.repo]), 0)
        common.forget_layout()
        return out.getvalue()

    def test_a_reply_past_its_budget_says_nothing_and_the_next_reply_says_it(self):
        self.hook("--brief")                                                      # a session starts; all is clean
        write(self.sub, LONG)                                                      # a file crosses the target
        before = read(self.watch_record)
        self.assertEqual(self.hook("--watch", seconds_ago=doctor.REPLY_BUDGET_SECONDS + 1), "")
        self.assertEqual(read(self.watch_record), before, "the record is left as it was")
        message = json.loads(self.hook("--watch"))["systemMessage"]
        self.assertIn("sub/CLAUDE.md has 207 lines", message)

    def test_a_reply_lists_the_files_once(self):
        # The budget check and the check of the records of decisions each listed every file, and a listing walks the
        # whole working tree for untracked files: 12 of the 16.5 seconds of a cold run in a large repository.
        self.hook("--brief")
        write(self.sub, LONG)
        with programs_started() as started:
            self.assertIn("sub/CLAUDE.md has 207 lines", self.hook("--watch"))
        self.assertEqual(len(listings(started, "--others")), 1, started)

    def test_a_start_past_its_budget_says_its_own_lines_and_the_first_reply_says_the_findings(self):
        write(self.sub, LONG)

        def slow(*args, **kwargs):                                                # a listing that outlasts the budget
            while common.time_left() > 0:
                time.sleep(0.05)
            common.check_time()
        with mock.patch.object(doctor, "START_BUDGET_SECONDS", 3), mock.patch.object(budget, "measure", slow):
            out = self.hook("--brief")
        self.assertIn("bowline did not finish measuring this repository's instructions or memory", out)
        self.assertNotIn("sub/CLAUDE.md", out)
        self.assertIn("/bowline:decide", out, "the sentence about decisions is said all the same")
        self.assertIn("no other Claude Code session shows a sign of work", out, "and so is the line about the others")
        message = json.loads(self.hook("--watch"))["systemMessage"]              # the first reply says the finding
        self.assertIn("sub/CLAUDE.md has 207 lines", message)

    def test_the_hooks_measure_a_folder_by_what_a_session_started_there_loads(self):
        # A folder of repositories that is not a repository: its hooks walked every subfolder outside its
        # repositories, 13,636 of them and six minutes on the first user's machine, and were cancelled every time.
        folder = os.path.join(self.root, "work")
        write(os.path.join(folder, "CLAUDE.md"), ROOT)
        write(os.path.join(folder, ".claude", "rules", "style.md"), "# Style\n\nShort.\n")
        write(os.path.join(folder, "notes", "deep", "down", "CLAUDE.md"), LONG)
        child = os.path.join(folder, "service")
        os.makedirs(child)
        git(child, "init", "-q", "-b", "main")
        walked = []
        walk = common.walk_files

        def recorded(root, pattern):
            walked.append(os.path.normcase(os.path.normpath(root)))
            return walk(root, pattern)
        with mock.patch.object(common, "walk_files", recorded):
            brief = self.hook("--brief", repo=folder)
        self.assertNotIn(os.path.normcase(folder), walked, "the folder itself is not walked")
        self.assertIn(os.path.normcase(os.path.join(folder, ".claude", "rules")), walked, "its rules are")
        self.assertNotIn("notes/deep/down/CLAUDE.md", brief)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):                                     # the report still walks it all
            doctor.main(["--no-memory", "--repo", folder])
        self.assertIn("notes/deep/down/CLAUDE.md has 207 lines", out.getvalue())

    def test_the_main_checkout_is_found_from_a_worktree_without_asking_git_again(self):
        git(self.repo, "worktree", "add", "-q", "-b", "other", os.path.join(".claude", "worktrees", "other"))
        other = os.path.join(self.repo, ".claude", "worktrees", "other")
        common.forget_layout()
        with programs_started() as started:
            crew.state_dir(other)
            self.assertEqual(os.path.normcase(common.main_checkout(other)), os.path.normcase(self.repo))
        self.assertEqual(len([command for command in started if "--git-common-dir" in command]), 1, started)


class AutosplitHookTests(ScratchRepo):
    """Autosplit's hook after a reply and at a session's end: what a split may start on is in git's index."""

    def setUp(self):
        super().setUp()
        common.forget_layout()
        write(os.path.join(self.repo, "CLAUDE.md"), ROOT)
        write(os.path.join(self.repo, "sub", "CLAUDE.md"), LONG)
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps({"autosplit": {"enabled": True}}))
        git(self.repo, "add", "CLAUDE.md", "sub/CLAUDE.md", ".claude/bowline.json")
        git(self.repo, "commit", "-q", "-m", "a long nested file, autosplit on")
        write(os.path.join(self.repo, "build", "out", "big.txt"), "untracked\n")
        self.started = []

    def hook(self, seconds_ago=0):
        """Runs the hook in this process, the run's clock started seconds_ago, as a hook's process starts with it."""
        with mock.patch.object(sys, "stdin", io.StringIO(json.dumps({"cwd": self.repo, "hook_event_name": "Stop"}))), \
                mock.patch.object(autosplit, "waiting_reason", return_value=None), \
                mock.patch.object(autosplit, "start_worker", lambda root, path, *rest: self.started.append(path)), \
                started_ago(seconds_ago):
            self.assertEqual(autosplit.do_hook(type("Options", (), {"repo": None})()), 0)
        common.forget_layout()

    def test_the_hook_reads_the_index_and_never_walks_the_working_tree(self):
        with programs_started() as started:
            self.hook()
        self.assertEqual(self.started, ["sub/CLAUDE.md"])
        self.assertEqual(listings(started, "--others"), [], "no walk of the working tree for untracked files")
        self.assertEqual(len(listings(started, "--cached")), 1, started)

    def test_the_hook_past_its_budget_starts_nothing_and_the_next_reply_does(self):
        self.hook(seconds_ago=autosplit.HOOK_BUDGET_SECONDS + 1)
        self.assertEqual(self.started, [])
        self.assertFalse(os.path.exists(autosplit.state_path(self.repo, "sub/CLAUDE.md")), "no split's record is taken")
        self.hook()
        self.assertEqual(self.started, ["sub/CLAUDE.md"])


class BeforeEditHookTests(ScratchRepo):
    """The check before an edit, in a repository with a second worktree, and the measuring it starts."""

    def setUp(self):
        super().setUp()
        common.forget_layout()
        write(os.path.join(self.repo, "CLAUDE.md"), ROOT)
        write(os.path.join(self.repo, "src", "a.py"), "a = 1\n")
        git(self.repo, "add", "CLAUDE.md", "src/a.py")
        git(self.repo, "commit", "-q", "-m", "a file")
        git(self.repo, "worktree", "add", "-q", "-b", "other", os.path.join(".claude", "worktrees", "other"))
        self.other = os.path.join(self.repo, ".claude", "worktrees", "other")
        self.config = common.load_config(self.repo)
        crew.survey(crew.Place(self.repo))
        self.record_path = os.path.join(crew.state_dir(self.repo), "changed.json")

    def age_record(self, seconds, took):
        record = crew.read_json(self.record_path, None)
        record["at"], record["took"] = time.time() - seconds, took
        crew.write_json(self.record_path, record)

    def test_an_edit_does_not_wait_for_a_measuring_that_takes_longer_than_its_wait(self):
        # Measuring 27 worktrees took 2 minutes 48 seconds on a USB hard disk; the hook waited two seconds for it before
        # every such edit, and answered from the record it had all the same.
        self.age_record(seconds=900, took=100)
        started = []
        with mock.patch.object(crew_edit, "start_measuring", started.append):
            began = time.monotonic()
            record = crew_edit.measured(self.repo, self.config, crew_edit.HOOK_WAIT_SECONDS)
            waited = time.monotonic() - began
        self.assertEqual(started, [self.repo], "a measuring is started")
        self.assertLess(waited, 1, "and not waited for")
        self.assertIsNotNone(record)

    def test_no_measuring_starts_while_the_last_one_rests(self):
        # The hook started the next measuring as soon as the record was a minute old, so a measuring of minutes held
        # the disk most of the time while sessions edited.
        self.age_record(seconds=200, took=100)
        started = []
        with mock.patch.object(crew_edit, "start_measuring", started.append):
            record = crew_edit.measured(self.repo, self.config, crew_edit.HOOK_WAIT_SECONDS)
        self.assertEqual(started, [], "none within four times the last one's length")
        self.assertIsNotNone(record)
        self.age_record(seconds=401, took=100)
        with mock.patch.object(crew_edit, "start_measuring", started.append):
            crew_edit.measured(self.repo, self.config, 0)
        self.assertEqual(started, [self.repo], "and one after it")

    def test_an_edit_past_its_budget_says_nothing_and_the_next_edit_says_it(self):
        write(os.path.join(self.other, "src", "a.py"), "a = 10\n")
        crew.survey(crew.Place(self.repo))
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": "the-session",
                              "cwd": self.repo, "tool_input": {"file_path": os.path.join(self.repo, "src", "a.py")}})

        def hook(budget_seconds):
            out = io.StringIO()
            with mock.patch.object(sys, "stdin", io.StringIO(payload)), started_ago(0), \
                    mock.patch.object(crew_edit, "EDIT_BUDGET_SECONDS", budget_seconds), contextlib.redirect_stdout(out):
                self.assertEqual(crew_edit.do_before_edit(type("Options", (), {"hook": True})()), 0)
            common.forget_layout()
            return out.getvalue()
        self.assertEqual(hook(-1), "")
        self.assertEqual(crew.read_json(crew_edit.told_path(self.repo), {}), {}, "nothing is recorded as told")
        self.assertIn("changed there and not committed", json.loads(hook(crew_edit.EDIT_BUDGET_SECONDS))
                      ["hookSpecificOutput"]["additionalContext"])

    def test_git_is_asked_once_about_a_commit_that_several_stamps_name(self):
        head = subprocess.run(["git", "-C", self.repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        for name in ("a", "b", "c"):
            write(os.path.join(self.repo, "web", name + ".source-commit"), head + "\n")
        config = {"crew": {"stamps": [{"file": f"web/{name}.source-commit"} for name in ("a", "b", "c")]}}
        with programs_started() as started:
            self.assertEqual(crew.stale_stamps(self.repo, config), [])
        self.assertEqual(len(started), 2, started)


if __name__ == "__main__":
    unittest.main()
