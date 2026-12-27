# bowline

Claude Code reads less of your `CLAUDE.md` than you think. A nested one is cut at a fixed size and the rest is never
applied; the documentation's target is 200 lines, and real files grow to thousands. The memory Claude keeps about your
project lives on one machine, loads only its index at the start of a session, and is lost with the machine. A long
conversation is summarized while you are away, and nothing tells the summary what to keep.

bowline is a small set of tools and one explanation. It measures a repository and a machine against what Claude Code
actually reads and says what to do; it scaffolds a layout where each kind of knowledge lives where the tool loads it;
it backs up and curates the personal memory; it moves an oversized instruction file into that layout without losing a
line; and it refuses a commit that carries what must never be committed. Every number it uses is a visible, dated
setting with its source. The name is the sailor's knot that holds fast under load and still comes undone by hand:
knowledge tied down so that it holds, with nothing locked.

## Install

As a Claude Code plugin, so its skills and hooks are there in every session:

```
claude plugin marketplace add taljacob2/bowline
claude plugin install bowline@bowline
```

Then, in any repository, `/bowline:doctor`. The plugin's hooks run on their own: at a session's start the doctor puts a
one-line finding into Claude's context when something is over budget or unbacked, and nothing when all is well; after
every reply the memory folder is pushed to its backup once `/bowline:memory-backup` has tied it to a private remote; and
before every `git commit` Claude issues, the gate checks the staged lines; and before an edit of a file that another
worktree of the repository holds, Claude is told which one, without the edit being blocked. During a session, when a `CLAUDE.md`, the
memory index or one of its notes crosses a limit, you get one reminder in the doctor's words, and Claude gets the same line at your next
message. A repository that turns `autosplit` on in `.claude/bowline.json` gets one more: when a `CLAUDE.md` outgrows
the limits, the hook after a reply starts a worker that prepares its split in the background, on a branch of its own,
for you to review and merge. Every session's start in a repository also gets one line about working beside other
sessions, which names the ones at work, one that names the sessions that wait for you, and a line, before
everything else, for each worktree that holds a link to a
folder outside it, such as a `node_modules` junction to another checkout's, with the command that takes the link away
alone, because a removal of the worktree can delete what the link points to; a running session is told before a prompt when another one appears;
and after a `git rebase`, `git pull`, `git push` or `git commit` that Claude issues, Claude is told when a roadmap
number now appears twice, a build's stamp went stale, or another session waits on this worktree. Four reminders
keep a decision from being lost late in a long session, and none of them blocks anything: when your message follows
a reply that asked you a question in its last three lines and held a recommendation, Claude is told once to record
the decision if your message decides it and to read the records again if not; the same is said next to your answer to a question
Claude asked in its own dialog (the AskUserQuestion tool) with a choice marked as recommended; after a compaction, Claude is told to open the record
of a recommendation that the summary holds before repeating it; and before a compaction, the summary is told to keep
an open question's choices, their reasons and what was read for it. You see those words in the line Claude Code
shows after a compaction; `decisions.remind` false in `.claude/bowline.json` turns the four off. Everything else is
a skill you or Claude invoke, with you approving before anything moves on your branch.

The doctor prints three lines per finding: what it found, why it matters, and what to do. Nothing is changed.

## What is here today

