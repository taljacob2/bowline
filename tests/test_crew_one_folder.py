"""Sessions that share one folder, on a scratch repository with an origin. Several Claude Code sessions can work in one
checkout, as thirteen once did in a repository's main checkout: what each says of itself, the claims it takes and its
place in the push queue are its own, told apart by the session id Claude Code gives every command
(CLAUDE_CODE_SESSION_ID) and every hook (session_id). An entry that names no session belongs to its whole folder, as
every entry did before, and so does everything to a caller outside a session. A claim of a session that has ended is
never dropped, and falls to its folder: another session there may take it, or give it back by name."""

import json
import os
import subprocess
import sys
import unittest

from support import SCRIPTS, ScratchRepo, git, write

import crew  # noqa: E402 - support puts the scripts on the path

FAKE_CLAUDE = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_claude.py")]
A, B = "aaaaaaaa-1111-4111-8111-111111111111", "bbbbbbbb-2222-4222-8222-222222222222"


def flat(text):
    return " ".join(text.split())


class OneFolderCase(ScratchRepo):
    def setUp(self):
        super().setUp()
        self.agents_file = os.path.join(self.root, "agents.json")
        os.environ["FAKE_CLAUDE_AGENTS"] = self.agents_file
        write(os.path.join(self.repo, ".claude", "bowline.json"),
              json.dumps({"crew": {"claude": FAKE_CLAUDE, "sayChars": 200}}) + "\n")
        git(self.repo, "add", ".claude/bowline.json")
        git(self.repo, "commit", "-q", "-m", "the crew's settings")
        bare = os.path.join(self.root, "origin.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
        git(self.repo, "remote", "add", "origin", bare)
        git(self.repo, "push", "-q", "-u", "origin", "main")
        self.listed(A, B)

    def listed(self, *sessions, busy=()):
        """Claude Code's list of sessions, as the stand-in prints it: each in the main checkout."""
        names = {A: "the first session", B: "the second session"}
        write(self.agents_file, json.dumps([{"sessionId": s, "cwd": os.path.realpath(self.repo), "kind": "interactive",
                                             "name": names.get(s, s), "status": "busy" if s in busy else "idle"}
                                            for s in sessions]) + "\n")

    def crew(self, *args, session=None, cwd=None):
        env = dict(os.environ)
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        if session:
            env["CLAUDE_CODE_SESSION_ID"] = session
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "crew", *args],
                                cwd=cwd or self.repo, capture_output=True, text=True, encoding="utf-8", env=env)
        return result.returncode, result.stdout, result.stderr

    def hook(self, action, command, session, stdin=None):
        payload = stdin or json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Bash", "session_id": session,
                                       "tool_input": {"command": command}, "cwd": self.repo})
        env = dict(os.environ)
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "crew", action, "--hook"],
                                input=payload, cwd=self.root, capture_output=True, text=True, encoding="utf-8", env=env)
        return result.returncode, result.stdout

    def model(self):
        code, out, err = self.crew("--json")
        self.assertEqual(code, 0, out + err)
        return json.loads(out)

    def main_item(self, model):
        return next(item for item in model["worktrees"] if item["main"])

    def state(self, name):
        with open(os.path.join(self.repo, ".git", "bowline", "crew", name), encoding="utf-8") as handle:
            return json.load(handle)


