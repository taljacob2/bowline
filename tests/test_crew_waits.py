"""The crew and a session that waits for the person though git, processes and claims say it holds nothing: Claude
Desktop's marks in its sidebar (unread, from the app's Local Storage; needing an answer and failed, from the app's
record of the session), and what the session's transcript says (its last message asks a question, a question in
Claude Code's dialog was never answered, it proposed a session that nobody started). On 2026-12-07 the look listed two
such worktrees under IDLE, HOLDING NOTHING, and prune's only reason to keep them was "archive it first".

The tests build a scratch repository with a worktree, a scratch folder of the app's records and of its Local Storage,
and scratch transcripts written as Claude Code writes them."""

import datetime
import json
import os
import struct
import subprocess
import sys
import time
import unittest
from unittest import mock

from support import SCRIPTS, ScratchRepo, age_git_folder, assert_lines_fit, git, write

import common  # noqa: E402 - support puts the scripts on the path
import crew  # noqa: E402
import crew_waits  # noqa: E402

FAKE_CLAUDE = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_claude.py")]
PARKED = "local_11111111-2222-3333-4444-555555555555"
OTHER = "local_22222222-3333-4444-5555-666666666666"
TITLE = "#202: container upgrade steps for Controller and Aggregator"
PROPOSED = "#213: the 2026-11-20 container note starts the old image"
TASK = "task_4e3be6d0"


def flat(text):
    return " ".join(text.split())


# Transcript records, as Claude Code writes them: one compact JSON object per line.