| Command | What it does |
|---|---|
| `doctor` | Measures every `CLAUDE.md` against the loading limits (naming the section where a nested file is cut), the rules and skills against their budgets, the memory folder against its index cap, its notes against the commits each one names (a note that keeps finished work like a log) and its backup (whether one exists, and whether a change has waited for it longer than a day), the repository against the layout, and every worktree for a link to a folder outside it in its top level or one level down, with where it points and the command that takes it away alone. It warns of an entry of the records of decisions that approves by reference, such as "all three as recommended", and notes a repository whose instructions have no section about looking a decision up before a question goes to you. From a folder of repositories it measures eight at a time, prints each repository as it is measured, and groups a finding found the same in several of them into one that names them; `--verbose` lists every finding, size and name one by one, and `--folder-only` measures the folder alone. As hooks: `--brief` at a session's start, `--watch` after every reply (one reminder when something new crosses a limit), `--pending` before a prompt (the same line for Claude). |
| `gate` | Refuses a commit whose staged lines hold a token, a control byte, a carriage return, a byte-order mark, a character outside the accepted set when the repository says so, or a word from a private never-commit list kept outside every repository. Also runs as a Claude Code hook on `git commit`. |
| `budget` | Refuses an instruction file over the sizes Claude Code reads, or one that names a path no other machine can see. |
| `memory setup <remote>` | Makes Claude Code's memory folder for the repository a git repository tied to a private remote of yours, and installs the hook that pushes it after every reply. `memory status`, `memory restore <remote>` on a new machine, `memory push`. With `--branch <name>` the remote may be the repository's own: the backup is then a branch that only the notes use, which shares no commit with the code and which everyone who can read the repository can read; without it the repository's own remote is refused. `memory move <remote> [--branch <name>]` sends the backup, with its whole history, out to a repository of its own or into a branch of the repository's remote, and leaves the old place as it was. `memory losses` lists the lines one session added to a note and another session removed within a day, from the backup's history, and `--meant <commit>` records a removal that was meant. |
| `crew` | For several sessions in one repository, each in its own worktree. Alone, it puts what waits for you first (a session that asks you a question or is blocked, that is idle with work not committed, or that Claude Desktop marks unread or its summary of the last turn says is blocked on you, whose last message asks a question, or that proposed a session you have not started, offline sessions included), then the worktrees at work, then the idle and the quiet ones folded, in plain text within 100 columns; `crew --json` gives the same as data, and `crew watch` draws it again every ten seconds in a terminal beside the app. For each, it lists every worktree with its branch, the last sign of work there (a session's transcript, its git folder, a claim), its sessions by name with whether each is busy, idle or blocked (from `claude agents --json`, Claude Desktop's included), or offline, as a session in Claude Desktop's sidebar whose process has ended (from the app's own record of its sessions, which also gives each session's full title and the id by which a reply in the app links it), its heavy processes and listening ports (a process goes by its session, its command line, its children or its parents), a worktree that is broken or being removed, a link in a worktree's top level or one level down to a folder outside it, with the command that takes it away alone, the claims, and the files changed differently in more than one worktree, with the shared records apart; it asks git nothing that takes another worktree's lock, and keeps what it measured for a hook to read (`crew refresh` measures again). `crew claim <key>` takes a note, a file or a number and is refused when another worktree holds it, or another session open in the same folder (sessions that share one checkout are told apart by their session id); `crew claim <list> --new` takes the next free number of a numbered list across every worktree; `crew release` gives it back. `crew run -- <command>` waits for a slot of the turn (`crew.slots`, one unless the repository says more; a heavy process no `crew run` started takes one too), then runs the command and says the most memory it took; `crew run --small` is for a check of a few files, which runs beside the full ones; a check beside another waits until its own measured peak is free; it never stops a process. The look shows each session's memory beside its name, the machine's memory in use, and the largest peaks. `crew after-rebase` says when a number appears twice or a stamp names a commit the branch lost, and `crew after-push` and `crew after-commit` who waits on this worktree; all three also run as hooks. `crew say "<words>"` keeps a few sentences this session writes about itself, one per session, which every worktree's look shows under the session's name; `crew say` alone prints them and `--clear` takes them back. `crew say --asks "<question>"` says that the session waits for your answer, which the hook after a reply also says for a reply that asks a question in its last three lines; your next prompt takes it back. `crew queue join` takes a place in the push queue before the full checks and says which worktree ahead changes the same files, so that the session rebases onto that push first; the hook after a push gives the place up and names who comes next. `crew prune` lists the worktrees that are safe to remove and why the others are not (a session offline in the sidebar keeps its worktree until you archive it, a session that waits for you comes first and is never offered for archiving, and a worktree with a junction or a link to a folder outside it is named with each link, because Git for Windows' `git worktree remove` deletes what a junction points to), and `crew prune --remove <name>` removes one with plain `git worktree remove`, only when you say so, after it has taken each such link away, the link alone, and checked that what it pointed to is untouched. `crew before-edit --file <path>` says whether another worktree holds a file, and runs as a hook before every edit. |
| `decisions find <words>` | Lists where a subject was decided, before a question about it goes to you: every place where the words stand within three lines of each other, in the records of decisions first, then the other documents, the tests, the code and the commit messages. For a line of a test or of the code it names the commit that last wrote it; for a comment that cites a decision by its date, the record that holds that date; and for an entry that approves a number of things by reference, such as "all three as recommended", it says that the entry names a recommendation without saying it. It ends with what it did not search. `decisions records` prints the files taken as records: those `.claude/bowline.json` names under `decisions.records`, or the documents whose name says so. `decisions section` is for a repository whose rule about recording decisions is older than the section "Before a question goes to the person": it prints where the section goes, what it adds to the rules every session loads, the earlier bullet it replaces and the text, and changes no file. `decisions after-question`, `decisions after-compact` and `decisions before-compact` print the words of three of the reminders, the line next to the answer to a question asked with the AskUserQuestion tool, the line after a compaction and the words for the summary; as hooks, with `--hook`. |
| `init` | Scaffolds the repository's side: three sections for the root CLAUDE.md, `.claude/README.md`, two starter rules, two starter skills, repository-local copies of the gate and the budget check, a pre-commit hook, `.claude/bowline.json`. `--plan` shows, `--write` does; nothing that exists is overwritten. The plan says whether autosplit is on and what one split may spend, and `--autosplit` turns it on in the new `.claude/bowline.json`. From a folder of repositories it writes the folder's own scaffold; `--no-describe` leaves the table of repositories for you to fill, and `--verbose` names every repository in a list. |
| `move` | Moves an oversized CLAUDE.md into long-form pages, scoped rules and an index without losing a line: `plan` shows the sections and where the cutoffs fall, `run --spec` moves them verbatim, `find-pointers` and `pointers` update every mention, `place --spec` copies finished drafts into rules, skills, pages or an index. |
| `autosplit` | With `autosplit.enabled` in `.claude/bowline.json`, prepares the split of a CLAUDE.md that outgrew the limits in the background: the hook after a reply starts a headless Claude Code session on a branch of its own, the worker checks the result, and the doctor says when it is ready for you to review and merge. `deliver` chooses between that branch (the default) and merging onto your branch on its own when your tree is clean. `run` does it now in the foreground; `status`, `show`, `done` after the merge, `discard`. Off by default, because one split may spend up to `maxBudgetUsd` ($20 by default); while it is off, the doctor's finding about a file over the limits offers it with that cost. |
| `plans` | Keeps every plan Claude shows you and the markdown Claude writes for itself, where Claude Code's cleanup never deletes them. Claude Code writes a plan to `~/.claude/plans`, overwrites it with the session's next plan, and deletes it after `cleanupPeriodDays` (30 by default), with the session's scratchpad. Three hooks copy them into the project's memory folder, which every worktree shares and the memory backup pushes: before you answer a plan that Claude shows through ExitPlanMode, into `plans/<date>-<time>-<title>.md`, marked approved when you approve it; and after Claude writes a markdown file with Write or Edit in the system's temp folder or in the plans folder, its last state into `scratch/`. A string shaped like a token is left out. `plans` alone says where they are kept; `plans rescue` keeps the plans the transcripts still hold, `--all` for every project on the machine, `--dry-run` to see them first. `plans.folder` in `.claude/bowline.json` keeps them elsewhere, such as `~/Documents/Claude plans`; `plans.keep` and `plans.scratch` turn them off. |
| `cost` | Says what Claude Code's sessions spent, and on what, from the transcripts on your machine. It weighs every request of the repository's sessions, the main checkout's and every worktree's with their subagents', by the kind of token it used, at Anthropic's list prices (`cost.prices` in `defaults.json`, with the day they were read): reading the conversation again from the prompt cache, writing into the cache, thinking, tool calls, and text to you. It says the same by model and effort with the subagents apart; how many tokens a request carried, what a session's first request carried before any conversation, and what reading beyond the first 200,000 tokens weighed; what was written into the cache a second time and why (a pause of over an hour, a compaction, a change of model or of effort); by week; and the sessions that weighed most, or with `--sessions` every session of that time, the heaviest first, so that what any one session spent can be looked up afterwards. A week by default; `--days <n>`, or `--from <date>` with `--to <date>`, for another stretch, `--all` for every project on the machine with a table by repository, `--json` for the same as data. On a subscription plan the weight is not what you pay: it shows which part of the use is large. It takes numbers and names only, never a prompt or a reply, keeps nothing and changes nothing. |

