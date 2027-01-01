# Privacy

This page says what the bowline plugin reads, writes and sends, for anyone who installs it. It applies from bowline
0.6.2 on; what the crew reads and writes was added in 0.10.0, its check before an edit in 0.11.0, and the record of
the hooks' own time and the copies of plans and notes in 0.23.0, and what the crew reads to say which sessions wait
for you in 0.24.0; the same at a session's start, and what `bowline cost` reads, in 0.25.0; and the memory's backup
as a branch in the repository's own remote in 0.26.0.

## Who is behind bowline, and what they receive

bowline is an open-source Claude Code plugin by Tal Jacob, under the MIT licence. It runs no service, has no server and
collects no telemetry. Its author receives nothing from your use of it: no data, no usage counts and no error reports.

## What leaves your machine

Two features send data off your machine. Each one is off until you turn it on.

- **The memory backup.** Once you run `/bowline:memory-backup` with a git remote of your choosing, the plugin's hooks
  push Claude Code's memory folder for the repository to that remote with git, after every reply and when a session
  ends. Nothing is pushed before you set it up, and `memory status` shows where the backup goes. Use a private
  repository, because the memory can hold personal data (see below). The remote may also be the repository's own,
  with a branch that only the notes use (`--branch`): everyone who can read that repository can then read the notes,
  and the plans kept beside them, and a fetch brings that branch to every clone. `memory move` sends the backup to
  another place and leaves the old one as it was, so the notes stay there until you remove that branch or repository.
- **Autosplit.** When a repository turns `autosplit` on in its `.claude/bowline.json`, bowline starts a headless Claude
  Code session on your machine to prepare the split of a `CLAUDE.md` that outgrew the limits. That session works like
  any Claude Code session: it signs in as you, and what it reads of the repository goes to Anthropic. It never starts
  in a repository that has not turned it on.

Nothing else bowline does reaches the network.

## What bowline reads

- The repository's instruction files: its `CLAUDE.md` files, rules and skills.
- The staged lines of a commit, when the commit gate runs.
- Claude Code's memory folder for the repository.
- A private list of words never to commit, at `~/.claude/private/never-commit.txt`, when that file exists.
- For the crew, which helps several sessions work in one repository: the list of the processes on your machine with
  their command lines, the memory each one holds and the TCP ports they listen on, and how much of the machine's
  memory is free, when you or Claude run `bowline crew` or `bowline crew run`;
  the files of the repository's other worktrees that the repository names as numbered lists, and the names of the
  files each worktree changed; the list of Claude Code's sessions on your machine that `claude agents --json` gives,
  with each session's name, folder, process id and whether it is busy, when you or Claude run `bowline crew`; and,
  at a session's start and before each prompt, when the transcript files in Claude Code's project folders for the
  repository's worktrees, and each worktree's own git folder, were last written. For this, of a transcript bowline
  reads only the session's title, from the last 256 KB of the file, to name a session when that list cannot be had;
  never the conversation (what `bowline crew` reads to say which sessions wait for you is below). It keeps the names
  of the worktrees it has named to a session, in the repository's git folder, so that it names each one once;
  nothing of this is sent.
- From 0.16.0, when you or Claude run `bowline crew`, Claude Desktop's record of each of its Code sessions on your
  machine, every account's. Of each record bowline reads only the session's id in the app and in Claude Code, the
  Claude Code ids it had before the app cleared it, its title, whether it is archived, its folder, its worktree and
  when it was last active; never its settings, its tools or its conversation. It keeps none of it, and
  `crew.desktop: false` turns this off.
- From 0.24.0, when you or Claude run `bowline crew` or `bowline crew prune`, to say which sessions wait
  for you: from Claude Desktop's record of each session, when you last opened it, when its last turn ended, the
  app's mark that a question of its waits for your answer, an error that ended a turn, the app's one-line summary of
  its last turn when it says the session is blocked on you, with what you must do, the ids of the sessions it
  proposed that were started, dismissed or ran out, and the proposal it was started from; from the app's Local
  Storage, only the key that says which sessions the sidebar marks unread; and from the transcript of each listed
  session that is not at work, its last message, a question in Claude Code's dialog left without an answer, and the
  calls that propose, start or dismiss a session. Of a transcript bowline keeps only the question it asks you and
  each proposal's title, id and time, in the repository's git folder (`transcripts.json`), so that a transcript that
  has not changed is not read again; nothing of it is sent. Of the app's record and its Local Storage bowline keeps
  nothing. `crew.waitsFromTranscripts: false` reads no transcript, and `crew.desktop: false` nothing of the app.