class SayTests(OneFolderCase):
    def test_each_session_says_its_own_and_clears_only_its_own(self):
        self.assertEqual(self.crew("say", "A: the parser.", session=A)[0], 0)
        self.assertEqual(self.crew("say", "B: the docs.", session=B)[0], 0)
        self.assertEqual(sorted(entry["words"] for entry in crew.load_said(self.repo)), ["A: the parser.", "B: the docs."])
        self.crew("say", "A: the parser and its tests.", session=A)                # replaces A's alone
        self.assertEqual(sorted(entry["words"] for entry in crew.load_said(self.repo)),
                         ["A: the parser and its tests.", "B: the docs."])
        code, out, _ = self.crew("say", session=B)
        self.assertIn('this session said, at ', out)
        self.assertIn("B: the docs.", out)
        # The look puts each status under its own session's name.
        self.listed(A, B, busy=(A,))
        sessions = {s["id"]: s for s in self.main_item(self.model())["sessions"]}
        self.assertEqual(sessions[A]["said"]["words"], "A: the parser and its tests.")
        self.assertEqual(sessions[B]["said"]["words"], "B: the docs.")
        code, out, _ = self.crew()
        block = flat(out[out.index("AT WORK"):out.index("ACROSS THE WORKTREES")])
        self.assertLess(block.index('session "the first session"'), block.index('"A: the parser and its tests."'))
        self.assertLess(block.index('session "the second session"'), block.index('"B: the docs."'))
        self.assertLess(block.index('"A: the parser and its tests."'), block.index('session "the second session"'))
        # --clear takes back this session's words only.
        code, out, _ = self.crew("say", "--clear", session=B)
        self.assertIn("taken back; this session says nothing now", out)
        self.assertEqual([entry["words"] for entry in crew.load_said(self.repo)], ["A: the parser and its tests."])
        code, out, _ = self.crew("say", "--clear", session=B)
        self.assertIn("this session had said nothing", out)

    def test_a_session_that_ended_says_nothing_and_its_words_are_dropped(self):
        self.crew("say", "A: done, 1a2b3c4.", session=A)
        self.listed(B)                                                              # A has ended
        item = self.main_item(self.model())                                         # and the look asked claude now
        self.assertEqual(item["said"], [])
        self.assertNotIn("said", next(s for s in item["sessions"] if s["id"] == B))
        self.crew("say", "B: the docs.", session=B)                                 # the next say drops A's words
        self.assertEqual([entry["words"] for entry in crew.load_said(self.repo)], ["B: the docs."])

    def test_words_that_name_no_session_belong_to_the_folder(self):
        os.makedirs(os.path.join(self.repo, ".git", "bowline", "crew"), exist_ok=True)
        crew.write_json(os.path.join(self.repo, ".git", "bowline", "crew", "said.json"),
                        {"said": [{"worktree": self.repo, "words": "Written by an older bowline.", "at": crew.now_stamp()}]})
        item = self.main_item(self.model())
        self.assertEqual([spoke["words"] for spoke in item["said"]], ["Written by an older bowline."])
        code, out, _ = self.crew("say", session=A)                                  # any session of the folder reads it
        self.assertIn("Written by an older bowline.", out)
        self.crew("say", "From a terminal.")                                        # outside a session: replaces it
        self.crew("say", "A: mine.", session=A)                                     # a session replaces it in turn
        self.assertEqual([entry["words"] for entry in crew.load_said(self.repo)], ["A: mine."])
        self.crew("say", "From a terminal again.")                                  # never a session's words
        self.assertEqual(sorted(entry["words"] for entry in crew.load_said(self.repo)), ["A: mine.", "From a terminal again."])


