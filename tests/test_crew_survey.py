"""The crew's measuring of the worktrees (crew.survey), on scratch repositories: how many worktrees it measures at a
time, and what it records when git gives no answer about one of them.

On the first user's machine, every repository is on a USB hard disk. Measured cold there on 2026-12-06 (the decisions
entry "2026-12-06: the measuring of the worktrees on a spinning disk"), the 28 worktrees of one repository took 228
seconds eight at a time and 182 two at a time, and two of the git commands eight at a time ran past the two minutes
crew.git gives each. One of them was a `git status`, and the record then said that its worktree held nothing not
committed."""

import json
import os
import threading
import time
import unittest
from unittest import mock

from support import age_git_folder, git, write
from test_crew_prune import CrewCase, flat

import crew  # noqa: E402 - support puts the scripts on the path


class SurveyTests(CrewCase):
    def setUp(self):
        super().setUp()
        for name in ("one", "two", "three", "four", "five"):
            self.worktree(name)

    def test_the_worktrees_are_measured_two_at_a_time(self):
        # Eight git commands at a time on a spinning disk kept 27 requests waiting at the disk on average, up to 70,
        # and a `git log -1` in another repository waited up to 18 seconds; two at a time, 12 and 3.3 seconds.
        measure, lock, now, most = crew.survey_tree, threading.Lock(), [0], [0]

        def counted(tree, base):
            with lock:
                now[0] += 1
                most[0] = max(most[0], now[0])
            try:
                time.sleep(0.3)
                return measure(tree, base)
            finally:
                with lock:
                    now[0] -= 1

        with mock.patch.object(crew, "survey_tree", counted):
            record = crew.survey(crew.Place(self.repo))
        self.assertEqual(len(record["trees"]), 6)
        self.assertEqual(most[0], 2, "the measuring should keep exactly two worktrees going at a time")

    def test_a_worktree_git_gave_no_answer_about_is_measured_again_alone(self):
        # A git command that crew.git stopped at its two minutes returns code 1 and nothing, as a failed one does. The
        # first time, `git status` in "three" gives no answer; asked again with nothing else measured, it answers.
        write(os.path.join(self.trees["three"], "notes.txt"), "not committed\n")
        plain, calls, failed = crew.git, [], []

        def git_once_silent(folder, *args):
            began = time.monotonic()
            if args[0] == "status" and os.path.basename(folder) == "three" and not failed:
                failed.append(began)
                answer = (1, "")
            else:
                answer = plain(folder, *args)
            calls.append((os.path.basename(folder), args[0], began, time.monotonic()))
            return answer

        with mock.patch.object(crew, "git", git_once_silent):
            record = crew.survey(crew.Place(self.repo))
        three = next(tree for tree in record["trees"] if tree["name"].endswith("/three"))
        self.assertEqual((three["dirty"], three["uncommitted"], three["untracked"]), (["notes.txt"], 1, 1))
        self.assertEqual(three.get("unanswered"), [])
        again = [call for call in calls if call[0] == "three" and call[1] == "status"][-1]
        others = [call for call in calls if call[0] not in ("three", "repo")]
        self.assertTrue(others and all(call[3] <= again[2] for call in others),
                        "the second try should start after every other worktree was measured")

    def test_a_worktree_git_never_answers_about_is_not_called_empty_or_safe_to_remove(self):
        # git status in "silent" fails every time: its index is not one git can read. Before, the record said the
        # worktree held nothing, the look counted it among those holding nothing, and prune called it safe to remove.
        silent = self.worktree("silent")
        with open(os.path.join(self.repo, ".git", "worktrees", "silent", "index"), "wb") as handle:
            handle.write(b"not an index")
        for tree in list(self.trees.values()) + [self.repo]:
            age_git_folder(self.repo, tree, 8 * 3600)
        code, out, err = self.crew("prune")
        self.assertEqual(code, 0, out + err)
        safe, _, rest = flat(out).partition("Not safe")
        self.assertNotIn("silent", safe)
        self.assertIn("silent: git status gave no answer, so what it holds is not known", rest)
        self.assertIn("one: quiet for 8 hours", safe)                    # the others are measured as before
        code, out, err = self.crew()
        self.assertEqual(code, 0, out + err)
        self.assertIn("silent: git status gave no answer, so what it holds is not known. None of the others holds work "
                      "that is not on origin/main.", flat(out))
        model = json.loads(self.crew("--json")[1])
        item = next(item for item in model["worktrees"] if item["display"] == "silent")
        self.assertEqual(item["unanswered"], ["status"])
        kept = next(tree for tree in crew.cached_survey(self.repo)["trees"] if tree["name"].endswith("/silent"))
        self.assertEqual((kept["unanswered"], kept["dirty"]), (["status"], []))
        # With an idle session in it, it waits for the person, as a worktree that holds work does.
        write(self.agents_file, json.dumps([{"sessionId": "s1", "cwd": os.path.realpath(silent), "kind": "interactive",
                                             "name": "the silent session", "status": "idle"}]) + "\n")
        code, out, err = self.crew()
        waits = flat(out).partition("AT WORK")[0]
        self.assertIn("silent: idle, and git status gave no answer, so what it holds is not known", waits)


if __name__ == "__main__":
    unittest.main()