- From 0.25.0, the same at a session's start, to name in one line for Claude the sessions that wait for
  you, with the questions the hook after a reply recorded and the list of Claude Code's sessions the last `bowline
  crew` kept; a transcript the last look did not keep is read only in the first three seconds. And when a session's
  transcript is not in the project folder of its own folder, the names of Claude Code's other project folders, to
  find it there by the session's id.
- When a crew command or hook runs in a session: the first eight records of that session's transcript,
  for the one that names the id the session had before Claude Desktop cleared it, and the same of the transcripts
  before it. Only that id is used, and it is kept nowhere; never the conversation.
- From 0.16.0, when you or Claude run `bowline crew`, Claude Code's own record of each process it runs, the files
  `sessions/<process id>.json` in Claude Code's configuration folder, of which bowline reads only the session's id,
  title, folder, kind, state and start; the files beside them whose names end in `.key` are never opened. For a
  Claude Code process that no listed session owns, it also asks Windows for the path of its program, when it started
  and whether it runs as administrator, which Windows gives to any program of the same user. It keeps none of it.
- After each reply, the reply's text that Claude Code gives the hook, to see whether one of its last three lines asks
  you a question; only that question is kept, and `crew.asksFromReply: false` turns this off. Before each prompt, which session
  it is, to take that question back.
- Before an edit that Claude makes with the Edit, Write or NotebookEdit tool: the path of the file, from the hook's
  input, to say whether another worktree of the repository holds that file. Never the file's content or the edit.
- From 0.23.0, the plans Claude shows you through ExitPlanMode, which Claude Code gives the hook;
  after Claude writes a markdown file with Write or Edit, the file's path, and the file itself only when it is
  markdown in the system's temp folder or in Claude Code's plans folder and outside any git repository; and, when you
  or Claude run `bowline plans rescue`, the lines of the transcripts in Claude Code's project folders that name the
  ExitPlanMode tool or a plan file, and the plan files those lines name.
- From 0.25.0, when you or Claude run `bowline cost`: the transcripts in Claude Code's project folders
  for the repository, the main checkout's and every worktree's with their subagents'; with `--all`, those of every
  project on your machine. Of a transcript it reads the lines that hold a request, a compaction's mark or the
  session's title, and takes from them only numbers and names: each request's time, model, effort and token counts,
  whether it ran in fast mode, whether a subagent made it, how it ended, and how many characters its text and its
  tool calls' arguments are. Never a prompt, a reply, a tool's input or its result. It prints the report, with the
  titles of the sessions that weighed most, or with `--sessions` of every session of that time, and the names of the
  project folders, and keeps nothing; nothing of it is sent.

## What bowline writes

- The files `init` creates in a repository, when you ask it to.
- The state of autosplit and its log, and a small record of the reminders already shown, in the repository's own git
  folder; for a folder of repositories, the record of the reminders is in Claude Code's project folder for it.
- The commits of the memory backup, in the memory folder, once the backup is set up. From 0.10.0 each commit's message
  also names the session whose reply it follows, by the random identifier Claude Code gives it, so that bowline can
  tell when one session removed lines another had added; the identifier goes to your remote with the commit.
- The crew's claims, its turn for a heavy check, the list of the files each worktree changed, as last measured, the
  list of sessions `claude agents --json` last gave, the few sentences a session writes about its own work with
  `crew say`, and the question a session waits for you to answer (said with `crew say --asks`, or the last sentence
  of a question in a reply's last three lines, which Claude Code gives the hook after each reply), the order of the
  push queue, and the most memory each check run through `crew run` took, with its command line and how long it
  ran, in the repository's own git folder, on your machine only and never committed; and the list of memory removals you said were meant, in Claude Code's project
  folder for the repository.
- For the check before an edit, in the repository's own git folder: which warnings each session has already heard
  (the session's random identifier, the file's path and the worktrees named), kept for a day, and a marker while
  the worktrees are being measured.
- When a session clears its conversation with `/clear`, which gives it a new session id: its id before and after the
  clear, Claude Code's process id and the time, in Claude Code's configuration folder (`bowline/crew/cleared.json`),
  so that the crew counts what the session claimed and said before the clear as its own. A link is kept for 30 days;
  nothing of it is sent.
- A record of the hooks' own time, in Claude Code's configuration folder (`bowline/hooks.jsonl`), on your machine
  only. Each time one of bowline's hooks runs, it adds one line: when it began, which hook, the event, the folder of
  the repository it ran in, the session's random identifier, how many seconds node, Python and its own work took, the
  seconds of its slowest parts, how many programs it started and how many of them were git, whether it ran out of its
  time, whether it was still at work two seconds before its limit, its exit code, and what bowline itself had running
  in that repository at that moment (a measuring of the worktrees, an autosplit worker, a check holding the turn,
  named by those words alone). Never a prompt, a reply, a file's content or any program's command line. Only
  `bowline hooks` reads it; nothing of it is sent. Lines are kept 14 days, and a repository's `.claude/bowline.json`
  turns the record off for its hooks with `hookTimes.record: false`.
- Copies of those plans and notes, in the memory folder of the project (`plans/` and `scratch/`), or in the folder
  `plans.folder` names, with the time, the session's random identifier, the folder, the branch and the path of the
  file each came from; a string shaped like a token is replaced by a note. Once the memory backup is set up, they go
  to your remote with the notes, so they stay as private as that repository. Beside them, in Claude Code's
  configuration folder (`bowline/plans`), which plans each session kept and where each note's copy is, forgotten
  after `plans.stateDays` (60). `plans.keep: false` turns all of it off for a repository.
- A hook entry in Claude Code's settings file, only when you run `memory setup` without the plugin.

## Personal data

The memory folder can hold personal details: Claude Code writes notes there about you and your work, such as your
role, your preferences and your links. bowline reads those notes to measure and sort the memory, and, once you set up
the backup, stores them as git commits in the memory folder and pushes them to your remote. bowline does not look for
names, email addresses or postal addresses, and it reads no one else's data.

## How long data is kept

bowline keeps nothing of its own but the record of the hooks' own time, whose lines it drops after 14 days. The
memory backup's commits stay in the memory folder and in your remote for as long
as you keep them, and you delete them as you would any git repository. Autosplit's state and log stay in the
repository's git folder until `autosplit done` or `autosplit discard` removes them. What Anthropic keeps of a Claude
Code session is governed by your own agreement with Anthropic.

## Children

bowline is a developer tool and is not intended for anyone under 18.

## Questions and changes

Ask in the repository's issues: https://github.com/taljacob2/bowline/issues. A version of bowline that changes what it
reads, writes or sends says so in its changelog, and this page changes in the same version.