def stamp(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def said(text, at):
    return {"parentUuid": None, "isSidechain": False, "type": "assistant", "timestamp": stamp(at),
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def used(tool_id, name, data, at):
    return {"isSidechain": False, "type": "assistant", "timestamp": stamp(at),
            "message": {"role": "assistant", "content": [{"type": "tool_use", "id": tool_id, "name": name, "input": data}]}}


def answer(tool_id, text, at, error=False):
    item = {"type": "tool_result", "tool_use_id": tool_id, "content": [{"type": "text", "text": text}]}
    if error:
        item["is_error"] = True
    return {"isSidechain": False, "type": "user", "timestamp": stamp(at), "message": {"role": "user", "content": [item]}}


def person(text, at, origin="human"):
    row = {"isSidechain": False, "type": "user", "timestamp": stamp(at), "message": {"role": "user", "content": text}}
    if origin:
        row["origin"] = {"kind": origin}
    return row


def proposal(tool_id, title, task, at, initiation="own_initiative"):
    """A start_session call that proposes a session, and the result the app gives it."""
    return [used(tool_id, "mcp__ccd_session__start_session", {"initiation": initiation, "title": title,
                                                              "prompt": "the brief"}, at),
            answer(tool_id, f'Proposed "{title}" (task_id: {task}). The user sees a card and nothing runs until they '
                            f"start it. It expires in 7 days unless started.", at + 1)]


def transcript(path, rows):
    write(path, "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows))


# Claude Desktop's Local Storage: LevelDB files, as Chromium writes them.

def varint(number):
    out = bytearray()
    while number >= 0x80:
        out.append(number & 0x7F | 0x80)
        number >>= 7
    out.append(number)
    return bytes(out)


def storage_key(name):
    return b"_https://claude.ai\x00\x01" + name.encode("latin-1")


def unread_value(turn=(), hand=()):
    text = json.dumps({"state": {"unreadIds": list(turn), "explicitUnreadIds": list(hand), "stoppedRuns": [],
                                 "reviewedIds": []}, "version": 0})
    return b"\x01" + text.encode("latin-1")


def log_file(path, sequence, changes):
    """A LevelDB log with one batch of changes, [(key, value, or None to delete it)], as one whole record."""
    batch = struct.pack("<QI", sequence, len(changes))
    for key, value in changes:
        batch += (b"\x00" + varint(len(key)) + key if value is None else
                  b"\x01" + varint(len(key)) + key + varint(len(value)) + value)
    with open(path, "wb") as handle:
        handle.write(b"\x00\x00\x00\x00" + struct.pack("<H", len(batch)) + b"\x01" + batch)


def literal_snappy(data):
    """Snappy's format with every byte written as it is, which a reader of the format must accept."""
    out = varint(len(data))
    for start in range(0, len(data), 65536):
        piece = data[start:start + 65536]
        size = len(piece) - 1
        out += (bytes([size << 2]) if size < 60 else bytes([60 << 2, size]) if size < 256 else
                bytes([61 << 2]) + struct.pack("<H", size)) + piece
    return out


def table_block(entries):
    body = b"".join(varint(0) + varint(len(key)) + varint(len(value)) + key + value for key, value in entries)
    return body + struct.pack("<II", 0, 1)


def table_file(path, entries, compress=False):
    """A LevelDB table of one data block: entries are [(key, sequence, value, or None where it was deleted)]."""
    keys = [(key + struct.pack("<Q", sequence << 8 | (0 if value is None else 1)), value or b"")
            for key, sequence, value in sorted(entries)]
    data = table_block(keys)
    stored = literal_snappy(data) if compress else data
    out = stored + (b"\x01" if compress else b"\x00") + b"\x00" * 4
    index = table_block([(keys[-1][0], varint(0) + varint(len(stored)))])
    at = len(out)
    out += index + b"\x00" * 5
    footer = varint(0) + varint(0) + varint(at) + varint(len(index))
    with open(path, "wb") as handle:
        handle.write(out + footer + b"\x00" * (40 - len(footer)) + crew_waits.TABLE_MAGIC)


class LocalStorageTests(unittest.TestCase):
    def test_snappy_copies_and_literals(self):
        self.assertEqual(crew_waits.snappy(varint(12) + b"\x08abc" + b"\x22\x03\x00"), b"abcabcabcabc")
        self.assertEqual(crew_waits.snappy(varint(7) + b"\x08abc" + b"\x01\x03"), b"abcabca")
        self.assertEqual(crew_waits.snappy(literal_snappy(b"x" * 300)), b"x" * 300)
        with self.assertRaises(ValueError):
            crew_waits.snappy(varint(5) + b"\x01\x09")              # a copy from before the start

    def test_the_newest_value_wins_in_whichever_file_it_is(self):
        folder = os.path.join(self.scratch(), "leveldb")
        os.makedirs(folder)
        key = storage_key("epitaxy-unread-v1")
        table_file(os.path.join(folder, "000005.ldb"), [(storage_key("another-key"), 3, b"\x01{}"),
                                                       (key, 7, unread_value([OTHER]))], compress=True)
        self.assertEqual(crew_waits.unread_marks(os.path.join(os.path.dirname(folder), "claude-code-sessions")), None)
        storage = os.path.join(self.scratch(), "Claude")
        leveldb = crew_waits.storage_folder(os.path.join(storage, "claude-code-sessions"))
        os.makedirs(leveldb)
        table_file(os.path.join(leveldb, "000005.ldb"), [(key, 7, unread_value([OTHER]))], compress=True)
        desktop = os.path.join(storage, "claude-code-sessions")
        self.assertEqual(crew_waits.unread_marks(desktop), {OTHER: "turn"})
        # A later change in the log wins over the table, and a mark the person set by hand says so.
        log_file(os.path.join(leveldb, "000006.log"), 9, [(key, unread_value([PARKED], [OTHER]))])
        self.assertEqual(crew_waits.unread_marks(desktop), {PARKED: "turn", OTHER: "hand"})
        # An older table of a lower sequence does not win; a deletion leaves no session unread.
        table_file(os.path.join(leveldb, "000004.ldb"), [(key, 2, unread_value([]))])
        self.assertEqual(crew_waits.unread_marks(desktop), {PARKED: "turn", OTHER: "hand"})
        log_file(os.path.join(leveldb, "000007.log"), 12, [(key, None)])
        self.assertEqual(crew_waits.unread_marks(desktop), {})
        # A log the app is writing, cut in the middle of a record, is read as far as it goes.
        with open(os.path.join(leveldb, "000008.log"), "wb") as handle:
            handle.write(b"\x00\x00\x00\x00\xff\x00\x01" + struct.pack("<QI", 20, 1) + b"\x01")
        self.assertEqual(crew_waits.unread_marks(desktop), {})
        # No key at all says nothing either way.
        self.assertIsNone(crew_waits.unread_marks(os.path.join(self.scratch(), "none", "claude-code-sessions")))
        self.assertIsNone(crew_waits.unread_marks(None))

    def scratch(self):
        if not hasattr(self, "folder"):
            import tempfile
            self.folder = os.path.realpath(tempfile.mkdtemp(prefix="bowline-test-"))
            self.addCleanup(lambda: __import__("shutil").rmtree(self.folder, ignore_errors=True))
        return self.folder


class TranscriptTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.folder = os.path.realpath(tempfile.mkdtemp(prefix="bowline-test-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.folder, ignore_errors=True))
        self.now = time.time()

    def facts(self, rows, cache=None):
        path = os.path.join(self.folder, "session.jsonl")
        transcript(path, rows)
        return crew_waits.transcript_facts(path, crew.question_in, {} if cache is None else cache)

    def test_the_last_message_asks_until_the_person_answers(self):
        start = self.now - 3600
        asks = [person("go", start), said("Done.\n\nShall I push it to main?\n\nThe tests pass.", start + 60)]
        facts = self.facts(asks)
        self.assertEqual((facts["question"], facts["at"]), ("Shall I push it to main?", int(start + 60)))
        # Another session's message, a task's notice and a note Claude Code adds are not the person's answer.
        for later in (person("Another Claude session sent a message: hello", start + 90, origin="peer"),
                      person("<task-notification>done</task-notification>", start + 90, origin="task-notification"),
                      dict(person("a skill's text", start + 90, origin=None), isMeta=True)):
            self.assertEqual(self.facts(asks + [later])["question"], "Shall I push it to main?")
        self.assertNotIn("question", self.facts(asks + [person("yes", start + 120)]))
        # A last message that asks nothing, and a question further up it, wait for nobody.
        self.assertNotIn("question", self.facts([said("Shall I push?\n\nOne.\n\nTwo.\n\nIt is pushed.", start)]))
        # A side chain's records, such as a subagent's, are another conversation's.
        self.assertEqual(self.facts(asks + [dict(said("Done, nothing left.", start + 200), isSidechain=True)])["question"],
                         "Shall I push it to main?")

    def test_a_question_in_the_dialog_that_was_never_answered(self):
        start = self.now - 3600
        ask = used("toolu_ask", "AskUserQuestion", {"questions": [{"question": "Which vault goes first?",
                                                                   "options": [{"label": "A"}, {"label": "B"}]}]}, start)
        self.assertEqual(self.facts([person("go", start - 60), ask])["dialog"], "Which vault goes first?")
        self.assertNotIn("dialog", self.facts([ask, answer("toolu_ask", "A", start + 30)]))
        # A later act of the session's means the dialog is over, answered or not.
        self.assertNotIn("dialog", self.facts([ask, said("I go on with A.", start + 60)]))

    def test_the_sessions_it_proposed_and_those_taken_up(self):
        start = self.now - 3600
        rows = (proposal("toolu_1", PROPOSED, TASK, start)
                + proposal("toolu_2", "#214: the steps on Windows", "task_0000aaaa", start + 10)
                + proposal("toolu_3", "a session offered, not proposed", "task_0000bbbb", start + 20, initiation="offer")
                + [used("toolu_4", "mcp__ccd_session__start_session", {"initiation": "own_initiative", "title": "refused"},
                        start + 30), answer("toolu_4", "The app refused it", start + 31, error=True)]
                + [used("toolu_5", "mcp__ccd_session__start_session", {"proposal_id": "task_0000aaaa"}, start + 40),
                   used("toolu_6", "mcp__ccd_session__dismiss_task", {"task_id": "task_0000cccc"}, start + 50),
                   {"type": "api-request-blob", "message": {"content": [{"type": "tool_use", "id": "toolu_7",
                    "name": "mcp__ccd_session__start_session", "input": {"proposal_id": TASK}}]}},
                   said("I proposed two sessions.", start + 60)])
        facts = self.facts(rows)
        self.assertEqual([(p["task"], p["title"], p["at"]) for p in facts["proposals"]],
                         [(TASK, PROPOSED, int(start)), ("task_0000aaaa", "#214: the steps on Windows", int(start + 10))])
        self.assertEqual(facts["taken"], ["task_0000aaaa", "task_0000cccc"])      # the app's bookkeeping is not read

    def test_a_transcript_is_read_again_only_when_it_changed(self):
        cache = {}
        path = os.path.join(self.folder, "session.jsonl")
        first = self.facts([said("Shall I push?", self.now)], cache)
        self.assertEqual(cache[path]["facts"], first)
        cache[path]["facts"] = {"question": "kept from before"}
        self.assertEqual(crew_waits.transcript_facts(path, crew.question_in, cache), {"question": "kept from before"})
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(person("yes", self.now + 5), separators=(",", ":")) + "\n")
        self.assertNotIn("question", crew_waits.transcript_facts(path, crew.question_in, cache))
        self.assertIsNone(crew_waits.transcript_facts(os.path.join(self.folder, "none.jsonl"), crew.question_in, cache))


class WaitsOfTests(unittest.TestCase):
    """crew_waits.waits_of: which signal counts, in which order, and in which words."""

    def waits(self, session=None, record=None, facts=None, marks=None, taken=(), now=None):
        session = dict({"status": "offline", "desktop": PARKED, "asks": None}, **(session or {}))
        return crew_waits.waits_of(session, record, facts, marks, set(taken), now or self.now, crew.MONTHS, crew.quoted)

    def setUp(self):
        self.now = time.time()

    def test_a_proposal_waits_until_it_is_taken_up_or_runs_out(self):
        made = self.now - 3600
        facts = {"proposals": [{"task": TASK, "title": PROPOSED, "at": made}], "taken": []}
        found = self.waits(facts=facts)
        self.assertEqual([wait["kind"] for wait in found], ["proposal"])
        self.assertEqual(found[0]["words"], f'it proposed a session you have not started: "{PROPOSED}", '
                         + crew_waits.until_words(made + 7 * 86400, self.now, crew.MONTHS))
        self.assertTrue(found[0]["words"].endswith(time.strftime("%H:%M", time.localtime(made))))
        # Started from its card, as the record of the session it started says; dismissed or run out, as the app's
        # record of the proposing session says; started or dismissed in the transcript itself; or older than 7 days.
        self.assertEqual(self.waits(facts=facts, taken={TASK}), [])
        self.assertEqual(self.waits(facts=facts, record={"resolved": [TASK]}), [])
        self.assertEqual(self.waits(facts=dict(facts, taken=[TASK])), [])
        self.assertEqual(self.waits(facts=facts, now=made + 7 * 86400 + 60), [])

    def test_the_apps_marks_and_their_words(self):
        record = {"turnEnded": self.now - 600, "focused": self.now - 3600}
        self.assertEqual([(w["kind"], w["words"]) for w in self.waits(record=record, marks={PARKED: "turn"})],
                         [("unread", "unread in Claude Desktop's sidebar")])
        self.assertEqual(self.waits(record=record, marks={PARKED: "hand"})[0]["words"],
                         "you marked it unread in the sidebar")
        self.assertEqual(self.waits(record=record, marks={OTHER: "turn"}), [])
        # An error that ended the last turn, not opened since: the unread mark says so, or without it the time the
        # person last opened the session.
        failed = dict(record, error="You've hit your 5-hour limit", errorAt=self.now - 600)
        self.assertEqual([(w["kind"], w["words"]) for w in self.waits(record=failed, marks={PARKED: "turn"})],
                         [("failed", "its last turn failed, and you have not opened it since: You've hit your "
                                     "5-hour limit")])
        self.assertEqual(self.waits(record=failed, marks={}), [])
        self.assertEqual([w["kind"] for w in self.waits(record=failed)], ["failed"])
        self.assertEqual(self.waits(record=dict(failed, focused=self.now)), [])
        self.assertEqual(self.waits(record=dict(failed, errorAt=self.now - 7200), marks={PARKED: "turn"})[0]["kind"],
                         "unread")                                          # an error of an earlier turn
        # Needing an answer, unless the question is known in words.
        asked = dict(record, ask=self.now - 600)
        self.assertEqual([w["words"] for w in self.waits(record=asked)], ["Claude Desktop marks it as needing your answer"])
        self.assertEqual([w["words"] for w in self.waits(record=asked, facts={"question": "Push it?", "at": 1})],
                         ['its last message asks: "Push it?"'])

    def test_nothing_is_said_twice(self):
        facts = {"question": "Push it?", "dialog": "Which vault?", "at": self.now}
        # The hook after a reply recorded the question; Claude Code says the session waits in its dialog.
        self.assertEqual([w["kind"] for w in self.waits(session={"asks": {"words": "Push it?"}, "status": "waiting"},
                                                        facts=facts)], [])
        self.assertEqual([w["kind"] for w in self.waits(facts=facts)], ["dialog", "question"])

    def test_the_apps_summary_of_the_last_turn(self):
        record = {"turnEnded": self.now - 600, "focused": self.now - 60,
                  "summary": "approve [#94 round 2](#local_0a1b2c3d) before the upgrade"}
        words = 'Claude Desktop\'s summary of its last turn says it is blocked on you: "approve #94 round 2 before the upgrade"'
        self.assertEqual([(w["kind"], w["words"]) for w in self.waits(record=record)], [("summary", words)])
        # The least firm signal, so it comes last.
        self.assertEqual([w["kind"] for w in self.waits(record=record, marks={PARKED: "turn"})], ["unread", "summary"])
        # With the app's mark that it needs an answer, the summary says what the answer is about, in one line.
        self.assertEqual([w["words"] for w in self.waits(record=dict(record, ask=self.now - 600))],
                         ['Claude Desktop marks it as needing your answer: "approve #94 round 2 before the upgrade"'])
        # The session's own words win: its last message's question, a question the hook recorded, its dialog.
        self.assertEqual([w["kind"] for w in self.waits(record=record, facts={"question": "Push it?", "at": 1})],
                         ["question"])
        self.assertEqual(self.waits(session={"asks": {"words": "Push it?"}}, record=record), [])
        self.assertEqual([w["kind"] for w in self.waits(record=record, facts={"dialog": "Which?", "at": 1})], ["dialog"])
        self.assertEqual(self.waits(session={"status": "waiting"}, record=record), [])
        long = dict(record, summary="x" * 300)
        self.assertTrue(self.waits(record=long)[0]["words"].endswith('x..."'))

    def test_only_a_blocked_summary_of_the_last_turn_counts(self):
        record = {"postTurnSummary": {"status_category": "blocked", "status_detail": "needs your yes",
                                      "needs_action": "say  yes\nto #94", "summarizes_uuid": "u-2"},
                  "postTurnSummaryFor": "u-2", "lastAssistantUuid": "u-2"}
        self.assertEqual(crew.blocked_summary(record), "say yes to #94")
        summary = record["postTurnSummary"]
        self.assertEqual(crew.blocked_summary(dict(record, postTurnSummary=dict(summary, needs_action=None))),
                         "needs your yes")
        self.assertIsNone(crew.blocked_summary(dict(record, lastAssistantUuid="u-3")))      # of an earlier turn
        self.assertIsNone(crew.blocked_summary(dict(record, postTurnSummary=dict(summary, status_category="review_ready"))))
        self.assertIsNone(crew.blocked_summary({"postTurnSummary": summary}))               # no last message known
        self.assertEqual(crew.blocked_summary(dict(record, postTurnSummaryFor=None)), "say yes to #94")
        self.assertIsNone(crew.blocked_summary({}))


    def test_words_count_as_the_same_up_to_case_spaces_and_a_final_period(self):
        def session(name, words):
            return {"name": name, "waits": [{"kind": "summary", "summary": words, "words": "..."}]}
        items = [{"display": "one", "sessions": [session("a", "Waiting on you: #94."), session("b", "waiting on you: #94")]},
                 {"display": "two", "sessions": [session("c", "waiting  on you: #94"), session("d", "waiting on you: #93")]}]
        gone = [dict(session("e", "WAITING ON YOU: #94"), folder=".claude/worktrees/removed")]
        found = crew.repeated_summaries(items, gone)
        # The spelling most of them use, without its final period; a different matter stays apart.
        self.assertEqual(found, [{"words": "waiting on you: #94", "sessions": [
            {"name": "a", "where": "one"}, {"name": "b", "where": "one"}, {"name": "c", "where": "two"},
            {"name": "e", "where": ".claude/worktrees/removed"}]}])
        self.assertEqual([wait.get("repeated") for item in items for s in item["sessions"] for wait in s["waits"]],
                         [3, 3, 3, None])
        self.assertEqual(crew.wait_words(items[0]["sessions"][0]["waits"][0]),
                         "Claude Desktop's summary of its last turn says it is blocked on you, in the same words as 3 other "
                         "sessions (under ACROSS THE WORKTREES)")
        self.assertEqual(crew.wait_words(items[1]["sessions"][1]["waits"][0]), "...")

class BackwardsOs:
    """The os module as crew sees it, except that a walk lists each folder's entries in reverse, as a disk may. Only
    crew's name for os is replaced: Python 3.8's os.walk calls itself through os.walk for each folder below."""

    def __getattr__(self, name):
        return getattr(os, name)

    @staticmethod
    def walk(folder, *args, **kwargs):
        for top, dirs, files in os.walk(folder, *args, **kwargs):
            files.reverse()
            dirs.reverse()
            yield top, dirs, files


class LookTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        self.agents_file = os.path.join(self.root, "agents.json")
        os.environ["FAKE_CLAUDE_AGENTS"] = self.agents_file
        self.agents()
        self.configure({})
        git(self.repo, "add", ".claude/bowline.json")
        git(self.repo, "commit", "-q", "-m", "the crew's settings")
        write(os.path.join(self.repo, ".git", "info", "exclude"), ".claude/worktrees/\n")
        git(self.repo, "worktree", "add", "-q", "-b", "other", os.path.join(".claude", "worktrees", "other"))
        self.main, self.other = (tree["path"] for tree in crew.worktrees(self.repo))
        bare = os.path.join(self.root, "origin.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
        git(self.repo, "remote", "add", "origin", bare)
        git(self.repo, "push", "-q", "-u", "origin", "main")
        for tree in (self.repo, self.other):
            age_git_folder(self.repo, tree, 8 * 3600)
        base = (os.environ["APPDATA"] if os.name == "nt" else os.path.join(self.root, "Library", "Application Support")
                if sys.platform == "darwin" else os.environ["XDG_CONFIG_HOME"])
        self.desktop = os.path.join(base, "Claude", "claude-code-sessions")
        self.now = time.time()
        self.made = self.now - 3600

    def configure(self, settings):
        write(os.path.join(self.repo, ".claude", "bowline.json"),
              json.dumps({"crew": dict({"claude": FAKE_CLAUDE}, **settings)}) + "\n")

    def agents(self, *rows):
        write(self.agents_file, json.dumps(list(rows)) + "\n")

    def record(self, local_id, cli, title, folder, **fields):
        write(os.path.join(self.desktop, "account-1", "organization-1", local_id + ".json"), json.dumps(dict({
            "sessionId": local_id, "cliSessionId": cli, "cwd": folder, "worktreePath": folder, "title": title,
            "isArchived": False, "lastActivityAt": 1795313419720}, **fields)) + "\n")

    def session_transcript(self, cli, rows, folder=None):
        transcript(os.path.join(common.project_folder(folder or self.other), cli + ".jsonl"), rows)

    def crew(self, *args, env=None):
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "crew", *args],
                                cwd=self.repo, capture_output=True, text=True, encoding="utf-8",
                                env=dict(os.environ, **(env or {})))
        return result.returncode, result.stdout, result.stderr

    def model(self):
        code, out, err = self.crew("--json")
        self.assertEqual(code, 0, out + err)
        return {item["display"]: item for item in json.loads(out)["worktrees"]}

    def proposing(self):
        """The session of 2026-12-07: offline in the sidebar, finished, and it proposed a session nobody started."""
        self.record(PARKED, "cli-parked", TITLE, self.other)
        self.session_transcript("cli-parked", [person("build #202", self.made - 600)]
                                + proposal("toolu_1", PROPOSED, TASK, self.made)
                                + [said("#202 is done and on main.\n\n**Worth a decision**\n- one\n- two", self.made + 60)])

    def test_an_offline_session_with_a_proposal_nobody_started_waits_for_the_person(self):
        self.proposing()
        until = crew_waits.until_words(int(self.made) + 7 * 86400, time.time(), crew.MONTHS)
        other = self.model()["other"]
        self.assertEqual((other["group"], other["reason"]), ("waits", "attention"))
        self.assertEqual([(w["kind"], w["task"]) for w in other["sessions"][0]["waits"]], [("proposal", TASK)])
        code, out, err = self.crew(env={"CLAUDECODE": "1"})
        self.assertEqual(code, 0, out + err)
        text = flat(out)
        self.assertIn("1 wait for you", text)
        self.assertIn("WAITS FOR YOU other: a session waits for you: it proposed a session you have not started", text)
        self.assertIn(f'session "{TITLE}": offline: it is in Claude Desktop\'s sidebar, not archived, and no process of '
                      "it runs. It waits for you, as below: open it in the sidebar and take it up; do not archive it "
                      f'before waits for you: it proposed a session you have not started: "{PROPOSED}", {until}', text)
        self.assertNotIn("Archive it before this worktree is removed", text)
        self.assertIn(f'#{PARKED} "{TITLE}"', text[text.index("SESSION LINKS"):])
        assert_lines_fit(self, out)
        # prune keeps the worktree, with this reason first, and never says to archive the session.
        code, out, err = self.crew("prune")
        self.assertEqual(code, 0, out + err)
        text = flat(out)
        self.assertIn("Safe to remove: none.", text)
        self.assertIn(f'other: its session "{TITLE}" waits for you: it proposed a session you have not started: '
                      f'"{PROPOSED}", {until}; take it up in the sidebar, and archive it only once nothing of it is left '
                      "open", text)
        self.assertNotIn("archive it first", text)
        assert_lines_fit(self, out)
        code, out, err = self.crew("prune", "--remove", "other")
        self.assertEqual(code, 1, out + err)
        self.assertIn("other is not removed: its session", flat(out))
        self.assertTrue(os.path.isdir(self.other))

    def test_a_proposal_started_from_its_card_waits_no_more(self):
        self.proposing()
        # The person clicked the card: the app's record of the session it started names the proposal.
        self.record(OTHER, "cli-started", PROPOSED, self.main, spawnedFrom={"sessionId": PARKED, "taskId": TASK})
        other = self.model()["other"]
        self.assertEqual((other["group"], other["sessions"][0]["waits"]), ("idle", []))
        text = flat(self.crew("prune")[1])
        self.assertIn(f'other: its session "{TITLE}" is offline in Claude Desktop\'s sidebar, not archived: reopened '
                      "after a removal, it would find its folder gone, so archive it first", text)
        # Started by the person's words in the session itself, which then calls start_session with the proposal's id.
        os.remove(os.path.join(self.desktop, "account-1", "organization-1", OTHER + ".json"))
        self.assertEqual(self.model()["other"]["reason"], "attention")
        self.session_transcript("cli-parked", [person("build #202", self.made - 600)]
                                + proposal("toolu_1", PROPOSED, TASK, self.made)
                                + [person("start it", self.made + 120),
                                   used("toolu_2", "mcp__ccd_session__start_session", {"proposal_id": TASK}, self.made + 130),
                                   answer("toolu_2", "Started.", self.made + 131), said("It runs now.", self.made + 140)])
        self.assertEqual(self.model()["other"]["group"], "idle")

    def test_a_dismissed_proposal_waits_no_more(self):
        self.proposing()
        self.record(PARKED, "cli-parked", TITLE, self.other, resolvedBackgroundTaskSuggestions={TASK: "dismissed"})
        self.assertEqual(self.model()["other"]["group"], "idle")
        self.record(PARKED, "cli-parked", TITLE, self.other)
        self.session_transcript("cli-parked", proposal("toolu_1", PROPOSED, TASK, self.made)
                                + [used("toolu_2", "mcp__ccd_session__dismiss_task", {"task_id": TASK}, self.made + 30),
                                   answer("toolu_2", "Withdrawn.", self.made + 31), said("Withdrawn.", self.made + 40)])
        self.assertEqual(self.model()["other"]["group"], "idle")

    def test_unread_in_the_sidebar_and_a_last_message_that_asks(self):
        self.record(PARKED, "cli-parked", TITLE, self.other)
        self.session_transcript("cli-parked", [person("go", self.made), said("Done.\n\nShall I push it?", self.made + 60)])
        leveldb = crew_waits.storage_folder(self.desktop)
        os.makedirs(leveldb)
        log_file(os.path.join(leveldb, "000003.log"), 5, [(storage_key("epitaxy-unread-v1"), unread_value([PARKED]))])
        other = self.model()["other"]
        self.assertEqual([w["kind"] for w in other["sessions"][0]["waits"]], ["question", "unread"])
        text = flat(self.crew()[1])
        self.assertIn("other: a session waits for you: its last message asks you and unread in the sidebar", text)
        self.assertIn('waits for you: its last message asks: "Shall I push it?" waits for you: unread in Claude '
                      "Desktop's sidebar", text)
        # The person answered: the question goes, the mark stays until the app clears it.
        self.session_transcript("cli-parked", [person("go", self.made), said("Done.\n\nShall I push it?", self.made + 60),
                                               person("yes", self.made + 90), said("Pushed.", self.made + 120)])
        self.assertEqual([w["kind"] for w in self.model()["other"]["sessions"][0]["waits"]], ["unread"])
        log_file(os.path.join(leveldb, "000004.log"), 6, [(storage_key("epitaxy-unread-v1"), unread_value([]))])
        self.assertEqual(self.model()["other"]["group"], "idle")
        # crew.desktop false reads nothing of the app, its marks included.
        log_file(os.path.join(leveldb, "000005.log"), 7, [(storage_key("epitaxy-unread-v1"), unread_value([PARKED]))])
        self.assertEqual(self.model()["other"]["group"], "waits")
        self.configure({"desktop": False})
        self.assertEqual(self.model()["other"]["sessions"], [])

    def test_the_apps_summary_says_it_is_blocked_on_the_person(self):
        blocked = {"postTurnSummary": {"status_category": "blocked", "needs_action": "update the BIOS and run the check"},
                   "postTurnSummaryFor": "u-2", "lastAssistantUuid": "u-2"}
        self.record(PARKED, "cli-parked", TITLE, self.other, **blocked)
        self.session_transcript("cli-parked", [person("go", self.made), said("Done here; the BIOS is yours.", self.made + 60)])
        other = self.model()["other"]
        self.assertEqual((other["group"], other["reason"]), ("waits", "attention"))
        text = flat(self.crew()[1])
        self.assertIn("other: a session waits for you: Claude Desktop's summary of its last turn says so", text)
        self.assertIn('waits for you: Claude Desktop\'s summary of its last turn says it is blocked on you: "update the '
                      'BIOS and run the check"', text)
        text = flat(self.crew("prune")[1])
        self.assertIn(f'other: its session "{TITLE}" waits for you: Claude Desktop\'s summary of its last turn says it is '
                      'blocked on you: "update the BIOS and run the check"; take it up in the sidebar', text)
        # A summary of an earlier turn than the last says nothing.
        self.record(PARKED, "cli-parked", TITLE, self.other, **dict(blocked, lastAssistantUuid="u-3"))
        self.assertEqual(self.model()["other"]["group"], "idle")

    def test_a_transcript_kept_in_another_folders_project_folder_is_read(self):
        # The session works in "other", but its transcript lies in the project folder of the folder it started in.
        self.record(PARKED, "cli-parked", TITLE, self.other)
        self.session_transcript("cli-parked", proposal("toolu_1", PROPOSED, TASK, self.made)
                                + [said("I proposed a session for it.", self.made + 60)], folder=self.main)
        other = self.model()["other"]
        self.assertEqual([wait["kind"] for wait in other["sessions"][0]["waits"]], ["proposal"])
        # Nowhere at all: the app's marks still count, and nothing else is said.
        os.remove(os.path.join(common.project_folder(self.main), "cli-parked.jsonl"))
        self.assertEqual(self.model()["other"]["group"], "idle")

    def test_a_sessions_start_names_the_sessions_that_wait(self):
        self.proposing()
        config = common.load_config(self.repo)
        line = crew.waiting_line(self.repo, config)
        self.assertEqual(line, f'bowline: 1 session of this repository waits for the person, though git may show nothing '
                               f'open in them: "{TITLE}" in .claude/worktrees/other (it proposed a session the person has '
                               "not started). Tell the person when it fits, and never archive such a session or remove its "
                               "worktree before the person has taken it up; `bowline crew` says why each one waits, and "
                               "`bowline crew prune` keeps their worktrees.")
        self.assertIsNone(crew.waiting_line(self.repo, config, own="cli-parked"))       # the session that starts
        # Through the hook at a session's start, before the line about other sessions.
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "doctor", "--brief"],
                                input=json.dumps({"session_id": "cli-new", "hook_event_name": "SessionStart",
                                                  "source": "startup"}),
                                cwd=self.repo, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(line, result.stdout)
        # A question the hook after a reply recorded, and the app's unread mark, without the transcript: past its time,
        # the start reads no transcript the last look did not keep.
        os.remove(crew.transcripts_path(self.repo))
        self.assertEqual(crew.waiting_now(self.repo, config, read_seconds=0), [])
        leveldb = crew_waits.storage_folder(self.desktop)
        os.makedirs(leveldb)
        log_file(os.path.join(leveldb, "000003.log"), 5, [(storage_key("epitaxy-unread-v1"), unread_value([PARKED]))])
        write(crew.asks_path(self.repo), json.dumps({"asks": [{"worktree": self.other, "session": "cli-parked",
                                                              "words": "Push it?", "seconds": self.now, "by": "reply"}]}))
        self.assertEqual(crew.waiting_now(self.repo, config, read_seconds=0),
                         [{"name": TITLE, "where": ".claude/worktrees/other", "why": ["asks", "unread"]}])

    def test_a_summary_that_several_sessions_share_is_said_once(self):
        # On 2026-12-08 four sessions ended with the same summary; the look said it under each of their worktrees.
        def blocked(words):
            return {"postTurnSummary": {"status_category": "blocked", "needs_action": words},
                    "postTurnSummaryFor": "u-2", "lastAssistantUuid": "u-2"}
        self.record(PARKED, "cli-parked", TITLE, self.other, **blocked("waiting on you: #94, #85 and #95 v2."))
        self.record(OTHER, "cli-done", "#129: the status-tick tests", self.main, **blocked("waiting on you:  #94, #85 and #95 v2."))
        code, out, err = self.crew("--json")
        self.assertEqual(code, 0, out + err)
        model = json.loads(out)
        self.assertEqual([(entry["words"], sorted(s["name"] for s in entry["sessions"])) for entry in model["repeated"]],
                         [("waiting on you: #94, #85 and #95 v2", sorted([TITLE, "#129: the status-tick tests"]))])
        code, out, err = self.crew()
        self.assertEqual(code, 0, out + err)
        text = flat(out)
        self.assertEqual(text.count("#95 v2"), 1, out)
        self.assertIn('ACROSS THE WORKTREES Claude Desktop\'s summary of the last turn of 2 sessions says, in the same words, '
                      'that each is blocked on you: "waiting on you: #94, #85 and #95 v2". The sessions: ', text)
        self.assertIn(f'"{TITLE}" in other', text)
        self.assertEqual(text.count("waits for you: Claude Desktop's summary of its last turn says it is blocked on you, "
                                    "in the same words as 1 other session (under ACROSS THE WORKTREES)"), 2)
        assert_lines_fit(self, out)
        # Each worktree stays under WAITS FOR YOU, and prune gives each its reason whole.
        self.assertEqual(self.model()["other"]["group"], "waits")
        text = flat(self.crew("prune")[1])
        self.assertIn(f'other: its session "{TITLE}" waits for you: Claude Desktop\'s summary of its last turn says it is '
                      'blocked on you: "waiting on you: #94, #85 and #95 v2."', text)
        # Other words are said under the session, as before.
        self.record(OTHER, "cli-done", "#129: the status-tick tests", self.main, **blocked("waiting for you: #93 and #94"))
        code, out, err = self.crew()
        self.assertEqual(flat(out).count("#95 v2"), 1)
        self.assertNotIn("in the same words", flat(out))
        self.assertEqual(json.loads(self.crew("--json")[1])["repeated"], [])

    def test_the_apps_records_are_read_in_one_order_on_every_system(self):
        # Windows lists a folder sorted by name; macOS and Linux in the order the disk keeps, which once put two
        # sessions whose worktree is gone in the other order on macOS only.
        self.record(OTHER, "cli-done", "#129: the status-tick tests", self.other)
        self.record(PARKED, "cli-parked", TITLE, self.other)
        with mock.patch.object(crew, "os", BackwardsOs()):
            self.assertEqual([record["desktop"] for record in crew.desktop_sessions({})], [PARKED, OTHER])

    def test_a_session_whose_worktree_is_gone_is_not_told_to_be_archived_while_it_waits(self):
        removed = os.path.join(self.repo, ".claude", "worktrees", "removed")
        self.record(PARKED, "cli-parked", TITLE, removed)
        self.record(OTHER, "cli-done", "#129: the status-tick tests", os.path.join(self.repo, ".claude", "worktrees", "old"))
        self.session_transcript("cli-parked", proposal("toolu_1", PROPOSED, TASK, self.made)
                                + [said("I proposed a session for it.", self.made + 60)], folder=removed)
        code, out, err = self.crew()
        self.assertEqual(code, 0, out + err)
        text = flat(out)
        self.assertIn('2 sessions whose worktree is gone or being removed: "#202: container upgrade steps for Controller '
                      'and Aggregator" (.claude/worktrees/removed); "#129: the status-tick tests" (.claude/worktrees/old). '
                      'Reopened, each finds its folder missing; archive "#129: the status-tick tests" in the sidebar. '
                      f'"{TITLE}" waits for you: it proposed a session you have not started: "{PROPOSED}"', text)
        self.assertIn("Take it up first, in a session that has the work, and archive it only after.", text)
        assert_lines_fit(self, out)

    def test_a_session_at_work_is_not_asked_and_transcripts_can_be_left_unread(self):
        self.proposing()
        self.agents({"sessionId": "cli-parked", "cwd": self.other, "kind": "interactive", "pid": None, "status": "busy",
                     "name": TITLE})
        other = self.model()["other"]
        self.assertEqual((other["group"], other["sessions"][0]["waits"]), ("work", []))
        self.agents({"sessionId": "cli-parked", "cwd": self.other, "kind": "interactive", "pid": None, "status": "idle",
                     "name": TITLE})
        self.assertEqual(self.model()["other"]["reason"], "attention")
        # The facts of each transcript are kept for the next look, in the repository's git folder.
        with open(crew.transcripts_path(self.repo), encoding="utf-8") as handle:
            kept = json.load(handle)
        self.assertEqual(kept["version"], crew_waits.FACTS_VERSION)
        self.assertEqual([p["task"] for f in kept["files"].values() for p in f["facts"]["proposals"]], [TASK])
        self.configure({"waitsFromTranscripts": False})
        self.assertEqual(self.model()["other"]["group"], "idle")


if __name__ == "__main__":
    unittest.main()
