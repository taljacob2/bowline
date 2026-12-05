"""Plays, in real Claude Code sessions, when a session's id changes and whether the crew keeps what a session held.

    python -I evals/session_ids.py                 say what it would do, and start nothing
    python -I evals/session_ids.py --run           do it, and say for each check whether it held
    python -I evals/session_ids.py --run --keep    the same, and keep the scratch folder with the hooks' log

bowline's crew tells the sessions of one folder apart by the id Claude Code gives a session (CLAUDE_CODE_SESSION_ID
for a command, session_id for a hook), so it matters when that id changes while a conversation goes on. On
2026-12-04 this was found by hand: --resume and /compact keep the id, --fork-session and /clear give a new one, and
/clear made the session's own claims another session's. This script plays the same again, so that a later Claude Code
can be checked against it.

It makes a scratch git repository in the temporary folder and starts one headless Claude Code process in it
(`claude -p` with stream-json input, so that one process takes several messages), with this repository's plugin/
loaded by --plugin-dir, the person's own settings left out (--setting-sources project,local) so that an installed
bowline does not run beside it, and a second hook, from --settings, that writes down what every SessionStart and
SessionEnd hook is given. Between two messages it runs `bowline crew` itself, with CLAUDE_CODE_SESSION_ID set to the
id the process holds then, as a tool of that session would have it; that a tool does see that id was checked by hand
the same day. Each message to the model asks for one word. Then it resumes the session in a second process, and forks
it in a third.

What it costs: three short sessions on the person's account, on the model --model names (haiku unless told
otherwise), each capped by --max-budget-usd (0.50 dollars unless told otherwise); a run on 2026-12-05 cost less than
a cent in all, and the script prints what its run cost. What it writes outside the scratch folder: Claude Code's transcripts of those sessions, in its project
folder for the scratch path, and the link bowline keeps after the /clear, in <Claude config>/bowline/crew/cleared.json,
which expires after 30 days. Run it only with the person's word. CI does not run it.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN = os.path.join(ROOT, "plugin")
BOWLINE = os.path.join(PLUGIN, "scripts", "bowline.py")

LOG_HOOK = '''import json, os, sys
data = json.load(sys.stdin)
row = {"event": data.get("hook_event_name"), "session": data.get("session_id"), "source": data.get("source"),
       "reason": data.get("reason"), "env_session": os.environ.get("CLAUDE_CODE_SESSION_ID"),
       "claude_pid": os.environ.get("CLAUDE_PID")}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hooks.jsonl"), "a", encoding="utf-8") as out:
    out.write(json.dumps(row) + "\\n")
'''

ONE_WORD = "Reply with the single word OK."


class Process:
    """One headless Claude Code process that takes messages one at a time, each after the result of the one before."""

    def __init__(self, args, cwd):
        env = dict(os.environ)
        for name in ("CLAUDE_CODE_SESSION_ID", "CLAUDECODE", "CLAUDE_PID"):
            env.pop(name, None)                 # the process makes its own; one inherited from a caller would mislead
        self.env = env
        self.cwd = cwd
        self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, cwd=cwd)
        self.session = None
        self.cost = 0.0

    def send(self, text):
        line = json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n"
        self.proc.stdin.write(line.encode("utf-8"))
        self.proc.stdin.flush()
        while True:
            raw = self.proc.stdout.readline()
            if not raw:
                raise SystemExit(f"session_ids: Claude Code ended before it answered {text!r}.")
            data = json.loads(raw)
            if data.get("type") == "system" and data.get("subtype") == "init":
                self.session = data.get("session_id") or self.session
            if data.get("type") == "result":
                self.session = data.get("session_id") or self.session
                self.cost = data.get("total_cost_usd") or self.cost      # what this process spent so far
                return data

    def crew(self, *words):
        """`bowline crew` as a tool of this session would run it, with this session's id."""
        env = dict(self.env)
        env["CLAUDE_CODE_SESSION_ID"] = self.session
        done = subprocess.run([sys.executable, "-I", BOWLINE, "crew", *words], cwd=self.cwd, env=env,
                              capture_output=True, text=True, encoding="utf-8")
        return (done.stdout + done.stderr).strip()

    def close(self):
        self.proc.stdin.close()
        self.proc.wait()


def claude_args(claude, folder, options, extra=()):
    return [claude, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--model", options.model, "--setting-sources", "project,local",
            "--settings", os.path.join(folder, "settings.json"), "--plugin-dir", PLUGIN,
            "--permission-prompts", "none", "--max-budget-usd", str(options.max_budget_usd), *extra]


