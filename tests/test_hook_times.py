"""The record of the hooks' own time, on scratch repositories and a scratch Claude Code configuration folder: a hook's
run adds one line with its time, its programs and its session, and nothing of the conversation; a command that is not
a hook adds none; the launcher passes when it started node and Python; a run past its budget is marked; what bowline
runs beside it is named from its own records, never by a command line; old lines go once a day; a repository can turn
the record off; and `bowline hooks` names each hook and the slow stretches."""

import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from unittest import mock

from support import SCRIPTS, ScratchRepo, git, read, write

import common  # noqa: E402 - support puts the scripts on the path
import hooktimes  # noqa: E402

ROOT = "# Root\n\n## Compact Instructions\n\nKeep.\n\n## Memory between sessions\n\nShort.\n"
NODE = shutil.which("node")
FRESH_RUN = {"repo": None, "session": None, "event": None, "parts": {}, "cut": False}


def stamp(seconds):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))


class HookTimesTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        write(os.path.join(self.repo, "CLAUDE.md"), ROOT)
        git(self.repo, "add", "CLAUDE.md")
        git(self.repo, "commit", "-q", "-m", "root")
        self.record = os.path.join(self.config_dir, "bowline", "hooks.jsonl")

    def bowline(self, *args, stdin="", launcher=False):
        command = [NODE, os.path.join(SCRIPTS, "run.mjs")] if launcher else [sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py")]
        env = {key: value for key, value in os.environ.items() if key not in ("BOWLINE_LAUNCHED", "BOWLINE_NODE")}
        result = subprocess.run(command + list(args), input=stdin, cwd=self.repo, capture_output=True, text=True,
                                encoding="utf-8", env=env)
        return result.returncode, result.stdout, result.stderr

    def lines(self):
        return [json.loads(line) for line in read(self.record).splitlines()] if os.path.exists(self.record) else []

    def reply(self, launcher=False):
        """The doctor's hook after a reply, as Claude Code starts it, with a reply whose words must never be kept."""
        facts = {"cwd": self.repo, "session_id": "the-session", "hook_event_name": "Stop",
                 "last_assistant_message": "Words of the reply that must never be kept?"}
        code, out, err = self.bowline("doctor", "--watch", stdin=json.dumps(facts), launcher=launcher)
        self.assertEqual(code, 0, out + err)

    def test_a_hook_run_adds_one_line_with_its_time_and_nothing_of_the_conversation(self):
        self.reply()
        [line] = self.lines()
        self.assertEqual((line["hook"], line["event"], line["session"], line["exit"], line["cut"]),
                         ("doctor --watch", "Stop", "the-session", 0, False))
        self.assertEqual(os.path.normcase(line["repo"]), os.path.normcase(self.repo))
        self.assertGreater(line["git"], 0)
        self.assertGreaterEqual(line["programs"], line["git"])
        self.assertGreaterEqual(line["seconds"], 0)
        self.assertRegex(line["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertIsNone(line["python"], "started without the launcher, Python's start is not known")
        self.assertNotIn("must never be kept", read(self.record))
        code, out, _ = self.bowline("doctor", "--no-memory")                    # a command a person runs: no line
        self.assertEqual(len(self.lines()), 1)

    @unittest.skipUnless(NODE, "node is not installed on this machine")
    def test_the_launcher_passes_when_it_started_node_and_python(self):
        self.reply(launcher=True)
        [line] = self.lines()
        self.assertIsInstance(line["node"], float)
        self.assertIsInstance(line["python"], float)
        self.assertGreaterEqual(line["python"], 0)

    def test_a_run_past_its_budget_is_marked(self):
        with mock.patch.dict(common.RUN, dict(FRESH_RUN, parts={}), clear=True):
            with common.budget(-1):
                with self.assertRaises(common.OutOfTime):
                    common.check_time()
            with common.part("listing"):
                # Well past the record's 0.05 seconds: on Windows the monotonic clock ticks every 15.6 ms, so a sleep
                # of 0.06 could measure 0.047 and the part was left out of the line (CI, 2026-12-08).
                time.sleep(0.1)
            line = hooktimes.line_for(["doctor", "--watch"], 0)
        self.assertTrue(line["cut"])
        self.assertGreaterEqual(line["parts"]["listing"], 0.05)

    def test_what_bowline_runs_beside_is_named_from_its_own_records_and_never_by_a_command_line(self):
        crew_folder = os.path.join(self.repo, ".git", "bowline", "crew")
        write(os.path.join(crew_folder, "changed.measuring"), "1\n")
        write(os.path.join(crew_folder, "turn.json"), json.dumps({"pid": os.getpid(), "command": "python -I secret.py --x"}))
        write(os.path.join(crew_folder, "turn-small.json"), json.dumps({"pid": 2000000000, "command": "gone"}))
        write(os.path.join(self.repo, ".git", "bowline", "autosplit", "sub-CLAUDE-md.json"),
              json.dumps({"file": "sub/CLAUDE.md", "state": "running", "pid": os.getpid()}))
        beside = hooktimes.background_work(self.repo)
        self.assertEqual(len(beside), 3, beside)
        self.assertTrue(beside[0].startswith("a measuring of the worktrees, started "))
        self.assertIn("a full check holding the turn", beside)
        self.assertIn("an autosplit worker on sub/CLAUDE.md", beside)
        self.assertNotIn("secret", " ".join(beside))
        git(self.repo, "worktree", "add", "-q", "-b", "other", os.path.join(".claude", "worktrees", "other"))
        self.assertEqual(len(hooktimes.background_work(os.path.join(self.repo, ".claude", "worktrees", "other"))), 3,
                         "from a worktree, the same records are read without starting git")

    def test_old_lines_go_once_a_day(self):
        now = time.time()
        os.makedirs(os.path.dirname(self.record))

        def keep(*days_ago):
            with open(self.record, "w", encoding="utf-8", newline="\n") as handle:
                for days in days_ago:
                    handle.write(json.dumps({"at": stamp(now - days * 86400), "hook": f"{days} days ago"}) + "\n")
        keep(14.5, 3, 0)
        self.assertFalse(hooktimes.trim(self.record, now), "the first line is not a day past the fourteen")
        self.assertEqual(len(self.lines()), 3)
        keep(20, 14.5, 3, 0)
        self.assertTrue(hooktimes.trim(self.record, now))
        self.assertEqual([line["hook"] for line in self.lines()], ["3 days ago", "0 days ago"])

    def test_a_repository_can_turn_the_record_off(self):
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps({"hookTimes": {"record": False}}))
        self.reply()
        self.assertEqual(self.lines(), [])

    def test_the_report_names_each_hook_and_the_slow_stretches(self):
        now = time.time()
        os.makedirs(os.path.dirname(self.record))

        def line(minutes_ago, hook, seconds, cut=False, beside=()):
            return {"at": stamp(now - minutes_ago * 60), "hook": hook, "repo": self.repo, "seconds": seconds,
                    "node": 0.2, "python": 0.3, "cut": cut, "gitSeconds": seconds / 2, "beside": list(beside)}
        lines = [line(90, "doctor --watch", 0.5), line(60, "doctor --watch", 0.7), line(30, "doctor --watch", 0.6),
                 line(10, "doctor --watch", 12.0, beside=["a measuring of the worktrees, started 40 seconds before"]),
                 line(9, "autosplit --hook", 3.0, cut=True), line(8, "crew before-edit --hook", 1.0),
                 line(4 * 24 * 60, "doctor --watch", 19.0)]                     # four days ago: outside the two
        with open(self.record, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("".join(json.dumps(item) + "\n" for item in lines) + "not a whole line\n")
        out = io.StringIO()
        with mock.patch.object(sys, "stdout", out):
            self.assertEqual(hooktimes.main([]), 0)
        text = " ".join(out.getvalue().split())
        self.assertIn("doctor --watch: 4 runs", text)
        self.assertIn("of the 20 seconds it may take", text, "the limit is read from hooks.json")
        self.assertIn("autosplit --hook: 1 run,", text)
        self.assertIn("1 ran out of their budget", text)
        self.assertIn("Slow stretches", text)
        self.assertIn("2 runs in 1 place (autosplit --hook 1, doctor --watch 1), 1 out of their budget", text)
        self.assertIn("beside them: a measuring of the worktrees, started 40 seconds before", text)
        self.assertNotIn("19.", text)


if __name__ == "__main__":
    unittest.main()
