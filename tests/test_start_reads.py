"""What the hook at a session's start reads, on scratch repositories. In the first days of the record of the hooks' own
time (2026-12-07 to 2026-12-11), 18 of 77 starts ran out of their ten seconds. Measured cold on a USB hard disk, a
start in a repository of 4,039 files took 57 seconds, 51.5 of them in one listing that walks the whole working tree
for files git does not track, and its 29 rules, read one after the other, took up to 9.6 seconds. So a start gives
that walk a second and then lists from git's index, with the untracked files only where its own instructions stand;
what it leaves out, the check after the first reply says. And instruction files are read several at a time."""

import contextlib
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock

import test_hook_budgets as hooks           # as a module, so that its tests run in their own file only
from support import SCRIPTS, ScratchRepo, git, write

import budget  # noqa: E402 - support puts the scripts on the path
import common  # noqa: E402
import decisions  # noqa: E402


@contextlib.contextmanager
def reads_counted(seconds=0.05):
    """Makes every reading of an instruction file take a moment, and records the most that went on at the same time."""
    read, lock, now, most = common.read_text, threading.Lock(), [0], [0]

    def slow(path):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        try:
            time.sleep(seconds)
            return read(path)
        finally:
            with lock:
                now[0] -= 1
    with mock.patch.object(common, "read_text", slow):
        yield most


class StartReadsTests(ScratchRepo):
    hook = hooks.DoctorHookTests.hook

    def setUp(self):
        super().setUp()
        common.forget_layout()
        write(os.path.join(self.repo, "CLAUDE.md"), hooks.ROOT)
        write(os.path.join(self.repo, "docs", "decisions.md"), "# Decisions\n\n## One\n\nWe chose the short way.\n")
        git(self.repo, "add", "CLAUDE.md", "docs/decisions.md")
        git(self.repo, "commit", "-q", "-m", "root and a record")
        self.sub = os.path.join(self.repo, "sub", "CLAUDE.md")

    def rules(self, count, text="# Rule\n\nShort.\n"):
        for number in range(count):
            write(os.path.join(self.repo, ".claude", "rules", f"rule{number}.md"), text)

    def test_a_start_gives_up_a_slow_walk_and_the_first_reply_says_what_only_a_walk_finds(self):
        write(os.path.join(self.repo, "kept", "CLAUDE.md"), hooks.LONG)
        git(self.repo, "add", "kept/CLAUDE.md")                             # in the index, deep in the tree
        self.rules(1, "# Rule\n\n" + "A line.\n" * 205)                     # new, where the instructions stand
        write(self.sub, hooks.LONG)                                         # new, deep in the tree
        with mock.patch.object(budget, "WALK_SECONDS", 0):                  # a disk on which no walk ends in time
            out = self.hook("--brief")
        self.assertNotIn("did not finish measuring", out)
        self.assertIn("kept/CLAUDE.md has 207 lines", out)
        self.assertIn(".claude/rules/rule0.md has 207 lines", out)
        self.assertNotIn("sub/CLAUDE.md", out)
        message = json.loads(self.hook("--watch"))["systemMessage"]
        self.assertIn("sub/CLAUDE.md has 207 lines", message)
        self.assertNotIn("kept/CLAUDE.md", message, "what the start said is not said again")

    def test_a_start_whose_walk_is_quick_says_every_file_as_before(self):
        write(self.sub, hooks.LONG)
        with hooks.programs_started() as started:
            self.assertIn("sub/CLAUDE.md has 207 lines", self.hook("--brief"))
        self.assertEqual(len(hooks.listings(started)), 1, started)
        self.assertEqual(self.hook("--watch"), "")

    def test_an_ignored_rule_is_not_measured_at_a_start(self):
        write(os.path.join(self.repo, ".gitignore"), ".claude/rules/mine.md\n")
        write(os.path.join(self.repo, ".claude", "rules", "mine.md"), hooks.LONG)
        with mock.patch.object(budget, "WALK_SECONDS", 0):
            files = budget.start_listing(self.repo, common.load_config(self.repo))
        self.assertNotIn(".claude/rules/mine.md", files)
        self.assertIn("docs/decisions.md", files)

    def test_instruction_files_are_read_several_at_a_time(self):
        self.rules(12)
        config = common.load_config(self.repo)
        with reads_counted() as most:
            self.assertFalse(decisions.has_section(self.repo, config))
        self.assertTrue(2 <= most[0] <= 8, f"the rules were read {most[0]} at a time")
        with reads_counted() as most:
            _, facts = budget.measure(self.repo, config)
        self.assertTrue(2 <= most[0] <= 8, f"the rules were measured {most[0]} at a time")
        self.assertEqual([path for path, *_ in facts["rules"]],
                         sorted(f".claude/rules/rule{number}.md" for number in range(12)), "in the order of before")

    def test_a_standard_input_nobody_closes_does_not_hold_the_start(self):
        # hook_facts goes on waiting for the input's end in a thread of its own; on Windows a git that inherited that
        # input then waited as well, and a start in an empty repository ran out of its ten seconds.
        hook = subprocess.Popen([sys.executable, "-I", os.path.join(SCRIPTS, "doctor.py"), "--brief", "--no-memory"],
                                cwd=self.repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            hook.stdin.write(json.dumps({"session_id": "the-session", "cwd": self.repo}).encode())
            hook.stdin.flush()
            out = hook.stdout.read().decode("utf-8", "replace")
        finally:
            hook.kill()
            hook.wait()
            hook.stdin.close()
            hook.stdout.close()
        self.assertIn("bowline:", out)
        self.assertNotIn("bowline did not finish measuring", out)

    def test_a_reading_past_the_budget_ends_the_work_and_a_file_that_cannot_be_read_does_not(self):
        self.rules(3)
        config = common.load_config(self.repo)
        with mock.patch.object(decisions, "instruction_files", return_value=[
                os.path.join(self.repo, "gone.md"), decisions.STARTER_RULE]):
            self.assertTrue(decisions.has_section(self.repo, config), "the file after the missing one is read")
        with self.assertRaises(common.OutOfTime), common.budget(1, time.monotonic() - 2):
            decisions.has_section(self.repo, config)


if __name__ == "__main__":
    unittest.main()