def scratch(folder):
    """The scratch repository, the hook that writes down what Claude Code gives a session's start and end, and the
    settings that load it."""
    repo = os.path.join(folder, "repo")
    os.makedirs(repo)
    with open(os.path.join(repo, "README.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("# A scratch repository\n")
    for words in (["init", "-q"], ["add", "README.md"],
                  ["-c", "user.name=scratch", "-c", "user.email=scratch@example.invalid", "commit", "-q", "-m", "start"]):
        subprocess.run(["git", "-C", repo, *words], check=True)
    hook = os.path.join(folder, "log_hook.py")
    with open(hook, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(LOG_HOOK)
    command = [{"hooks": [{"type": "command", "command": sys.executable, "args": ["-I", hook]}]}]
    with open(os.path.join(folder, "settings.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"hooks": {"SessionStart": command, "SessionEnd": command}}, handle, indent=1)
    return repo


def hooks_said(folder):
    try:
        with open(os.path.join(folder, "hooks.jsonl"), encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]
    except OSError:
        return []


def play(claude, folder, options):
    """Plays the steps and returns [(check, held, what was seen)]."""
    repo = scratch(folder)
    checks = []

    def check(name, held, seen):
        checks.append((name, bool(held), seen))
        print(f"{'held  ' if held else 'FAILED'}  {name}\n        {seen}")

    first = Process(claude_args(claude, folder, options), repo)
    first.send(ONE_WORD)
    before = first.session
    print(f"session_ids: the session started as {before}.")
    first.crew("claim", "file:README.md", "--why", "before the clear")
    first.crew("say", "the README, before the clear")
    first.send("/clear")
    cleared = first.session
    check("/clear gives the conversation a new id", cleared and cleared != before, f"{before} -> {cleared}")
    log = hooks_said(folder)
    end = next((r for r in log if r["event"] == "SessionEnd" and r["session"] == before and r["reason"] == "clear"), None)
    start = next((r for r in log if r["event"] == "SessionStart" and r["session"] == cleared and r["source"] == "clear"), None)
    check("the hooks see the old id end with reason clear and the new one start with source clear, in one process",
          end and start and end["claude_pid"] and end["claude_pid"] == start["claude_pid"]
          and start["env_session"] == cleared,
          f"end: {end}; start: {start}")
    out = first.crew("claim", "file:README.md", "--why", "after the clear")
    check("after the clear the claim is still this session's", "was already this session's" in out, out)
    out = first.crew("say")
    check("after the clear the status is still this session's", "the README, before the clear" in out, out)
    out = first.crew("release", "--all")
    check("after the clear release --all gives the claim back", "given back: file:README.md." in out, out)
    first.send("/compact")
    check("/compact keeps the id", first.session == cleared, f"{cleared} -> {first.session}")
    first.close()

    second = Process(claude_args(claude, folder, options, ["--resume", cleared]), repo)
    second.send(ONE_WORD)
    check("--resume keeps the id", second.session == cleared, f"{cleared} -> {second.session}")
    second.close()

    third = Process(claude_args(claude, folder, options, ["--resume", cleared, "--fork-session"]), repo)
    third.send(ONE_WORD)
    check("--fork-session gives a new id", third.session and third.session != cleared, f"{cleared} -> {third.session}")
    third.close()
    print(f"session_ids: the three sessions cost {first.cost + second.cost + third.cost:.4f} dollars, as Claude Code "
          "counted it.")
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plays when a Claude Code session's id changes, and whether the crew keeps what a session held.")
    parser.add_argument("--run", action="store_true", help="start the sessions; without it, nothing starts")
    parser.add_argument("--keep", action="store_true", help="keep the scratch folder, with the hooks' log")
    parser.add_argument("--model", default="haiku", help="the model of the three sessions (default: haiku)")
    parser.add_argument("--max-budget-usd", type=float, default=0.5, help="the cap of each session (default: 0.5)")
    options = parser.parse_args(argv)
    claude = shutil.which("claude")
    if not options.run:
        print("session_ids: this would start three short headless Claude Code sessions on your account "
              f"(model {options.model}, at most {options.max_budget_usd} dollars each), in a scratch repository in "
              "the temporary folder, with this repository's plugin/ loaded and your own settings left out, and "
              "check when a session's id changes and whether the crew keeps what a session held across /clear. "
              "It starts nothing without --run.")
        if not claude:
            print("session_ids: no `claude` on the search path; --run needs one.")
        return 0
    if not claude:
        print("session_ids: no `claude` on the search path.", file=sys.stderr)
        return 2
    folder = tempfile.mkdtemp(prefix="bowline-session-ids-")
    try:
        checks = play(claude, folder, options)
    finally:
        if options.keep:
            print(f"session_ids: kept {folder}; remove it when you are done.")
        else:
            shutil.rmtree(folder, ignore_errors=True)
    failed = [name for name, held, _ in checks if not held]
    print(f"session_ids: {len(checks) - len(failed)} of {len(checks)} checks held." +
          (" Failed: " + "; ".join(failed) + "." if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