class ClaimTests(OneFolderCase):
    def test_a_second_session_in_the_folder_is_refused_and_named(self):
        code, out, _ = self.crew("claim", "file:src/parser.py", "--why", "lines 1 to 40", session=A)
        self.assertEqual(code, 0, out)
        self.assertIn("file:src/parser.py is this session's", out)
        code, out, _ = self.crew("claim", "file:src/parser.py", session=B)
        self.assertEqual(code, 1, out)
        self.assertIn('is taken by another session in this worktree, "the first session" (session aaaaaaaa)', flat(out))
        self.assertIn("lines 1 to 40", out)
        code, out, _ = self.crew("claim", "file:src/parser.py", "--why", "lines 1 to 60", session=A)
        self.assertEqual(code, 0, out)
        self.assertIn("was already this session's", out)
        self.assertEqual([c["why"] for c in crew.load_claims(self.repo)], ["lines 1 to 60"])

    def test_release_gives_back_only_this_sessions_claims(self):
        self.crew("claim", "note:1", session=A)
        self.crew("claim", "note:2", session=A)
        self.crew("claim", "note:3", session=B)
        code, out, _ = self.crew("release", "--all", session=B)
        self.assertIn("given back: note:3", out)
        self.assertIn("left the claims of other sessions in this worktree: note:1, note:2", flat(out))
        self.assertEqual(sorted(c["key"] for c in crew.load_claims(self.repo)), ["note:1", "note:2"])
        code, out, _ = self.crew("release", "note:1", session=B)
        self.assertIn('note:1 is held by another session in this worktree, "the first session" (session aaaaaaaa), not '
                      "by this one; it was left", flat(out))
        self.assertEqual(len(crew.load_claims(self.repo)), 2)
        code, out, _ = self.crew("release", "--all")                                # a person's terminal: the folder's
        self.assertIn("given back: note:1, note:2", out)
        self.assertEqual(crew.load_claims(self.repo), [])

    def test_a_claim_of_a_session_that_ended_falls_to_its_folder(self):
        self.crew("claim", "roadmap:7", "--why", "the log viewer", session=A)
        self.crew("claim", "note:4", session=A)
        self.listed(B)                                                              # A has ended
        code, out, _ = self.crew("claim", "roadmap:7", "--why", "taken up again", session=B)
        self.assertEqual(code, 0, out)
        self.assertIn("was held by session aaaaaaaa in this worktree, which is no longer open; it is this session's now",
                      flat(out))
        held = {c["key"]: c for c in crew.load_claims(self.repo)}
        self.assertEqual((held["roadmap:7"]["session"], held["roadmap:7"]["why"]), (B, "taken up again"))
        code, out, _ = self.crew("release", "--all", session=B)                     # --all leaves A's other claim
        self.assertEqual([c["key"] for c in crew.load_claims(self.repo)], ["note:4"])
        code, out, _ = self.crew("release", "note:4", session=B)                    # named, it is given back
        self.assertIn("given back: note:4", out)
        self.assertIn("note:4 was held by session aaaaaaaa in this worktree, which is no longer open", flat(out))
        self.assertEqual(crew.load_claims(self.repo), [])

    def test_a_claim_that_names_no_session_belongs_to_the_folder(self):
        os.makedirs(os.path.join(self.repo, ".git", "bowline", "crew"), exist_ok=True)
        crew.write_json(os.path.join(self.repo, ".git", "bowline", "crew", "claims.json"),
                        {"claims": [{"key": "note:9", "worktree": self.repo, "why": "older", "since": crew.now_stamp()}]})
        code, out, _ = self.crew("claim", "note:9", session=B)
        self.assertEqual(code, 0, out)
        self.assertIn("note:9 was already this session's", out)
        self.assertEqual(crew.load_claims(self.repo)[0]["session"], B)              # it names its session from now on
        code, out, _ = self.crew("claim", "note:9", session=A)
        self.assertEqual(code, 1, out)

    def test_a_worktree_whose_claim_another_session_holds_is_not_safe_to_remove(self):
        git(self.repo, "worktree", "add", "-q", "-b", "side", os.path.join(".claude", "worktrees", "side"))
        side = os.path.join(self.repo, ".claude", "worktrees", "side")
        self.crew("claim", "file:src/x.py", session=A, cwd=side)
        self.listed(B)                                                              # its session has ended, and
        code, out, _ = self.crew("prune", session=B)                                # still the claim keeps the worktree
        self.assertIn("it holds the claim file:src/x.py", flat(out))
        self.assertNotIn("side: safe", flat(out))