## A folder of repositories

Claude Code can be started in a folder that is not a repository but holds several, as with services cloned side by
side. bowline works there too. The doctor, the budget, the one-line finding at a session's start and the reminders
measure the folder's own `CLAUDE.md` and every repository directly under it, and name the repository in each finding.
The gate finds the repository a commit names (`git -C repo1 commit`, `cd repo1 && git commit`). The memory is the
folder's one memory, as Claude Code keeps it. Autosplit works per repository, each split on a branch of its own
repository, and a `.claude/bowline.json` in the folder is the layer every repository shares, under its own. From the
folder, `init` writes the folder's own `CLAUDE.md`, an index of the repositories with the sections every root file
needs, and the shared `.claude/bowline.json`; `init --each` scaffolds every repository. `move` and `autosplit` take the
repository from the file they are given, as a path from the folder (`repo1/sub/CLAUDE.md`); the few commands that take
no file want `--repo`.

**Keeping bowline's files in the folder.** When you cannot write into the repositories, or would rather not touch them,
set `"writeToRepositories": false` in the folder's `.claude/bowline.json`, or run `init --leave-repositories` from the
folder, which writes it. `init` then puts the README, the rules and the skills in the folder itself, and a rule for one
repository goes in `.claude/rules/<repository>/` with `paths: ["<repository>/**"]`, which Claude Code applies to that
repository's files in a session started in the folder. `init --each`, `move` and autosplit write nothing into the
repositories; the doctor still measures them, in notes that say why it changes nothing and what you can do instead. A
list of names, `["repo2"]`, lets bowline write into those repositories only. One limit is Claude Code's: a session
started inside one of the repositories reads the folder's `CLAUDE.md`, but not the folder's skills, and the
documentation does not say that it reads the folder's rules, so the folder's files serve sessions started in the folder.

