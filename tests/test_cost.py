"""What the sessions spent, on scratch transcripts in a scratch Claude Code configuration folder: a request is weighed
by kind at the list prices and counted once, though its message fills several lines and a copied session holds it too;
nothing of the conversation is printed or kept; a subagent's requests count as a subagent's, under its session; a
model without a price is counted and named; what was written into the cache again is told by its cause; the window,
the repository's own sessions and --all; every session listed when asked; thinking that was not recorded is never
said to be none; and the command is bowline's."""

import contextlib
import datetime
import io
import json
import os
import subprocess
import sys
import time

from support import SCRIPTS, ScratchRepo, write

import common  # noqa: E402 - support puts the scripts on the path
import cost  # noqa: E402

HOUR = 3600
DAY = 86400


def stamp(seconds):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(seconds)) + ".000Z"


def request(key, at, model="claude-opus-5-5", effort="xhigh", read=0, hour=0, minutes=0, fresh=0, output=0, thinking=0,
            text="", tool=None, stop="tool_use", sidechain=False, fast=False, details=True):
    """One line of a transcript: an assistant's message as Claude Code records it, with its usage."""
    usage = {"input_tokens": fresh, "cache_read_input_tokens": read, "cache_creation_input_tokens": hour + minutes,
             "cache_creation": {"ephemeral_1h_input_tokens": hour, "ephemeral_5m_input_tokens": minutes},
             "output_tokens": output, "speed": "fast" if fast else "standard"}
    if details:
        usage["output_tokens_details"] = {"thinking_tokens": thinking}
    content = [{"type": "text", "text": text}] if text else []
    if tool is not None:
        content.append({"type": "tool_use", "name": "Bash", "input": tool})
    return {"type": "assistant", "timestamp": stamp(at), "effort": effort, "perTurnEffort": effort,
            "isSidechain": sidechain, "message": {"id": key, "model": model, "stop_reason": stop, "usage": usage,
                                                  "content": content}}


class CostTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        self.now = time.time()
        self.project = common.project_folder_name(self.repo)

    def transcript(self, session, lines, project=None, under=None):
        """Writes a transcript: a session's own, or with under a subagent's, in the session's folder."""
        folder = os.path.join(self.config_dir, "projects", project or self.project)
        path = os.path.join(folder, under, "subagents", session + ".jsonl") if under else os.path.join(folder, session + ".jsonl")
        write(path, "".join(json.dumps(line) + "\n" for line in lines))
        return path

    def cost(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cost.main(["--repo", self.repo, *args])
        self.assertEqual(code, 0)
        return out.getvalue()

    def summary(self, *args):
        return json.loads(self.cost("--json", *args))

    def kinds(self, summary):
        return {entry["kind"]: entry for entry in summary["kinds"]}

    def test_a_request_is_weighed_by_kind_at_the_list_prices(self):
        tool = {"command": "x" * 65}
        self.assertEqual(len(json.dumps(tool)), 80)
        self.transcript("one", [request("msg_1", self.now - HOUR, read=1000000, hour=100000, minutes=100000, fresh=10000,
                                        output=10000, thinking=4000, text="t" * 40, tool=tool)])
        summary = self.summary()
        kinds = self.kinds(summary)
        # Claude Opus 5.5: 4 dollars a million tokens of input, 20 of output, 0.20 of a cache read; a write for an
        # hour costs twice the input price and one for five minutes 1.25 times. The 6,000 tokens of output that are
        # not thinking are split by length: 80 characters of a tool's arguments, 40 of text.
        self.assertEqual({kind: entry["weight"] for kind, entry in kinds.items()},
                         {"read": 0.2, "write": 1.3, "input": 0.04, "thinking": 0.08, "tools": 0.08, "text": 0.04})
        self.assertEqual({kind: entry["tokens"] for kind, entry in kinds.items()},
                         {"read": 1000000, "write": 200000, "input": 10000, "thinking": 4000, "tools": 4000, "text": 2000})
        self.assertEqual(summary["weight"], 1.74)
        self.assertEqual((summary["requests"], summary["sessions"], summary["subagentRuns"]), (1, 1, 0))
        self.assertEqual([(entry["model"], entry["effort"], entry["subagent"], entry["requests"], entry["weight"])
                          for entry in summary["models"]], [("claude-opus-5-5", "xhigh", False, 1, 1.74)])
        said = self.cost()
        self.assertIn("1 session and 0 subagent runs made 1 request.", said)
        self.assertRegex(said, r"reading the conversation again, from the cache +\$0\.20 +11% +1\.0M tokens")
        self.assertRegex(said, r"claude-opus-5-5 at xhigh +1 requests +\$1\.74 +100%")
        self.assertIn("as read on " + summary["pricesReadOn"], said)
        self.assertIn("On a\nsubscription plan that is not what you pay", said)

    def test_a_message_of_several_lines_is_one_request(self):
        # Claude Code writes one line per part of a message, each with the message's id and its usage; an earlier
        # line can hold the output as it stood then.
        first = request("msg_1", self.now - HOUR, read=1000, output=10, thinking=10)
        second = request("msg_1", self.now - HOUR, read=1000, output=300, thinking=100, tool={"command": "ls"})
        self.transcript("one", [first, second])
        summary = self.summary()
        self.assertEqual(summary["requests"], 1)
        kinds = self.kinds(summary)
        self.assertEqual((kinds["read"]["tokens"], kinds["thinking"]["tokens"], kinds["tools"]["tokens"]), (1000, 100, 200))

    def test_nothing_of_the_conversation_is_printed_or_kept(self):
        secret = "the-words-that-must-never-be-kept"
        prompt = {"type": "user", "timestamp": stamp(self.now - HOUR),
                  "message": {"role": "user", "content": f'{secret} "usage" and "assistant", quoted in a prompt'}}
        result = {"type": "user", "timestamp": stamp(self.now - HOUR), "toolUseResult": {"stdout": secret},
                  "message": {"role": "user", "content": [{"type": "tool_result", "content": secret + ' "usage" "assistant"'}]}}
        self.transcript("one", [prompt, request("msg_1", self.now - HOUR, read=5000, output=500, thinking=100, text=secret,
                                                tool={"command": "echo " + secret}), result])
        before = sorted(os.path.join(base, name) for base, _, names in os.walk(self.root) for name in names
                        if ".git" not in base.split(os.sep))
        for said in (self.cost(), self.cost("--json"), self.cost("--all"), self.cost("--sessions"),
                     self.cost("--sessions", "--json")):
            self.assertNotIn(secret, said)
        after = sorted(os.path.join(base, name) for base, _, names in os.walk(self.root) for name in names
                       if ".git" not in base.split(os.sep))
        self.assertEqual(before, after, "the report keeps nothing")
        self.assertEqual(self.summary()["requests"], 1, "a line that only quotes the words is no request")

    def test_a_subagents_requests_count_as_a_subagents_under_its_session(self):
        self.transcript("parent", [{"type": "custom-title", "customTitle": "The  parent\nsession", "sessionId": "parent"},
                                   request("msg_1", self.now - HOUR, read=1000000)])
        self.transcript("agent-a1", [request("msg_2", self.now - HOUR, model="claude-haiku-5-5", effort="low", read=50000,
                                             minutes=10000, sidechain=True)], under="parent")
        summary = self.summary()
        self.assertEqual((summary["requests"], summary["sessions"], summary["subagentRuns"]), (2, 1, 1))
        self.assertEqual([(entry["model"], entry["subagent"]) for entry in summary["models"]],
                         [("claude-opus-5-5", False), ("claude-haiku-5-5", True)])
        [session] = summary["heaviest"]
        self.assertEqual((session["session"], session["title"], session["requests"], session["place"]),
                         ("parent", "The parent session", 2, "the main checkout"))
        self.assertEqual(summary["sizes"]["requests"], 1, "a subagent's request is not one of the session's own")
        said = self.cost()
        self.assertRegex(said, r"subagents: claude-haiku-5-5 at low +1 requests")
        self.assertIn('"The parent session"', said)
        self.assertIn("in the main checkout", said)

    def test_a_model_without_a_price_is_counted_and_named(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, read=1000000),
                                request("msg_2", self.now - HOUR + 60, model="claude-next-9", read=1000000)])
        summary = self.summary()
        self.assertEqual(summary["notWeighed"], [{"model": "claude-next-9", "requests": 1}])
        self.assertEqual((summary["requests"], summary["weight"]), (2, 0.2))
        self.assertIn("Not weighed: 1 request on claude-next-9, which cost.prices does not name", self.cost())
        # The repository's own settings add the model, and its window.
        write(os.path.join(self.repo, ".claude", "bowline.json"), json.dumps(
            {"cost": {"days": 1, "prices": {"claude-next-9": {"input": 10, "output": 50, "cacheRead": 1}}}}))
        common.forget_layout()
        summary = self.summary()
        self.assertEqual((summary["notWeighed"], summary["weight"]), ([], 1.2))
        self.transcript("old", [request("msg_3", self.now - 3 * DAY, read=1000000)])
        self.assertEqual(self.summary()["requests"], 2, "cost.days is the window when none is given")

    def test_what_was_written_into_the_cache_again_is_told_by_its_cause(self):
        at = self.now - 10 * HOUR
        lines = [
            request("msg_1", at, hour=300000),                                          # the conversation, written once
            request("msg_2", at + 60, read=300000, hour=2000),                          # an ordinary step
            request("msg_3", at + 120, model="claude-fable-5-2", read=40000, hour=265000),      # another model's cache
            request("msg_4", at + 180, model="claude-fable-5-2", effort="low", read=305000, hour=1000),   # effort: kept
            request("msg_5", at + 180 + 2 * HOUR, model="claude-fable-5-2", effort="low", hour=310000),   # a long pause
            {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "manual"}},
            request("msg_6", at + 240 + 2 * HOUR, model="claude-fable-5-2", effort="low", read=30000, hour=60000),
            request("msg_7", at + 300 + 2 * HOUR, model="claude-fable-5-2", effort="low", read=40000, hour=55000),
        ]
        self.transcript("one", lines)
        again = self.summary()["writtenAgain"]
        self.assertEqual([(entry["cause"], entry["times"], entry["tokens"]) for entry in again["causes"]],
                         [("pause", 1, 310000), ("compaction", 1, 60000), ("model", 1, 265000), ("other", 1, 55000)])
        # Claude Fable 5.2: 8 dollars a million tokens of input, so 16 for a write that lasts an hour.
        self.assertEqual([entry["weight"] for entry in again["causes"]], [4.96, 0.96, 4.24, 0.88])
        self.assertEqual((again["modelChanges"], again["effortChanges"], again["effortChangesKept"]), (1, 1, 1))
        said = self.cost()
        self.assertIn("4 requests wrote over 20K tokens into the cache", said)
        self.assertRegex(said, r"after the model was changed +1 time +265K tokens +\$4\.24")
        self.assertIn("The model was changed inside a session 1 time; each model has a cache of its own.", said)
        self.assertIn("The effort was changed inside a session 1 time, and 1 of them kept the cache.", said)

    def test_a_quiet_week_says_that_nothing_was_written_again(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, hour=30000),
                                request("msg_2", self.now - HOUR + 60, read=30000, hour=500)])
        self.assertIn("No request wrote over 20K tokens again that the request before it had sent.", self.cost())

    def test_how_much_a_request_carried(self):
        at = self.now - 5 * HOUR
        self.transcript("one", [request("msg_%d" % index, at + index * 60, read=read, hour=1000)
                                for index, read in enumerate((79000, 149000, 299000, 399000, 499000))])
        self.transcript("two", [request("msg_9", at, read=99000, hour=1000)])
        sizes = self.summary()["sizes"]
        self.assertEqual((sizes["requests"], sizes["median"], sizes["oneInTen"], sizes["largest"]),
                         (6, 225000, 500000, 500000))
        self.assertEqual((sizes["floor"], sizes["floorSessions"]), (90000, 2),
                         "the first request of each session, at the median: 80,000 and 100,000")
        # Reading 90,000 tokens again at every request, or all that was read where it was less: 79,000 and four
        # times 90,000 in one session and 90,000 in the other, at 0.20 dollars a million; and beyond the first
        # 200,000: 99,000, 199,000 and 299,000.
        self.assertEqual((sizes["floorWeight"], sizes["beyondWeight"]), (0.11, 0.12))
        said = self.cost()
        self.assertIn("A session's request carried 225K tokens at the median; one in ten carried over 500K", said)
        self.assertIn("A session's first request carried 90K at the median", said)
        self.assertIn("beyond the first 200K tokens of a request weighed $0.12", said)

    def test_a_session_that_began_before_the_window_says_nothing_of_what_every_request_carries(self):
        # Its requests inside the window already carry a conversation, and so do those of a session copied from it.
        early = request("msg_1", self.now - 10 * DAY, read=80000)
        self.transcript("long", [early, request("msg_2", self.now - HOUR, read=600000)])
        self.transcript("copied", [early, request("msg_3", self.now - HOUR, read=500000)])
        sizes = self.summary()["sizes"]
        self.assertEqual((sizes["requests"], sizes["floor"], sizes["floorWeight"]), (2, None, None))
        self.assertIn("No session began in that time, so what a request carries before the conversation itself was not "
                      "measured.", self.cost())
        sizes = self.summary("--days", "30")["sizes"]
        self.assertEqual((sizes["requests"], sizes["floor"], sizes["floorSessions"]), (3, 80000, 1))

    def test_the_window(self):
        today = datetime.datetime.fromtimestamp(self.now).replace(hour=12, minute=0, second=0, microsecond=0)
        early, late = today - datetime.timedelta(days=20), today - datetime.timedelta(days=10)
        self.transcript("one", [request("msg_1", early.timestamp(), read=1000000),
                                request("msg_2", late.timestamp(), read=2000000),
                                request("msg_3", self.now - HOUR, read=4000000)])
        self.assertEqual(self.summary()["requests"], 1, "a week, unless the window is given")
        self.assertEqual(self.summary("--days", "15")["requests"], 2)
        self.assertEqual(self.summary("--days", "30")["requests"], 3)
        one_day = self.summary("--from", early.strftime("%Y-%m-%d"), "--to", early.strftime("%Y-%m-%d"))
        self.assertEqual((one_day["requests"], one_day["weight"]), (1, 0.2))
        self.assertEqual((one_day["from"], one_day["to"]), (early.strftime("%Y-%m-%d"), early.strftime("%Y-%m-%d")))
        self.assertEqual(self.summary("--from", late.strftime("%Y-%m-%d"))["requests"], 2)
        weeks = self.summary("--days", "30")["weeks"]
        self.assertEqual(sum(entry["requests"] for entry in weeks), 3)
        self.assertGreaterEqual(len(weeks), 2)
        self.assertTrue(all(datetime.date.fromisoformat(entry["week"]).weekday() == 0 for entry in weeks))
        self.assertIn("BY WEEK", self.cost("--days", "30"))
        for wrong in (["--to", "2026-01-01"], ["--from", "2026-01-01", "--days", "3"], ["--from", "January"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                cost.main(["--repo", self.repo, *wrong])

    def test_this_repositorys_sessions_alone_unless_all_is_asked(self):
        self.transcript("mine", [request("msg_1", self.now - HOUR, read=1000000)])
        self.transcript("tree", [request("msg_2", self.now - HOUR, read=2000000)],
                        project=self.project + "--claude-worktrees-quiet-otter-1a2b3c")
        self.transcript("theirs", [request("msg_3", self.now - HOUR, read=4000000)], project="X--another-repository")
        summary = self.summary()
        self.assertEqual((summary["requests"], summary["scope"]), (2, "repository"))
        self.assertEqual([entry["place"] for entry in summary["heaviest"]],
                         ["the worktree quiet-otter-1a2b3c", "the main checkout"])
        self.assertNotIn("repositories", summary)
        everything = self.summary("--all")
        self.assertEqual((everything["requests"], everything["scope"]), (3, "machine"))
        self.assertEqual([(entry["repository"], entry["requests"], entry["weight"]) for entry in everything["repositories"]],
                         [("X--another-repository", 1, 0.8), (self.project, 2, 0.6)])
        said = self.cost("--all")
        self.assertIn("what Claude Code's sessions on this machine spent", said)
        self.assertIn("BY REPOSITORY", said)
        self.assertIn(f"in {self.project}, the worktree quiet-otter-1a2b3c", said)

    def test_every_session_is_listed_when_asked(self):
        for index in range(7):
            lines = [request("msg_%d" % index, self.now - HOUR, read=(index + 1) * 1000000)]
            if index == 6:
                lines.insert(0, {"type": "custom-title", "customTitle": "The heaviest", "sessionId": "s6"})
            self.transcript("s%d" % index, lines)
        self.transcript("agent-a1", [request("msg_7", self.now - HOUR, read=500000, sidechain=True)], under="s0")
        self.transcript("unpriced", [request("msg_8", self.now - HOUR, model="claude-next-9", read=1000000)])
        summary = self.summary()
        self.assertEqual(summary["sessions"], 8)
        self.assertEqual([entry["session"] for entry in summary["heaviest"]], ["s6", "s5", "s4", "s3", "s2"])
        self.assertNotIn("everySession", summary, "the whole list is given when it is asked for")
        said = self.cost()
        self.assertIn("THE SESSIONS THAT WEIGHED MOST", said)
        self.assertIn("\n  --sessions lists every session of that time.", said)
        self.assertNotIn("session s1", said)
        # Every session, the heaviest first: Claude Opus 5.5 reads a million tokens from the cache for 0.20 dollars,
        # so the sessions weigh 1.40 down to 0.20, and the lightest 0.10 more for its subagent's request.
        listed = self.summary("--sessions")["everySession"]
        self.assertEqual([entry["session"] for entry in listed], ["s6", "s5", "s4", "s3", "s2", "s1", "s0", "unpriced"])
        self.assertEqual([(entry["weight"], entry["requests"], entry["notWeighed"], entry["median"]) for entry in listed[-3:]],
                         [(0.4, 1, 0, 2000000), (0.3, 2, 0, 1000000), (0.0, 1, 1, 1000000)])
        self.assertEqual(round(sum(entry["weight"] for entry in listed), 2), summary["weight"])
        self.assertEqual(self.summary("--sessions")["heaviest"], summary["heaviest"])
        said = self.cost("--sessions")
        self.assertIn("EVERY SESSION, THE HEAVIEST FIRST", said)
        self.assertNotIn("THE SESSIONS THAT WEIGHED MOST", said)
        self.assertNotIn("--sessions lists", said)
        self.assertRegex(said, r'\$1\.40 +25%  "The heaviest"')
        self.assertRegex(said, r"\$0\.30 +5%  session s0\n +\S+, 2 requests, median request 1\.0M\n +in the main checkout")
        self.assertRegex(said, r"\$0\.00 +0%  session unpriced\n +\S+, 1 request, 1 of them not weighed, median request")

    def test_one_session_or_five_say_nothing_of_a_longer_list(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, read=1000000)])
        self.assertNotIn("--sessions", self.cost())

    def test_thinking_that_was_not_recorded_is_never_said_to_be_none(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, read=1000, output=1000, text="words", details=False)])
        kinds = self.kinds(self.summary())
        self.assertEqual(sorted(kinds), ["output", "read"])
        self.assertEqual(kinds["output"]["tokens"], 1000)
        said = self.cost()
        self.assertIn("output whose thinking was not recorded apart", said)
        self.assertNotRegex(said, r"\n  thinking ")

    def test_a_model_priced_by_the_length_of_the_prompt(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, model="claude-haiku-5-5", read=100000, output=1000000),
                                request("msg_2", self.now - HOUR + 60, model="claude-haiku-5-5", read=100000, fresh=1,
                                        output=1000000)])
        # Claude Haiku 5.5 up to 100,000 tokens of prompt: 0.01 a million read from the cache, 0.50 of output; over
        # it, 0.05 and 2.50.
        self.assertEqual(self.summary()["weight"], round(0.001 + 0.5 + 0.005 + 0.0000005 + 2.5, 2))

    def test_a_request_in_fast_mode_weighs_what_fast_mode_costs(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, read=1000000, fast=True)])
        self.assertEqual(self.summary()["weight"], 0.4)

    def test_a_request_that_a_copied_session_holds_too_is_counted_once(self):
        # A session copied from another one (/fork), or moved to another folder, holds the other's conversation.
        first = request("msg_1", self.now - 2 * HOUR, read=1000000)
        self.transcript("before", [first])
        self.transcript("copied", [first, request("msg_2", self.now - HOUR, read=1000000)])
        summary = self.summary()
        self.assertEqual((summary["requests"], summary["repeated"], summary["weight"]), (2, 1, 0.4))
        self.assertEqual(summary["sessions"], 2)
        self.assertIn("1 request stands in two transcripts, as a session copied from another one holds the other's; each "
                      "is counted once.", self.cost())

    def test_no_request_says_so(self):
        said = self.cost()
        self.assertIn("No request was made in that time, in this repository's main checkout or in a worktree of it.", said)
        self.assertIn("--all reads every project on this machine", said)
        self.assertEqual(self.summary()["requests"], 0)

    def test_a_models_id_as_the_price_table_names_it(self):
        for given in ("claude-opus-4-5", "claude-opus-4-5-20251101", "claude-opus-4-5@20251101", "claude-opus-4-5[1m]",
                      "us.anthropic.claude-opus-4-5-20251101-v1:0", "anthropic.claude-opus-4-5", "Claude-Opus-4-5"):
            self.assertEqual(cost.plain_model(given), "claude-opus-4-5", given)
        self.assertEqual(cost.plain_model("claude-fable-5-2"), "claude-fable-5-2")
        self.assertIsNone(cost.rates_for({"model": "claude-fable-5-3", "fast": False, "input": 0, "read": 0, "write5": 0,
                                          "write1": 0}, cost.settings(common.load_config(None))),
                          "a model the table does not name is never weighed as its neighbour")

    def test_every_setting_has_its_reason(self):
        config = common.load_config(None)
        self.assertEqual(sorted(config["cost"]), sorted(config["costWhy"]))
        for model, prices in config["cost"]["prices"].items():
            self.assertEqual(cost.plain_model(model), model)
            self.assertTrue({"input", "output", "cacheRead"} <= set(prices), model)

    def test_the_command_is_bowlines(self):
        self.transcript("one", [request("msg_1", self.now - HOUR, read=1000000)])
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "cost", "--json"],
                                cwd=self.repo, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["weight"], 0.2)
        listed = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py")], cwd=self.repo,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertIn("bowline.py cost [--days <n>", listed.stdout)
        self.assertRegex(listed.stdout, r"\n  cost +what the sessions spent")
        self.assertFalse(os.path.exists(os.path.join(self.config_dir, "bowline", "hooks.jsonl")), "it is no hook")
