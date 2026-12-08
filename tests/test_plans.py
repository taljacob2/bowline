"""bowline keeps every plan Claude shows and the markdown Claude writes for itself in its temporary places, where
Claude Code's cleanup never reaches: the hooks on ExitPlanMode, Write and Edit, and the rescue of the plans that the
transcripts still hold. Each test plays the hooks' JSON the way Claude Code gives it, on a scratch repository with a
scratch configuration folder and a temp folder of its own."""

import glob
import json
import os
import shutil
import subprocess
import sys
import unittest

from support import SCRIPTS, ScratchRepo, git, read, write

import common  # noqa: E402 - support puts the scripts on the path
import plans  # noqa: E402

NODE = shutil.which("node")
LAUNCHER = os.path.join(SCRIPTS, "run.mjs")
PYTHON_BESIDE_NODE = bool(NODE) and any(shutil.which(name, path=os.path.dirname(NODE)) for name in ("python", "python3", "py"))
FAKE_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"   # built at runtime, never a literal token
PLAN = "# Plan: Keep the plans\n\n## Context\n\nThe plans are lost after 30 days.\n"
CHANGED = "# Plan: Keep the plans\n\n## Context\n\nThe plans are lost after 30 days, and overwritten.\n"
PLUGIN = os.path.dirname(SCRIPTS)


class PlansTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        self.temp = os.path.join(self.root, "tmp")
        os.makedirs(self.temp)
        for name in ("TMPDIR", "TEMP", "TMP"):
            os.environ[name] = self.temp
        self.memory = common.memory_folder(self.repo)

    def hook(self, command, payload):
        """Runs a hook as Claude Code runs it: its JSON on standard input, in a process of its own."""
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "plans.py"), command, "--hook"],
                                input=json.dumps(payload), cwd=self.repo, capture_output=True, text=True,
                                encoding="utf-8", env=dict(os.environ))
        return result.returncode, result.stdout, result.stderr

    def show(self, text, session="session-1", cwd=None, event="PreToolUse", response=False):
        payload = {"hook_event_name": event, "session_id": session, "cwd": cwd or self.repo, "tool_name": "ExitPlanMode",
                   "tool_input": {"plan": text, "planFilePath": os.path.join(self.config_dir, "plans", "happy-blue-fox.md")}}
        if response:
            payload["tool_response"] = {"plan": text, "filePath": payload["tool_input"]["planFilePath"]}
        return self.hook("approved" if event == "PostToolUse" else "shown", payload)

    def wrote(self, path, session="session-1", tool="Write"):
        return self.hook("written", {"hook_event_name": "PostToolUse", "session_id": session, "cwd": self.repo,
                                     "tool_name": tool, "tool_input": {"file_path": path}})

    def kept(self, part="plans", memory=None):
        return sorted(glob.glob(os.path.join(memory or self.memory, part, "*.md")))

    def test_a_plan_shown_is_kept_once_in_the_memory_folder_with_where_it_came_from(self):
        self.assertEqual(self.show(PLAN + "Token " + FAKE_TOKEN + "\n"), (0, "", ""))
        self.assertEqual(self.show(PLAN + "Token " + FAKE_TOKEN + "\n")[:2], (0, ""))
        files = self.kept()
        self.assertEqual(len(files), 1, files)
        self.assertRegex(os.path.basename(files[0]), r"^\d{4}-\d\d-\d\d-\d{4}-keep-the-plans\.md$")
        fields, body = plans.split_kept(read(files[0]))
        fields = dict(fields)
        self.assertEqual((fields["kind"], fields["status"], fields["session"], fields["branch"]),
                         ("plan", "shown", "session-1", "main"))
        self.assertTrue(fields["plan-file"].endswith("happy-blue-fox.md"))
        self.assertIn("The plans are lost after 30 days.", body)
        self.assertNotIn(FAKE_TOKEN, read(files[0]))
        self.assertIn("[bowline left out a GitHub token here]", body)

    def test_a_plan_sent_back_and_changed_is_kept_again_and_the_approval_marks_the_one_approved(self):
        self.show(PLAN)
        self.show(CHANGED)
        self.assertEqual(self.show(CHANGED, event="PostToolUse", response=True), (0, "", ""))
        files = self.kept()
        self.assertEqual(len(files), 2, files)
        statuses = sorted(dict(plans.split_kept(read(path))[0])["status"] for path in files)
        self.assertEqual(statuses, ["approved", "shown"])
        approved = [path for path in files if "overwritten" in read(path)][0]
        keys = [key for key, _ in plans.split_kept(read(approved))[0]]
        self.assertEqual(keys[:4], ["kind", "status", "shown", "approved"])

    def test_an_approval_whose_plan_was_not_kept_when_shown_keeps_it_approved(self):
        self.show(PLAN, event="PostToolUse", response=True)
        files = self.kept()
        self.assertEqual(len(files), 1)
        self.assertEqual(dict(plans.split_kept(read(files[0]))[0])["status"], "approved")

    def test_a_plan_shown_in_a_worktree_is_kept_with_the_main_checkouts(self):
        tree = os.path.join(self.repo, ".claude", "worktrees", "side")
        git(self.repo, "worktree", "add", "-q", "-b", "side", tree)
        self.show(PLAN, cwd=tree)
        files = self.kept()
        self.assertEqual(len(files), 1, "the worktree's plan is in the main checkout's memory folder")
        self.assertEqual(dict(plans.split_kept(read(files[0]))[0])["branch"], "side")

    def test_the_settings_turn_it_off_or_choose_another_folder(self):
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps({"plans": {"keep": False}}))
        self.show(PLAN)
        self.assertEqual(self.kept(), [])
        documents = os.path.join(self.root, "Documents", "Claude plans")
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps({"plans": {"folder": documents}}))
        self.show(PLAN)
        self.assertEqual(self.kept(), [])
        place = os.path.join(documents, common.project_folder_name(self.repo))
        self.assertEqual(len(self.kept(memory=place)), 1)

    def test_a_note_claude_writes_in_its_temp_folder_is_kept_and_follows_its_edits(self):
        note = os.path.join(self.temp, "claude", "s", "1", "scratchpad", "thinking.md")
        write(note, "# What I found\n\nFirst.\n")
        self.assertEqual(self.wrote(note), (0, "", ""))
        write(note, "# What I found\n\nFirst, then second.\n")
        self.wrote(note, tool="Edit")
        files = self.kept("scratch")
        self.assertEqual(len(files), 1, files)
        fields, body = plans.split_kept(read(files[0]))
        self.assertEqual(dict(fields)["kind"], "note")
        self.assertEqual(dict(fields)["file"], note)
        self.assertIn("First, then second.", body)

    def test_a_plan_drafted_in_the_plans_folder_is_kept_as_a_draft(self):
        draft = os.path.join(self.config_dir, "plans", "happy-blue-fox.md")
        write(draft, PLAN)
        self.wrote(draft)
        files = self.kept("scratch")
        self.assertEqual(len(files), 1, files)
        self.assertEqual(dict(plans.split_kept(read(files[0]))[0])["kind"], "draft of a plan")

    def test_other_files_are_not_kept(self):
        in_a_repository = os.path.join(self.temp, "a-scratch-repo")
        os.makedirs(in_a_repository)
        git(in_a_repository, "init", "-q")
        write(os.path.join(in_a_repository, "README.md"), "# A repository's own file\n")
        write(os.path.join(self.temp, "output.txt"), "not markdown\n")
        for path in (os.path.join(in_a_repository, "README.md"), os.path.join(self.temp, "output.txt"),
                     os.path.join(self.repo, "README.md"), "relative.md"):
            self.wrote(path)
        outside = os.path.join(self.root, "outside", "note.md")
        write(outside, "# Outside\n")
        if os.name == "nt" or not os.path.realpath(outside).startswith("/tmp/"):
            self.wrote(outside)                 # on Linux the scratch folder is itself under /tmp, a temp place
        self.assertEqual(self.kept("scratch"), [])
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps({"plans": {"scratch": False}}))
        note = os.path.join(self.temp, "note.md")
        write(note, "# A note\n")
        self.wrote(note)
        self.assertEqual(self.kept("scratch"), [])

    def transcript(self, project, name, records):
        path = os.path.join(self.config_dir, "projects", project, name + ".jsonl")
        write(path, "".join(json.dumps(record) + "\n" for record in records))
        return path

    def plan_call(self, call, text, cwd, stamp="2026-10-09T22:03:47.437Z", plan_file="old-plan.md"):
        return {"type": "assistant", "timestamp": stamp, "sessionId": "old-session", "cwd": cwd, "gitBranch": "main",
                "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "id": call, "name": "ExitPlanMode",
                     "input": {"plan": text, "planFilePath": os.path.join(self.config_dir, "plans", plan_file)}}]}}

    @staticmethod
    def answer(call, words, error=False):
        part = {"type": "tool_result", "tool_use_id": call, "content": words}
        if error:
            part["is_error"] = True
        return {"type": "user", "message": {"role": "user", "content": [part]}}

    def test_the_rescue_keeps_the_plans_the_transcripts_hold_once_with_what_the_person_answered(self):
        own = common.project_folder_name(self.repo)
        self.transcript(own, "a", [
            {"type": "user", "message": {"role": "user", "content": "plan it"}, "cwd": self.repo},
            self.plan_call("t1", PLAN, self.repo),
            self.answer("t1", "The user doesn't want to proceed with this tool use.", error=True),
            self.plan_call("t2", CHANGED, self.repo, stamp="2026-10-09T23:00:00.000Z"),
            self.answer("t2", [{"type": "text", "text": "User has approved your plan. You can now start coding."}]),
        ])
        removed_worktree = os.path.join(self.repo, ".claude", "worktrees", "gone")
        self.transcript(own + plans.WORKTREE_PART + "gone", "b", [
            self.plan_call("t3", "# A plan made in a worktree since removed\n", removed_worktree)])
        write(os.path.join(self.config_dir, "plans", "old-plan.md"), "# Edited by the person after the approval\n")
        self.transcript(common.project_folder_name(os.path.join(self.root, "another")), "c", [
            self.plan_call("t4", "# Another project's plan\n", os.path.join(self.root, "another"), plan_file="its-own.md")])

        code, out, err = self.run_script("plans", "rescue", "--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertIn("would keep 4 plans", out)
        self.assertEqual(self.kept(), [], "a dry run writes nothing")

        code, out, err = self.run_script("plans", "rescue")
        self.assertEqual(code, 0, out + err)
        self.assertIn("kept 4 plans", out)
        statuses = sorted(dict(plans.split_kept(read(path))[0])["status"] for path in self.kept())
        self.assertEqual(statuses, ["approved", "as left in the plans folder", "sent back", "shown"])
        for path in self.kept():
            keys = [key for key, _ in plans.split_kept(read(path))[0]]
            self.assertEqual(len(keys), len(set(keys)), keys)
            self.assertEqual(dict(plans.split_kept(read(path))[0])["kept-by"], "bowline plans rescue")
        first = [path for path in self.kept() if "overwritten" not in read(path) and "Keep the plans" in read(path)][0]
        self.assertTrue(os.path.basename(first).startswith("2026-10-"), "named by the time it was shown")
        self.assertNotIn("Another project", "".join(read(path) for path in self.kept()))

        code, out, err = self.run_script("plans", "rescue")
        self.assertIn("kept 0 plans, and 4 were kept already", out)

        code, out, err = self.run_script("plans", "rescue", "--all")
        self.assertIn("kept 1 plan,", out)
        another = common.memory_folder(os.path.join(self.root, "another"))
        self.assertEqual(len(self.kept(memory=another)), 1, "with --all, each project's plans go to its own place")

    def test_status_says_where_they_are_kept(self):
        self.show(PLAN)
        code, out, err = self.run_script("plans")
        self.assertEqual(code, 0, out + err)
        self.assertIn(self.memory, out)
        self.assertIn("1 plan in plans/, 0 notes in scratch/", out)

    def test_the_hooks_are_in_the_plugins_hooks_file(self):
        hooks = json.loads(read(os.path.join(PLUGIN, "hooks", "hooks.json")))["hooks"]

        def commands(event, matcher):
            return [hook["args"][1:] for entry in hooks.get(event, []) if entry.get("matcher") == matcher
                    for hook in entry["hooks"]]
        self.assertEqual(commands("PreToolUse", "ExitPlanMode"), [["plans", "shown", "--hook"]])
        self.assertEqual(commands("PostToolUse", "ExitPlanMode"), [["plans", "approved", "--hook"]])
        self.assertEqual(commands("PostToolUse", "Write|Edit"), [["plans", "written", "--hook"]])


@unittest.skipUnless(NODE, "node is not installed on this machine")
class PlansLauncherTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        self.temp = os.path.join(self.root, "tmp")
        os.makedirs(self.temp)
        for name in ("TMPDIR", "TEMP", "TMP"):
            os.environ[name] = self.temp

    def launch(self, path, python=True):
        env = dict(os.environ)
        if not python:
            env["PATH"] = os.path.dirname(NODE)
        payload = {"hook_event_name": "PostToolUse", "session_id": "launcher", "cwd": self.repo, "tool_name": "Write",
                   "tool_input": {"file_path": path}}
        result = subprocess.run([NODE, LAUNCHER, "plans", "written", "--hook"], input=json.dumps(payload),
                                cwd=self.repo, capture_output=True, text=True, encoding="utf-8", env=env)
        return result.returncode, result.stdout, result.stderr

    @unittest.skipIf(PYTHON_BESIDE_NODE, "python sits in node's own folder here, so a PATH without it cannot be made")
    def test_an_edit_of_any_other_file_never_starts_python(self):
        outside = os.path.join(self.root, "outside", "note.md")
        in_a_repository = os.path.join(self.temp, "a-scratch-repo")
        os.makedirs(os.path.join(in_a_repository, "docs"))
        git(in_a_repository, "init", "-q")
        # The scratch repository's README is under /tmp on Linux, a temp place there, as this one is on every system.
        paths = [os.path.join(self.repo, "README.md"), os.path.join(in_a_repository, "docs", "notes.md"),
                 os.path.join(self.temp, "output.txt"), "relative.md"]
        if os.name == "nt" or not os.path.realpath(outside).startswith("/tmp/"):
            paths.append(outside)
        for path in paths:
            self.assertEqual(self.launch(path, python=False), (0, "", ""), path)

    def test_a_note_in_the_temp_folder_reaches_python_and_is_kept(self):
        note = os.path.join(self.temp, "scratchpad", "note.md")
        write(note, "# A note\n")
        self.assertEqual(self.launch(note), (0, "", ""))
        self.assertEqual(len(glob.glob(os.path.join(common.memory_folder(self.repo), "scratch", "*.md"))), 1)


if __name__ == "__main__":
    unittest.main()