**The folder as a git repository of its own.** The folder can itself be a git repository that holds only what its
repositories share, so that its files are versioned and backed up like any repository's. bowline still sees a folder
of repositories, as long as the folder does not track them: `init` writes the `.gitignore` lines that keep them out,
and a submodule, which the folder does track, counts as part of it. The folder's own files are then committed, gated and
split like a repository's.

**A folder of many repositories.** The doctor measures eight repositories at a time and prints each one as it is
measured, with a line on standard error every tenth of the way, so a folder of a hundred repositories takes seconds and
a person sees it work. A finding found the same in several repositories is one finding that names them (the first ten,
and how many more), with its why and its fix once; `--verbose` restores one finding per repository. `--folder-only`
measures the folder alone, for a quick check. `init` names at most ten repositories in a list and says how many more.
It fills each row of the folder's table from the repository's README, its package description, or the first sentence
at the opening of its `CLAUDE.md` that describes it, never a warning, a rule or a list item, and the plan says which
rows came from where; `--no-describe` leaves every row for you. In a folder that is a git repository, `init` also
installs the gate, as for a repository: `.claude/scripts/` and `.githooks/pre-commit`. In a plain folder it cannot,
since no commit is made there, and the folder's rules and skills say so in place of naming a gate that is not there.

The `.gitignore` that keeps the repositories out of the folder's history has one line per repository, because git
cannot ignore "every folder that holds a `.git`". Running `init` again adds a line for a repository cloned since. If
you would rather not list them, an allowlist does it by hand: `/*` ignores everything at the folder's top, and lines
such as `!/.claude/`, `!/.githooks/`, `!/CLAUDE.md` and `!/.gitignore` bring back the folder's own files, new clones
staying out.

## Several sessions in one repository

When you run more than one Claude Code session on a repository at once, each in its own worktree, the sessions share
one machine, one memory folder and the lists each of them adds to. `/bowline:crew` is the procedure that keeps them
apart, and `bowline crew` is what it runs. bowline takes several sessions as the usual case, so every
session's start tells Claude, in one line, how to work beside the others, and names the places where another session
worked in the last half hour, or says that none shows now. A session that is already running is told before its
next prompt when another one appears. In a repository that has no rule about this yet, the line at the start carries
the rule's main points and says that `/bowline:crew` sets the repository up. `crew` shows who is here. A session claims a roadmap number, a note or a file before it works on it, and the next free number is taken
across every worktree's copy of the list, so two sessions cannot take the same one. A shared file, the memory above all, is changed with an edit and never
saved over whole; the doctor warns when the memory's backup shows that one session removed lines another had added
within a day, and `memory losses` lists them. A test suite or a build runs through `crew run`, which waits for a quiet
machine and never stops anything. After a rebase, Claude is told when a number appears twice or a build's stamp names
a commit that no longer exists. Before an edit, Claude is told when another worktree holds the file: changed there and
not committed, committed there and not pushed, or claimed there. It is told once per session and file, the edit is
never blocked, and `crew before-edit --file <path>` asks the same by hand.