class QueueTests(OneFolderCase):
    def test_each_session_has_its_own_place_and_leaves_only_its_own(self):
        code, out, _ = self.crew("queue", "join", "--why", "the parser", session=A)
        self.assertIn("the main checkout (this session) has place 1", flat(out))
        code, out, _ = self.crew("queue", "join", "--why", "the docs", session=B)
        self.assertIn("has place 2", out)
        self.assertIn(f"is ahead of you in this same folder: {crew.SAME_FOLDER}", flat(out))
        self.assertEqual([(p["session"], p["why"]) for p in self.state("queue.json")["queue"]],
                         [(A, "the parser"), (B, "the docs")])
        code, out, _ = self.crew("queue", session=B)
        self.assertIn('1. the main checkout, "the first session" (session aaaaaaaa), since', flat(out))
        self.assertIn('2. the main checkout, "the second session" (session bbbbbbbb) (this one), since', flat(out))
        self.assertIn(f"shares this working tree with the main checkout, \"the first session\" (session aaaaaaaa): "
                      f"{crew.SAME_FOLDER}", flat(out))
        code, out, _ = self.crew("queue", "leave", session=B)
        self.assertIn("left the push queue", out)
        self.assertEqual([p["session"] for p in self.state("queue.json")["queue"]], [A])

    def test_a_push_gives_up_this_sessions_place_and_names_the_other(self):
        self.crew("queue", "join", session=A)
        self.crew("queue", "join", session=B)
        write(os.path.join(self.repo, "a.txt"), "a\n")
        git(self.repo, "add", "a.txt")
        git(self.repo, "commit", "-q", "-m", "A's work")
        git(self.repo, "push", "-q", "origin", "HEAD:main")
        code, out = self.hook("after-push", "git push -q origin HEAD:main", A)
        said = flat(json.loads(out)["hookSpecificOutput"]["additionalContext"])
        self.assertIn("This session's place in the push queue is given up", said)
        self.assertIn('"the second session" (session bbbbbbbb) shares this working tree and keeps its place', said)
        self.assertEqual([p["session"] for p in self.state("queue.json")["queue"]], [B])


class RunTests(unittest.TestCase):
    def test_two_sessions_in_one_folder_running_heavy_checks_take_two_slots(self):
        tree = {"path": "/repo", "name": "repo", "main": True}
        by_tree = {crew.same("/repo"): [{"pid": 10, "id": A}, {"pid": 20, "id": B}]}
        snapshot = [{"pid": 10, "ppid": 1}, {"pid": 11, "ppid": 10}, {"pid": 20, "ppid": 1}, {"pid": 21, "ppid": 20},
                    {"pid": 30, "ppid": 1}]
        busy = [{"pid": 11}, {"pid": 21}]
        found = {11: tree, 21: tree, 30: tree}
        self.assertEqual(crew.heavy_owners(busy, snapshot, found, by_tree), 2)
        self.assertFalse(crew.room_for(False, 2, [], crew.heavy_owners(busy, snapshot, found, by_tree)))
        # One session's two heavy processes are one check; a heavy process no session started is its worktree's.
        self.assertEqual(crew.heavy_owners([{"pid": 11}, {"pid": 11}], snapshot, found, by_tree), 1)
        self.assertEqual(crew.heavy_owners([{"pid": 11}, {"pid": 30}], snapshot, found, by_tree), 2)


class EditTests(OneFolderCase):
    def before_edit(self, session):
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": session,
                              "tool_input": {"file_path": os.path.join(self.repo, "src", "parser.py")}, "cwd": self.repo})
        return self.hook("before-edit", None, session, stdin=payload)

    def test_a_file_another_session_of_the_folder_claimed_is_warned_about(self):
        self.crew("claim", "file:src/parser.py", "--why", "lines 1 to 40", session=A)
        self.model()                                    # a look keeps the list of sessions the hook names them from
        code, out = self.before_edit(B)
        self.assertEqual(code, 0)
        words = flat(json.loads(out)["hookSpecificOutput"]["additionalContext"])
        self.assertIn('src/parser.py is claimed by another session in this same folder: "the first session" '
                      "(session aaaaaaaa)", words)
        self.assertIn("lines 1 to 40", words)
        self.assertIn("share one working tree", words)
        self.assertEqual(self.before_edit(B)[1], "")                                # once per session and file
        self.assertEqual(self.before_edit(A)[1], "")                                # never to the one that holds it
        code, out, _ = self.crew("before-edit", "--file", "src/parser.py", session=B)
        self.assertIn("is claimed by another session in this same folder", flat(out))
        code, out, _ = self.crew("before-edit", "--file", "src/parser.py")         # a person's terminal: the folder's
        self.assertIn("this repository has one worktree", out)


C, D = "cccccccc-3333-4333-8333-333333333333", "dddddddd-4444-4444-8444-444444444444"


