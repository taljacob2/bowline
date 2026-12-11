"""A hook near the end of its time limit, on scratch repositories. A budget ends a hook between two steps of its work; a
single step that waits on a busy disk cannot be ended from inside. Each test plays such a step: a hook of the doctor's
says what it has and ends itself before Claude Code would cancel it and drop its words, and any hook still at work
then has its line in the record of the hooks' own time, where a cancelled run left none until 2026-12-11. Then the
budget itself: on Windows it stops git and not only the small program that starts git, it ends the look into every
worktree before a prompt, and it ends the reading of a long transcript at a session's start."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from unittest import mock

from support import SCRIPTS, ScratchRepo, git, load_json, read, write

import common  # noqa: E402 - support puts the scripts on the path
import crew  # noqa: E402
import crew_waits  # noqa: E402
import doctor  # noqa: E402
import hooktimes  # noqa: E402

ROOT = "# Root\n\n## Compact Instructions\n\nKeep.\n\n## Memory between sessions\n\nShort.\n"
# Runs bowline.py as a hook's own process does, after the changes a test makes: the limit of the hook, and the step
# that outlasts it. A step waits STEP seconds, so that a version without a last moment fails and does not hang.
STEP = 12
HOOK = """
import json, os, sys, time
sys.path.insert(0, {scripts!r})
import bowline, common, crew, doctor, hooktimes, memory
def step(*args, **kwargs):
    time.sleep({step})
{changes}
sys.argv = ["bowline.py"] + {words!r}
sys.exit(bowline.main())
"""


class HookCase(ScratchRepo):
    def setUp(self):
        super().setUp()
        common.forget_layout()
        write(os.path.join(self.repo, "CLAUDE.md"), ROOT)
        git(self.repo, "add", "CLAUDE.md")
        git(self.repo, "commit", "-q", "-m", "root")
        self.watch_record = os.path.join(self.repo, ".git", "bowline", "watch.json")
        self.record = os.path.join(self.config_dir, "bowline", "hooks.jsonl")

    def lines(self):
        return [json.loads(line) for line in read(self.record).splitlines()] if os.path.exists(self.record) else []

    def hook(self, words, limit, changes):
        """Runs a hook in a process of its own and returns what it printed and the seconds it took."""
        changes = f"hooktimes.limits = lambda: {{{' '.join(words)!r}: {limit}}}\n" + changes
        env = {key: value for key, value in os.environ.items() if key not in ("BOWLINE_LAUNCHED", "BOWLINE_NODE")}
        facts = {"cwd": self.repo, "session_id": "the-session", "hook_event_name": "AnEvent"}
        began = time.monotonic()
        result = subprocess.run([sys.executable, "-I", "-c", HOOK.format(scripts=SCRIPTS, step=STEP, changes=changes,
                                                                          words=words)],
                                input=json.dumps(facts), cwd=self.repo, capture_output=True, text=True,
                                encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout, time.monotonic() - began


class LastMomentTests(HookCase):
    def test_a_prompt_gets_the_lines_the_hook_has_and_the_record_gets_the_run(self):
        write(self.watch_record, json.dumps({"told": [], "pending": ["A file grew. Fix: split it"], "others": []}))
        out, took = self.hook(["doctor", "--pending"], 4, "doctor.arrived_line = step")
        self.assertIn("- A file grew. Fix: split it", out)
        self.assertLess(took, STEP - 2, "the hook ends before the step does")
        self.assertEqual(load_json(self.watch_record)["pending"], [], "a finding that was said waits no more")
        [line] = self.lines()
        self.assertEqual((line["hook"], line["session"], line["late"], line["exit"]),
                         ("doctor --pending", "the-session", True, None))
        self.assertGreater(line["parts"]["others"], 0.5, "the part it was in is named, though it did not end")

    def test_a_start_says_the_lines_it_has_and_the_first_reply_says_the_rest(self):
        write(os.path.join(self.repo, "sub", "CLAUDE.md"), "# Sub\n\n" + "A line.\n" * 205)
        out, took = self.hook(["doctor", "--brief"], 5, "crew.waiting_line = step")
        self.assertLess(took, STEP - 2)
        self.assertIn("bowline did not finish measuring this repository's instructions or memory", out)
        self.assertIn("no other Claude Code session shows a sign of work", out, "worked out before the step that waits")
        self.assertEqual(out.count("bowline did not finish"), 1)
        self.assertEqual(load_json(self.watch_record)["told"], [])
        facts = {"cwd": self.repo, "session_id": "the-session", "hook_event_name": "Stop"}
        reply = io.StringIO()
        with mock.patch.object(doctor, "hook_input", return_value=facts), contextlib.redirect_stdout(reply), \
                mock.patch.object(doctor, "STARTED", time.monotonic()):
            doctor.main(["--watch", "--no-memory", "--repo", self.repo])
        self.assertIn("sub/CLAUDE.md has 207 lines", json.loads(reply.getvalue())["systemMessage"])

    def test_a_hook_that_ends_itself_leaves_no_lock_behind(self):
        # Another session's hook would wait for a lock left behind until it is 30 seconds old.
        lock = os.path.join(crew.state_dir(self.repo), "lock")
        _, took = self.hook(["doctor", "--pending"], 4, "def held(*args):\n    with crew.Lock(" + repr(os.path.dirname(lock))
                            + "):\n        step()\ndoctor.load_watch = held")
        self.assertLess(took, STEP - 2)
        self.assertFalse(os.path.exists(lock))

    def test_a_hook_ends_though_its_last_words_wait_too(self):
        # The words themselves may wait on the disk; the process then ends a second later, and gives its lock back.
        lock = os.path.join(crew.state_dir(self.repo), "lock")
        _, took = self.hook(["doctor", "--pending"], 4, "hooktimes.write_late = step\ndef held(*args):\n    with crew.Lock("
                            + repr(os.path.dirname(lock)) + "):\n        step()\ndoctor.load_watch = held")
        self.assertLess(took, STEP - 2)
        self.assertFalse(os.path.exists(lock))

    def test_another_hook_goes_on_past_its_last_moment_and_has_one_line(self):
        out, took = self.hook(["memory", "push", "--hook"], 3, "memory.main = lambda rest: time.sleep(2.5) or print('done') or 0")
        self.assertEqual(out.strip(), "done", "it is not ended, and what it does is not lost")
        self.assertGreater(took, 2.4)
        [line] = self.lines()
        self.assertTrue(line["late"], "still at work two seconds before its limit")

    def test_a_run_that_ends_in_time_is_not_late(self):
        out, _ = self.hook(["memory", "push", "--hook"], 30, "memory.main = lambda rest: print('done') or 0")
        [line] = self.lines()
        self.assertEqual((line["late"], line["exit"]), (False, 0))

    def test_a_repository_that_turned_the_record_off_gets_no_late_line(self):
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps({"hookTimes": {"record": False}}))
        write(self.watch_record, json.dumps({"told": [], "pending": [], "others": []}))
        _, took = self.hook(["doctor", "--pending"], 4, "doctor.arrived_line = step")
        self.assertLess(took, STEP - 2, "the hook ends itself all the same")
        self.assertEqual(self.lines(), [])

    def test_the_report_counts_the_runs_still_at_work_near_their_limit(self):
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60))
        rows = [{"at": now, "hook": "doctor --pending", "repo": self.repo, "seconds": seconds, "node": 0.1, "python": 0.1,
                 "cut": False, "late": late, "gitSeconds": 0, "beside": []} for seconds, late in ((0.3, False), (7.8, True))]
        write(self.record, "".join(json.dumps(row) + "\n" for row in rows))
        text = " ".join(" ".join(hooktimes.report(2)).split())
        self.assertIn("doctor --pending: 2 runs", text)
        self.assertIn("of the 10 seconds it may take; 1 was still at work near the limit", text)
        self.assertIn("(doctor --pending 1), 1 still at work near the limit", text)

    def test_lines_of_hooks_that_end_together_never_mix(self):
        # On Windows 11 of the first 3,073 lines were broken: several hooks run after one reply and end together.
        script = ("import sys; sys.path.insert(0, %r)\nimport hooktimes\n"
                  "for number in range(150): hooktimes.write(['hook', sys.argv[1], 'x' * (number %% 70)], 0)" % SCRIPTS)
        running = [subprocess.Popen([sys.executable, "-I", "-c", script, str(number)]) for number in range(6)]
        for process in running:
            self.assertEqual(process.wait(120), 0)
        whole = self.lines()                                                     # a broken line fails here
        self.assertEqual(len(whole), 6 * 150)


class BudgetHoldsTests(HookCase):
    @unittest.skipUnless(os.name == "nt", "only Git for Windows starts git through a small program of its own")
    def test_a_budget_stops_git_and_not_only_the_program_that_starts_it(self):
        found = shutil.which("git")
        tops = [os.path.dirname(os.path.dirname(found)), os.path.dirname(os.path.dirname(os.path.dirname(found)))]
        starter = next((folder for top in tops for folder in (os.path.join(top, "cmd"), os.path.join(top, "bin"))
                        if os.path.isfile(os.path.join(folder, "git.exe"))
                        and os.path.basename(top).lower() not in common.REAL_GIT), None)
        if starter is None:
            self.skipTest("this git is not Git for Windows' own installation")
        # git cat-file --batch waits for its standard input, which stays open here longer than the budget. run_git gives
        # git no standard input, so the script hands its own on.
        script = ("import sys, time; sys.path.insert(0, %r)\nimport common\ncommon.subprocess.DEVNULL = None\nbegan = time.monotonic()\ntry:\n"
                  "    with common.budget(1, began):\n        common.run_git(['cat-file', '--batch'], cwd=%r)\n"
                  "except common.OutOfTime:\n    print('%%.1f' %% (time.monotonic() - began), flush=True)" % (SCRIPTS, self.repo))
        process = subprocess.Popen([sys.executable, "-I", "-c", script], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   env=dict(os.environ, PATH=starter + os.pathsep + os.environ["PATH"]))
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(6)
        out, _ = process.communicate()                                           # closes the standard input at last
        self.assertLess(float(out), 4, "the budget of one second ended the wait for git")

    @unittest.skipUnless(os.name == "nt", "only Git for Windows starts git through a small program of its own")
    def test_the_real_git_is_found_where_each_git_for_windows_keeps_it(self):
        # Git for Windows 2.56.0 moved it from mingw64 to ucrt64; CI's machine had that one, the first user's had not.
        layouts = [(["mingw64"], "mingw64"), (["ucrt64"], "ucrt64"), (["mingw64", "ucrt64"], "ucrt64"),
                   (["clangarm64"], "clangarm64"), (["elsewhere"], None)]
        for number, (folders, expected) in enumerate(layouts):
            top = os.path.join(self.root, f"Git {number}")
            for folder in ["cmd"] + [os.path.join(name, "bin") for name in folders]:
                write(os.path.join(top, folder, "git.exe"), "")
            with mock.patch.dict(os.environ, {"PATH": os.path.join(top, "cmd")}):
                self.assertEqual(common.git_program(), "git", "without a budget, the one on the PATH")
                real = os.path.join(top, expected, "bin", "git.exe") if expected else "git"
                with common.budget(60, time.monotonic()):
                    self.assertEqual(common.git_program(), real)

    def test_a_prompt_ends_the_look_into_the_worktrees_at_its_budget(self):
        for number in range(6):
            git(self.repo, "worktree", "add", "-q", "-b", f"w{number}", os.path.join(".claude", "worktrees", f"w{number}"))
        before = {"told": [], "pending": [], "others": []}
        write(self.watch_record, json.dumps(before))
        facts = {"cwd": self.repo, "session_id": "the-session", "hook_event_name": "UserPromptSubmit"}
        signs = crew.last_sign

        def prompt(wait, budget_seconds):
            common.forget_layout()
            out, began = io.StringIO(), time.monotonic()

            def slow(*args, **kwargs):
                time.sleep(wait)
                return signs(*args, **kwargs)
            with mock.patch.object(doctor, "hook_input", return_value=dict(facts)), contextlib.redirect_stdout(out), \
                    mock.patch.object(crew, "last_sign", slow), mock.patch.object(doctor, "STARTED", began), \
                    mock.patch.object(doctor, "PROMPT_BUDGET_SECONDS", budget_seconds):
                self.assertEqual(doctor.main(["--pending", "--repo", self.repo]), 0)
            return out.getvalue(), time.monotonic() - began
        out, took = prompt(1, 2)
        self.assertEqual(out, "")
        self.assertLess(took, 5, "the look into six worktrees, a second each, ends at the budget of two")
        self.assertEqual(load_json(self.watch_record), before, "nothing is kept as told")
        self.assertIn("started to work in this repository since you were last told", prompt(0, 30)[0])

    def test_a_long_transcript_is_left_in_its_middle_and_the_sessions_mark_still_counts(self):
        git(self.repo, "worktree", "add", "-q", "-b", "other", os.path.join(".claude", "worktrees", "other"))
        other = os.path.join(self.repo, ".claude", "worktrees", "other")
        row = {"type": "assistant", "timestamp": "2026-12-10T10:00:00.000Z", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "toolu_1", "name": "mcp__ccd_session__start_session", "input": {"title": "x"}}]}}
        write(os.path.join(common.project_folder(other), "cli-long.jsonl"), (json.dumps(row) + "\n") * 120)
        session = {"desktop": "local_1", "cli": ["cli-long"], "current": "cli-long", "title": "A long session",
                   "archived": False, "cwd": other, "worktree": other, "at": time.time(), "focused": None,
                   "turnEnded": None, "ask": time.time() - 60, "error": None, "errorAt": None, "summary": None,
                   "resolved": [], "spawnedTask": None}
        loads, parsed = json.loads, []

        def slow(text, *args, **kwargs):
            parsed.append(1)
            time.sleep(0.05)
            return loads(text, *args, **kwargs)
        began = time.monotonic()
        with mock.patch.object(crew, "desktop_sessions", return_value=[session]), \
                mock.patch.object(crew_waits, "json", mock.Mock(loads=slow, load=json.load)):
            found = crew.waiting_now(self.repo, common.load_config(self.repo), read_seconds=1)
        self.assertEqual([(entry["name"], entry["why"]) for entry in found], [("A long session", ["needs-input"])])
        self.assertLess(len(parsed), 60, "240 lines to read at 0.05 seconds each, and one second to read them in")
        self.assertLess(time.monotonic() - began, 6)
        kept = crew_waits.load_cache(crew.transcripts_path(self.repo))
        self.assertEqual(kept, {}, "half a transcript is never kept as the whole of it")

    def test_a_start_that_ends_early_keeps_what_the_last_look_read(self):
        # Until 2026-12-11 a start that ran out of time wrote only the transcripts it had reached, so on a busy disk the
        # next start had to read the others again, and ran out of time again.
        for name in ("one", "two"):
            git(self.repo, "worktree", "add", "-q", "-b", name, os.path.join(".claude", "worktrees", name))
        trees = [os.path.join(self.repo, ".claude", "worktrees", name) for name in ("one", "two")]
        row = {"type": "assistant", "timestamp": "2026-12-10T10:00:00.000Z",
               "message": {"role": "assistant", "content": [{"type": "text", "text": "Push it?"}]}}
        sessions = []
        for number, tree in enumerate(trees):
            write(os.path.join(common.project_folder(tree), f"cli-{number}.jsonl"), json.dumps(row) + "\n")
            sessions.append({"desktop": f"local_{number}", "cli": [f"cli-{number}"], "current": f"cli-{number}",
                             "title": f"Session {number}", "archived": False, "cwd": tree, "worktree": tree,
                             "at": time.time(), "focused": None, "turnEnded": None, "ask": None, "error": None,
                             "errorAt": None, "summary": None, "resolved": [], "spawnedTask": None})
        config, waits = common.load_config(self.repo), crew_waits.waits_of

        def files():
            return sorted(os.path.basename(path) for path in crew_waits.load_cache(crew.transcripts_path(self.repo)))
        with mock.patch.object(crew, "desktop_sessions", return_value=sessions):
            self.assertEqual(len(crew.waiting_now(self.repo, config)), 2)
            self.assertEqual(files(), ["cli-0.jsonl", "cli-1.jsonl"])
            write(os.path.join(common.project_folder(trees[0]), "cli-0.jsonl"), (json.dumps(row) + "\n") * 2)

            def out_of_time(*args, **kwargs):                                    # the budget ends after one session
                waits(*args, **kwargs)
                raise common.OutOfTime()
            with mock.patch.object(crew_waits, "waits_of", out_of_time), self.assertRaises(common.OutOfTime):
                crew.waiting_now(self.repo, config)
        self.assertEqual(files(), ["cli-0.jsonl", "cli-1.jsonl"])


if __name__ == "__main__":
    unittest.main()
