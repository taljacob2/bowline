"""The four reminders of the standard for decisions, on a scratch repository: the line Claude gets when the person's
answer arrives after a reply that put a question to them with a recommendation, once per question and only in that
session; the same line next to the answer to a question asked with the AskUserQuestion tool that held a
recommendation; the line after a compaction, and only after one; the words a summary is given before a compaction,
which are the template's own; the hooks that carry them; and the one setting, decisions.remind, that turns all four
off."""

import json
import os
import re
import subprocess
import sys
import time
import unittest

from support import SCRIPTS, ScratchRepo, git, read, write

import common
import crew
import decisions

PLUGIN = os.path.dirname(SCRIPTS)

ASKS_WITH_A_PICK = """The page says "Running" and the manual says "Failed". Two ways to make them agree:

1. Keep "Running" and correct the manual.
2. Show "Export failed", as the import page does for a failed import.

I recommend the second, because the product already uses that word one screen away.

**Which one do you want?**"""

ASKS_TO_PUSH = "The tests pass and the gate is clean.\n\nShall I push?"

PICKS_AND_ASKS_NOTHING = "I recommend the second, and I made that change. The tests pass."


def tool_question(*labels):
    """The input of an AskUserQuestion call, as Claude Code gives it to a PostToolUse hook, with one question and a
    choice for each label."""
    return {"questions": [{"question": "Which word should the export page show for a failed export?", "header": "Word",
                           "multiSelect": False,
                           "options": [{"label": label, "description": "The page and the manual then agree."}
                                       for label in labels]}]}


class RemindTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        write(os.path.join(self.repo, "CLAUDE.md"), "# Root\n\n## Compact Instructions\n\nKeep.\n")
        git(self.repo, "add", "CLAUDE.md")
        git(self.repo, "commit", "-q", "-m", "root")
        self.asked = os.path.join(self.repo, ".git", "bowline", "asked")

    def doctor(self, mode, **facts):
        """Runs the doctor the way the hook after a reply (--watch) or before a prompt (--pending) does."""
        facts.setdefault("cwd", self.repo)
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "doctor.py"), mode, "--no-memory"],
                                input=json.dumps(facts), cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", env=dict(os.environ))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return result.stdout

    def replied(self, session, message):
        self.doctor("--watch", session_id=session, last_assistant_message=message, hook_event_name="Stop")

    def prompt(self, session):
        return self.doctor("--pending", session_id=session, hook_event_name="UserPromptSubmit")

    def compact(self, command, cwd=None, **facts):
        facts.setdefault("cwd", cwd or self.repo)
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "decisions", command, "--hook"],
                                input=json.dumps(facts), cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", env=dict(os.environ))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return result.stdout

    def answered(self, tool_input, cwd=None, tool_name="AskUserQuestion"):
        """Runs after-question the way the PostToolUse hook does, after the person answered the tool's question."""
        out = self.compact("after-question", cwd=cwd, hook_event_name="PostToolUse", session_id="s1",
                           tool_name=tool_name, tool_input=tool_input,
                           tool_response={"answers": {"Which word?": "Failed"}})
        return json.loads(out)["hookSpecificOutput"] if out.strip() else None

    def settle(self, settings):
        write(os.path.join(self.repo, common.CONFIG_FILE), json.dumps({"decisions": settings}))

    def test_the_answer_to_a_question_with_a_recommendation_is_reminded_once(self):
        self.replied("s1", ASKS_WITH_A_PICK)
        out = self.prompt("s1")
        self.assertEqual(out.splitlines()[0], decisions.ANSWER_LINE)
        self.assertTrue(out.startswith("bowline: if this message decides the question"))   # the action first
        self.assertIn("/bowline:decide", out)
        self.assertEqual(self.prompt("s1"), "")                                         # once
        self.replied("s1", ASKS_WITH_A_PICK)                                              # the same question again
        self.assertEqual(self.prompt("s1"), "")
        self.replied("s1", ASKS_WITH_A_PICK.replace("Which one do you want?", "Shall I show Export failed, then?"))
        self.assertIn(decisions.ANSWER_LINE, self.prompt("s1"))                         # a question of its own
        record = json.loads(read(os.path.join(self.asked, "s1.json")))
        self.assertEqual(record["open"], None)
        self.assertEqual(len(record["told"]), 2)
        self.assertNotIn("Export", read(os.path.join(self.asked, "s1.json")))           # a key, not the words

    def test_a_lock_another_session_holds_costs_the_line_nothing(self):
        # The person's answer also takes the session's question off the crew's list, under the crew's lock. A command
        # waits ten seconds for that lock, as long as Claude Code gives this whole hook; the hook waits two, and when the
        # lock is still held it says its line all the same and leaves the question listed until the next prompt.
        self.replied("s1", ASKS_WITH_A_PICK)
        asks = os.path.join(self.repo, ".git", "bowline", "crew", "asks.json")
        self.assertEqual([entry["session"] for entry in json.loads(read(asks))["asks"]], ["s1"])
        lock = os.path.join(self.repo, ".git", "bowline", "crew", "lock")
        write(lock, "")                                                                 # another session is writing
        began = time.monotonic()
        out = self.prompt("s1")
        self.assertLess(time.monotonic() - began, crew.LOCK_WAIT_SECONDS)
        self.assertEqual(out.splitlines()[0], decisions.ANSWER_LINE)
        self.assertEqual([entry["session"] for entry in json.loads(read(asks))["asks"]], ["s1"])
        os.remove(lock)
        self.assertEqual(self.prompt("s1"), "")                                         # the line once
        self.assertEqual(json.loads(read(asks))["asks"], [])                            # the question taken back

    def test_a_question_without_a_recommendation_or_a_pick_without_a_question_is_not_reminded(self):
        self.replied("s1", ASKS_TO_PUSH)
        self.assertEqual(self.prompt("s1"), "")
        self.replied("s1", PICKS_AND_ASKS_NOTHING)
        self.assertEqual(self.prompt("s1"), "")
        self.assertFalse(os.path.exists(self.asked))                     # nothing written for a session that never asked
        self.replied("s1", ASKS_WITH_A_PICK)                             # asked, then a later reply that asks nothing
        self.replied("s1", ASKS_TO_PUSH.replace("Shall I push?", "Pushed."))
        self.assertEqual(self.prompt("s1"), "")

    def test_a_question_followed_by_a_closing_line_is_reminded(self):
        self.replied("s1", ASKS_WITH_A_PICK + "\n\nYour plans still waiting: #93, #94, #85, #95 v2.")
        self.assertIn(decisions.ANSWER_LINE, self.prompt("s1"))           # the crew's rule: one of the last three lines

    def test_each_session_hears_only_its_own_question(self):
        self.replied("s1", ASKS_WITH_A_PICK)
        self.assertEqual(self.prompt("s2"), "")
        self.assertIn(decisions.ANSWER_LINE, self.prompt("s1"))
        self.replied("", ASKS_WITH_A_PICK)                               # no session id: nothing to keep it by
        self.assertEqual(self.prompt(""), "")

    def test_the_line_comes_before_what_the_doctor_found_during_the_session(self):
        watch = os.path.join(self.repo, ".git", "bowline", "watch.json")
        self.doctor("--watch", session_id="s1", last_assistant_message="Done.")      # the first watch writes the record
        write(os.path.join(self.repo, "sub", "CLAUDE.md"), "# Sub\n\n" + "A line.\n" * 205)
        self.replied("s1", ASKS_WITH_A_PICK)
        self.assertTrue(os.path.isfile(watch))
        lines = self.prompt("s1").splitlines()
        self.assertEqual(lines[0], decisions.ANSWER_LINE)
        self.assertTrue(lines[1].startswith("bowline found this during the session"), lines)

    def test_the_answer_to_a_tool_question_with_a_recommendation_is_reminded_every_time(self):
        question = tool_question("Show \"Export failed\" (Recommended)", "Keep \"Running\"")
        for _ in range(2):                                          # each call of the tool is a question asked once
            said = self.answered(question)
            self.assertEqual(said, {"hookEventName": "PostToolUse", "additionalContext": decisions.QUESTION_LINE})
        self.assertTrue(decisions.QUESTION_LINE.startswith("bowline: if the person's answer"))   # the action first
        self.assertIn("/bowline:decide", decisions.QUESTION_LINE)
        mentioned = tool_question("Export failed", "Running")
        mentioned["questions"][0]["question"] = "I recommend the first. Which word should the page show?"
        self.assertIsNotNone(self.answered(mentioned))              # the recommendation in the question's words
        self.assertFalse(os.path.exists(self.asked))                 # nothing is kept for it

    def test_a_tool_question_without_a_recommendation_or_another_tool_is_not_reminded(self):
        self.assertIsNone(self.answered(tool_question("Export failed", "Running")))
        self.assertIsNone(self.answered(tool_question("Export failed (Recommended)"), tool_name="Bash"))
        for shape in (None, "text", {"questions": "text"}, {"questions": [None, {"options": "text"}]}):
            self.assertIsNone(self.answered(shape), shape)
        outside = os.path.join(self.root, "not-a-repository")
        os.makedirs(outside)
        self.assertIsNone(self.answered(tool_question("Export failed (Recommended)"), cwd=outside))
        code, out, _ = self.run_script("decisions", "after-question")               # by hand, for a person to read
        self.assertEqual((code, out.strip()), (0, decisions.QUESTION_LINE))

    def test_after_compact_speaks_only_after_a_compaction(self):
        self.assertEqual(self.compact("after-compact", source="compact").strip(), decisions.AFTER_COMPACT_LINE)
        for source in ("startup", "resume", "clear", "fork", None):
            self.assertEqual(self.compact("after-compact", source=source), "", source)
        outside = os.path.join(self.root, "not-a-repository")
        os.makedirs(outside)
        self.assertEqual(self.compact("after-compact", cwd=outside, source="compact"), "")
        code, out, _ = self.run_script("decisions", "after-compact")                 # by hand, for a person to read
        self.assertEqual((code, out.strip()), (0, decisions.AFTER_COMPACT_LINE))
        self.assertTrue(out.startswith("bowline: before you repeat"))                # the action first

    def test_before_compact_gives_the_summary_the_template_words(self):
        out = self.compact("before-compact", trigger="auto", custom_instructions=None).strip()
        self.assertEqual(out, decisions.SUMMARY_WORDS)
        self.assertLess(len(out), 10000)
        template = " ".join(read(os.path.join(PLUGIN, "templates", "CLAUDE.md.sections.md")).split())
        for sentence in re.split(r"(?<=\.)\s+", decisions.SUMMARY_WORDS)[1:]:          # the open question's two sentences
            self.assertIn(sentence, template)
        self.assertEqual(self.compact("before-compact", cwd=os.path.join(self.root, "claude-config")), "")

    def test_remind_false_turns_all_four_off(self):
        self.settle({"remind": False})
        self.replied("s1", ASKS_WITH_A_PICK)
        self.assertEqual(self.prompt("s1"), "")
        self.assertFalse(os.path.exists(self.asked))
        self.assertEqual(self.compact("after-compact", source="compact"), "")
        self.assertEqual(self.compact("before-compact", trigger="manual"), "")
        self.assertIsNone(self.answered(tool_question("Export failed (Recommended)")))

    def test_an_empty_or_broken_pattern_turns_off_only_the_answer_line(self):
        for pattern in ("", "(unclosed"):
            self.settle({"recommends": pattern})
            self.replied("s1", ASKS_WITH_A_PICK)
            self.assertEqual(self.prompt("s1"), "", pattern)
            self.assertIn(decisions.AFTER_COMPACT_LINE, self.compact("after-compact", source="compact"))

    def test_what_counts_as_a_recommendation(self):
        config = common.load_config(self.repo)
        for text in ("I recommend (a).", "I" + chr(0x2019) + "d go with B.", "My pick: keep it.", "Option A (Recommended)",
                     "I would suggest the first.", "Recommendation: B", "My preference is A.", "I lean toward A."):
            self.assertTrue(decisions.recommends(text, config), text)
        for text in ("Shall I push?", "Do you want me to recommend one?", "Approved as recommended by the owner.",
                     "That is my choice of words.", "Which do you prefer?"):
            self.assertFalse(decisions.recommends(text, config), text)

    def test_a_session_record_left_for_two_weeks_is_removed(self):
        old = os.path.join(self.asked, "gone.json")
        write(old, json.dumps({"open": None, "told": ["x"]}))
        stamp = time.time() - (decisions.ASKED_DAYS + 1) * 86400
        os.utime(old, (stamp, stamp))
        kept = os.path.join(self.asked, "recent.json")
        write(kept, json.dumps({"open": None, "told": ["y"]}))
        self.replied("s1", ASKS_WITH_A_PICK)
        self.assertFalse(os.path.exists(old))
        self.assertTrue(os.path.exists(kept))

    def test_the_hooks_carry_the_four(self):
        hooks = json.loads(read(os.path.join(PLUGIN, "hooks", "hooks.json")))["hooks"]

        def commands(event, matcher=None):
            return [hook["args"][1:] for entry in hooks.get(event, []) if entry.get("matcher") == matcher
                    for hook in entry["hooks"]]
        self.assertIn(["doctor", "--watch"], commands("Stop"))
        self.assertIn(["doctor", "--pending"], commands("UserPromptSubmit"))
        self.assertEqual(commands("SessionStart", "compact"), [["decisions", "after-compact", "--hook"]])
        self.assertEqual(commands("PreCompact"), [["decisions", "before-compact", "--hook"]])
        self.assertEqual(commands("PostToolUse", "AskUserQuestion"), [["decisions", "after-question", "--hook"]])
        self.assertIn(["doctor", "--brief"], commands("SessionStart"))


if __name__ == "__main__":
    unittest.main()