class ClearTests(OneFolderCase):
    """/clear starts the conversation again under a new id in the same Claude Code process (CLAUDE_PID). The hook at
    the end of the old session and the one at the start of the new one pair up by the process id, whichever runs
    first, and the old id's claims, words and place in the queue become the new id's."""

    def clear_hook(self, event, session, pid, word="clear"):
        facts = {"hook_event_name": event, "session_id": session, "cwd": self.repo,
                 ("reason" if event == "SessionEnd" else "source"): word}
        env = dict(os.environ)
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        env.pop("CLAUDE_PID", None)
        if pid:
            env["CLAUDE_PID"] = str(pid)
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "crew", "after-clear", "--hook"],
                                input=json.dumps(facts), cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", env=env)
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)

    def clear(self, old, new, pid=4242, start_first=False):
        steps = [("SessionEnd", old), ("SessionStart", new)]
        for event, session in (reversed(steps) if start_first else steps):
            self.clear_hook(event, session, pid)

    def test_a_cleared_session_keeps_its_claims_words_place_and_drops_its_question(self):
        self.assertEqual(self.crew("claim", "file:src/parser.py", "--why", "the parser", session=A)[0], 0)
        self.crew("say", "A: the parser.", session=A)
        self.assertEqual(self.crew("queue", "join", "--why", "the parser", session=A)[0], 0)
        crew.write_json(os.path.join(self.repo, ".git", "bowline", "crew", "asks.json"),
                        {"asks": [{"worktree": self.repo, "session": A, "words": "Shall I push?", "seconds": 1.0e10,
                                   "by": "reply"}]})
        self.clear(A, C)
        self.listed(C, B)                                                           # Claude Code lists the new id
        self.assertEqual(crew.load_asks(self.repo), [])                              # a clear answers nothing
        code, out, _ = self.crew("claim", "file:src/parser.py", "--why", "the parser, again", session=C)
        self.assertEqual(code, 0, out)
        self.assertIn("was already this session's", out)
        self.assertEqual([c["session"] for c in self.state("claims.json")["claims"]], [C])
        code, out, _ = self.crew("claim", "file:src/parser.py", session=B)            # the other session is still refused
        self.assertEqual(code, 1, out)
        self.assertIn("session cccccccc", out)                                       # named by its new id
        sessions = {s["id"]: s for s in self.main_item(self.model())["sessions"]}
        self.assertEqual(sessions[C]["said"]["words"], "A: the parser.")
        code, out, _ = self.crew("queue", session=C)
        self.assertIn("1. the main checkout (this one)", out)
        self.assertEqual(len(self.state("queue.json")["queue"]), 1)
        code, out, _ = self.crew("release", "--all", session=C)
        self.assertIn("given back: file:src/parser.py.", out)
        self.assertNotIn("left the claims", out)

    def test_a_question_the_clear_left_is_taken_back_at_the_next_prompt(self):
        # The hook at a clear waits only two seconds for the repository's lock, as every hook does. When another session
        # holds it longer, the old id's question stays in the record, which the look shows as a question of the worktree
        # whenever claude cannot list the sessions; the new id's next prompt takes it back, reading it through the link
        # like every other entry.
        crew.write_json(os.path.join(self.repo, ".git", "bowline", "crew", "asks.json"),
                        {"asks": [{"worktree": self.repo, "session": A, "words": "Shall I push?", "seconds": 1.0e10,
                                   "by": "reply"}]})
        lock = os.path.join(self.repo, ".git", "bowline", "crew", "lock")
        write(lock, "")                                                              # another session is writing
        self.clear(A, C)
        self.assertEqual([entry["session"] for entry in crew.load_asks(self.repo)], [A])
        os.remove(lock)
        prompt = {"hook_event_name": "UserPromptSubmit", "session_id": C, "cwd": self.repo, "prompt": "go on"}
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "doctor.py"), "--pending", "--no-memory"],
                                input=json.dumps(prompt), cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", env=dict(os.environ))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(crew.load_asks(self.repo), [])

    def test_the_start_may_run_before_the_end_and_clears_chain(self):
        self.crew("claim", "note:17", session=A)
        self.clear(A, C, start_first=True)
        self.clear(C, D, pid=4343)
        self.assertEqual(crew.entry_session({"session": A}), D)                      # read in this process, from any repository
        self.listed(D, B)
        # The cleared conversation, resumed under its old id, acts as the session the clears made of it.
        self.assertEqual(self.crew("claim", "note:18", session=A)[0], 0)
        self.assertIn("was already this session's", self.crew("claim", "note:18", session=A)[1])
        self.assertIn("was already this session's", self.crew("claim", "note:18", session=D)[1])
        code, out, _ = self.crew("release", "--all", session=D)
        self.assertIn("given back: note:17, note:18.", out)

    def test_nothing_is_linked_across_processes_without_a_process_id_or_for_another_end(self):
        self.crew("claim", "note:17", session=A)
        self.clear_hook("SessionEnd", A, 4242)
        self.clear_hook("SessionStart", C, 4343)                                     # another process
        self.clear_hook("SessionEnd", A, None)
        self.clear_hook("SessionStart", C, None)                                     # no CLAUDE_PID
        self.clear_hook("SessionEnd", A, 4444, word="other")
        self.clear_hook("SessionStart", C, 4444, word="startup")                     # not a clear
        self.assertEqual(crew.entry_session({"session": A}), A)
        self.listed(C, B)
        code, out, _ = self.crew("claim", "note:17", session=C)                      # A is another session to C, one
        self.assertIn("was held by session aaaaaaaa in this worktree, which is no longer open", out)   # that ended
        # An end left waiting longer than a clear takes is not paired with a later start of the same process.
        with open(crew.clears_path(), encoding="utf-8") as handle:
            record = json.load(handle)
        for entry in record["pending"]:
            entry["seconds"] -= crew.CLEAR_PAIR_SECONDS + 1
        crew.write_json(crew.clears_path(), record)
        self.clear_hook("SessionStart", C, 4242)
        self.assertEqual(crew.entry_session({"session": A}), A)


