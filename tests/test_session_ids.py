"""The parts of evals/session_ids.py that need no Claude Code session: without --run it starts nothing, and the
scratch repository it plays in, with the hook that writes down what a session's start and end are given, is whole. A
change that breaks them fails here and not in a paid run."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "evals", "session_ids.py")


def load():
    spec = importlib.util.spec_from_file_location("bowline_session_ids", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SessionIdsTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="bowline-test-")
        self.addCleanup(shutil.rmtree, self.folder, True)

    def test_without_run_it_starts_nothing(self):
        done = subprocess.run([sys.executable, "-I", SCRIPT], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("It starts nothing without --run.", done.stdout)

    def test_the_scratch_repository_and_the_hook_that_writes_down_a_start(self):
        module = load()
        repo = module.scratch(self.folder)
        count = subprocess.run(["git", "-C", repo, "rev-list", "--count", "HEAD"], capture_output=True, text=True, check=True)
        self.assertEqual(count.stdout.strip(), "1")
        with open(os.path.join(self.folder, "settings.json"), encoding="utf-8") as handle:
            settings = json.load(handle)
        self.assertEqual(sorted(settings["hooks"]), ["SessionEnd", "SessionStart"])
        hook = settings["hooks"]["SessionStart"][0]["hooks"][0]
        env = dict(os.environ, CLAUDE_PID="4242", CLAUDE_CODE_SESSION_ID="new-id")
        facts = {"hook_event_name": "SessionStart", "session_id": "new-id", "source": "clear"}
        subprocess.run([hook["command"], *hook["args"]], input=json.dumps(facts), text=True, env=env, check=True)
        self.assertEqual(module.hooks_said(self.folder),
                         [{"event": "SessionStart", "session": "new-id", "source": "clear", "reason": None,
                           "env_session": "new-id", "claude_pid": "4242"}])


if __name__ == "__main__":
    unittest.main()