What is yours stays in the repository's `.claude/bowline.json`, under `crew`: `heavy`, the processes that must not
run beside one another, as regular expressions over a command line; `keepPorts`, the ports of your own servers, which
`crew` lists as never to be stopped; `numbers`, the numbered lists and the pattern of an item's number; `shared`, the
files every session adds to by rule, which `crew` lists apart; and `stamps`, the files a build writes with a commit
and the command that remakes each. All are empty until you fill them, and the
skill asks for them the first time. `warnBeforeEdit: false` turns the warning before an edit off, and the files of
`shared`, `numbers` and `stamps` are never warned about. The claims and the turn live in the repository's git folder on your machine, and
bowline sends no message itself: Claude tells the other sessions with its own tools.

**Working together, not only apart.** `/bowline:collaborate` is the other half. A session says its subject before it
designs (`crew claim subject:<name>`), so that a second session started on the same subject is told at once. Two
sessions exchange the lists of the files each will change before either edits. One asks the other to try its
uncommitted work from its own worktree, which finds what its own tests cannot. And each keeps a short status of its
own, `bowline crew say "<what is done, what it waits on, what it asks>"`, which the look shows beside its worktree
with its age: a message between sessions arrives when the other next looks and may cross the answer on its way,
while a status is there, whole, whenever anyone looks. The skill also says what another session's word is worth:
information, never your approval of a push or of anything else that cannot be undone.

## The skills, for Claude Code

`skills/` holds the nine procedures Claude runs these tools through, with the person in the loop: `doctor`, `init`,
`memory-backup`, `curate-memory` (sort the memory with a map you approve), `split-instructions` (move first, condense
second), `conventions` (a decisions section, a roadmap with slots, a notes queue, a decision looked up before a question, offered one at a time), `crew`
(several sessions in one repository: who is here, claims, shared files edited and never saved over, a quiet machine
before a heavy check, what to read again after a rebase), `collaborate` (the same sessions as a team: a subject
said before a design, file lists exchanged, a trial of each other's work, a status of each session's own) and
`decide` (before a design question goes to you: what was already decided, which side is the mistake when a record and
the program disagree, what the product already does as one of the choices, and your answer recorded in your own
words). You start
one by its name, `/bowline:doctor` and the like, or Claude does when one fits the work. The commands they run, and the
hooks, go through `scripts/run.mjs`, which finds Python on the machine and runs bowline.

The guide: [`docs/guide.md`](docs/guide.md) (the problem in a page, the three homes, the budgets, the five flows
drawn), [`docs/facts.md`](docs/facts.md) (what bowline measures against, with sources and the date checked),
[`docs/conventions.md`](docs/conventions.md) (the conventions and the loss each prevents),
[`docs/migrating.md`](docs/migrating.md) (move first, condense second; sorting a memory),
[`docs/compared.md`](docs/compared.md) (how it differs from doing it by hand, from `claude-md-management`, and from
Claude Code's own features) and [`docs/decisions.md`](docs/decisions.md) (the design questions that settled, and why).

## Privacy

bowline runs no service, collects no telemetry, and its author receives nothing from your use of it. Two features
send data off your machine, and each one is off until you turn it on:

- **The memory backup** pushes Claude Code's memory folder for the repository, which can hold personal data, to a git
  remote you name, after every reply. When you name the repository's own remote and a branch for the notes, everyone
  who can read the repository can read them.
- **Autosplit** starts a headless Claude Code session on your machine, which talks to Anthropic as any session does.

The [privacy policy](PRIVACY.md) says in full what bowline reads, writes and sends, what personal data it touches and
how long anything is kept.

## Requirements

Python 3.8 or later (standard library only), git, and Node.js on the PATH: Claude Code starts the plugin's hooks with
`node`, and the skills use the same launcher. Windows, Linux and macOS.

## Configuration

`defaults.json` holds every limit and policy with its reason. A repository lays its own values over them in
`.claude/bowline.json`, for example to make characters outside ASCII a refusal rather than a warning, to name the
characters it accepts, to turn `autosplit` on, or to name under `crew` its heavy processes, your own ports, its
numbered lists and its stamps.

## License

MIT.