E = "eeeeeeee-5555-4555-8555-555555555555"


class DesktopClearTests(OneFolderCase):
    """Claude Desktop clears a session in a new Claude Code process, whose hook at the start is given source "startup",
    so the hooks around /clear never pair. The app keeps the link itself: the new id's transcript begins with a record
    naming the id before the clear, "via" "clear", which the session reads of itself; and the app's record of the
    session lists the earlier ids as priorCliSessionIds, which every look reads. Observed on 2026-12-06."""

    def setUp(self):
        super().setUp()
        crew._APP_LINKS.clear()                                 # what this process read of the app, test by test
        self.addCleanup(crew._APP_LINKS.clear)

    def transcript(self, session, before=None, via="clear"):
        """A session's transcript in the scratch Claude configuration, beginning as the app begins a cleared one."""
        lines = ([{"type": "derived-from", "v": 1, "sessionId": session,
                   "sessions": [{"type": "claude_code_session", "id": before, "via": via}]}] if before else [])
        lines.append({"type": "queue-operation", "operation": "enqueue", "sessionId": session})
        path = os.path.join(crew.common.project_folder(self.repo), session + ".jsonl")
        write(path, "".join(json.dumps(line) + "\n" for line in lines))
        return path

    def app_record(self, present, prior, title):
        """The app's record of one of its sessions, where it keeps them on this system; support points it into the
        test's own folder."""
        if os.name == "nt":
            base = os.environ["APPDATA"]
        elif sys.platform == "darwin":
            base = os.path.join(self.root, "Library", "Application Support")
        else:
            base = os.environ["XDG_CONFIG_HOME"]
        write(os.path.join(base, "Claude", "claude-code-sessions", "account-1", "organization-1",
                           "local_99999999-8888-4777-8666-555555555555.json"),
              json.dumps({"sessionId": "local_99999999-8888-4777-8666-555555555555", "cliSessionId": present,
                          "lastAssistantCliSessionId": present, "priorCliSessionIds": prior, "cwd": self.repo,
                          "worktreePath": None, "title": title, "isArchived": False, "lastActivityAt": 1796526707581})
              + "\n")

    def prompt(self, session, transcript):
        facts = {"hook_event_name": "UserPromptSubmit", "session_id": session, "transcript_path": transcript,
                 "cwd": self.repo, "prompt": "go on"}
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "doctor.py"), "--pending", "--no-memory"],
                                input=json.dumps(facts), cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", env=dict(os.environ))
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def before_edit(self, session, transcript):
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": session,
                              "transcript_path": transcript, "cwd": self.repo,
                              "tool_input": {"file_path": os.path.join(self.repo, "src", "parser.py")}})
        return self.hook("before-edit", None, session, stdin=payload)

    def test_a_session_the_app_cleared_reads_its_earlier_id_from_its_transcript(self):
        self.assertEqual(self.crew("claim", "file:src/parser.py", "--why", "the parser", session=A)[0], 0)
        self.crew("say", "A: the parser.", session=A)
        self.assertEqual(self.crew("queue", "join", "--why", "the parser", session=A)[0], 0)
        crew.write_json(os.path.join(self.repo, ".git", "bowline", "crew", "asks.json"),
                        {"asks": [{"worktree": self.repo, "session": A, "words": "Shall I push?", "seconds": 1.0e10,
                                   "by": "reply"}]})
        self.transcript(A)
        cleared = self.transcript(C, before=A)                                       # the app's clear: no hook pairs
        self.listed(C, B)
        self.model()                                    # a look keeps the list of sessions the hooks read
        self.prompt(C, cleared)                                                      # the first prompt after the clear
        self.assertEqual(crew.load_asks(self.repo), [])                              # takes the old id's question back
        self.assertEqual(self.before_edit(C, cleared), (0, ""))                      # never warned of its own claim
        code, out, _ = self.crew("claim", "file:src/parser.py", "--why", "the parser, again", session=C)
        self.assertEqual(code, 0, out)
        self.assertIn("was already this session's", out)
        self.assertEqual([c["session"] for c in self.state("claims.json")["claims"]], [C])
        code, out, _ = self.crew("claim", "file:src/parser.py", session=B)            # the other session is still refused
        self.assertEqual(code, 1, out)
        self.assertIn("session cccccccc", out)
        self.assertIn("A: the parser.", self.crew("say", session=C)[1])
        self.assertIn("1. the main checkout (this one)", self.crew("queue", session=C)[1])
        code, out, _ = self.crew("release", "--all", session=C)
        self.assertIn("given back: file:src/parser.py.", out)
        self.assertNotIn("left the claims", out)

    def test_the_apps_record_links_the_earlier_ids_for_every_look(self):
        self.crew("claim", "note:17", "--why", "the trial", session=A)
        self.app_record(C, [A], "The trial session")                                 # C has no transcript here
        self.listed(C, B)
        code, out, _ = self.crew("claim", "note:17", session=B)                      # A is not an ended session to B
        self.assertEqual(code, 1, out)
        self.assertIn('is taken by another session in this worktree, "The trial session" (session cccccccc)', flat(out))
        code, out, _ = self.crew("claim", "note:17", "--why", "the trial, again", session=C)
        self.assertEqual(code, 0, out)
        self.assertIn("was already this session's", out)
        self.assertEqual(crew.entry_session({"session": A}), A)                      # nothing read of the app yet here
        crew.desktop_sessions({})
        self.assertEqual(crew.entry_session({"session": A}), C)                      # read in this process

    def test_clears_chain_and_only_a_clear_links(self):
        self.crew("claim", "note:17", session=A)
        self.transcript(A)
        self.transcript(C, before=A)
        latest = self.transcript(D, before=C)
        self.listed(D, B)
        code, out, _ = self.crew("claim", "note:17", session=D)
        self.assertEqual(code, 0, out)
        self.assertIn("was already this session's", out)
        self.assertEqual(crew.own_session(D, latest), D)
        self.assertEqual((crew.entry_session({"session": A}), crew.entry_session({"session": C})), (D, D))
        # A record "via" anything but "clear", such as the "launch" found in other transcripts, links nothing.
        crew._APP_LINKS.clear()
        self.transcript(E, before=B, via="launch")
        self.assertEqual(crew.own_session(E), E)
        self.assertEqual(crew.entry_session({"session": B}), B)
        # A transcript that does not begin as the app begins a cleared one, or that is missing, links nothing.
        write(os.path.join(crew.common.project_folder(self.repo), E + ".jsonl"), "not a record\n")
        self.assertEqual((crew.own_session(E), crew.cleared_from(os.path.join(self.root, "missing.jsonl"))), (E, None))
        self.assertEqual(crew._APP_LINKS, {})


if __name__ == "__main__":
    unittest.main()
