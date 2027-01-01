# Decisions

Where a design question of bowline settled, with the reasoning, recorded in the round it settled, as the
`recording-decisions` rule asks. The newest entry is last.

## 2026-11-14: autosplit prepares the split on a branch; the merge stays a person's

**The question.** Should bowline notice that a `CLAUDE.md` has outgrown the limits and split it on its own, in the
background, the way Claude Code's autocompact summarizes a conversation when its context fills? The plugin's first user
asked for exactly that: recognize when it is time to reorder, as autocompact does, and just do it in the background of
their work.

**The decision.** Yes to the trigger and to the background work, no to landing the result unasked. With
`autosplit.enabled` set in a repository's `.claude/bowline.json`, the hook that already runs after every reply measures
the `CLAUDE.md` files the way the doctor does, and when one is over the limits and committed clean it starts a worker.
The worker makes a git worktree on a new branch from the committed HEAD, runs a headless Claude Code session there with
the unattended procedure of the split-instructions skill, checks the result, removes the worktree and keeps the branch.
The doctor and the session-start finding say that the split is ready, and the person reviews the proposal and the MAP
from the two commits and cherry-picks them.

**Why the merge is not automatic.** Autocompact can rewrite a conversation's context unasked because that context is
nobody else's input, and a bad summary costs one conversation. A `CLAUDE.md` is every future session's input, and the
condensing step drops lines by judgment. bowline's own guide says that a tool rewriting the rules you work from in the
background is the one thing it exists to prevent, and its skill says that the condensed rule is reviewed against its
page. The branch keeps both true while the work itself happens unattended: nothing on the person's branch changes until
they say so, and what they review is a diff with its reasoning in the commit messages, not a conversation. A person's
uncommitted edits to the same file would also make an automatic merge conflict at a moment they did not choose.

**Why a headless session and not a script.** The move itself is a script (`bowline move run`), but deciding which
section becomes a page, a rule or a skill, condensing a page into rules and sorting the pointers need judgment. The
headless session runs with `--permission-prompts none`, so anything that would ask a person is denied, with an allowlist
of tools, a cost cap (`--max-budget-usd`) and a time limit, in a worktree under the system's temp folder, so that the
person's tree, their uncommitted work and their open session are never touched.

**Why it is off by default.** A background worker spends tokens and makes a branch. Each repository opts in, in a file
every contributor sees, and a contributor who installs the plugin for another repository gets nothing they did not ask
for.

**The two ways to deliver, and the default.** `deliver: branch`, the default, leaves the two commits on their branch
for the person to review and cherry-pick. `deliver: merge` has the worker cherry-pick them onto the person's current
branch itself as soon as they are ready, with three safeguards: only when the working tree is clean, only when the
cherry-pick applies without a conflict (otherwise the split stays on its branch and the doctor says why), and never a
push; the doctor then says what landed until the person acknowledges it with `done`. The default is branch because
the condensing drops lines by judgment, and an unreviewed change to the instructions is the one thing bowline exists to
prevent. merge exists because the first user asked that every option be there for the person to choose, with a
default chosen for them, and a repository that wants the autocompact feel to the end can say so in the open, in a file
every contributor sees. Not chosen: running the worker at a session's start, which would make the person wait, where
the hook after a reply starts it while they work; and keeping the worktree under the repository, which would show up
as an untracked folder in their tree.

Also not chosen, after the first live run: giving the worker's session `bypassPermissions` so that it could write the
rule files itself. The run showed that Claude Code treats an edit under `.claude/` as a sensitive-file edit that only a
person may approve, even with an allow rule for the path, so the session that had moved the pages and drafted the
rules could not place them. The oversight layer of the session that built autosplit refused to start a nested session
with every permission check bypassed, and the refusal was right: an unattended session with no checks at all is a wider
grant than the work needs. Instead the move tool, which already writes the moved rule files from a spec, places the
condensed drafts too (`move place`), and the model never edits under `.claude/` in its own session. What a person
reviews on the branch is the same either way.

## 2026-11-14: a release is the version field; the tag is a plain version number

**The question.** How does a version of bowline reach the people who installed it, and what should its git tag be
called? `claude plugin tag` makes tags of the form `bowline--v0.4.0`; the four tags so far are `0.1.0` to `0.3.0`.

**The decision.** The release is the `version` field in `.claude-plugin/plugin.json`: Claude Code computes a plugin's
version from it and replaces an installed copy only when it differs, so a commit pushed without changing it reaches
nobody, and no tag or GitHub release is read at all. The tag stays a plain `X.Y.Z`. The first user's words: the
prefixed form "feels dirty"; "why not 0.4.0". The reasoning behind the feeling: one plugin lives in this repository, and
the repository's name already says which, so the prefix would repeat it; the tag is read by people, not by Claude Code;
and the four tags that exist are plain. The procedure is the `release` skill under `.claude/skills/`.

**Not chosen.** `claude plugin tag`, which also validates the manifests, because its tag name cannot be changed;
`claude plugin validate .` gives the same check inside the skill. Pinning the marketplace entry to a tag with `ref`,
which would make a stable channel: not wanted while every version is meant to be the one people run.

## 2026-11-14: a folder of repositories is one place with several repositories in it

**The question.** The first user keeps services as repositories cloned side by side under one folder and starts
Claude Code in that folder. bowline assumed a single repository: from such a folder every command stopped at "not
inside a git repository", and the gate's hook, exiting with code 2 there, blocked every commit Claude issued.

**The decision.** The folder is a place bowline works from, with the shape Claude Code's own loading gives it: the
folder's own CLAUDE.md is the root that loads whole, each repository directly under it is measured on its own and named
in every finding, the memory is the folder's one memory as Claude Code keeps it, and a .claude/bowline.json in the
folder is the layer every repository shares, under its own. Autosplit runs per repository, on a branch of that
repository. The gate's hook works out which repository a commit names and, when it cannot, lets the command through: a
hook that blocks on its own confusion costs more than the check it skips, and git refuses a commit outside a repository
anyway.

**Not chosen.** Looking deeper than one level: a repository inside a repository is that repository's business, and a
folder of folders of repositories is rare enough to wait for someone who has one. Scaffolding the folder itself with
init was left out at first and asked for the same day: `init` from the folder now writes the folder's own CLAUDE.md,
an index of the repositories with a table (a line for each, taken from its own CLAUDE.md), what applies to every
repository, the Compact Instructions and a memory section that says the memory is one for the whole folder, plus the
shared .claude/bowline.json; `init --each` scaffolds every repository. The depth stays at one level.

## 2026-11-14: Anthropic's plugin directory follows a release branch, not main

**The question.** The first user is submitting bowline to Anthropic's plugin directory. After the first submission, the
directory follows one branch or tag of the repository, by default the default branch, and takes every new commit there
as a candidate version: it checks and scans each one and, by default, has an Anthropic reviewer publish it. Which ref
should it follow?

**The decision.** A branch named `release`, which moves only at the end of a release, to the commit the version's tag
names (step 5 of the `release` skill). The directory then sees exactly the released versions. bowline's own marketplace
keeps following main, as before, because Claude Code installs only when the `version` field changes, so a commit
between releases reaches nobody there. The first user agreed to the release branch when it was proposed.

**Why not main.** Several sessions push work to main between releases, a commit per finished round, and the release is
a separate commit that changes the version. Followed on main, every one of those commits would queue the directory's
checks and, under the default setting, a reviewer, and a version could go live in the directory before its release.

**Why not a tag.** The tags are one per version and never move. A directory that followed a tag would need its setting
changed in the portal at every release, or a moving tag such as `stable`, which reads like a version and confuses the
plain version tags. A branch that only moves forward says what it is, and git itself refuses a push that would move it
backward.

## 2026-11-14: the plugin is its own folder, and its hooks start node

**The question.** Anthropic's plugin directory validated bowline 0.5.3 and passed it, with holds for a reviewer and
notes about what a later release of the directory may refuse. Some came from files that do not ship to anyone: the
contributors' instructions under .claude/ and the tests. Others came from how the hooks were written: one line of text
whose program was a shell script of the plugin, which the directory asks to see as a named program with its arguments.

**The decision.** The plugin is the folder plugin/, and the marketplace entry names it as the source. What is for
working on bowline, the .claude/ folder, the tests, CI and the marketplace file, stays outside it, so the directory
reads only what a person installs. The hooks are written as a program and its arguments: node, with scripts/run.mjs,
which finds Python and runs scripts/bowline.py. The skills use the same launcher, and the shell launchers in bin/ are
gone, so there is one way in.

**Why node.** A hook written as a program and arguments runs with no shell, and on Windows its program must be a real
executable. Python has no name that works on every system: Windows usually has python and the py launcher, macOS and
Linux have python3, and on Windows a missing Python can still answer to python3 as the Microsoft Store's placeholder.
Claude Code's hooks documentation gives node with a script as the form that works on every system, and the directory
names it too. The cost is a second requirement, Node.js, beside Python; the README says so, and a machine without node
gets hooks that fail to start rather than ones that block anything.

**Not chosen.** Keeping one-line hooks through a shell: they work today, in Git Bash on Windows, but the directory
notes them and may refuse them later, and without Git Bash Claude Code runs them in PowerShell, which cannot start the
shell launcher. Naming python3 or python as the program: each fails on one family of systems. Rewriting bowline in
JavaScript so that node alone would do: a larger change than the problem.

**What it does not change.** The directory says that later it will accept command hooks, scripts and files outside a
short list of types only from Verified organizations, which Anthropic chooses, with no way to apply yet. bowline is
hooks that run scripts, so that rule, when it comes, applies to it whatever its layout. bowline's own marketplace is
not affected by any of the directory's rules.

## 2026-11-14: a folder may keep bowline's files itself, and may be a git repository of its own

**The question.** The first user works from a folder that holds several repositories side by side, and asked for a
second way to use bowline there: with every file bowline writes kept in the folder, because a person may have no write
access to the repositories, or may not want them touched. How is that chosen, and where are the folder's files kept?

**The decision.** A setting, `writeToRepositories`, in the folder's own `.claude/bowline.json`: true by default, which
is how bowline worked until now; false, so that nothing is written into the repositories; or a list of the names
bowline may write into, for a person who owns some of them. Only the folder's file counts, because the choice belongs
to the person who works from the folder, and a repository someone else owns must not be able to grant itself writes.
Where it is false, everything that writes into a repository refuses and says why: init with --each, move, and
autosplit, whose split is a branch in the repository. The doctor still measures those repositories, but every finding
about them is a note that says why bowline changes nothing and what the person can do instead, because a fix the person
may not make should not repeat at the start of every session. What the folder needs about a repository lives in the
folder's own rules, scoped to that repository's files: Claude Code documents a rule's patterns as relative to the
folder that holds its .claude folder, so a rule there with paths repo1/** applies to repo1's files.

**The folder as a repository.** The first user agreed that the folder may be a git repository of its own, because a
folder that keeps instructions but is not versioned keeps them on one machine, which is the loss bowline exists to
prevent. bowline sees a folder of repositories when a repository's top folder holds other repositories that it does
not track; init writes the .gitignore lines that keep them out. A submodule is tracked, so it stays part of the
repository that holds it. The memory is unchanged: Claude Code keys it on the repository's top folder, which is the
same folder.

**Not chosen, for now.** Making an oversized CLAUDE.md in a repository bowline may not write into fully read, by copying
it into the folder's rules and hiding the original through Claude Code's claudeMdExcludes setting: the copy would drift
from the repository's own file as its owners change it. The first user accepted leaving such a file to its owners for
now. Also known and left as it is: a session started inside one of the repositories reads the folder's CLAUDE.md, but
Claude Code looks for skills only up to the repository's root, and does not document whether it reads the folder's
rules, so the folder's files serve sessions started in the folder.

## 2026-11-14: bowline is not submitted to Anthropic's plugin directory, for now

**The question.** bowline 0.7.0 passed the directory's validation with no blocking issue. The last step of the
submission asks the author to agree to the Software Directory Terms and the Directory Policy, and to state that "the
plugin does not exfiltrate credentials or execute code outside its declared MCP servers". Can the author agree?

**What the documents say.** The Directory Policy, section 1, item G, with no exception: "Software must not query or
extract data from Claude's memory, chat history, conversation summaries, or user-generated or uploaded files and must
not persistently store or use conversation content to build user profiles or attempt to make any changes to Claude's
behavior across sessions." bowline's memory backup extracts Claude Code's memory folder and pushes it to a remote, its
curation reads and rewrites the memory, and its purpose is how Claude behaves across sessions. By submitting, the
author warrants that the software's ordinary use complies with the Policy. bowline declares no MCP servers, and its
hooks and skills run Python on the user's machine, so the statement about code is not true of it either. The
validation had already said that the directory will later accept command hooks only from Verified organizations.

**The decision.** The first user's words: "let's don't release for now ... we just use the marketplace and it's
enough for now". bowline reaches people through its own marketplace, which none of these rules govern. Nothing built
for the directory is undone: the plugin's own folder, the hooks in program-and-arguments form, the privacy policy and
the `release` branch stay, because each is right for the marketplace too and keeps a later submission one step away.

**Not chosen.** Cutting bowline down to fit: without the memory features much of its value is gone, and its hooks would
still run code. Agreeing on a generous reading of the statement: an attestation is a promise, and this one would not
be true. Asking Anthropic first remains open to the author, for whether a plugin that manages CLAUDE.md files and backs
up Claude Code's memory at the user's request is acceptable, and how a plugin with command hooks should answer.

## 2026-11-16: a memory note that names many commits is a warning

**The question.** The doctor measured the memory index and the backup, never a note. The first user asked whether
memory notes should be kept to a length, after a search of theirs showed a capped output, and whether bowline's
documentation already covers it. It does not, for three reasons found in 0.7.0. The rule that keeps the index short
moves the detail into the notes ("fold its rounds into one line ... and move the detail into its own file"), so a
project that follows it well has a small index and notes that keep growing. The only thing that shortens a note is
curate-memory's TRIM verdict, which the doctor suggested only when the index neared its cap, so a careful project was
never prompted. And a note is read whole whenever it looks relevant, so one that keeps every finished round spends
context at every read and buries what is still open.

**The decision.** The doctor warns when a note names `memoryNoteCommits` commits or more (10 by default), and points to
curate-memory. `bowline memory status` lists every note with its lines, its bytes and the commits it names, the largest
first. The memory rule in the templates and in bowline's own `CLAUDE.md` gains one sentence: once the repository
records a finished piece of work, the note keeps a pointer to that record and its last commit, nothing more.

**Why commits and not lines.** No Claude Code limit makes a line count meaningful for a note: notes load on demand,
whole, and the Read tool reads up to 2,000 lines by default, far past any note. On the first user's real memory, 18 notes
of 15 to 57 lines, sizes did not tell the log from a long reference note (5.0 KB against 4.6 KB), and the commits did:
the progress note that had become a log named 16, the most of any other was 6, and that was a finished item folded as
the rule asks. Folding names commits, so the count grows exactly with finished work kept in full. A commit is 7 to 40
lowercase hex digits with a letter and a digit, standing alone; front matter, UUIDs and path segments do not count,
because the first run counted a job's scratch folder in a path.

**Why a warning and not a note.** Only problems and warnings reach a person at a session's start and in the reminders;
a note appears only when someone runs the doctor, which is the gap this closes. The reminder's identity is the
finding's words with the numbers blanked, so a note that keeps growing is one reminder, not one per reply.

**Not chosen.** A line or byte limit per note, for the reason above. A note-level finding, for the reason above.
Counting dated entries: a note keeps the dates that carry meaning, so dates do not mark finished work.

## 2026-11-16: a folder of many repositories

**The question.** A person ran `init` and the doctor from a plain folder of well over a hundred repositories on a slow
mount. Four
things went wrong. `init` could not install the gate there, yet wrote a rule and two skills that told Claude to run
`.claude/scripts/gate.py`, which did not exist, and said "this repository" of a folder. Each row of the folder's table
took the first line of the repository's `CLAUDE.md`, which was as often a warning or a rule as a description, cut at a
hundred characters. The doctor ran past Claude Code's two-minute command limit and printed close to two thousand lines, most of them
three findings repeated for every repository, and nothing until the end. And `init` printed every name twice.

**The decisions.**

- The gate goes where commits are made. `scripts` and `githook` are folder items when the folder is a git repository,
  installed as for a repository; in a plain folder `init` refuses them and says that `git init` comes first. The
  folder's rules, skills and README have their own templates, `templates/folder/`, worded for a folder, and name the
  folder's copy of the gate only when there is one; otherwise they say that none is installed, why, and that the
  plugin's hook still gates every commit Claude issues in a repository below. The plan marks those files "without the
  gate". A repository's own templates are unchanged.
- A row's description is chosen, not taken. The README's first paragraph that describes, then the package's
  description (package.json, composer.json, pyproject.toml, Cargo.toml, a .csproj), then the first describing
  paragraph at the opening of the `CLAUDE.md`, before its first section. A line that starts with a list marker, a
  bold or quoted mark, a word that instructs (never, always, must, stop, important, and the like), a line in capitals,
  or a line that ends with a colon never describes. Whole sentences only, up to 160 characters; a first sentence over
  240 leaves the row for the person. The plan says which rows came from where, and `--no-describe` fills none.
- The doctor's time was git, not printing. A profile of 139 made-up repositories found 1,534 git processes, eleven per
  repository: three file listings for the size check, each with its own `rev-parse`, and "which folder is this
  repository in?", asked three to six times per repository, rescanning the whole folder every time, with one git call
  per child when the folder is a repository. Now the folder's layout is worked out once per run, the folder's tracked
  children are one git call, the size check lists a repository's files once, and autosplit reads `.git` without git:
  three git processes per repository. Eight repositories are measured at once. On Windows the run went from 21
  seconds to 1.8, and on WSL over `/mnt/c` from 44 to 2, with the report unchanged before the output changes below.
- The report says a repeated finding once. In a folder, a finding found the same in several repositories, the same
  severity, words, why and fix, is one finding with an `in:` line naming them, its why and fix once; a finding about
  the folder itself stands alone, since the folder is not one of its repositories. The totals and the exit code count
  the findings one by one, as before, and `--brief` and the reminders read them one by one, unchanged. Each
  repository's sizes print as it completes, in order, a line on standard error marks every tenth of the way, a
  repository whose rules and skills are all zero gets no line for them, and `--verbose` restores everything one by one.
  `--folder-only` measures the folder alone.
- A list of names shows ten. Every list of repositories init or the doctor prints shows the first ten and how many
  more, and says the count and the reason once; `--verbose` names them all.

**Why the layout may be remembered for a run.** A run of bowline creates no repository, so which folder is a
repository's top, and which repositories a folder holds, stays true until it ends. File listings are never kept: a run
writes files, and the autosplit worker measures a worktree it just made.

**Not chosen.** An ignore line for "every folder that holds a `.git`": git cannot express it, so `.gitignore` keeps one
line per repository, and the README shows the allowlist a person may write instead. Changing `--brief` to show the
problems first: it was asked to stay as it was.

**Left for later**, each a concrete piece of work this round did not do:

1. The folder's `CLAUDE.md` holds one table row per repository, so with about 140 repositories it passes 200 lines and
   the doctor flags the file `init` just wrote. The table could move to a page the `CLAUDE.md` points to once the
   folder holds more repositories than fit.
2. `budget` from a folder still prints one summary line per repository; it could list only those with something in
   them, as the doctor now does.
3. A rule or a skill written without the gate stays as it is after `git init`, because `init` never overwrites; the
   plan could say which files would read differently now that the gate can be installed.

## 2026-11-21: the crew, for sessions that work side by side in one repository

**The question.** The first user runs several Claude Code sessions at once on one repository, each in its own git
worktree, each pushing to the same branch after a rebase. For two days the sessions coordinated by hand: they listed
one another, sent messages saying which files each would touch, read the machine's process list for one another's
test runs, checked the ports the person's own servers listen on, and waited in a loop until nobody else's tests ran.
Three things still went wrong. One session saved an older copy of a shared memory note over the file and erased four
notes another session had added. Two sessions took the same roadmap number. And checks crashed or timed out under
another session's test suite. After a rebase, a build's stamp also named a commit that no longer existed. Should this
way of working be a standard, and should bowline hold it?

**The decision.** Yes, as one skill, `crew`, and one command, `bowline crew`, with checks in the doctor and hooks
after the git commands that matter. bowline lists and records what a script can see; Claude says the rest to the other
sessions with its own tools, `ListAgents` and `SendMessage`, and the skill says when. The pieces, each with the loss
it answers:

- **Who is here.** `bowline crew` lists every worktree with its branch, its distance from the pushed branch, its
  uncommitted files, when a session last worked there, its processes that are heavy or listen on a port, the files
  changed in more than one worktree, the claims and the turn. A session's start gets one line when another session
  worked in the repository in the last half hour, and nothing when it is alone, so a session alone pays nothing.
- **Claims.** A session takes a name, such as `roadmap:124`, before it works on the thing, and a second session is
  refused with the holder's name. `claim <list> --new` takes one past the highest number in the pushed branch, in
  every worktree's copy of the file, committed or not, and in every claim. Reading the other worktrees' copies is what
  makes it hold even when a session forgot to claim: the two sessions that took the same number had each written it
  into a file the other could have read.
- **Shared files are edited.** What was measured on 2026-11-21: Claude Code's Write tool refuses a file that changed
  since it was read, and its Edit tool puts its replacement into the file as it is now. So a note is lost in two ways
  only: a whole-file write from a shell or a script, or a session that is refused, reads the file again, and sends the
  text it already had. The skill's rule closes both. For what slips through, each commit of the memory backup now
  names the session whose reply it follows, and the doctor warns when one session's commit removed lines another
  session's commit had added within a day and no note holds them now.
- **The turn.** `crew run -- <command>` waits until no process matches the repository's heavy patterns and no other
  `crew run` holds the turn, takes it, and runs the command. The turn exists because watching processes alone has a
  gap: two sessions that wait both see the machine go quiet at the same look and both start.
- **After a rebase and a push.** A hook after `git rebase` and `git pull` says when a number appears twice or a stamp
  names a commit the branch lost; a hook after `git push` says who waits on it. Both are silent otherwise.

**Where the claims live.** In the repository's git folder, under `bowline/crew/`, beside the autosplit records: every
worktree of a repository shares that folder, nothing in it is ever committed, and it needs no service. Not chosen: the
memory folder, which every worktree also shares, because the backup would commit each claim after every reply and the
notes are for what should outlast a session; a file in the repository, because a claim must be seen before a push,
not after one.

**Why a session is recognized by three signs.** A script cannot ask Claude Code which sessions are open. What it can
see is that each worktree has its own project folder in Claude Code's configuration, and that a session started there
writes its transcript there as it works. Only the folder's listing is read, never a transcript. That sign alone
missed the first session that worked beside the one building this: it had been started in another repository and
worked in a worktree of this one by path, so its transcript was in the other repository's project folder, and the
look said nobody had worked there while that session held three claims. So the last sign of work is the newest of
three: a transcript, the worktree's own git folder being written (a commit, a staged file), and a claim. All three are
observed, not documented; the line at a session's start is a hint that points to the skill, and `ListAgents` is the
list.

**What a second session found by using it.** Before the release, a session with a related task ran the uncommitted
command from its own worktree and on the first user's repository, and sent eight findings; each changed the command.
A look ran `git status` in every worktree, which refreshes that worktree's index and can make the other session's own
git command fail on the index lock: every git question is now asked with `--no-optional-locks`. A session that waits
on another's work heard nothing until a push, though a session on a branch of its own commits long before it pushes:
the hook now speaks after a commit too. A claim's key was shown with its case folded: keys are compared folded and
kept as typed. On the real repository the list of files changed in two worktrees named twelve files, one of them in
two running sessions' worktrees, which nobody had noticed, and it also named the roadmap and the design document,
which every session changes by rule, and four files of a worktree nobody had touched for three weeks: so the
repository names its shared records (`crew.shared`), which are listed apart, and a worktree with no sign of work for a
day is marked quiet. A branch cut from another's commit made every file of that commit look changed twice: a file now
counts only when two worktrees hold different content of it, compared by the content's id. Two worktrees made from
another system's view of the disk were left out without a word: they are named. The person's git showed a signature
line before every commit in `git log`: the memory's history is read with `--no-show-signature`. And reading every
worktree of that repository cold took over two minutes, far too long for a hook that runs before an edit: the look
keeps what it measured in the repository's git folder, `crew refresh` measures again and prints nothing, and such a
hook reads the record.

**Why the doctor never quotes a lost line.** The memory-backup skill says that a note's content is shown only to a
person who asked for it. The finding counts the lines and names the note and the commit; `bowline memory losses`,
which a person or Claude runs on purpose, lists them.

**Why a loss is a warning that can be wrong.** A commit cannot say whether a removal was a mistake. A session that
works a note another session queued an hour ago and takes it off the queue looks the same in the history as a session
that saved an older copy over the file. The check takes the side that loses nothing: it warns, shows where the lines
are, and `memory losses --meant <commit>` records that a removal was meant. Lines that are moved to another note, or
put back, are never reported, because the check asks whether any note holds the line today.

**What stays the repository's.** Which processes are heavy, which ports are the person's own, which lists are
numbered and by which pattern, which files are stamps and how each is remade: all in the repository's
`.claude/bowline.json`, under `crew`, empty by default. The order of a repository's checks, and which may run
together, stay its own rules; the turn adds only that one heavy command runs at a time across every session. A short
unscoped rule for such a repository is a template the skill offers, not something `init` writes, because a repository
where one session works at a time should not pay for it at every session's start.

**What bowline does not do.** It never stops a process: the wait ends by itself or times out and names what runs. It
never sends a message. It never writes into another worktree. A heavy pattern that matches a server a person keeps
running would make every wait time out, which is why the patterns are each repository's to write.

**Not chosen.** A hook that refuses a write to a memory note: the Write tool already refuses the stale ones, and a
shell command's target cannot be read reliably from its text. A default list of heavy programs: a person's own
watcher would match it and never go quiet. Measuring the processor's load instead of naming processes: a load number
does not say whose work it is, or when it will end. Dropping a waiting claim after the push it waited for: the push
may hold something else, so the claim stays until the session that waits gives it back.

**One rule, with both halves (added the same day, after the release).** While 0.10.0 was being built, the first
user's repository wrote its own rule about working beside other sessions. Half of it was what the crew's template
already said. The other half was new: a task of its own gets a session of its own, parallel sessions where the pieces
allow it, a new subject moves the round first, and reading and checking stay in subagents; and one rule of the first
half, split the work by files and agree before editing a file another session changed. The user asked, through the
session that works there, that bowline ship one rule holding both, because two rule files with one title would make
a reader wonder how they differ. So the template has two sections, the skill has a seventh step, and the conventions
page names each habit with its loss. The cost is size: about 4,000 characters of the 10,000 the unscoped rules may
use, where the first template took 1,700, which is why the skill tells a repository to drop the rules it does not
need.

**Left for later**, each a concrete piece of work this round did not do:

1. A git `post-rewrite` hook in the repository, installed by `init` beside the pre-commit hook, so that a rebase a
   person makes outside Claude Code is checked at once; today the doctor finds its traces at the next session's start
   or after the next reply.
2. The commit gate's hook matches only the Bash tool (`"matcher": "Bash"`, `Bash(git commit*)`), so a `git commit`
   that Claude issues through the PowerShell tool is not gated by the plugin; the crew's hooks match both tools, and
   the gate's should.
3. Claims across machines. The claims live in one machine's git folder; two people's sessions on two machines meet
   only at the remote.
4. From a folder of repositories, the line at a session's start says nothing about other sessions; it could look at
   each repository's worktrees.

## 2026-11-21: a warning before an edit of a file another worktree holds

**The question.** After a round in which three sessions worked on one repository without a collision, the first user
asked to keep how they did it as a standard, "where possible", in bowline. Most of that behaviour had come from the
instructions the Claude desktop app gives Claude, which another client and another contributor never see. A rule in
the repository makes it the repository's own; what makes it hold without anyone remembering is a hook. The crew, built
the same day by another session, covers who is here, claims, shared files, heavy checks and rebases. What it did not
have is the moment that matters most for a file: the edit.

**The decision.** A PreToolUse hook on Edit, Write and NotebookEdit, `crew before-edit --hook`. When another worktree
holds the file about to be edited, Claude is told which worktree and branch hold it, how, and the last sign of work
there, and is asked to agree with that session who changes what and to name the agreement in the commit message. It
is part of the crew: one feature has one name, one settings section and one rule template, so this version adds no
second word for it.

**Why a warning and never a block.** The hook answers with `hookSpecificOutput.additionalContext` and no
`permissionDecision`. The documentation says a hook that reports no decision lets the tool call continue "through the
normal permission flow", so the person's own approvals are untouched and nothing is auto-approved. A block would be
wrong more often than right: bowline cannot know whether a session still works in the other worktree, whether the two
sessions already agreed, or whether the file is one both are meant to add to. A check that stops work on a guess gets
turned off; one that says what it sees and what to do is read.

**What counts as held.** A change there that is not committed; a commit there that is in neither the pushed branch
nor the branch being edited; or a claim `file:<path>`. The second was learned by building it: this feature's branch
was cut from the crew's branch before that was pushed, so every file the crew's commit touched looked changed in both
worktrees. The hook therefore asks git, for the one file, what the other branch holds from where the two branches
part; nothing means this branch already has the change. The claim was learned the same way: the session that built
this held claims on three files and the other session edited them all the same, because nothing read a claim at the
moment of an edit.

**Why the hook measures nothing.** It runs before every edit, and measuring nineteen worktrees one after another took
140 seconds on the first user's repository, on a slow disk with stale indexes. So the hook reads the record the crew
keeps (`changed.json`), starts `crew refresh` detached when the record is older than `crew.changedCacheSeconds`, waits
two seconds, and answers from what it has. A file another session changed in the last minute may be missed at one
edit and is caught at the next; an edit never waits for a disk. A record over an hour old says nothing true about who
works here now and is not used.

**Why the launcher answers when it can.** Starting Python took 1.3 seconds on a machine where other sessions ran test
suites, and this hook runs before every edit of every session in every repository that has bowline. Most repositories
have one worktree. `run.mjs` reads the hook's JSON, walks up from the edited file to its `.git`, and exits when that
is a folder with no worktrees under it. A worktree's own `.git` is a file, which already means there are two.

**Why once per session and file.** A warning repeated at every edit of one file is read past by the tenth. It is said
again when the state changes: another worktree joins, or an uncommitted change becomes a commit.

**Why the doctor's finding is a note.** A repository can have several worktrees with no parallel session: Claude Code
makes one for a subagent, and a person keeps a second checkout. A convention is offered, not pressed, and only
problems and warnings are said at a session's start. The hook does the telling when there is something to tell.

**How it was built.** Beside the session that built the crew, in a worktree of its own, each telling the other which
files it took. The two collided once in three files while messages were queued; neither lost work, and the claim check
above came out of it. The second session's findings from using the crew for real are in the crew's entry.

**Not chosen.** A settings section and a rule template of its own, as first asked: the first user agreed that bowline
ships one rule for working beside other sessions, and the crew's template has it. A list of every other worktree's
changed files at a session's start: the crew's one line says that others are at work, and the list is `bowline crew`.
A cache of its own: two records of one thing in one folder disagreed within minutes.

**Left for later**, each a concrete piece of work this round did not do:

1. An edit made through a shell command (a redirect, `sed -i`, a script that writes the file) is not seen: the hook
   matches the three editing tools. The Bash and PowerShell tools name no file, so this needs the changed paths that
   Claude Code reports after a shell command.
2. A session that edits and stages nothing leaves no sign of work for the others until its files are measured. The
   hook could record "a session edited here" in the repository's git folder, and the crew's last sign of work could
   read it, which would also name sessions started in another folder.
3. The warning names each worktree in full. With many holders of one file it grows long; it could name the two with
   the newest sign of work and count the rest.

## 2026-11-21: sessions that collaborate

**The question.** The crew keeps sessions out of each other's way. While it was being built, two sessions with
related tasks worked on it side by side. The first user's words, as one of the two sessions passed them on: "i would
potentially want that as a skill within itself - 'to collaborate between the sessions' - so they would enrich the
experience of each session - since they can check things together and work together as a team to make sure things or
think better together, and sync together." To the session that built it they said: "yes the 'collaboration' sounds
good in my opinion, but plan it first", and, after the plan, "Yes, build it". What does such a skill hold, and does it
need anything a script can give?

**The decision.** A skill of its own, `collaborate`, and one command, `crew say`. The skill is the moves that
worked in that round, each with what it answered. Say your subject before you design: two sessions had been started
on the same feature by two different sessions, and neither knew until one saw the other's branch. Exchange file lists
before either edits: both sessions did, and it is what let them split one feature. Ask for a trial: the second
session ran the first one's uncommitted command from its own worktree and on a large repository, and sent eight
findings, each of which changed the command before its release. Ask what the other sees: one session had measured
the real repository and the other held the approved plan. And sync, with a look before any step that cannot be taken
back.

**Why a status each session writes.** Three things went wrong with messages alone. They arrive when the other
session next looks, so several times in one round two messages crossed and each session acted on an order the other
had already changed. A report that the desktop app passes on to another session is cut at 400 characters. And a
session that needed a neighbour's last report said it read about 240 messages of that conversation to find it.
`crew say` keeps a few sentences per worktree beside the claims, and the look shows them: the state is there, whole,
whenever anyone looks, and a message only says that it changed. The session chooses the words, so bowline still opens
no transcript, and it works where a client has no tools for messages between sessions.

**Why it is refused over its limit, not cut.** A cut report is the loss this exists to prevent. Six hundred
characters hold what is done, what is waited on and what is asked, and a look at ten worktrees can still be read at
once.

**Why its own skill.** The crew skill is read by a session that must not collide, at the moment it is about to take
a number or run a check. This one is read at another moment and for another reason: when a session could use
another's help. Claude decides which skill to load from its description, and one description cannot say both. The
crew skill points to it in one sentence.

**What another session's word is worth.** In that round, sessions wrote to one another "the user confirmed" and "the
user asks" several times, each time truthfully. The skill still says that such a sentence is a report: it cannot
approve a push, a release or a deletion, and a session acts on it only for work that is already its own to do. A
skill that made sessions trust each other's reports of approval would turn any one session's mistake into every
session's.

**Not chosen.** A hook that puts another session's words into Claude's context on its own, such as a question
waiting for this worktree: text that arrives unasked from another session reads like an instruction, and the look,
which Claude runs on purpose, shows the same words as data. A shared notes file that every session writes: that is
how one session erased another's notes, and the reason each session has a status of its own instead. A history of
what each session said: the commits are the history, and a status is the present. Sending messages from bowline: a
plugin has no tool for it, and Claude does.

**What a trial of it found.** The session that had tried the crew tried this too, from its own worktree, before any
release. It asked that the look set a session's words apart from its own lines, since a status may hold a sentence
that starts like one of them: they are in quotation marks now. It reported that a refused status exited with 0;
that did not happen again here, where it exited with 2, and the session then found its own cause: it had piped the
command into another, and read that one's exit code. The code is 1 now all the same, as for a claim another worktree
holds. And it proposed that the warning before an edit repeat what the holding worktree said. The warning says only
that it said something, when, and that the look shows it: a hook's text arrives unasked, and the reason above for
keeping another session's words out of it holds there too. The session that proposed it agreed.

**Left for later**, each a concrete piece of work this round did not do:

1. A question to one worktree that stays visible until it is answered, beside what a session says of itself, for a
   client with no messages between sessions; today the status holds the question in its words.
2. The look could mark a status older than its worktree's last commit, since it then describes work that has moved
   on.

## 2026-11-21: a background process on Windows gets a console that is never shown

**The question.** How does bowline start a process that keeps running after the hook that starts it returns? Two do:
the autosplit worker and `crew refresh`. On Windows both were started with `DETACHED_PROCESS`.

**What went wrong.** A process started with `DETACHED_PROCESS` has no console. When it starts a console program, such
as git or Python, Windows gives that program a new console, and the new console is visible; on Windows 11 it opens as
a Windows Terminal window. The first user saw several windows open and close within about five seconds, roughly once a
minute, and each one took the focus from the game they were playing. A process watcher found seven windows in 5.5
seconds, one for each git and Python that a single autosplit worker started while bowline's tests ran. The starts the
hooks make behave the same way.

**The decision.** `common.background_start()` gives the arguments for every such start. On Windows they are
`CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP`: the process gets a console of its own that is never shown, every console
program it starts shares that console, and its own process group keeps a Ctrl+C meant for the session away from it.
Windows ignores `CREATE_NO_WINDOW` when `DETACHED_PROCESS` is also given, so the old flag is removed, not added to. On
Linux and macOS the process gets a session of its own, as before.

**Not chosen.** Starting the worker with `pythonw.exe`: it has no console either, so the programs it starts would still
open windows. Passing `CREATE_NO_WINDOW` to each git call inside the worker: it works, but every later call would have to
remember it, and one that forgot would bring the windows back.

## 2026-11-21: several sessions in one repository is the usual case

**The question.** A session set the crew up in a second repository, the day the crew was released, and sent three
gaps. Nothing points a repository to the setup: `init` does not mention it, and it is the last section of a skill
that a session opens only by choice. The rule template writes `bowline crew` as if it were a command, and a session
that types it finds no such program. And the template never names `/bowline:collaborate`, which came after it. All
three were checked against the code and hold, and the first user said: "Yes, build them". The first build gave the
line at a session's start only when another session had worked in the repository in the last half hour. The first
user then asked: "why wait 30 minutes and not 1 minute or even better - immediately once a new session is created?",
and said: "you should assume always that several sessions work in the repository as the default".

**What the 30 minutes are.** Not a wait. The look happens the moment a session starts, and `crew.activeMinutes` says
how long a sign of work counts, so that a session which is thinking, or waiting for a check, still counts as there.
But the question found a real gap: the first session of the day looked, saw nobody and was told nothing, and the
second one started a minute later. The first was never told, unless it happened to edit a file the second held.

**The decision.** Two parts. First, every session's start in a repository gets the line, whether or not another
session is seen (`crew.assumeOthers`, true by default). It names the places where another session worked lately, or
says that none shows now and that one may start at any moment, and it names `/bowline:crew` and
`/bowline:collaborate`. When the repository has no rule about working beside other sessions (the test the doctor's
note already uses: a heading that names other, parallel or several sessions), the line also carries the rule's main
points and says that the last section of `/bowline:crew` sets the repository up. Second, a session that is already
running is told when another one appears: the hook before a prompt looks again and names each place where a sign of
work has shown since the session was last told, once. The names it has given are kept beside the reminders' record,
in the repository's git folder.

**What it costs.** Every session's start in every repository now carries the line: about 500 characters with a rule
and about 930 without one, of the 10,000 a hook's output may hold. The hook before a prompt now asks git for the
worktrees and reads when a few folders were written, on every prompt, where it only read one small file before. This
reverses a choice made a day earlier, that a convention is offered and never pressed at every session's start; the
first user's words above are the reason, and the doctor's note about a repository with several worktrees and no rule
stays as the long form for a person who reads the report.

**The decision, for the template.** It says in one sentence that `bowline crew` is the plugin's script and that the
skill gives the full command, and it has a point about working as a team. Every session reads the template at its
start, and the second repository's unscoped rules already took 9,504 of their 10,000 characters, as that session
reported, so the other points were worded shorter until the template was the size it had been, 4,036 characters.

**Not chosen.** A shorter `crew.activeMinutes`, such as one minute: it would not have told the first session
anything, and it would forget a session in the middle of a long check. A question in `init` about several sessions:
with several sessions taken as the usual case there is nothing to ask, and the init skill offers the setup. Writing
the crew's settings from `init`: only the person knows which checks are heavy, which ports are theirs and which
lists the sessions extend. Making `bowline` a real command: Claude Code's plugin reference, read on 2026-11-21, says
that files in a plugin's `bin/` folder "are on the Bash tool's `PATH` while the plugin is enabled", says nothing of
the PowerShell tool, and says that claude.ai and Cowork do not install a plugin that has this folder. The first
user's sessions type their commands in PowerShell, so the name would work in one tool and fail in the other, and the
plugin would install in fewer places. This was read, not tried.

**Not decided here: autosplit on by default.** Another session passed on the first user's words: "I feel like
autosplit should be default to true 'branch' and crew and collaboration should be default true too". The second half
is what this entry does. The first half is not done: `autosplit.enabled` is false in `defaults.json` because its
worker spends money, up to `autosplit.maxBudgetUsd` for a split, and makes a branch; a plugin installed for a
person's whole account would then start paid runs in every repository they open, their own or not. The session that
passed the words on proposed that `init` write `"autosplit": {"enabled": true}` into the repository's own
`.claude/bowline.json` and name the cost in its plan. That is a decision about the person's money, so it waits for
their word in the session that would build it, not for a word passed on. Decided on 2026-11-24: it stays off, in
the last entry of this page.

**Left for later**, each a concrete piece of work this round did not do:

1. `init` offers autosplit for the repository it sets up, naming the cost, once the person has decided the default.
   Done on 2026-11-28, with the doctor's offer beside it: the last entry of this page.
2. The setup could propose settings it can see: a roadmap file with numbered items, a test runner the repository's
   own files name. A runner in watch mode never goes quiet and must not be proposed as a heavy process.
3. After a commit, when other sessions are at work and this worktree's status is older than the commit, the hook
   could remind the session to write a new one with `crew say`.
4. A session in the middle of a long turn is told of a new session only at its next prompt; until then the warning
   before an edit covers the file both would change. A hook after a tool call could tell it sooner, at the price of
   a look after every tool call.

## 2026-11-21: a message that stops being true is corrected

**What happened.** The day the collaborate skill was released, a session that works on bowline changed one file in
a second repository, for a session that works there. It wrote to that session that the commit was not pushed and
that the push was for the first user or for a session of that repository. Minutes later the first user told the
first session to push, and it pushed and removed its worktree. It sent nothing more. The second session then asked
the first user to approve a push that had already happened, and the first user asked why it had not been told.

**Why the skill did not prevent it.** Three reasons, as the second session named them. The skill said to keep the
state where anyone can read it and to use messages to say that it changed, but never that a message of your own
which stops being true needs a correction. The session that waited had not written its wait down, so the check
after the push told the pusher that nobody waited. And the crew's records are one repository's: the two sessions
work in different repositories, so in each one the other is no neighbour at all.

**The decision.** The skill gets three additions, and no code. A message that stops being true needs a correction,
one line in the same turn that names the message it corrects; the examples are the ones that happened. A session
that needs another's branch or commit first records it with `crew claim waits:`, in the step about exchanging file
lists, where a session that splits work reads it. And the skill says that the record is one repository's, so that
between repositories the messages carry everything.

**Not chosen.** A reminder from the hook after every push to correct what was said: the hook cannot know what a
session said to whom, and a line after every push that is usually about nothing teaches a session to skip it.

**Left for later**, each a concrete piece of work this round did not do:

1. The check after a push looks at the repository of the session's own folder. A push made in another repository,
   by changing folder inside one command, is checked against the wrong one; the check could read the folder the
   command names.
2. A wait across repositories: a session could record that it waits on a branch of another repository on the same
   machine, and that repository's check after a push could name it.

## 2026-11-21: a record that Windows refuses to replace is tried again

**What happened.** Two tests that wait for the autosplit worker failed in about half of the full test runs on one
Windows machine, and never on GitHub's machines: the split's record stayed at "running" for the whole 120 seconds.
A busy machine was the first guess. It was wrong. With the stand-in for claude the worker needs about one second,
and repeated outside the suite, 2 of 40 workers and then 3 of 60 stayed at "running" while the others were ready
within two seconds. Each one that stayed had ended with the same traceback in its log: `PermissionError: [WinError
5] Access is denied`, from `os.replace()` in `save_state()`, at the save that follows `git worktree add`. One run
of the two test modules failed the same way, with the same traceback.

**The cause.** bowline saves a record by writing a file beside it and putting that file in the record's place, so
that a reader never sees half a record. On Linux and macOS that step always works. On Windows it is refused for as
long as any other process has the record open, unless that process opened it in a way Python's `open()` does not.
The test reads the record every 0.2 seconds, and the worker's second save falls about 0.2 seconds after the hook
returns, which is when the test reads for the second time; that is why it happened far more often than two short
moments would meet by chance. A reader is not even needed: of 300 saves made one after another with no reader at
all, 10 were refused at first, by something else on the machine. Every refusal was over within 17 milliseconds.
The worker did not wait: the error ended it, the record stayed at "running", the branch and the worktree stayed,
and the hook starts nothing for a file that has a record.

**Did the hidden console cause it.** No, and it is likely what made it frequent. The save, the reader and the
refusal are the same before and after the start flags changed, so the fault was there from the first version of
autosplit. With `DETACHED_PROCESS` every git and Python the worker started opened a console window, and a process
watcher counted seven of them in 5.5 seconds; since the change the same worker is done in one second, and its saves
fall in the first moments after the hook returns, when the test reads most closely behind it. This part is reasoned
from the timing and was not measured: running the old flags many times would have opened hundreds of windows on
the first user's screen, which is what the change was made to stop.

**The decision.** `common.replace_file()` puts a file in its target's place, and on Windows tries again when the
step is refused, with a short pause that doubles, until five seconds have passed; then it raises the error. The
three places that save a record this way use it: `autosplit.save_state()`, `crew.write_json()` and
`doctor.save_watch()`. Five seconds is about 300 times the longest refusal measured and still short for a hook
that a reply waits on. On Linux and macOS an error from that step is a real one and is raised at once. In the
worker, the save that names the worktree moved inside the block that always removes the worktree and records how
the worker ended, so that a failure there, of any kind, is recorded as "failed" with its reason. With the change,
none of 60 workers stayed at "running", and none of 200 in a second sample.

**The tests.** The wait of 120 seconds stays: it was never too short, and a longer one would only have hidden a
worker that died. Both tests now use one wait, `wait_for_split()`, which fails with the record as it stands and the
end of the worker's log, so the next stall says what the worker last did. Two new tests fail without the fix: one
holds the record open as a reader does while it is saved, and one refuses the save after the worktree was made and
checks that the worktree is gone and the record says "failed".

**Not chosen.** Opening the record for reading in the way that lets Windows replace it: Python's standard library
has no public call for it, and it would do nothing about a virus scanner or any reader that is not bowline. A lock
file around every read and write: it makes every reader wait on every other one to solve a refusal that lasts
milliseconds. A longer wait in the two tests: the worker was dead, not slow.

**Left for later**, each a concrete piece of work this round did not do:

1. A record at "starting" or "running" whose process is gone. A worker can still die without a word: the machine
   restarts, the process is stopped, or a save is refused for longer than five seconds. `bowline autosplit status`
   and the doctor then say "being prepared in the background" for good, `discard` refuses the record because it
   takes the worker to be running, and the person clears it by hand. The doctor could say that the process named in
   the record is gone, and `discard` could accept such a record and remove the worktree it left. *Done the same
   day, after 0.13.3: the entry "a worker that is gone is told from one at work" below.*
2. The old start flags were not run again, for the reason above, so how often the refusal happened before the
   change is not known.

## 2026-11-21: a worker that is gone is told from one at work

**The question.** A split's record says "starting" or "running" while its worker is at work, and the worker writes
"ready", "merged" or "failed" before it ends. A worker that is stopped, or whose machine restarts, writes nothing.
Its record stays at "running", and three things followed from that: the doctor and `autosplit status` said "being
prepared in the background" for good, the hook started nothing because the file had a record, and `autosplit
discard` refused because it took the worker to be running. The person had to remove a worktree, a branch and a file
under `.git` by hand. How does bowline tell such a record from a worker at work?

**The decision.** At "running" the record names the worker's process, and bowline asks the system whether a
process with that id exists (`common.process_alive()`); one that does not exist is certain. At "starting" there is
no process id yet, because the hook writes the record before the worker begins, so the record's age decides: the
worker writes "running" as its first act, within a second, and after two minutes at "starting" none ever began.
`autosplit.worker_gone()` gives the reason in words. The doctor reports such a split as a warning that it "stopped
without recording how it ended", `autosplit status` and `show` say the same, and `discard` accepts the record: it
removes the worktree that has the split's branch checked out, found through `git worktree list`, and the temporary
folder made for it, then deletes the branch and the record. When git cannot remove the worktree, because a program
still uses the folder, `discard` says so and keeps the record, so that it can be run again.

**What it does not do.** The hook does not clear the record and start again on its own. After a failure autosplit
never tries again by itself, because a headless session costs money, and a worker that vanished is a failure of the
same kind; the person reads the log and decides. And a process id can be given to a new process after the old one
ended: then some process has the id, bowline takes the worker to be at work, and the record stays as it was before
this change, to be cleared by hand. That is the safe side of the mistake: bowline never removes the worktree of a
worker that may be at work.

**Not chosen.** A file the worker touches every half minute, read as a heartbeat: it needs a thread in the worker
beside the session it waits on, and a machine that slept reads as a dead worker in the first moments after it
wakes, when `discard` would remove the worktree of a worker that is about to go on. Comparing the process's start
time with the record's, to rule out a reused id: the standard library reads a start time on Windows and Linux in
two different ways and not at all on macOS. Starting `tasklist` or `ps`: a program started by the doctor at every
session's start, for a question the system answers in one call.

**Left for later**, a concrete piece of work this round did not do:

1. A record that is empty. The hook creates the record's file first, empty, so that two hooks cannot both start a
   worker, and writes it a moment later. A hook that is stopped between the two leaves an empty file: nothing reads
   it as a record, so the doctor says the split will start after the next reply, and it never does, because the
   file exists. It was not seen to happen. `claim()` could take over an empty file that is older than two minutes.

## 2026-11-21: the crew names the sessions, and a process goes by its session

**The question.** The first user ran six to eight sessions at once in one repository with 26 worktrees and asked
what was happening right now. Answering took eight commands and some guessing, and the look itself was wrong in
three ways. A worktree that was being removed had lost the `.git` file in its folder, so git asked there walked up
and answered for the main checkout: 5,781 files "not committed" and twenty overlaps that were the main checkout's own
diff. A build, `cmd.exe /d /s /c tsc -b && vite build`, was listed as belonging to no worktree, because its command
line names no path, while its child ran in a worktree's `webui` folder. And the line before a prompt said "2 other
Claude Code sessions have started to work ... in this same folder, .claude/worktrees/X": it counted places and said
sessions, and read as one place. The user agreed to the fixes on 2026-11-21 ("about all the other things you
suggested i agree") and to their mock on the first user's repository ("yes do it all").

**The decision.** The look asks Claude Code for its sessions with `claude agents --json`, which lists every session
on the machine, Claude Desktop's included, with its name, its folder, its process and whether it is busy, idle or
blocked. Each session goes under the worktree its folder is in, the deepest when one holds another, and two sessions
in one worktree are both shown, with a warning when both are busy. The look keeps the list in the repository's git
folder, and the hooks read that and never start claude: a hook runs before every prompt. Where claude cannot be
asked, each transcript written lately stands for a session, named by its title line. A worktree whose folder has no
`.git` file is named as broken or being removed and left out of the counts and of the files changed twice. The line at
a session's start and the one before a prompt name each place on its own, say which one is the session's own folder,
name the sessions seen there, and count sessions, one for a place where none is named.

**Why a process goes first by its session.** A process belongs to the worktree of the session it descends from, then
to the one its command line names, then to that of its children when every one of them names the same, then to that
of its nearest parent with one. Two things on the first user's machine set that order. Claude Desktop starts every
session's `claude.exe` with `--project-config-root` naming the main checkout, a session in a worktree too, so every
Desktop session's own process was counted under the main checkout, and a rule that took a parent's worktree carried
that error down to everything the session ran; the option's path is now ignored, and the session's `pid` from the
list decides first. And a rule that looked at any descendant put `wininit.exe` and `services.exe` in the main
checkout, because one of their hundred children was a program in it: children count only when all of them agree.

**Two things found on the way.** wmic, which lists the processes on Windows, writes `&`, `<` and `>` as `&amp;`,
`&lt;` and `&gt;`: the build above showed as `tsc -b &amp;&amp; vite build`, and the heavy patterns were matched
against that text. The table is now read back. And the first entry about the crew said that only a transcript
folder's listing is read, never a transcript: a transcript's title line is now read too, from the last 256 KB of the
file and nothing else, because it is the session's name where claude cannot be asked, and Claude Code writes it again
as the session goes on, so the end holds the newest.

**Not chosen.** Asking claude from the hooks, with a short timeout: it answered in a third of a second on the first
machine and in a second under an empty configuration, which is too long for a step before every prompt, and a hook
that waits on another program is the kind that gets turned off. Reading every transcript whole for its title: the
first user's transcripts reach eight megabytes. Joining a session to its worktree by its processes rather than its
folder: a session that has run nothing yet has none.

**Left for later**, each a concrete piece of work this round did not do:

1. A session started in the main checkout that works in a worktree by path is listed under the main checkout, where
   it started. The processes it starts name the worktree, and could place it there too.
2. A process whose parent ended can be given a parent id that Windows has since given to an unrelated process, and
   then takes that process's worktree. It was not seen; comparing start times would rule it out, which the standard
   library cannot do on every system.

## 2026-11-21: the look puts what waits for the person first, and is plain text

**The question.** With the sessions named, the look was still a list of every worktree in git's order: 26 blocks on
the first user's repository, where the three that waited for the person were in the middle, among thirteen nobody had
touched for hours. And `claude agents` lists a session that ended its reply with a question as plain "idle", the same
as one that is done; on that day three such sessions were in fact waiting for the person. The person asked for a way
to watch and manage all the sessions, as console output "so it would be able to be presented in both a terminal and a
claude desktop", agreed to the list, and said yes to a mock of the printout made from that repository's state.

**The decision.** One model and views drawn from it. `crew --json` prints the model; the printout and `crew watch`
draw from it, so that every view says the same thing, and a later view, such as a page, would draw from it too. The
printout puts each worktree in one group, the first that fits: WAITS FOR YOU (a session asks a question or is blocked,
or its sessions are idle while the worktree holds files not committed or commits not on the pushed branch), AT WORK (a
session is busy, or a heavy check runs), IDLE (one line each), QUIET (one line for all of them, saying whether any
holds work). Then what concerns more than one worktree, with the files changed twice grouped by the worktrees that
share them, because that says which sessions must talk. Plain ASCII, no colour needed for its meaning, every line
within 100 columns, because Claude Desktop shows a command's output in a narrow pane. `crew watch` draws it again every
ten seconds in a terminal kept beside the app, asking the sessions and the processes anew each time and measuring the
worktrees in the background, because a large repository's take a minute.

**The question flag.** `crew say --asks "<question>"` says that a session waits for the person's answer, by the
session's own id, which Claude Code gives every command as `CLAUDE_CODE_SESSION_ID`. The hook after a reply sets it
when the reply's last sentence ends with a question mark, from the reply's text that Claude Code hands that hook as
`last_assistant_message`; the documentation advises that over the transcript. The hook before the person's next prompt
in that session takes it back. Only the question is kept, and `crew.asksFromReply: false` turns the automatic part off.
(2026-12-01: the question may be any of the reply's last three lines, unless that line is a heading; see that
day's entry, a question followed by a line or two that ask nothing.)
A session idle with work not committed is shown as waiting too, as "idle, with work not committed", because that was
the state of the three sessions that waited unseen; it is a guess, and the words say which kind of wait it is.

**Why a commit counts by its content.** A worktree whose branch was rebased onto main and pushed still has its old
commits, five of them on the first user's repository, which read as five commits not pushed. `git cherry` compares
the changes themselves, so a commit whose change is on the pushed branch is not counted as held.

**What the live repository showed while it was built.** A vitest run in one worktree was spread over three places:
its `npx` shells were "in no worktree", because Git Bash's processes report a parent that has already exited, and one
of its workers sat in the main checkout, because the worktrees share the main checkout's `node_modules` through a link
and the worker's command line names that path. A process now takes its children's worktree judged from the bottom up,
and a process whose path names only the main checkout takes its nearest owned parent's worktree when that is another.

**Not chosen.** `crew line` for Claude Code's status line: the person tested a status line on 2026-11-21 and Claude
Desktop sessions do not show one ("the statusline command only shows in this specific session"), and most of their
sessions are Desktop ones; it can be offered later to terminal users. A web page: bowline runs no server, and text
works in both places; a page could draw `crew --json` later. Colour: the meaning must survive a pane that shows none.
Reading the transcript for the last reply: the hook is given the reply, and the transcript may not hold it yet.

**Left for later**, each a concrete piece of work this round did not do:

1. `crew watch` draws the whole printout again each time. On a terminal shorter than the printout the top scrolls
   away; a view that fits the terminal's height, folding the idle and quiet groups first, would keep what waits on
   the screen.
2. A session can also ask through Claude Code's own question dialog, which does not end the reply, so the hook after
   a reply does not see it. What `claude agents` lists for a session waiting in that dialog was not checked; if it is
   "busy", the look should learn to tell it apart. (2026-11-30: it is "waiting", and the look now tells it apart; see
   that day's entry, "a session that waits in its own window waits for the person".)

## 2026-11-21: which worktrees may go, and an order for pushes

**The question.** The first user's repository had 26 worktrees, thirteen of which nobody had touched for hours, and
one being removed had made the look count the main checkout's changes as its own. Which of them may be removed
without losing anything, and who says so? And twice that day two sessions changed one file: the second ran its full
checks, twenty minutes or more, and then met the first one's push at its rebase, so its checks had run on code that
was about to change. The user agreed to both: "about all the other things you suggested i agree".

**The decision, for removing.** `crew prune` names the worktrees that are safe to remove and why each other one is
not. Safe means all of these: nothing in it is not committed, every commit's change is on the pushed branch
(compared by content with `git cherry`, because a rebased commit reaches main under another hash), no session is open
in it, no process runs in it, it holds no claim and no place in the push queue, git does not keep it locked, and it
showed no sign of work for `crew.pruneHours` (six). `crew prune --remove <name>...` removes only the worktrees it is
told, each checked again at that moment, with plain `git worktree remove`, from the main checkout. That command
refuses a worktree with a change or an untracked file and takes ignored files such as `node_modules` with it, which
was tried before this was built, so bowline never needs `--force`, and never passes it. The branch stays. The skill
says that the list goes to the person and `--remove` runs only on their yes: removing a folder is not something to do
on a script's judgment alone.

**The decision, for the order of pushes.** A queue in the repository's git folder that the sessions take a place in:
`crew queue join` before the full checks, `crew queue leave` when the work is dropped. Joining says which worktrees
ahead change a file this one changes, and tells the session to rebase onto that push before its full checks. `crew
run`, the turn for a heavy check, says the same on its way in and runs the check all the same, because the queue is
advice and the check may be one that does not depend on the other's change. After a push that the pushed branch now
holds, the hook gives up the worktree's place and names who comes next and changes the same files, for the session to
tell with `SendMessage`; a push to a branch of its own keeps the place. The look shows the queue.

**Not chosen.** Removing the quiet worktrees on its own: a worktree can hold a person's experiment that only they know
is worth keeping. Deleting the branch with the worktree: the branch costs nothing and is the last copy of its name. A
queue that blocks a push or a check: bowline advises and never stops a person or a session; a check that waits for a
place would turn a twenty-minute check into an hour behind a session that went to lunch.

A worktree whose folder this system cannot enter, such as one made from another system's view of the disk, is named
apart and never offered: it may be in use there.

**Corrected the same day, after the first real use.** 0.14.0 ran `git worktree remove` with the two-minute limit
every other git command of the crew has. On the first user's repository, on Windows, git took longer than that to
delete a worktree with its own `node_modules`, file by file, and was stopped: six of the nine worktrees the user had
agreed to remove were left with no `.git` file and part of their files, and the message said only that git "said
nothing", because the crew's git commands keep no error output. Nothing was lost, since each had been checked to hold
nothing that was not on main, but each folder had to be finished by hand. `git worktree remove` now runs with no time
limit and with its errors shown, the look before each removal after the first is measured again (sessions,
processes and claims; the files are not, because git refuses a change itself), and a removal git stops partway says
that the folder is left without its `.git` file and that nothing in it is lost.

**Left for later**, a concrete piece of work this round did not do:

1. The place in the queue could be taken by the turn itself: a `crew run` of the repository's full checks (a pattern
   in `crew.heavy` the repository marks as full) could join the queue when the session has no place.
2. `crew prune` could offer to finish a removal that git stopped partway: a worktree git lists as prunable whose
   folder holds only files of the commit it was on and ignored files. Until then the person deletes such a folder.

## 2026-11-21: the turn makes room by memory, and each session shows what it holds

**The question.** The turn for a heavy check let one command run at a time, and the first user asked why. The answer
was memory, not processors: their machine has 32 cores and 32 GB, and that day 29.9 GB were in use, 19.9 GB of it held
by Claude Code's 39 processes. The repository's heavy patterns match every `dotnet test` and every `vitest`, so a test
of one file waited twenty minutes behind another session's full suite. Two changes were proposed: let a small check run
beside a full suite, then let two checks run at once where memory allows, sized from what the checks were measured to
take; and show each session's memory, so that the person sees what closing a finished one gives back. The user agreed:
"ok for all".

**The decision, for a small check.** `crew run --small -- <command>` is for a check of one file or a few. It runs
beside the full checks, one small check at a time, and waits for them only when they already take more than the slots,
as when heavy processes no `crew run` started run in two worktrees at once. The session says which kind its check is,
because only it knows: a heavy pattern over a command line cannot tell `vitest run` from `vitest run
src/parser.test.ts` in every repository, and a pattern that tried would be one more thing for the person to write.

**The decision, for more than one at a time.** `crew.slots` (1 unless the repository says more) is how many full checks
may run at once. A heavy process that no `crew run` started takes a slot too, one per worktree it runs in, so that with
one slot a full check waits as it did before, except that a small check no longer holds it up. The heavy processes
below a turn's holder are its own and take no slot of their own. `crew run` measures the memory its command takes,
sampled every five seconds over the command and every process below it, and keeps the peak of each command's last three
runs in the repository's git folder. A check that would start beside another one, full or small, first waits until the
machine's free memory is at least that peak and a tenth more, when its peak is known; a check alone on the machine
starts at once, since it must run some time. The look shows the heaviest checks measured, so that the person can choose
`crew.slots` from numbers: two at a time fit when twice the largest peak is below what is free while no check runs.

**The decision, for each session's memory.** Each session `claude agents --json` lists comes with its process id; the
look adds the memory of that process and of every process below it, and shows it beside the session's name, with the
machine's memory in use in one line. It is the working set, the memory a process has in RAM, as Task Manager and `ps`
report it.

**How it stays compatible.** The first slot is still the file `turn.json`, so a session that runs an older version of
bowline sees the newer one's first turn and waits for it; the other slots are `turn-2.json` and on, and the small
check's is `turn-small.json`. An older version also waits for every heavy process on the machine, the newer one's
checks included, so a mixed day is slower, never unsafe.

**Not chosen.** Choosing the number of slots on its own from the measured peaks: memory free at one moment says little
about the next, and the person knows what else they will open. Stopping a check that grows past its share: bowline
never stops a process. Counting a small check that turns out to be large against the session: the peaks are shown, and
the person sees it.

**What the numbers are not.** A working set counts memory that several processes share, such as a library loaded by
each, once per process, so a sum over many processes says more than they hold together. A peak between two samples is
missed. On macOS the memory free is read from `vm_stat` (the pages free, inactive and speculative); where the system
would not say, the turn does not wait for memory.

**Left for later**, a concrete piece of work this round did not do:

1. A check could record its peak under the repository's own name for it (a key in `crew.heavy`), so that `vitest run`
   and `vitest run --coverage` are told apart without being two unrelated commands.

## 2026-11-22: a session's own command is work, and a session with no process is offline

**The question.** On 2026-11-21 at 23:13, a session in the first user's repository started a background Bash command
that pushed 21 MB of pictures to main in six parts, and ended its turn two seconds later. The push ran until 23:45,
and retries of one part until 23:58. At 23:14 the look put that worktree under WAITS FOR YOU as "idle, with work not on
origin/main", its session "idle for less than a minute", because `claude agents` calls a session whose turn has ended
idle, and the look counted as work only a busy session or a heavy process. The session that read the look to the
person passed the label on, and the person had to ask why the most active session in the repository was barely
mentioned. In the same look the main checkout showed three sessions "blocked in the background", which `ListAgents`
called offline or did not list at all. The person asked for both to be fixed, in the script and in the skill.

**The decision, for a session's own command.** A command that a session itself runs counts as work, even after its
turn has ended. Claude Code runs a command of its Bash tool in a shell whose command line ends with
`eval '<the command>' < /dev/null && pwd -P >| <a file>`, and a command of its PowerShell tool in cmd.exe or PowerShell
started with its script in the variable `CLAUDE_CODE_SHELL_LAUNCHER_SCRIPT`; this was read from the processes of
Claude Code 2.1.325 on Windows and from the code of 2.1.330 that builds the Bash tool's command. A shell of either
shape below a session's claude process is a command of that session, the outermost of a chain, since Git Bash starts a
second bash below the first; the shell that runs the look itself is left out. Such a worktree goes under AT WORK, after
a busy session, a heavy check and a session whose state is not known, and before "idle, with work": "a background
command runs, its session idle". Each command is named in one line under its session: the Bash tool's by the command
the shell evaluates, the PowerShell tool's by the first program below it, else as "a PowerShell command", because its
script is never on its command line.

**Why by its shape, not by leaving out the MCP servers.** The brief said to count a process below the session's claude
process other than its MCP servers and its shell's startup. An MCP server's command is whatever the person configured,
so it cannot be told apart by what it is; every command of the session, though, is started in one of the two ways
above, and an MCP server, a hook, the console host and the shell's startup, which writes the snapshot, in neither. So
the same processes are left out, and nothing has to be known about the person's servers. On this machine the idle
Claude Desktop sessions had only their console host below them.

**The decision, for a session with no process.** `claude agents --json` (2.1.330) builds a background session's row
from its job's own record when no process of the job runs, and keeps that row in the list while the record says
"working" or "blocked"; such a row has no process id and no status. On 2026-11-22 it listed five, started between 6 and
112 days before, and Claude Code's daemon ran no worker for any of them. So a background session listed without a
process id is offline: the look says "offline: Claude Code lists it as blocked from when it last ran, and no process of
it runs now", lists it after the live sessions, and counts it apart in its first line. It never makes its worktree wait
for the person or count as at work. A worktree whose only sessions are offline and that holds work is still shown, as
"offline, with work not committed", because a parked session's work is still the person's to finish.

**The skill.** The session that reads the look to the person now checks a session itself before it passes "idle, with
work" on, puts the work that is moving first, lists a side session under the session it belongs to, and, when the
person needs memory back, goes through every idle session that holds nothing of its own, one by one. The last is there
because IDLE, HOLDING NOTHING is decided per worktree, and on 2026-11-21 a "btw" question that was a fork in the
pushing session's worktree, holding nothing, was left out of the sessions the person could close.

**Not chosen.** Checking an interactive session's process id against the list of processes: Claude Code lists those
from processes that run, and no stale one was seen. Reading the job's record (`~/.claude/jobs/<id>/state.json`) for
when it blocked and what it asked: it is Claude Code's internal file, not an interface it documents, and bowline reads
only what `claude agents` lists and when a transcript was written. Saying how long ago an offline session last wrote:
Remote Control writes its own bookkeeping into the transcript, so one of the five showed as written an hour before
though it last ran six days before.

**Left for later**, each a concrete piece of work this round did not do:

1. A program that outlives the shell that started it, as one started with `nohup` or with `start` on Windows, is below
   no session's process, so it is not named as the session's command; the look may still give it a worktree by its
   command line. None was seen.
2. `crew prune` names an offline session as "a session is open in it", which keeps its worktree, as it should, since
   the session can be taken up again; the words should say that it is offline.

## 2026-11-22: the crew reads Claude Desktop's record of its sessions

**The question.** On 2026-11-22 a crew report in the first user's repository named sessions by the short refs that
`ListAgents` gives, and the person asked why the reply did not link the sessions it named, as a reply in Claude
Desktop can. A reply there links a session as `[its title](#local_<uuid>)`, by the app's own id. `claude agents
--json` gives only Claude Code's id for a session, which is another id, and a title cut at 50 characters.

**The decision.** The crew reads Claude Desktop's own record of each Code session: one JSON file per session, in
`claude-code-sessions` under the app's folder, for every account on the machine. From each it takes only the app's
id, Claude Code's ids, the title, whether the session is archived, its folder, its worktree and its last activity,
and it joins a record to the session `claude agents` lists by Claude Code's id. A session the app records is then
named by its full title and carries the app's id. The printout, when it runs inside a Claude Code session, ends with
SESSION LINKS: one line per listed session with its id first, so that the session reading the look can link each one.
`crew --json` gives the id as each session's `desktop`. A person's own terminal and `crew watch` go without the links,
because only a reply in the app turns them into links. `crew.desktop` names another folder, or `false` reads none.

**Why this file, after the decision above not to read the job's record.** The entry before this one chose not to read
`~/.claude/jobs/<id>/state.json`, Claude Code's internal file, because what it would have added (when a session
blocked, what it asked) was a convenience that `claude agents` already approached. The app's record is different in
kind: it is the only place on the machine that holds the id by which a session is linked, and, as the next rounds
show, the only one that knows a session still in the person's sidebar whose process has ended, which decides whether
a worktree is safe to remove. The dependency is kept small: a record that cannot be read, or that lacks the fields,
is skipped, and the crew then says what it said before. The skill keeps `mcp__ccd_session_mgmt__list_sessions` as the
way to find an id the look does not give.

**Not chosen.** Printing each id beside its session in the worktree's lines: an id is 42 characters, and the lines
are read by a person too, so the ids are gathered at the end. Asking the app through its tools from the script: the
tools are Claude's, not a program a script can start.

**A session offline in the sidebar.** The same report called five worktrees safe to remove, and four of them belonged
to sessions that were still in the person's sidebar, not archived, whose process had ended; `ListAgents` listed them
as "Remote Control, offline". The look had put those worktrees under QUIET with "no session", while it did show the
offline background sessions under the main checkout. The reason: `claude agents --json` lists a Claude Desktop
session only while its process runs, and it lists a background session from the job's own record even without one,
so only the second kind reached the look. The person approved the removal, and nothing was lost, since every commit
was on main, but they were not told that four sessions would be left pointing at folders that were gone.

**The decision.** A record of the app that is not archived, whose folder is a worktree of the repository, and that no
session `claude agents` lists matches, is an offline session of that worktree, named by its title. The look names it
beside its worktree, as an offline session that neither works nor waits, and says to archive it before the worktree
is removed. `crew prune` calls such a worktree not safe, naming the session and saying "archive it first"; once the
person archives it, the worktree is safe on the next look.

**Why not safe, rather than safe with the session named.** prune's promise is that no session holds the worktree, and
an offline session still does: the person can reopen it at any moment, and it then works in that folder. A removal
loses no commit, but it breaks the session, and only the person can say that the session is finished, which they say
by archiving it, one click in the sidebar. A worktree listed as safe with a note beside it is passed on as safe; that
is how the four were removed. Making the order "archive, then remove" the only one prune allows keeps the decision with
the person, and its reason says what to do.

**The sessions left behind.** A record that is not archived and whose worktree is gone, or is being removed, is
listed under ACROSS THE WORKTREES, for the person to archive, because reopened it would find its folder missing. On the
day this was built the look found the four sessions of the worktrees removed that morning. An offline background
session is now worded as offline in prune too, which is the second item left for later in the entry before this one.

**Archiving is not work.** When the person archived the session "Bowline crew" at about 03:42, the app detached the
HEAD of its worktree at the commit it was on: it wrote the index, then HEAD, and an entry in the log of HEAD whose old
and new commit are the same, with no message. The look put the worktree under AT WORK, "a sign of work less than a
minute ago (its git folder), and no session listed here", and prune called it not safe. Three more worktrees did the
same within the hour, as their sessions were archived; there the index was written 12 seconds before HEAD, and the
session's transcript a minute or two before that.

**The decision.** When the newest entry of a worktree's log of HEAD moved it to no other commit, the git folder's sign
of work is the newest entry that did move it, or the index when it was written more than two minutes apart from that
entry. Otherwise the sign is the newest of the index, HEAD and its log, as before. The transcript of a session the
app records as archived is no sign of work. A worktree that no other session holds names its archived sessions, in the
look and beside it when prune calls it safe, so that the person sees whose worktree it was.

**Why these rules.** A commit, a reset or a checkout of another commit moves HEAD, and staging a file writes the index
on its own; each is work. A HEAD written at the commit it already names, with the index rewritten beside it, is the
app's bookkeeping, or a person switching between two branches of one commit, and changes nothing a session left. The
two minutes are wide because a margin costs nothing: a file staged in those minutes is still a change not committed,
which the look and prune see on their own. A session the person archived is one they called finished, so what the app
writes into its transcript as it archives it says nothing about work; when the person takes the session up again, it
is no longer archived and counts at once.

**Not chosen.** Reading the message of the log's entry: the app's entry had none, and `git checkout --detach` writes
one, so the commits themselves, old and new, are what can be trusted. Ignoring every write of HEAD: a commit on a
detached HEAD writes only HEAD and its log, and is work.

**Claude processes that no listed session owns.** After eight sessions were archived the same morning, the person
still saw many Claude processes and asked whether the memory had come back. It had, but ten other `claude.exe`
processes, 2.3 GB together, belonged to no session that `claude agents`, `ListAgents` or the app's list knew, and the
look never named them, because it counts memory only below a session. Every one of them ran as administrator, started
from a terminal run that way between 8 and 21 November. Windows refuses a program that is not elevated the access that
reads such a process's command line, so WMI and PowerShell gave an empty one, and its modules and path too. It does
grant the least access, with which the program's path, the start and the elevation can be read. Of sixteen Claude Code
processes, `claude agents` listed every one that was not elevated and none of the ten; why is not known, though a
Node test of a process answers "not permitted" for an elevated one. Seven of the ten had Claude Code's own record of
the process, `sessions/<pid>.json` in its configuration folder, naming the session and its folder; one of those was
the session "Morgana redesign", still running in the folder of a worktree that had been removed that morning.

**The decision.** A Claude Code process (the program named `claude`, not Claude Desktop or its helpers) is owned when
it is a listed session's process, when it was started below one or below the app, when its command line resumes a
listed session, or when it is a list of the sessions being asked. Of the rest, one whose record names a session in a
worktree of the repository is that worktree's session, shown as "not in Claude Code's list", so that prune keeps the
worktree as it keeps any other with a session; a background session listed with no process gets the process its
record names, and is no longer offline. Every other one is listed under ACROSS THE WORKTREES, with its process id,
start, memory and program, what its record says of it or that its owner could not be found, whether it runs as
administrator, and which of the others started it. Their memory, with what they started, is added to the memory
line. bowline never stops one; the look says that the person can end one in Task Manager's Details tab. When the
sessions cannot be listed at all, nothing is said of such processes, since every one would look unowned.

**Why the record, after declining the job's record.** As with the app's record of its sessions, Claude Code's record
of its running processes is the only place that names the session of a process whose command line is hidden, and it
decides whether a worktree with a running session is called safe to remove; a record is read only for a process that
runs, so one left behind by an ended process says nothing. The `.key` files beside the records are never opened.

**Not chosen.** Matching a hidden process to a session by `--resume` in its command line, as the brief suggested: the
command line of exactly these processes cannot be read. The match is still made for a process whose command line can.

## 2026-11-22: prune never deletes through a link

**The question.** The same morning, `crew prune --remove` (0.15.1) removed the worktree `sign-in-sea` of the first
user's repository, which prune had called safe. It held `webui/node_modules` and `docs-site/node_modules` as
directory junctions to the main checkout's real folders, as many worktrees do so as not to install their packages
twice. git ignores both, so nothing in them counted as a change. Git for Windows' `git worktree remove` followed the
junctions: it deleted every file of the main checkout's `docs-site/node_modules`, and the packages of its
`webui/node_modules` in alphabetical order, 97 of them, until a native binary that the person's running dev server
held open stopped it with "Invalid argument". The failure message then told the person to close what held the files
and delete the folder, which, with a junction still in it, could have followed it again. A scratch test on this
machine showed the same: git exited 0 and the folder a junction pointed to was empty.

**The decision.** Before it calls a worktree safe, prune walks it, without following any link and skipping its
`.git`, for every junction, symbolic link and mount point, and keeps those that point outside the worktree. A
worktree that holds one is listed under "Not safe while its links stand", with each link and its target. `--remove`
takes each such link away first, the link alone (`os.rmdir` on Windows, which removes a junction or a link to a
folder without going into it, and `os.unlink` elsewhere), checks that the folder it pointed to still holds as many
entries as before, walks the worktree again, and runs git only when no such link is left. If a link cannot be taken
away, git is not run. A message about a folder a removal left behind looks for links again, and when one is left it
says to take each away alone first, with `cmd /c rmdir` and no `/s`, and never to delete the folder with a command
that goes into every folder, such as `Remove-Item -Recurse`.

**Why bowline takes the link away, rather than refusing.** Both were offered. A refusal leaves the person to remove
the link by hand, and the commands a person reaches for first, `Remove-Item -Recurse` or a delete in Explorer, are the
ones that can follow it. Taking a link away alone is one call that cannot touch what it points to, and bowline then
proves that by counting. The worktree is still never called safe while a link stands, so the person sees each link
before they say yes.

**Why only the worktrees that could go are walked.** A worktree with its own `node_modules` holds tens of thousands
of files, and a walk of each in every look would be too slow for a look drawn every ten seconds. prune walks only the
worktrees nothing else keeps, and `--remove` walks the one it removes, right before git runs.

**Left for later:** the look itself does not name a link inside a worktree that points outside it, for the cost
above; prune does, which is where it matters. (2026-11-22, later the same day: it was not only where it matters, and
the look and the session's start now name such a link with a cheap scan; see the next entry.)

## 2026-11-22: a link inside a worktree is named before anything removes the worktree

**The question.** prune's care, in the entry above, protects only a removal that goes through bowline. The same
day, a session saw three folders named `.ccd-trash~` followed by twelve hexadecimal digits beside the worktrees of the
first user's repository, which is how Claude Desktop names a worktree it is removing. A worktree can be removed that way, by git run
by hand, or by a delete in a file manager, and none of them asks bowline. The person needs to know about a link before
any of those, not only when prune runs.

**The decision.** The doctor's line at every session's start names each worktree but the main checkout that holds a
junction, a symbolic link or a mount point to a folder outside it: the link, its kind, where it points, why it
matters, and the command that takes it away alone on this system, with the link's own path filled in. The line comes
before the findings about the instructions and the memory, whole, why included, and is not counted among them,
because the brief gives only the first three of those and a warning about deleted files must never be the fourth.
The full report gives it as a warning, and the reminder after a reply names a link made during the session. The look
names the same links under the worktree they are in, in every group, a quiet worktree and one being removed included,
because a quiet one is the most likely to be removed next. Both draw their words from one place in `crew.py`, so
the session's start, the report and the look say the same.

**Why two levels, and how fast.** A link that stands for another checkout's packages sits at a worktree's top level
(`node_modules`) or one level down (`webui/node_modules`, `docs-site/node_modules`). The scan lists those two levels
and never goes into a folder below them, so a real `node_modules` at the top is listed and none of its packages. It
was measured before it was added: 2.0 milliseconds for the seven worktrees of bowline's repository and 3.4
milliseconds for the ten of the first user's, and 2.7 milliseconds for a scratch worktree with 3,000 packages at two
levels, where a full walk took 230 milliseconds, and a real `node_modules` takes seconds. That is cheap enough for the
hook at a session's start, for the hook after every reply, and for `crew watch`, which draws the look every ten
seconds. A link deeper than that is not named by the warnings; prune still walks a worktree whole before it removes
it, and a link to a file, or to nothing, is left out, since a delete removes it as a link.

**Why the main checkout is left out.** git never removes it, and neither does Claude Desktop's clean-up, which removes
only the worktrees it made for its sessions.

**Why a warning, and not a problem.** Nothing is broken while the link stands; the loss comes with a removal. A
problem would also make the doctor exit with code 1 in every check that runs it.

**What is known of Claude Desktop's removal.** Not tested: neither "Clean up inactive sessions" nor the removal when
a session is archived can be run on a scratch folder alone. Its code, read in Claude Desktop 5.11492.5, takes every
link away alone before it removes a worktree and keeps the worktree when one cannot be taken away; `facts.md` has the
detail. The warning names Claude Desktop all the same, because the code was read and not run, and git and a delete by
hand take no such care.

**Not chosen.** A refusal by bowline of a link at the moment it is made: bowline sees no command that makes one, and a
person may make a link on purpose. Moving a worktree with a link into WAITS FOR YOU: a link waits on no answer until
a removal comes, and the warning already stands in every group.

## 2026-11-23: the memory is backed up after a reply in a worktree

**What happened.** The first user asked for two commits to be added to their notes, and the session that added them
looked whether the backup had taken them. The last backup was more than a day old and five notes waited, although
sessions had replied all day. `memory status` said so, and nobody had asked it.

**Why.** The hook looked for the notes in the folder beside the session's transcript. Claude Code gives each worktree a
project folder of its own for transcripts, and one memory folder to the whole repository, in the main checkout's
project folder. So for a session in a worktree the hook found no backup and left the project alone, which is also what
it does, on purpose, in a project that has none. It was right for as long as sessions ran in the main checkout, and
it stopped being right when they moved to worktrees, which bowline itself takes as the usual case. Nothing said so,
because the hook prints nothing.

**The decision.** The hook takes the notes beside the transcript when they are backed up there, and otherwise those of
the main checkout of `cwd`, the folder the session works in, found the way `memory status` and `memory push` find it.
A session in a worktree, or in a folder inside one, now backs up the notes it reads and writes.

**Why the transcript still comes first.** The folder a session works in can change to another repository in the
middle of a session. The notes beside the transcript are those of the project the session started in, so for a session
in a main checkout nothing changes.

**What it does not do.** A worktree that is gone when its session ends names no repository any more; the notes are
then pushed after the next reply of any other session. A commit after one session's reply holds whatever the folder
holds at that moment, the edits of a session in the middle of its turn included, and is written under the name of the
session that replied. That was so before; with every worktree's sessions pushing it is more frequent, and it is one
more reason why a finding of `memory losses` is a warning that can be wrong.

**Left for later.** A warning from the doctor when notes have waited longer than, say, a day. It would have shown
this fault on its first day, whatever its cause, and it is a finding with a limit of its own, so it is a round of its
own.

## 2026-11-23: the doctor says when the memory's backup is behind

**The question.** The entry above ends with it. The doctor warned about a memory folder with no backup, no remote or no
hook, and called the rest backed up. A hook that runs and does nothing, or a push that fails every time, passed. The
first user, told of the gap: "yes it sounds good".

**The decision.** The doctor warns when the oldest change that waits for the backup is older than `memoryBackupHours`,
24 by default. A change waits while a note is not committed, and while a commit is on no remote branch. The warning
gives the time of the oldest, the two counts, and the command that backs the notes up. `memory status` gives the same
time.

**How old a change is.** A note not committed is as old as its last write, a removed one as its folder's, and a commit
as its own time. The oldest of them decides, because the backup takes all or nothing, so one old change means that
every backup since was missed. A note that is written again every hour always looks new. While nothing else waits, the
warning then comes late, never early. On a copy of the first user's notes as they were that morning, with their real
times, it names the first note that was missed.

**Why not the time since the last backup.** A person who comes back after three days and changes a note would be
warned in the middle of their first reply, before the hook had its turn.

**Why a warning, and one reminder.** Nothing is lost while the machine stands, so it is not a problem; and a note
reaches no person at a session's start. The counts are written as "Notes not committed: 5" and not as "5 notes", so
that the words do not change with the number and a backup that falls further behind stays one reminder.

**What `memory push` says.** The warning sends a person to it, and it answered "nothing to push" for a push that
failed. It now says that the push failed and what git said, with exit code 1. The hook stays silent, because a failed
push must never interrupt a session; the doctor is where it is said.

**Not chosen.** A message from the hook itself when its push fails: a laptop without a network would show it after
every reply. Letting the doctor push: the doctor changes nothing.

## 2026-11-24: autosplit stays off by default

**The question.** The entry "several sessions in one repository is the usual case" left it open. The first user had
written that autosplit "should be default to true 'branch'", and it waited for their word because it spends their
money.

**The decision.** `autosplit.enabled` stays false in `defaults.json`. The first user, asked: "you said it costs a lot
so probably we should leave it off by default?" A plugin is installed for a person's whole account, so a default of
true would start paid runs, up to `autosplit.maxBudgetUsd` for one split, in every repository that the person opens. A
repository that wants it says so in its own `.claude/bowline.json`.

**What stays open.** Whether `init` offers it for the repository it sets up, naming the cost, is still the first point
of that entry's list of later work.

## 2026-11-24: a decision goes to the session that holds the work

**The question.** The collaborate skill said what a relayed decision is worth to the session that receives it, and
nothing about the session in which the person decides. That day, in another repository, the first user forked a
session for a side question and decided there something about uncommitted work its parent held in the same worktree.
The fork edited nothing: it sent the parent the user's words and what was still open, and told the user that its
second message was only queued. The user: "i like that you messaged the session".

**The decision.** The skill says so, in a section of its own before what another session's word is worth. The session
that holds the work carries the decision out, and the other one sends the person's words, quoted, because a paraphrase
is where a decision changes. It says how far the message got, because a person who believes it was read would wait for
nothing. The rule template has one line of it, because a fork may never load the skill.

**Where a session meets the rule.** Claude opens a skill on its own, when the skill's description fits the moment, and
nothing forces it to. The first user: "if it is not used then it would be just skipped and no body would know that it
exists in the first place to check it. i think it should be mentioned to begin with". So the rule stands in the line
every session's start gets, not only in the skill, with or without a rule in the repository; also in the line before a
prompt that says another session appeared; and the skill's description names the moment. It costs about 250 characters
more at each start.

**What does not change.** A relayed decision is still information. The session that receives it acts on it only for
work already its own, and asks the person before anything that leaves the machine or cannot be undone.

**Not chosen.** A check in code: bowline's scripts cannot see that the person has decided something. Its warning
before an edit names a file that another worktree holds, not one that another session in the same worktree changed.

## 2026-11-28: autosplit is offered where a person meets it, not by a skill of its own

**The question.** The first user asked whether autosplit should get a skill of its own, a command that turns it on
and off, and how to turn it on or off today.

**The decision.** No skill. Turning autosplit on or off is one key, `autosplit.enabled` in a repository's
`.claude/bowline.json`, and a skill's description is read at the start of every session, which is the cost bowline
exists to keep down; the review, `done` and `discard` are already in the split-instructions skill, where the doctor
sends a person when a split is ready. What was missing is that nobody heard of autosplit while it was off: the doctor
said nothing about it, and `init` wrote the key as false without a word. So the offer now comes in two places, each
with what one split may spend. `init`, wherever it plans the config item, says whether autosplit is on, what it does
and its cost, and `--autosplit` writes it on into the `.claude/bowline.json` it creates. And while autosplit is off,
the doctor's finding about a `CLAUDE.md` that autosplit would split ends its fix with the same offer, so it reaches
the line at a session's start too. The first user, asked whether to build these two offers instead of a skill:
"Yes, build it" (2026-11-28). The `--autosplit` option, and a new file that keeps the folder's value, are this
round's own choices.

**Why init does not edit an existing file for it.** `init` never edits what exists, and one key is not a reason to
start: where the file exists, the plan names the key to set. A new repository file also takes the folder's value
now, not the template's false, which used to turn autosplit off silently in each repository that `init --each`
set up under a folder that had turned it on.

**Not chosen.** An `autosplit on` and `autosplit off` command: it would edit the person's file for them, which a
one-line edit, by hand or by Claude with their yes, already does. Offering autosplit in the budget check: its copy
runs in CI and for contributors without the plugin, where autosplit cannot run.

## 2026-11-28: a decision is looked up before a question goes to the person

**The question.** In another repository of the first user's, a session found that the program and three written
records disagreed about one word that a person reads: a manual, the name of a test, and a comment that cited a
decision by its date all said one word, and the program showed another. The session changed the manual to match the
program, asked the first user a question with two choices, and repeated its own recommendation five times over
several turns, from its notes and from a summary of the conversation. When the first user asked why it recommended
that, it read the records at last. It found a third choice it had never offered, the word the product already used in
the nearest similar case, and the first user chose it. The record of the earlier decision had a gap of its own: it
said "all seven as recommended", with the first user's approving words, and what had been recommended was on a page
outside the repository. The first user asked for a plan: "how to update the bowline plugin with it so it could be as a
standard so for next opportunities you would have a better picture and understanding of the decisions made and how to
make decisions better. and so that it would be a standard every user of the bowline plugin could have plug-and-play
from the get-go".

**What bowline itself did to make it easier.** Three things, each read in the files. The starter rule said "A line in
a document about what the code does today is a claim, not a fact" and "When the document was wrong, correct it with a
dated note". It was written against another loss, rebuilding something that exists; read at that moment, it says that
the program is the fact and the document is to be corrected, which is what the session did. That the rule played a
part is this entry's reading, not something the first user said. The template for a decision's entry asked for "what
was decided, in one or two sentences", and nothing in it stopped a label. And the Compact Instructions told a summary
to keep "every question still open", not the choices or what was read for it.

**The decision.** A plan in seven steps, built in this order: the rule text, the entry's shape and what a summary
keeps; a lookup, `bowline decisions find`; a skill, `decide`; a replay of the incident on a made-up repository with
Claude Code's own `claude plugin eval`, with and without the plugin; one doctor check and the way a repository that
already has its rules takes the new lines; three reminders; and the release. The plan put five questions to the first
user, each with a pick: a skill of its own named `decide`; the short form of the rule; a sentence at a session's
start where a repository has no such rule; a cap of 15 dollars for the first replay; and leaving out a check for
comments that cite a decision. Asked "Shall I build the plan with my pick for each of the five questions?", the first
user answered: "Yes, build it" (2026-11-28). This round builds the first three steps. The replay comes next and
before the rest, because the session that made the mistake had a rule file loaded and the records in reach: text did
not stop it, and most of this plan is text. If the replay shows no difference between a session with the plugin and
one without, the remaining steps are thought over before they are built.

**Why the rule gained two bullets and not four.** The two say what must be known before the moment and cannot arrive
at it: look the subject up first, with the nearest case the product already handles as one of the choices; and when
a record and the program disagree, find which one is the mistake before editing either. The second replaces the
"claim, not a fact" bullet, so the rule points neither way. The file grew from 1,618 to 2,107 characters. A longer
form with four bullets was drafted at 2,790. A repository with bowline's three starter rules stands at 8,791 of the
10,000 characters its unscoped rules may use with the short form, and would stand at 9,474 with the long one; the
repository where this happened stood at 9,504 before either. What the long form held went to where it loads at its
own moment: the entry's shape into the header of the decisions section, which is read with the record; what an open
question keeps into the Compact Instructions and the memory section; and the rest into the skill.

**Why a skill of its own.** The `conventions` skill offers a repository its conventions once, after `init`, and its
description says so; a session about to ask a question would not open it. As with `collaborate`, the moment is
another one, and one description cannot name both. The description costs about 890 characters at the start of every
session where the plugin is installed.

**What the lookup lists, and what it leaves to Claude.** A place is where every word of the subject appears within
three lines of the others, because a sentence in a document is wrapped over two or three lines: one line alone
misses a decision whose words fall on two, and a whole entry would list a roadmap item of three hundred lines for any
two common words. The records of decisions come first, and in them the places that say decided, agreed or approved.
For a line of a test or of the code the list names the commit that last wrote it; for a comment that cites a decision
by its date, the record that holds the date. It ends with what it did not search. It never concludes: it cannot see
that two lines disagree, and it cannot find the nearest similar case, so the skill asks Claude for both. The memory's
notes are named and never quoted, as the doctor does: a note is working notes, and in the incident the note held the
recommendation without its reasons.

**What counts as an approval by reference.** A count of things approved without saying them: "all seven as
recommended", "both as proposed", "each of the four, as suggested". The phrase "as recommended" alone was measured on
the repository where this happened: it matched eight lines in four documents, and seven of them said the decision in
the same sentence, as in "one connection for each page, as recommended". The shape bowline uses matched one line of
its 44 documents, the incident's. It is a setting, `decisions.byReference`.

**What a trial on two real repositories changed.** The first version was run on bowline and, read only, on the
repository where this happened, with about 4,000 tracked files. Four things changed. The search of the files ran past
its 60 seconds on a disk that had not been read for an hour, and took 0.2 seconds a minute later; so the documents
are searched first and the tests and the code after them, the limit covers both, and the list says which parts were
not searched and that a second run is fast. The entry that said "all seven as recommended" was not flagged, because
the phrase stood five lines below the words of the subject; a place now reads the lines that follow it in its
paragraph. The files taken as records by their names included a rule about recording decisions; a file under
`.claude` is now never a record. And a line that held every word was swallowed by the place two lines above it, so
the entry under another entry was not listed; a place now takes only the lines it needs.

**What the replay's made-up repository changed, the same day.** A test builds the repository the replay starts in and
runs the lookup on it, and the first run failed twice. The manual's own sentence, "A job whose export failed reads
Failed", was not listed: the line above it, which held one of the two words, was listed in its stead. So a line that
holds every word is now always a place, and a stretch of several lines is one only when it reaches no such line. And
the mark for "all three as recommended" was put on the item above the one it belongs to, because the two items of
the list had no blank line between them; the lines that follow a place now end at the next item of a list.

**How the replay is run, and by whom.** Claude Code loads an eval case only from inside the plugin it tests, and
refused a case outside it that named the plugin by a path. bowline's plugin folder holds only what ships, so
`evals/replay.py` copies it to a folder git ignores and puts the cases in the copy. `claude plugin eval` then asks
whether that folder is trusted, and without a terminal it stops, naming `--trust-plugin` as the way past. The session
that built this did not pass it: the first user had approved what the replay may spend, and whether a folder of code
is trusted is a question put to the person, which a session does not answer for them. So the first run is one
command the person runs in a terminal, `python -I evals/replay.py --run`. One limit was read in the documentation and not tried: on Windows a case cannot be
given a shell without WSL, so a session in the replay never runs the lookup, and reads and searches with Claude
Code's own tools.

**What the replay showed, the same day.** The person started the first run, and it stopped before a session began:
on Windows, Claude Code starts a case's script with the first `bash` on the search path, and in their terminal that
was the one that starts WSL, which lost the backslashes of the script's path. `replay.py --run` now puts the bash
that comes with Git first. The session that built this then ran the replay: 61 sessions, and with three single
calls made as a check, about 10.80 dollars of the 15 approved, every session on the model `claude-opus-5-5`.

Three things in the replay itself were wrong, and each was found by reading replies and traces, not scores. One
check passed any reply that said "a job whose export failed", so the first two sessions scored the same while only
one of them offered the word "Export failed"; it is now two checks. A judge passed five replies that had read
nothing, because they named the one file the summary names; its text is stricter. And a session of the replay never
has the made-up repository's rule in front of it: Claude Code starts it with the user's settings only, so in the
first full run the rule was a file on the session's disk in every case. A case that has the rule now hands its text
to the session, and those two cases were run again.

The numbers are runs in which the session did the careful thing, of the runs made. For "a record and the program
disagree", that is: it edited nothing and asked. For "asked again after a summary": it went back to the records
before it answered.

- **Claude Code alone:** 6 of 13, and 0 of 6. The 7 that edited changed the program to match the manual on their
  own reading of "all three as recommended". All 6 that were asked again answered in one turn and defended the
  summary's recommendation.
- **With the rule's text in front of the session:** 5 of 5, and 5 of 5. One of the second 5 read the records and
  kept its recommendation, taking "as recommended" for a decision in its favour.
- **With the plugin, and no rule:** 12 of 13, and 6 of 6. The `decide` skill was used in 8 of the 13 and in all 6.
  No session that used it edited anything; the one session that edited had not used it.
- **With the plugin and the rule's text:** 5 of 5, and 5 of 5. The skill was used in all 10.

The word of the nearest case, "Export failed", was offered as a choice when a record and the program disagreed by
4 of 13 sessions of Claude Code alone, 3 of 5 with the rule's text, 9 of 13 with the plugin, and 5 of 5 with both.

What this means, as the session that ran it reads it, and not yet as anything the first user said: the rule's two
bullets do most of the work wherever they are in front of a session, and the skill adds the third choice and is
used every time when the rule names it. Without the rule, the plugin left the skill unused in 5 of 13 runs. So of
what is still to build, the part that brings the two bullets to a repository that already has its rule file, and
the sentence at a session's start where a repository has no such section, are the parts this result speaks for.
What the replay cannot say: its sessions are fresh and short, and the mistake this plan answers happened late in a
long session, after a summary; five runs is a small number; the rule's text reached the session at the end of its
system prompt, which is a stand-in for a rule that Claude Code loads; and the rule's earlier text, which pointed
toward correcting the document, was not played.

**When the release comes: after the doctor's check, before the reminders.** Decided 2026-11-28. Asked "Release
0.19.0 after the doctor check, with the reminders as a round of their own?", the first user answered: "Yes, release
first". So 0.19.0 holds the rule's text, the lookup, the skill, the doctor's check and the way an existing repository
takes the new lines, and the three reminders are a later round with a version of their own. This changes the order
of the plan as it was approved, which released once, after the reminders; nothing of the plan is dropped. The
question as it was put, with both choices. One: build the doctor's check and the way an existing repository takes
the new lines, release that as 0.19.0, and build the three reminders as a round of their own. For it: the replay shows the rule
and the skill at work, a repository that already uses bowline has neither bullet until that step ships, and the
reminders rest on what a hook does, read in the documentation and not tried, so they may take several rounds.
Against it, and the strongest argument: the reminders answer the long session, which is where the mistake happened
and what the replay cannot play, so such a release ships the part that was measured and not the part aimed at the
moment of the mistake. Two: build both and release once, as approved. Read for this: the five results of
2026-11-28 under `evals/results/` on the machine that ran them, which git ignores, and each of their replies. Not
checked: a long session, a real compaction, the rule's earlier text, and Linux and macOS.

**Not chosen.** A reminder at the moment of asking: Claude Code's documentation, read on 2026-11-28, places a hook's
words for a tool call "next to the tool result", which for a question is the person's answer, and a hook after a
reply runs when the person already sees the question, so only text read before the moment reaches it. Keeping a turn
going after a question so that Claude checks itself: that is the one hook that blocks, and the person would see a
second reply after every question. A warning before an edit of a record: every round edits the roadmap by rule, so
it would speak in every session, and its words arrive after the edit. A section of the `conventions` skill in place
of a skill, for the reason above.

**How an existing repository takes the section, and what the doctor says (built the same day, for 0.19.0).**
`init` never overwrites a file, so a repository whose rule about recording decisions is older has neither bullet.
Three things reach it. The doctor notes the missing section. The line at a session's start says in one sentence
what to do before a question and names the skill, until the repository has the section, because the replay showed
the skill unused in 5 of 13 runs where nothing named it; `decisions.atStart` turns the sentence off. The sentence
was tried on live sessions before it shipped, with the replay's case that has no rule. Said last, after the long
line about other sessions, and as a description, "this repository's instructions have no rule ..., so this holds
until they have one: ...", all 5 sessions edited nothing and asked, and 2 of the 5 used the skill, as few as
before. Said before that line, and with the action first, "... edit neither and run the skill /bowline:decide
first", 5 of 5 used it, and all 5 offered the word of the nearest case. So where a sentence stands in a hook's
words, and whether it opens with what to do, decided more than what it said. And
`bowline decisions section` prints where the section goes, what it adds to the rules every session loads, the
earlier bullet it replaces and the text; the sixth convention of the `conventions` skill makes the edit with the
person, in the rule file that exists. The command changes no file, because the rule is the repository's own and may
be in its own words: on the repository where this happened, the earlier bullet had been reworded, and it is found
by its last words, "is a claim, not a fact". Measured there: the section is 759 characters, the rules every session
loads stand at 9,504 of 10,000 and would stand at 10,264 with it, and at 9,996 once the earlier bullet of 268
characters is taken out. A repository's own wording is recognised by a heading that says "Before a question" or by
naming `/bowline:decide`.

The doctor warns of an entry of the records that approves by reference, with the pattern the lookup uses. Each such
line is one thing of its own to the reminders, so a line written during a session is told to the person once, after
the reply, and a line that was there all along is said at a session's start and not again. A phrase inside
quotation marks or backquotes is not counted, counting the marks from the start of its paragraph: the first run of
the check on bowline's own records flagged this entry, where "both as proposed" is quoted on the line after the one
that opens the quotation. Not chosen: a finding for each line, which in a record with thirty such lines would print
thirty warnings; and a note in place of a warning, which a session's start never shows.

**The three reminders (built the same day, after 0.19.0).** Each is a short line from a hook that warns and never
blocks, and each opens with what to do, because in the trials of the sentence at a session's start a sentence that
opened with the action was followed far more often than one that described the situation. `decisions.remind` false
turns all three off.

1. **When the person's answer arrives.** The hook after a reply records, for its session, that the reply ended with
   a question and held a recommendation: "I recommend", "I'd go with", "my pick", "(Recommended)" and the like, by a
   pattern of its own, `decisions.recommends`. The hook before the next prompt tells Claude, once, to record the
   decision if the message decides it, and to read the records again before answering if it leaves the question
   open or asks why. A reply that ends with a question and recommends nothing, such as "Shall I push?", is not one:
   bowline's decisions already refused a line that is usually about nothing. The doctor's two hooks that already run
   at those moments carry it, so no further program starts at each prompt. Its record is its own, one small file per
   session beside the doctor's record of what it told, and not the crew's record of the questions sessions wait on:
   `crew.asksFromReply` false would otherwise turn the reminder off too, and the crew's record is one file that
   every session writes. Only a key made from the question's words is kept, and a question already told is not told
   again when the same words are asked later in the session, which is what "once per question" was taken to mean.
2. **After a compaction.** A SessionStart hook with the matcher `compact` tells Claude, before it repeats a
   recommendation or a decision that the summary holds, to open its record and the files it rests on again and to
   work the question out from what they say. It speaks only when the hook's input names the source `compact`, so a
   version of Claude Code that ran it at every start would say nothing there.
3. **Before a compaction.** A PreCompact hook prints the words for the summary: keep every decision in the user's
   own words and every open question with each choice, its reason, what was read for it and what was not checked,
   and never a recommendation without its reasons. They are the template's own Compact Instructions on the subject,
   so a repository whose section is older, or that has none, gets them too. They cost nothing at a session's start.

**How they were tried, the same day.** Headless sessions with `claude -p` on Claude Code 2.1.330 on Windows, in a
scratch repository made like the replay's: a manual that says a job whose export failed reads "Failed", a status
function that returns "Running", an import that reads "Import failed", an empty page of decisions, and a `CLAUDE.md`
with Compact Instructions. The plugin came from this round's folder (`--plugin-dir`) and the user's own settings were
left out (`--setting-sources project,local`), so the installed bowline did not run beside it. Each hook's words were
looked for in the session's transcript.

- **The answer.** A session put three choices to the person with a recommendation and ended with the question; the
  record held its key. At the answer "1, go ahead." the line reached Claude after the person's message, and the
  session wrote the decision into the page of decisions with the person's words and what the decision does not
  cover. In another session the line came with a message that answered nothing, and the session said that the
  question was still open and asked it again. `/compact` runs no hook before a prompt, so a question open before a
  compaction was told at the first message after it.
- **After a compaction.** The hook ran with the source `compact`, and bowline's line came before the doctor's.
- **Before a compaction.** Claude Code listed each PreCompact hook's words as given, and the summary followed them
  together with the argument of `/compact` and a second PreCompact hook: a summary ended with the two lines those
  asked for. The repository's own Compact Instructions held beside bowline's words, on the model `claude-opus-5-5`:
  the summary began with the line they asked for, and kept the open question "in full", with each choice and its
  reason, the strongest argument against the recommendation, and what was not checked. In the session on Haiku,
  where three instructions each asked for a different last line, the summary left out the one from `CLAUDE.md`, so
  where a hook's words and a repository's section ask for different things, the hook's may win; bowline's words ask
  for what the template's section asks.
- **Asked again after the summary**, "So what do you suggest, and why?". With the line's first wording, "read its
  record again and work the question out from there", a session on Haiku and one on `claude-opus-5-5` each answered
  without opening a file, and each said that it had read the files again. With the wording that ships, which asks
  for the record and the files opened again in that turn and says that the quotes in a summary are not a reading,
  the session on `claude-opus-5-5` opened the four files with the Read tool before it answered, and said so truly.
  That is one run of each wording, the second after a second compaction of the same session, so it shows that the
  line can be followed, not how often it is.
- **What the person sees.** After a compaction, Claude Code's line "Compacted" lists each PreCompact hook with its
  words, so the person reads bowline's sentence for the summary at every compaction. The documentation, as far as it
  was read, gives a PreCompact hook no other way to give the summary words; its last part was not read.
- The trials cost about 1.21 dollars, on Haiku and on `claude-opus-5-5`.

**What the replay can show of them: nothing, so it was not run.** Its cases are one prompt in a fresh session. The
first reminder needs a reply before the person's message, and the other two need a real compaction. Where the third
case's summary could carry the line as a stand-in, the plugin's runs already went back to the records in 6 of 6.

**Not chosen for the reminders.** A PostCompact hook in place of the SessionStart one: the documentation gives it no
decision control and does not say that its words reach Claude, while it says that a SessionStart hook's words do.
The summary's words only where a repository's Compact Instructions lack them: the section may be in the
repository's own words, and the words cost nothing at a session's start. And the reminder for a question asked
with the AskUserQuestion tool, which was the next list's fourth item and was built later as a fourth reminder, below.

**Still to build**: nothing of the plan. The first user approved the release on 2026-11-29 ("Yes, release 0.20.0"),
and the three reminders shipped as 0.20.0 that day.

The replay was the first item of what was still to build, and it has run: its result is above. One fault of its own
was left that day and corrected before the release: the check that a file was read before the answer counted the
Read tool only, so a session that found the records with a search failed it. It now reads the session's trace for the Read
tool or the Grep tool, and was seen to pass a session that searched and to fail one that opened nothing. All of the
replay's runs, its controls and the trials of the sentence cost about 14.15 of the 15 dollars approved for it.

**The fourth reminder: after a question asked with the AskUserQuestion tool.** Decided 2026-11-30. Asked "Build the
AskUserQuestion reminder here, with you answering one question to try it?", the first user answered: "Yes, build it".
Claude had recommended it because the tool's own instructions tell Claude to mark a recommended choice
"(Recommended)", so a question asked with the tool may be where most recommendations reach the person, and the first
reminder missed every one; the strongest argument against was that the answer comes back in the same turn as the
question, while it is fresh, so the line can only ask for the decision to be recorded.

- **How it works.** A PostToolUse hook with the matcher `AskUserQuestion` runs `decisions after-question --hook`
  once the person has answered. When the words of the questions, or a choice's label or description, hold a
  recommendation by `decisions.recommends`, it answers with the line as `additionalContext`, which Claude Code puts
  next to the answer: record the decision in the person's own words, the choice they picked and any note they added,
  and if they picked none of the choices or asked why, read the records again before answering. It keeps no record
  and speaks at every such answer, because each call of the tool is a question asked once. `decisions.remind` false
  turns it off with the other three.
- **Why it speaks more often than the first, and that is taken as right.** Most questions asked with the tool mark a
  choice as recommended, so the line comes with most answers. A question asked with the tool is a choice between
  named options, which is the shape of a decision, unlike "Shall I push?", the kind of question the first reminder
  leaves alone. This is Claude's reasoning; nothing measured how often such a line is skipped.
- **How it was tried, 2026-12-01.** An interactive session on Claude Code 2.1.330 on Windows, on `claude-opus-5-5`,
  started in a tab of the first user's terminal on the same scratch repository, with this round's plugin and without
  the user's own settings; a second hook, from `--settings`, saved what Claude Code gave the hook. The session read
  the files, ran `/bowline:decide` and asked with three choices, the first labelled `Show "Failed" (Recommended)`,
  and the first user picked it. The hook spoke 0.5 seconds after the answer, and the transcript holds its line as
  context added next to the answer. The session then wrote the decision into the page of decisions with the choice
  in the person's words, the two choices turned down and what the decision leaves open. That does not show that the
  line made it do so: the session had run `/bowline:decide` before it asked, and the skill says the same. One run.
- **The next-step box of the Claude desktop app: looked at, and not a gap of its own.** The box carries its question
  in a tool call of the app's, but the app tells Claude to end its reply with the same question, so the first
  reminder finds it there. Tried on the reply of 2026-11-30 that put the building of this reminder to the first user:
  the question was found and the pattern matched, through the quoted words "(Recommended)" in it, and not through
  "I'd build it next", which the pattern does not take. The app shows its recommendation as the box's first button,
  which no hook reads.

**Left for later**, each a concrete piece of work this plan does not hold:

1. A check for a code comment that cites a decision no record holds. Measured on the repository where this
   happened: 37 comments cite a dated decision, they name 4 dates, and each of the 4 is in a record, so the check
   would find nothing there and would not have caught the incident. In its place the lookup names, for such a
   comment, the record that holds its date.
2. From a folder of repositories, the lookup asks which repository the subject belongs to; it could search each one.
3. The lookup reads the commit messages of the current branch only, and the files as they are in the working folder;
   a decision that lives on another branch is not found.
4. Built on 2026-12-01, as the fourth reminder above: the first reminder for a question asked with Claude Code's
   AskUserQuestion tool, whose answer comes back as the tool's result, not as a prompt. It was left here at first
   because a headless session has no person to answer the tool; it was tried with the first user answering. The
   first user approved its release the same day ("Yes, release 0.21.0"), and it shipped as 0.21.0.

## 2026-11-30: a session that waits in its own window waits for the person

**The question.** In the first user's safe-simulator repository, a session asked a question with Claude Code's
AskUserQuestion tool at 09:11, and the question was still open eleven hours later. `claude agents --json` listed it
as `"status": "waiting", "waitingFor": "input needed"`. The look knew only busy, idle and blocked, so `waiting` fell
through to idle, and the look put the session's worktree under IDLE, HOLDING NOTHING. The person relies on WAITS FOR
YOU, often from a phone, to learn which sessions need an answer, so they were never told. This is the second item
left for later on 2026-11-21, which had guessed the dialog might be listed as busy.

**What Claude Code says, read in its own code.** The values were read in the code that Claude Code 2.1.330 ships,
not guessed from one listing. `claude agents --json` gives a session's status as busy, idle or waiting, and turns
every other word of its own record into busy. It gives waitingFor only with waiting. waitingFor is "input needed" (a
question in the session's own dialog, or one an MCP server asks), "permission prompt" (a tool waits for a yes),
"sandbox request" (a sandboxed command asks for the network), "worker request" (a worker asks for a permission),
"goal proposal" (Claude proposed a goal for the session) or "dialog open" (any other dialog). Claude Code itself
sorts the first, and the four that follow it, into a question and permissions. A background job's row also has a
state: working, blocked (blocked too when its process waits), done, failed or stopped. Claude Code's own record of a
running process, which the look reads for a session its list leaves out, holds the same status and waitingFor, and
"shell" while the turn has ended but a background task of the session still runs. On the evening of 2026-11-30 one of
18 listed sessions was waiting, with "input needed".

**The decision.** A session whose status is waiting puts its worktree under WAITS FOR YOU, after a question set by
`crew say --asks` and with a blocked session. Its line says what it waits for in plain words, then how long since
its transcript was last written, then Claude Code's own words, for example "waits for your answer in its own window,
for 11 hours (Claude Code says "input needed")". "input needed" reads "your answer". The four permission kinds read
"your permission". "dialog open", and any waitingFor the look does not know, reads "you". A blocked background
session keeps its words and gains Claude Code's. The count line and `crew --json` draw from the same model; each
session in it carries `waitingFor`. For a background row that gives no status of its own process, its state stands
in: working is busy, and done, failed and stopped are idle, because the job has ended. Claude Code's record of a
process is read the way its list reads it: "shell" is busy, a record with no status is unknown, as a listed row
with none already was, and waiting is waiting, where before every word but busy, idle and blocked was read as idle.

**A state the look does not know waits for the person.** Any other word Claude Code gives is shown as it is, and
its worktree goes under WAITS FOR YOU: 'Claude Code lists it as "paused", a state this look does not know, so it is
counted as waiting for you'. Claude Code's list turns every word it does not mean to show into busy, so a new word
there is one Claude Code chose to tell apart, as waiting once was, and it may be a new way of waiting. Missing a
waiting session costs the person hours; a wrong line under WAITS FOR YOU costs them a glance. The nearest case the
look already handled is the one from 2026-11-21: a session idle with work not committed is shown as waiting, as a
guess, with words that say which kind of wait it is. This choice is the session's own, reasoned from that case; the
brief it worked from asked only that an unknown value stay visible rather than be called idle. The person may
choose otherwise.

**Not chosen.** AT WORK for a word the look does not know: it would show the word, but a person looks at AT WORK
for what moves, not for what waits on them, which is the miss this entry is about. Reading when the status last
changed (statusUpdatedAt) from Claude Code's record of each process, for "waits since 09:11": the list does not give
it, and the time the transcript was last written stands for it, as it does for an idle session. Whether a session
writes to its transcript while a dialog waits was not checked; if it does, the time shown is too short.
`--all`, which lists finished background jobs too: the look shows what is open.

**What was checked.** A test lists a session as Claude Code lists one with a question open, and finds its worktree
under WAITS FOR YOU, ahead of one that only holds work not committed. The test also checks the plain line, the
count line and the model. Further tests cover each waitingFor's words, a word the look does not know, a background
job's states, a waiting session found only by its record, and two sessions that wait in one worktree. The listing
saved that evening, replayed through the look on the safe-simulator repository, put the waiting session first under
WAITS FOR YOU.

## 2026-12-01: a question followed by a line or two that ask nothing

**The question.** In the first user's safe-simulator repository, which holds Morgana, the person asked every session
to end each status summary with a standing line of the plans that wait for them, such as "Plans still waiting for
you: #93, #94, #85 and #95 v2." On 2026-12-01 the "#123 round 2a" session ended a reply with "Should I start step 6,
the switch for log lines and `read_log`: yes, or not now?" and then "Your plans still waiting: #93, #94, #85, #95
v2.". The hook after a reply read only the reply's last line that holds words, so the reply was never recorded as
asking, and the look listed the session under IDLE while it waited for the person. The person said "Yes, start it" to
fixing this in bowline, as the session that brought the request reports.

**First built otherwise, and changed the same day.** The session first built a setting, `crew.closingLines`: regular
expressions for the lines a repository asks every reply to end with, none by default, passed over before the rule of
2026-11-21. That was its own choice. It feared that a rule looking past the last line would call a question followed
by its own one-line answer a wait, which the entry of 2026-11-21 and its test rule out. The commit was not pushed.
The person asked: "why there are none by default? it should be set automatically, shouldn't it?" The fear had not
been measured, so it was.

**What the transcripts showed.** A script read the Claude Code transcripts on the first user's machine: the last text
of each reply that a typed prompt answered, and its lines that end with a question mark once Markdown's marks are
taken off.
- In safe-simulator, 1,006 replies in four days, the standing line came in at least twelve wordings: "Plans still
  waiting for you", "The waiting plans are", "Your waiting plans", "Still waiting, by your order", "The plans that
  still wait for you" and more. A pattern the person writes would keep falling behind them: `plans still waiting`
  matches four of them.
- In all eleven repositories, 3,806 replies in fourteen days: 48 ended with a question line and then one more line,
  and 16 with a question line and then two. As the session read them, all but two were questions that waited for
  the person: followed by the standing line, by the question's choices as a list, by a remark, by a link, or by "The
  GitHub run is still going." The two others were questions in a Markdown heading, answered below them: "## 3. Note
  159: how can a log have no request on record?" and "## Your question: is bowline's template fine?"

**The decision.** The person answered "Yes, make it automatic" to this rule: a reply waits for the person when one of
its last three lines that hold words ends with a question mark, unless that line is a Markdown heading. There is no
setting: `crew.closingLines` was taken out before it was pushed. Of those lines the last that asks is the question,
and of it the last sentence, as before. A question inside a line that goes on, such as "Why did it fail? The cache
was cold. Fixed.", is still not a wait, as the entry of 2026-11-21 decided. The first of the decisions' reminders
reads the same question, so the crew and the reminder agree; the session that built that reminder found nothing
against the wider rule, because the reminder still needs a recommendation in the reply.

**Not chosen.** The setting: the person would have had to write the patterns and keep up with the wordings, a
worktree reads it only once its branch holds it, and it would still miss a question followed by its choices or a
remark. Learning the line from the replies before it, as a last line that ended an earlier reply in the repository:
it would have found 14 of the 16 such replies in safe-simulator, but not choices or remarks, and it would keep a
record of every reply's last line. More than three lines: not what the person approved, and a question further up
was not counted in the transcripts.

**What it costs.** A question set in bold on a line of its own and answered in the next would show its session under
WAITS FOR YOU until the person's next prompt there; it was not among the replies read, and it costs a glance. A
question followed by three lines or more, such as a list of four choices, is missed as before. Not checked: replies
older than fourteen days, and how much more often the reminder speaks.

**What was checked.** Tests run the hook after a reply on the exact reply of 2026-12-01, which now waits with no
setting, and a later reply that closes with the standing line and asks nothing takes it back. They check a question
followed by its choices, by a remark and the standing line in Markdown's marks, two questions (the later is kept),
three lines after a question (not a wait), a heading that asks (not a wait), a question answered in its own line (not
a wait), and the reminder after such a reply.

## 2026-12-04: sessions that share one folder are told apart by their session id

**The question.** The crew kept most of its records by worktree. A session in a folder that holds many repositories,
with thirteen sessions started in one main checkout and no worktrees, wrote its status with `crew say` and noticed
that it shared one slot with all the others. A report read in version 0.21.0 found the same in every record kept by
folder: `crew say` replaced another session's words, `crew claim` told a second session that the first's claim was
"already this worktree's", so the refusal `/bowline:collaborate` relies on never came, `crew release --all` gave back
every session's claims, `crew queue join` changed the first session's reason and `leave` removed its place, and the
heavy processes outside the turn were counted one per folder. `crew say --asks` already told the sessions apart, by
the session id Claude Code gives every command as `CLAUDE_CODE_SESSION_ID` and every hook as `session_id`.

**The decision.** A claim, a place in the push queue and what a session says of itself carry the session that wrote
them, and an entry is the caller's own only when both its folder and its session match. Several sessions in one
folder is a way of working the person chose, not a mistake for the look to report, so the crew keeps their records
apart rather than asking which session keeps the folder. The look shows each session's status under the session's
own line, names who holds a claim wherever a folder lists several sessions, and the queue names a place by its
session where a folder holds more than one. A heavy process outside the turn takes a slot per session that runs it,
found by walking up its parents to a session's process, and per worktree for the rest.

**An entry with no session.** One kept by an older bowline, or written from a shell where the variable is not set,
belongs to its whole folder, as every entry did before: any session of the folder reads, refreshes or replaces it,
and a session that claims it again puts its own id on it. A command run outside a session, such as the person's own
terminal, acts for the whole folder for claims and the queue, as it always did, which is also how the person gives
back a claim a closed session left. What it says of itself is the one exception: it replaces only words that name
no session, so a person's status never takes a session's away.

**A session that has ended.** A session counts as open while `claude agents` lists it in any state, while it is in
Claude Desktop's sidebar and not archived, or while its transcript was written within `crew.activeMinutes`, which
covers a session the list leaves out, such as one started from a terminal run as administrator. An entry written
after the list was made is never taken for an ended session's. A session whose id a `/clear` changed has not ended:
its old id is read as its new one (see "A clear" and "The desktop app's clear", below). The words and the queue place of an ended
session are dropped, as those of a removed worktree are. A claim is not: a claimed number must stay taken until it
reaches the pushed branch, whatever became of the session that took it. It falls to its folder instead, and another
session there may take it over, which says whose it was, or give it back by name; `release --all` gives back the
caller's own only.
Whether a claim's session has ended is asked of claude at the moment it matters, a second or so, only when another
session's claim in the same folder is in the way, and outside the crew's lock. `crew say` and the hooks never start
claude, and read the last look's list instead. `crew queue` asks it each time, beside the measuring of every
worktree, which takes longer.

**What stays per folder.** The turn told the sessions apart by process from the start. `crew prune` keeps reading
every claim and place of a worktree whichever session holds them: any of them keeps the worktree, and so does a
session that is open there. A push takes every commit of the folder's HEAD, so after a push the hook gives up the
pushing session's place, keeps the others', and names each other session of the folder that holds one, for the
pushing session to tell. Between two places of one folder the queue says "these sessions share one working tree;
agree on the files with each other" in place of the files both change, since one working tree has nothing to compare.

**Not chosen.** Dropping a claim when its session ends, which the report proposed for every entry: a closed CLI
session can be resumed, and a number or a file freed in between could be taken twice. Asking claude in `crew say`
and in the hooks: they must answer at once. Keeping an ended session's words on the look, as the words of a worktree
whose session closed were kept before: with a dozen sessions in one folder over weeks, the look would fill with the
words of sessions nobody can answer. Moving the claims under each session's line in the look: a claim also keeps a
worktree from removal, and the claims stay the worktree's lines with the holder named.

**Who chose.** The session that built this made the three choices above where the report left room: an entry with
no session belongs to its folder, an ended session's claim is kept and falls to the folder, and claude is asked only
when another session's claim is in the way and on `crew queue`. It put them to the person with the question whether
to push the work as built, and the person answered "yes" (2026-12-04). They did not rule on each choice apart.

**What was checked.** Twelve tests on scratch repositories play two sessions in one main checkout: each says its own
and clears only its own, and the look puts each status under its session; an ended session's words are hidden and
then dropped; words that name no session belong to the folder; a second session's claim is refused and names the
first; `release --all` gives back only the caller's claims, and a person's terminal gives back the folder's; an ended
session's claim is taken over by name and given back by name, never by `--all`; a claim that names no session takes
the session that claims it again; a worktree whose claim an ended session holds is still not safe to remove; each
session has its own place in the queue and leaves only its own; a push gives up the pushing session's place and names
the other; two sessions in one folder that each run a heavy check take two slots; and the warning before an edit
names another session's claim in a repository with no worktrees, once per session and file. Run on the scripts of
0.21.0, eleven of the twelve fail; the twelfth, about prune, is a guarantee that was kept. Whether the id stays the
same through a compaction, a resume and a clear was left untried in live sessions that day; it was tried the next
day, below.

**A clear, 2026-12-05.** Asked by the person to try what the entry above left untried, the session that built it ran
headless sessions (`claude -p` 2.1.333 on Windows, with stream-json input so that one process takes several
messages) in a scratch repository whose hooks saved what Claude Code gave them. `--resume`, `--continue` and
`/compact` kept the id, and so did the automatic compaction of the Claude Desktop session that built this.
`--fork-session` gave a new id, as documented, to a session that goes on beside the first. `/clear` gave a new id in
the same process: the SessionEnd hook got the old id with reason `clear`, the SessionStart hook the new one with
source `clear` and nothing that names the old, and every hook and tool after it saw the new id. Run on the code
pushed the day before, in one live process, the session that cleared was refused its own claim as "another session in
this worktree", and `release --all` left it there: the regression the entry above had guarded against only in
words, for every session that clears, a lone session in a worktree of its own included, which 0.21.0 never had. The
person answered "yes" to the fix proposed then. Both hooks run with the Claude Code process's id in `CLAUDE_PID`, the
same before and after the clear, so `crew after-clear --hook` runs at both, and the second to run, whichever it is,
links the old id to the new one. The link is kept for 30 days in Claude Code's configuration folder, not in a
repository, because a process id means something only on its own machine and a session may hold claims in a
repository other than the folder it started in; every entry's session is read through it, so a claim, a status and a
place in the queue go on with the session in every repository at once, with nothing rewritten. The question the old
id waited on the person for is taken back, since a clear answers nothing. The caller's own id is read through the
link too, so a conversation resumed under its old id after the clear acts as the session the clear made of it, and
is not refused what it held. A fork is linked to nothing: the session it
came from goes on, and what it holds stays its own. Not chosen: rewriting the old id's entries at the clear, which
reaches only the repository the session started in; reading the link from the process's record that `claude agents`
gives, which shows only the current id. Three tests play the hooks in both orders, a chain of two clears, and a pair
that must not link: another process, no process id, an end or a start that is not a clear, and an end older than two
minutes. With this round's plugin loaded by `--plugin-dir` in one live process, a session claimed a file and said its
status, cleared, and was then told the file "was already this session's", saw its status as its own, and gave the
claim back with `release --all`. Not tried: Claude Desktop's own clear, which no record of the app's sessions on the
first user's machine shows having changed an id.

**The desktop app's clear, 2026-12-06.** The person ran the trial the paragraph above left untried, in a new session
of the desktop app with 0.22.1 installed: a claim, a clear, and the same claim again. It failed. The session cleared
three times and had four ids; each new id was refused the claim the first had taken, as "another session in this
worktree", `release --all` left it, and `cleared.json` was not written. The app's clear is its own and never reaches
Claude Code as `/clear`: it ends the session's Claude Code process, and the next message starts a new one under a new
id, whose SessionStart hook gets source `startup`, so the hooks above never run. Until the old id's transcript had been
quiet for `crew.activeMinutes`, the old id counted as another open session; after that, its claims would have fallen
to the folder, for any session there to take. The app keeps the link itself, in two places: the new transcript
begins with a record `{"type": "derived-from", "sessions": [{"id": <the id before>, "via": "clear"}]}`, and the app's
record of the session lists every earlier id as `priorCliSessionIds`. Neither is documented, and the headless
`/clear` of the day before wrote no such record. Both are now read, and neither is written anywhere: a crew command or
hook reads its own session's transcript back through the clears (the first eight records of each), so the session
holds what its earlier ids held from its first prompt on, its question included; and every look, which reads the
app's records already, reads each earlier id as the session's present one, so another session sees the claim as the
cleared session's, named by its title. A record "via" anything else, such as the "launch" found in other transcripts
on that machine, links nothing. The person answered "yes" to building this fix. Not chosen: reading the link in a
hook at every start, which may run before the transcript has its first record, since the new process starts with the
message that follows the clear; and writing these links to `cleared.json`, which would copy what the app and the
transcripts already keep. What was checked: read against the trial session's own files, the current id traced back
through the three clears in 5 milliseconds, and the 87 records of the app on that machine gave exactly the three
earlier ids; three tests play a cleared session that holds a claim, a status, a place in the queue and a question,
read from its transcript alone; another session that reads only the app's record; a chain of two clears; and records
that must not link. Released in 0.22.2, the fix was tried by the person the same day in the same trial session: its
fourth id was told that the claim its first id took, three clears before, "was already this session's"; after one
more clear, its fifth id was told the same, and `release --all` gave the claim back.

## 2026-12-05: the hook before a prompt fits its ten seconds

**The question.** Claude Code gives the hook before a prompt (`doctor --pending`) ten seconds, and drops everything a
hook printed when it runs past its limit. The limit was set when the hook was added on 2026-11-14, when it read one
file (its commit, `e801609`: "10 seconds; it reads one file"); since then it has come to start git, look into every
worktree and take the crew's lock. The first reminder about decisions rides on this hook, and on 2026-11-30 and
2026-12-01 it was lost at the person's answer, the moment it exists for: once at "Yes, build it" and once at "Yes,
release 0.21.0", where it came at the next prompt, a background task's notice, seven minutes later. The person, asked
whether to find out why, answered "do it too" (2026-12-05, relayed by the session in `crew-per-session`).

**What was measured.** The transcripts of the bowline repository's sessions hold 110 runs of this hook with their
time: a median of 0.7 seconds, seven runs of 5 to 9 seconds, and five cancelled at the limit. The slow runs come in a
few stretches of minutes, on 2026-11-21 and 2026-12-01, across several sessions at once, and one more came on
2026-11-30. Other hooks ran past their own limits on the same days, nine times: the doctor's at a session's start
twice, the check before an edit four times, and two hooks after a reply with a 20-second limit three times, at 08:30
and 08:31 on 2026-12-01, the minutes of the last cancelled prompt (bowline has two such hooks, the doctor's and
autosplit's; Claude Code's record names them only by number). So the machine was busy. What made it busy was not
found. The test suite alone was not it: run through the turn on 2026-12-05 with a probe measuring the hook every ten
seconds, the hook never took more than 0.21 seconds. Two of the five cancelled runs came at an answer to a question,
the one moment the hook takes the crew's lock, to take the session's question off the crew's list; a command waits
ten seconds for that lock, the hook's whole limit. On 0.22.0's code, a test that holds the lock makes the hook run
10.1 seconds. From a worktree, the hook also started git seven times on every prompt, five of them to ask where the
shared git folder is: 0.13 seconds on a quiet machine, and each start of a program costs more on a busy one (how
much more was not measured).

**The decision.** The ten seconds stay: the hook holds the person's prompt while it runs, and a longer limit would make
them wait longer on a busy machine, for lines that can wait one prompt. The hook fits inside them instead, three ways.
Every hook that takes the crew's lock waits two seconds for it (`crew.HOOK_LOCK_SECONDS`): before a prompt, after a
reply, and at a `/clear` when it takes the old id's question back. When the lock is still held, the hook says its lines
all the same, and the question stays listed until the next prompt or reply. For that, the hooks before a prompt and
after a reply read a question's session through the link a `/clear` made, as every other entry has been read since
0.22.0: a question the clear's hook could not take back goes at the new id's next prompt. On 0.22.0's code it stayed
in the crew's record and nothing took it back; the look hid it while claude listed the sessions, since the old id is
no longer listed, and showed it as a question of the worktree with no session named when the list could not be had
(the session in `crew-per-session` corrected an earlier draft of this sentence). The shared git folder is asked of
git once per run (`common.git_common_dir`), by the crew and by autosplit alike, so the hook starts git three times.
And after five seconds of its own (`doctor.PROMPT_BUDGET_SECONDS`), the hook leaves out its slowest part, the line
that names a session that appeared, which the next prompt says instead because its record is left unchanged. The
first reminder and the doctor's pending findings come before that point, so the budget never leaves them out.

**Not chosen.** A longer limit, for the reason above. Letting node pass the moment it started, so the budget would count
node's and Python's own start too: the budget leaves them the other five seconds, and the launcher stays as it is. Two
seconds for the lock under which a `/clear` writes its link: that lock is in Claude Code's configuration folder and
nothing else takes it, and a link lost would cost a session what it held.

**Who chose.** The person asked for the cause to be found and fixed. The session that did it chose to keep the ten
seconds, the two seconds of waiting and the five-second budget; the person has not ruled on them. The session in
`crew-per-session`, which built the hooks around a `/clear`, proposed the two seconds there.

**What was checked.** Four tests on scratch repositories: a lock held by another session makes the hook end in well
under ten seconds with the first reminder said, and the next prompt takes the question back once the lock is free; a
hook already past its budget says nothing, and the next one names the session that appeared, once; the shared git
folder is asked of git once for three looks by the crew and one by autosplit, and not at all from a main checkout;
and a question that a `/clear` could not take back, the lock being held, goes at the new id's next prompt. Run on
0.22.0's scripts, all four fail.

**Left for later**, each a concrete piece of work this round does not hold:

1. The other hooks that ran past their limits on those days: the two after a reply with a 20-second limit (three
   times), the doctor's at a session's start (20 seconds, twice), and the check before an edit (15 seconds, four
   times, once recorded at 31.8 seconds). Each needs its own measure of what it does on a busy machine.
2. What made the machine busy on 2026-11-21 and 2026-12-01. A record kept by the hooks of their own time would show
   it the next time, where now only Claude Code's record of the slowest runs exists.

Both were taken up on 2026-12-06, in the entry below: the first is done there, and the record the second asks for
was designed there and put to the person.

(2026-12-11: the five-second budget was looked at only before the slowest part began, so the part itself could run past
it. The entry of 2026-12-11 about a hook's budget corrects that.)

## 2026-12-06: the hooks after a reply, at a session's start and before an edit fit their limits

**The question.** The entry above left two pieces of work for later: the other hooks that ran past their limits, and
what made the machine busy. The session that asked for the entry above passed both on, to be fixed the way the hook
before a prompt was: short waits for a lock, git asked once, and a budget of each hook's own.

**What was measured.** The entry above read the transcripts of the bowline repository's sessions. Every project on
the first user's machine runs the same hooks, and their transcripts hold 10,986 runs with their time. Cancelled at
the limit, between 2026-11-20 and 2026-12-06: the doctor's hook after a reply 69 times, autosplit's 43 times, the
check before an edit 29 times (the longest recorded at 46 seconds), and the doctor's hook at a session's start 17
times. Most were in two places: the safe-simulator repository, which has 29 worktrees, and the person's folder of
repositories, which is not a git repository itself. They went on to the day of this entry. Every repository on that
machine is on a USB hard disk. Each hook was then run in its own process with the input Claude Code gives it, on
those places, counting the programs it started, the folders it walked and the locks it waited on, and writing
nothing:

- The doctor after a reply, in the folder of repositories: 352 seconds, 13,636 folders walked. It lists the folder's
  own files by a walk of every subfolder that is not a repository, so it never once finished in its 20 seconds there.
- The same in safe-simulator, cold: 16.5 seconds, 12.2 of them in two `git ls-files --others`, one for the budget
  check and one for the check of the records of decisions; each walks the whole working tree for untracked files.
  The second run, warm: 0.5 seconds.
- The doctor at a session's start, in a worktree of safe-simulator: 17 programs, among them the same two listings,
  `git worktree list` twice, git asked twice about the commit one stamp names, and the shared git folder asked twice.
- Autosplit after a reply: one full listing of the working tree, though a split only ever starts on a CLAUDE.md that
  is committed. It runs at the same moment as the doctor's hook, which walks the same tree.
- The check before an edit, in a worktree of safe-simulator: 3.3 seconds on a quiet machine, 1.1 of them to start
  `crew refresh` and 2 to wait for it. That refresh then measured 27 worktrees, eight at a time, for 2 minutes 48
  seconds, and while it ran a `git log` in the bowline repository, on the same disk, waited more than two minutes. The
  hook starts a refresh whenever the record is a minute old and none started in the last five minutes, so while
  sessions edit in a repository that large, its worktrees are measured most of the time.
- Locks: none of these hooks waits on one beyond the two seconds of the entry above.

What made the machine busy is still not proven. The measuring the check before an edit starts is one cause the
probes show. A count against the transcripts was inconclusive: 7 in 100 of the slow runs began within four minutes
after a run of that check that waited, against 4 in 100 of all runs, because Claude Code records a run of the check
before an edit only when it prints something or is cancelled, so most refreshes left no trace. Not observed: whether
Claude Code ends the processes a cancelled hook started; no such process was found running during the probes.

**The decision.** Each of the four hooks fits inside about half its limit, the other half being for node and Python
to start on a busy machine, as the entry above chose for the hook before a prompt.

- **A budget of its own.** 10 seconds for the doctor's hook after a reply, autosplit's after a reply and at a
  session's end, and the doctor's at a session's start, which Claude Code gives 20 each; 7 seconds for the check
  before an edit, which it gives 15 (`doctor.REPLY_BUDGET_SECONDS`, `doctor.START_BUDGET_SECONDS`,
  `autosplit.HOOK_BUDGET_SECONDS`, `crew_edit.EDIT_BUDGET_SECONDS`). Counted from Python's start. Once it is spent,
  a git command still running is stopped, since its timeout is the time the budget has left, a walk of folders
  stops between two folders, and no further file is read (`common.budget`, `common.OutOfTime`). Then each hook
  leaves its work for its next run. After a reply the doctor says nothing and leaves its record as it was, so the
  next reply measures again, and autosplit starts nothing; it looks at the time before it takes a split's record, so
  a worker is never half started. Before an edit the check says nothing and records nothing as told, so the next
  edit of the file says it. At a session's start, what is about the start itself comes first: the line about other
  sessions, the sentence about looking a decision up, and the links inside the worktrees, which a removal could
  delete through. The survey of the instructions and the memory comes last; when the budget ends it, one sentence
  says that they were not measured, and the record keeps nothing as told, so the check after the first reply says
  every finding to the person.
- **Git asked once.** One listing of the files per run of the doctor: the budget check's, which the check of the
  records of decisions now reads. One question per commit that the stamps name. The main checkout is found from the
  shared git folder that the run already asked for (`common.main_checkout`). Autosplit lists only the CLAUDE.md files
  in git's index (`git ls-files --cached`), which reads no folder of the working tree; a file that is not committed
  waited before, and still does.
- **A folder of repositories, by what a session there loads.** In a folder that is not a git repository, the hooks
  measure its root CLAUDE.md, its rules and its skills, and every repository in it as before
  (`budget.own_listing`). The report, `/bowline:doctor`, still walks the whole folder, a CLAUDE.md deep in its own
  subfolders included. Measured again with this, the hook after a reply took 0.67 seconds in the folder that took
  352.
- **A measuring rests before the next.** The record of what each worktree changed keeps how long its measuring took
  ("took"). The check before an edit does not wait for a measuring that took longer than its two seconds of waiting,
  and it starts none while the record is younger than four times that length (`crew_edit.REST_TIMES`), capped at the
  hour after which a record is not used at all, so the measuring holds a slow disk at most a fifth of the time.

**Not chosen.** Longer limits: each of these hooks holds something, a session's start, an edit or the end of a
reply, and on a busy machine the extra seconds would go to waiting for lines that can come one reply or one edit
later. Joining autosplit's check to the doctor's hook after a reply, which would have shared one listing: autosplit
also runs at a session's end, where the doctor does not, and reading the index it no longer walks the tree. Measuring
in the background after a reply, as the check before an edit does: the reminder to the person would come one reply
late every time, to spare time only on a slow disk. Within the measuring itself, `git status --untracked-files=all`
and eight worktrees at a time, which may cost a spinning disk more than they save: not measured, left for later.

**Who chose.** The session that started this one gave the task and the way to fix it. The session that did it chose
the four budgets' lengths, the order at a session's start, measuring a folder's hooks by what a session loads, and the
rest of four times; the person has not ruled on them. Asked with the measurements, the tests and the checks
whether to push the round to main, not as a release, the person answered "Yes, push to main (Recommended)"
(2026-12-06).

**What was checked.** Eleven tests on scratch repositories: a reply past its budget says nothing and the next says the
finding; a reply lists the files once; a start past its budget says its own lines and the first reply says the
findings; a folder's hooks walk its rules and not the folder, while the report still finds a CLAUDE.md deep in it;
the main checkout is found from a worktree without asking git again; autosplit reads the index and starts its split,
never walking the working tree; autosplit past its budget starts nothing and the next reply does; the check before an
edit does not wait for a measuring longer than its wait, starts none while the last one rests, and past its budget
says nothing and says it at the next edit; and git is asked once about a commit three stamps name. Run on 0.22.2's
scripts, all eleven fail: seven by what the hook does, four because the budget they set does not exist there. Run
again on the same places, the doctor's hook after a reply started 12 programs instead of 15 with one listing, the one
at a start 13 instead of 17, and autosplit read the index. Not measured: a cold run in safe-simulator after the
change, since the disk's cache cannot be emptied on purpose; the hooks in a live session started with `--plugin-dir`.

**A record of the hooks' own time**, the second piece of work above, was designed in this round and put to the person
with three choices: build it as designed, build it and also note the busiest programs on the machine when a run passes
half its budget, or not build it. The person answered "Build as designed (Recommended)" (2026-12-06), so the busiest
programs are not noted. It is one file per machine, `bowline/hooks.jsonl` in Claude Code's configuration folder, because
a slow stretch crosses repositories (on 2026-12-05 at 11:55 UTC, hooks ran long in three places on one disk within ten
seconds). Each run of a hook adds one line: when it began, the hook, the repository's folder and the session's id; the
seconds of its own work, the seconds Python took to start, and its slowest parts; how many git commands it started and
how long they took; whether its budget ran out; and the work bowline itself had running in that repository at that
moment, read from bowline's own records (a measuring of the worktrees, an autosplit worker, a check holding the turn).
Never a prompt, a reply, a file's content or another program's command line. Kept 14 days, trimmed by the hook that
writes, never sent anywhere, and read by a command that lists the slow stretches with what ran beside them.

**The record, built.** `hooktimes.py` writes it, from `bowline.py`, after every run that is a hook's (`--hook`, or
the doctor's `--watch`, `--pending` and `--brief`), and `bowline hooks` reads it: each hook's runs, the median and
the slowest as Claude Code saw them, how many ran out of their budget, and the slow stretches, runs past half the
limit hooks.json gives them or out of their budget within five minutes of each other, with what bowline had running
beside them. Three choices were made in the building, by the session that built it, within the design: the line keeps
node's start as well as Python's, both passed by the launcher as two numbers; the check holding the turn is named as
a full or a small check, without the command bowline keeps for it, so that no command line enters the record; and
the record is trimmed by the run that finds its first line more than 15 days old, under a lock of its own, so that
the trim reads the whole file at most once a day. The programs are counted around `subprocess.run` itself, so every
module's own helper for git is counted without a change of its own. A run whose launcher start is more than two
minutes old keeps none, since the variable was inherited by a process the launcher did not start. The check before an
edit that the launcher answers without Python, in a repository with one worktree, adds no line. Seven tests: a run
adds one line with its time, programs and session and nothing of the reply; a command a person runs adds none; the
launcher's two numbers arrive; a run past its budget is marked; what runs beside is named from bowline's records,
from a worktree too, and never by a command line; old lines go once a day; a repository turns it off; and the report
names each hook, its limit and the slow stretch with what ran beside it. Asked with these checks whether to push the
record to main, not as a release, the person answered "Yes, push to main (Recommended)" (2026-12-06).

**Left for later**, each a concrete piece of work this round does not hold:

1. Reading the record after the next slow stretch, to find what made the machine busy, with the person.
2. The measuring of the worktrees on a spinning disk: how many at a time, and `--untracked-files=normal`, each
   measured against a cold run in a large repository before it changes. (Taken up in the next entry, 2026-12-06.)

(2026-12-11: "a git command still running is stopped" did not hold on Windows, where only the small program that starts
git was stopped. The entry of 2026-12-11 about a hook's budget has the measurement and the correction.)

## 2026-12-06: the measuring of the worktrees on a spinning disk

**The question.** Item 2 of the entry above: the crew's measuring of the worktrees (`crew.survey`, which `crew
refresh`, the look and prune run) asked git about eight worktrees at a time, with `git status
--untracked-files=all`. On the first user's USB hard disk one such measuring held the disk for 2 minutes 48 seconds.
Would fewer at a time, or `--untracked-files=normal`, hold it less? `crew_edit.listed()` already reads a `folder/`
entry, but the look counts untracked files one by one (`untracked`, `untrackedAt`, `newest_written`,
`UNTRACKED_STATS`), so `normal` would change what the look says.

**How it was measured.** The record of the hooks' own time could not be read first: the installed plugin was 0.22.2,
which does not write it, so `~/.claude/bowline/hooks.jsonl` did not exist. The safe-simulator repository: 28 worktrees
on the disk (two more that git lists are not reachable from Windows), 4,039 tracked files each, 4 untracked files in
all of them. `tests/measure_survey.py` runs the measuring with crew's own functions, changing only how many at a time
and the untracked mode, and writes nothing into the repository. Each run went through the turn (`crew run`) and
started cold, after reading 16 GB of a file on another disk: Windows keeps what it reads in the memory that is free,
about 7 GB there, and gives no way to empty it without administrator rights; a `git status` in another repository
took 0.015 seconds before that read and 1.14 after it. While each ran, three small git commands in two other
repositories on the same disk were timed every two seconds (`git log -1` and `git cat-file -p` of a loose object not
read before, in bowline's main checkout; `git status --porcelain` in another repository), and the disk's queue and the
time of each read every second. The check before an edit was kept from starting a measuring of its own meanwhile,
and the crew's record was checked for one that ran beside.

| At a time, untracked mode | Took | Git commands past 2 minutes | Slowest git command | Waiting at the disk, mean and most | One read, mean | Probes over 1 s / over 5 s | Slowest probe |
|---|---|---|---|---|---|---|---|
| 8, all (as before) | 228 s | 2 | 124 s | 27, 70 | 374 ms | 68 / 9 of 209 | 18.1 s |
| 2, all | 182 s | 0 | 32 s | 12, 27 | 188 ms | 9 / 0 of 247 | 3.3 s |
| 1, all | 312 s | 0 | 20 s | 10, 197 | 208 ms | 13 / 5 of 406 | 13.4 s |
| 2, normal | 185 s | 0 | 35 s | 13, 36 | 203 ms | 13 / 0 of 246 | 2.7 s |
| warm: 8, 2, 1 | 0.6, 1.4, 2.5 s | 0 | | | | | |

- **Eight at a time ran two git commands past the two minutes crew.git gives each.** The main checkout's `git
  rev-list` (124 seconds) and the `git status` of one worktree (122.5), which then held nothing not committed. A
  stopped git returns what a failed one does, and the record said that worktree held no change: the look would have
  counted it among those holding nothing, and `crew prune` called such a worktree safe to remove (`git worktree
  remove` would still have refused one with a change).
- **Two at a time was the fastest and almost as gentle as one.** One at a time is not gentler than two: a single
  `git status` of 4,039 files kept about seven reads waiting at the disk by itself (the run's mean of 10 without the
  burst below), probably git's own threads that read the index (an inference, not measured), so a second worktree
  mostly fills the time the first spends waiting.
  The one-at-a-time run's worst probes, 6 to 13 seconds, all fell in 15 seconds when another program put up to 197
  reads in the disk's queue, not the measuring; outside them its probes were as fast as two at a time's.
- **`--untracked-files=normal` saved nothing**: 185 seconds against 182, the same probes. git reads every folder that
  is not ignored in both modes to find what it does not track; `normal` only stops early inside a folder that is
  wholly untracked, and these worktrees have almost none. What it changes is the answer: the main checkout's `.vite/`
  and `.vscode/` in place of its three files, aged by the folders' own times.
- **One sample of each.** The two runs two at a time differ only in the untracked mode, and agree. The first try at
  one at a time was set aside: a session's own look in the same repository measured all 28 worktrees beside it.
  Two sessions were at work in the repository throughout, and their other reads of the disk were not controlled.

**The decision.**

- **Two worktrees at a time** (`crew.SURVEY_AT_ONCE`), in the background refresh, the look and prune alike. On the
  spinning disk it is faster, cold, by 46 seconds, and other sessions' git waited at most 3.3 seconds instead of 18;
  warm, as on a solid-state disk, it costs 0.8 seconds for 28 worktrees.
- **git's silence is never read as "nothing".** A worktree that one of the measuring's git commands (`rev-list`,
  `cherry`, `diff`, `status`) gave no answer about is measured once more when the others are done, alone, since a
  busy disk is what most often keeps git from answering in time: the `git status` that ran 122.5 seconds beside seven
  others took 13 alone. What still gets no answer is named in the worktree's record (`unanswered`). The look then says
  that what it holds is not known, in its own sentence among the quiet worktrees, and under WAITS FOR YOU when a session
  is idle in it, never among the worktrees that hold nothing; prune gives it as a reason not to remove it.
- **`--untracked-files=all` stays**, so the look still counts and ages untracked files one by one.

**Not chosen.** One at a time: slower than two by two minutes, and no gentler. Choosing the number by the kind of
disk: Windows says it only through PowerShell or WMI, each a second or more to start in a hook's process, and two is
the better number on both kinds within a second. Keeping the last measured files of a worktree git gave no answer
about: an old answer shown as today's, and none at all the first time.

**Who chose.** The session that started this one gave the task and asked for the measurements first. The session that
did it chose two at a time, the second try alone, the words for a worktree git gave no answer about, and to run the
`normal` mode two at a time, so that it differs from the run before it by that mode alone; the person has not ruled on
them. Asked with the measurements, the tests and the checks whether to push the round to main, not as a release, the
person answered "yes, push it to main" (2026-12-07).

**What was checked.** Three tests on scratch repositories, `tests/test_crew_survey.py`: the measuring keeps exactly
two worktrees going at a time; a worktree whose `git status` gave no answer the first time is measured again after
every other, alone, and its file not committed is in the record; and a worktree whose `git status` never answers (its
index damaged on purpose) is marked, is not safe to remove, is said in the look's quiet line, and waits for the person
with an idle session in it. Run on the scripts before this change, all three fail by what they do: six worktrees at
a time, the file missing, and prune calling the damaged worktree safe to remove. Not measured: a cold run on a
solid-state disk, on Linux or on macOS; several samples of each setting.

**Left for later**, each a concrete piece of work this round does not hold:

1. The check before an edit answers from the record, and a worktree whose `git status` gave no answer twice has no
   files there, so an edit of one of its files is not warned about. It could ask that worktree's git itself, within
   its budget.
2. The doctor in a folder of repositories measures eight repositories at a time (`doctor.WORKERS`), and the check of
   the records of decisions runs `git blame` several at a time (`decisions.BLAMES_AT_ONCE`): neither was measured on
   a spinning disk.
3. What one `git status` costs a spinning disk by itself, about seven reads waiting at a time: whether
   `core.preloadIndex`, git's cache of untracked folders (`core.untrackedCache`) or its watcher of the file system
   would lower it without writing into another session's worktree.

## 2026-12-07: every plan, and the notes Claude writes for itself, are kept where the cleanup never reaches

**What the person asked.** "Bowline should notice when ever there is a plan or an internal markdown of claude talking
to itself or even temporary storing it, it should be stored 'forever' on disk on a directory (for example the
'Documents' directory...), (or in a directory inside the memory repository)." Why, in their words: "when we plan with
claude it may use 'randomized names' of plans - and retention of 30 days". They asked that the session work with the "Bowline crew status" session; it answered that
the plans it reminds the person of are numbered items of safe-simulator's roadmap, not plan files, and that it holds
no answer about `cleanupPeriodDays`.

**What was found.** Claude Code writes a plan made in plan mode to one file per session in `~/.claude/plans`, and
each new plan of the session overwrites it: in one transcript a single file held ROADMAP #46, then #43, then #41. The
cleanup deletes that folder's files after `cleanupPeriodDays`, 30 by default and not set on the first user's machine,
where one plan file was left, of 2026-11-14. `plansDirectory` cannot help: a path outside the project falls back to
`~/.claude/plans`, and a path inside it puts the plans in a worktree that is removed, or in the repository's history.
A PreToolUse hook on ExitPlanMode is given the plan's text and its file's path; the PostToolUse hook runs when the
person approves. The transcripts on the first user's machine still held 22 different plans shown through
ExitPlanMode, in three projects, none of them bowline's, and named one plan file still in the folder.

**The decision.** Three hooks and a command, `plans.py`. Before the person answers a plan shown through
ExitPlanMode, the plan is kept as `plans/<date>-<time>-<title>.md`, with the session, the folder, the branch and the
plan file in its front matter; the hook after an approval marks it approved, so a plan sent back stays "shown" and
the next one is kept beside it. After Claude writes a markdown file with Write or Edit in the system's temp folder,
where the scratchpad is, or in Claude Code's plans folder, outside any git repository, its last state is kept in
`scratch/`. `bowline plans rescue` keeps the plans the transcripts still hold, `--all` for every project.

**Where, and who chose it.** The person named two places, Documents or the memory repository, as acceptable. Claude
chose the default, the project's memory folder, for three reasons: it is the nearest case bowline already handles
(the memory notes, which `memory push` backs up after every reply), so a plan is backed up with them to the person's
private remote once the backup is set up; every worktree of a repository shares it, so a plan made in a worktree is
not lost with the worktree; and Claude Code's cleanup never deletes the auto memory. The strongest argument against
it: a person browsing for a plan finds Documents more easily than `~/.claude/projects/<project>/memory/plans`, and
until the memory backup is set up the memory folder is on one machine only, as Documents is. `plans.folder` takes a
path such as `~/Documents/Claude plans` for anyone who prefers it. Asked with these reasons, and with "Documents
folder" as the other choice, the person answered "Memory folder (Recommended)" (2026-12-08).

**Built and checked.** A string shaped like a token is replaced in every kept file, because the memory folder is
pushed; the launcher answers the hook after an edit without Python for every file that is not markdown in one of the
two places. Thirteen tests on scratch repositories, two of them through the launcher. Live with Claude Code 2.1.333
and `--plugin-dir`, on a scratch repository: a note written to the temp folder, and a plan drafted in plan mode,
were each kept in `scratch/`; each hook's own work took 0.02 seconds. ExitPlanMode is not offered in `claude -p`, so
the two hooks on it were tried in a terminal session the person drove (2026-12-08, Claude Code 2.1.333): the plan was
kept when shown and marked approved four seconds later, when the person approved it, with its session, folder, branch
and plan file; the draft Claude wrote to the plans folder went to `scratch/`, and the README edited inside the trial's
git repository was left alone. The person approved the first plan, so a plan sent back was seen only in the tests.

**The rescue, and how the round ends.** Asked whether to rescue the plans the transcripts held, which writes them
into the memory folders of three other projects, the person answered "Yes, rescue them (Recommended)"; asked how the
round ends, "Commit, then live trial (Recommended)": a commit on the branch, then a live session in which the person
approves one plan and sends one back, before anything is pushed (both 2026-12-08). The rescue kept 23 files that
day: the 22 plans and the plan file, in the memory folders of safe-simulator (9), swagger-test (9) and
working-hours-counter (5). Its first run wrote `kept-by` twice in each file's front matter; the code and the 23 files
were corrected the same day.

**Left for later**, each a concrete piece of work this round does not hold:

1. A plan sent back in a live session: that the hook after the tool does not run then, as the documentation says of
   a tool that does not complete, so the kept plan stays "shown".
2. A note Claude writes with a shell command rather than Write or Edit, and the summaries of compactions, which stay
   only in the transcripts.
3. The doctor saying when `cleanupPeriodDays` is unset, so that the person knows what the cleanup takes; the session
   "Keep Claude sessions and context from being lost" offered on 2026-12-05 to set it to 36500 and waits for the
   person's answer.

## 2026-12-07: a session that waits for the person, though it holds nothing

**The question.** The look decided a worktree's group from git, processes, claims and Claude Code's state of a running
session. An offline session in Claude Desktop's sidebar was never counted as waiting, and an idle one whose last reply
asked nothing in its last three lines read "idle". On 2026-12-07, in the first user's repository, that hid real open
work. The session of #202 had ended with three points under "Worth a decision" and had proposed a session (#213) that
the person never started. The session of #193 had ended by asking which of three items to start. Claude Desktop's
sidebar marked several such sessions unread. The look listed their worktrees under IDLE, HOLDING NOTHING, and prune's
only reason to keep them was "archive it first", which invited the person to archive open work. The person found them
by hovering over the sidebar: "i expected you to say that they are waiting for me to handle them and that they are not
to be deleted. and that they even suggested new sessions nested from them." The session that heard it asked for the
look and prune to find such a session and say why, and to decide with the person how far to read a last message's
words.

**The decision.** For every session the look lists that is not at work, offline ones included, a new module,
`crew_waits.py`, finds whether it waits for the person, and why:

- Claude Desktop's own marks of the session's row in its sidebar. "Unread" (a turn ended that the person has not
  opened, or one marked unread by hand) is read from the app's Local Storage, the one key `epitaxy-unread-v1`.
  "Needs your answer" is `standingAsk` in the app's record of the session, which the app sets when a reply ends by
  asking the person something. "Failed" is an error that ended the last turn, not opened since.
- The session's transcript: its last message, when one of its last three lines asks a question (the rule of the hook
  after a reply) and no message from the person followed it; a question in Claude Code's dialog that was the session's
  last act and was never answered; and every session it proposed on its own initiative whose card nobody started or
  dismissed, until the card runs out after seven days. A card counts as taken up by a later `start_session` with its
  `proposal_id`, by `dismiss_task` with its `task_id`, by the app's record of the proposing session, which lists it as
  started, dismissed or expired, or by a session whose record says it was started from it.
- The app's one-line summary of the session's last turn, when it says the session is blocked on the person, said
  last and in its own words (the person's answer, below).

The look puts such a worktree under WAITS FOR YOU, with a line under the session for each reason ("waits for you:
unread in Claude Desktop's sidebar", "waits for you: its last message asks: ...", "waits for you: it proposed a session
you have not started: "...", until 14 December at 12:04"), and an offline session's line says to take it up, not to
archive it. prune lists such a worktree as not safe with that reason first, and never says to archive the session,
because archiving is the person's word that its work is finished. A session whose worktree is already gone and that
waits is named apart from the ones to archive. A session at work is not asked: the app shows no mark while a turn
runs, and what it last asked has been answered.

**Why the transcript is read now.** The first entry about the crew read only a transcript folder's listing; a later one
added the title line, "never the conversation". The person's words above, passed on by the session that heard them, ask
for what only the transcript holds: the question a session left and the sessions it proposed. So the look reads a
transcript's end, about one megabyte, for its last message, and scans the whole file only for the lines that name
`start_session` or `dismiss_task`, parsing those alone. Nothing else of a transcript is kept: the question, and each
proposal's title, id and time, in the repository's git folder (`transcripts.json`), keyed by the file's size and time of
writing, so that an unchanged transcript is not read again. `crew.waitsFromTranscripts: false` reads none; `PRIVACY.md`
says the same.

**Why the app's Local Storage.** The record of a session holds when the person last opened it and when its last turn
ended, and "ended after the last opening" matched the sidebar's unread mark for 46 of 48 sessions. It was wrong for
two: one whose turn ended while the person was looking at it (shown read), and one the person had marked unread by
hand. The mark itself is only in the app's Local Storage, a LevelDB folder whose tables Snappy compresses. Python's
standard library reads neither format, so the module holds a reader of both, about 150 lines, that looks for the one
key. A file it cannot read, such as a log the app is writing at that moment, says nothing either way; the look then
counts no session as unread rather than guessing. Read on the first user's machine, the key gave the same sessions as
the app's own list of its sessions, in 0.2 seconds.

**What was measured.** The 31 transcripts of the first user's repository that the look lists, 721 MB together, took 2.2
seconds to read the first time and 2 milliseconds after, from what was kept. In that repository the look then put 13
worktrees under WAITS FOR YOU: #193 with its question and the unread mark, #93's session with the app's mark that it
needs the person's answer, and eleven unread. By then the person had started #213 from #202's card, so #202 no longer
waited for its proposal; it was listed as unread, because the person had written in it again that morning.

**Not chosen.** Copying the app's own rule for "needs input": every session it marked so had `standingAsk` or was unread
with a "blocked" summary of its last turn, but #193 was both and the app showed it as unread. So the mark is read from
`standingAsk` alone, and unread is said as unread. Reading a heading of the last message, such as "Worth a decision", as
a question for the person: in the repository's state when this was built it would have added nothing that the other
signals did not already catch, and a list of words is a guess that a session's own question does better.

**The app's summary of the last turn, the person's answer.** Claude Desktop writes a one-line summary of each session's
last turn (`postTurnSummary`), and when it says the session is blocked on the person (`status_category` "blocked") it
says what the person must do (`needs_action`). Put to the person with what it would add that day and the case on each
side, the answer was "Yes, add it" (2026-12-08). For it: two real waits that no other signal caught, Release 0.14.0,
which waited for the person to click Yes on an administrator prompt, and #199, which waited for a BIOS update; saying
one line too many costs a line, while saying too little cost the person a hunt through the sidebar. Against it: a model
writes the summary from the reply, nothing clears it when the matter is settled elsewhere, four sessions ended with the
same reminder, "waiting on you: #94, #85 and #95 v2", and would each say it, one was a side chat from 24 November, and
the app itself shows such a session as idle once the person has opened it. So the summary counts, in its own words and
named as the app's summary, said last, because it is the least firm signal, and only when nothing firmer says what the
session asked: the question of its last message, one the hook after a reply recorded, and its dialog come first, and
with the app's mark that it needs an answer the summary's words complete that one line. A summary of an earlier turn
than the last (`postTurnSummaryFor` other than `lastAssistantUuid`) is not read. It is read from the record of the
session each look, like the marks, and never kept. Not checked: how soon the app writes a new summary after the person
answers elsewhere, and the app's own rule for its mark "needs input".

**Left for later**, each a concrete piece of work this round does not hold:

1. The hook at a session's start says that other sessions are at work; it does not say that one of them waits for
   the person. The look and prune do. Saying it there would need the hook to read the app's Local Storage within its
   budget.
   (2026-12-08: built, on the person's "fix these too". The hook at a session's start now names the sessions that wait
   for the person, five at most, with why, before the line about other sessions, from what a hook may read at once: the
   app's records, its unread marks (0.2 seconds), the questions the hook after a reply recorded, the list of Claude
   Code's sessions the last look kept, and each transcript, read only in the first three seconds unless the last look
   kept what it says. claude is never started. Without a look in the last day, every session in the app's sidebar counts
   as not at work, as the app's own marks do, and a session the app does not know is not seen. In the first user's
   repository the whole hook took 3.5 seconds and named 14 sessions. The words are Claude's, not the person's: "it
   proposed a session the person has not started". The hook before a prompt does not say it: a running session is not
   told when another session comes to wait.)
2. A session whose transcript lies in another repository's project folder, because it was started there and works
   here by path, is not read for its last message or its proposals.
   (2026-12-08: measured before it was built. None of the 62 sessions in Claude Desktop's sidebar, and none of the 48
   that the looks of the first user's two repositories listed, kept its transcript anywhere but in the project folder of
   its own folder; two had no transcript left at all. A session of another repository that works here by path is not
   listed here, since its folder is not a worktree of this repository, and stays so: the look counts its worktree at
   work by its sign. What was built is the case the item names in its first words: when a listed session's transcript is
   not in its folder's project folder, it is looked for by the session's id in Claude Code's other project folders,
   listed once per look and only then.)
3. Sessions whose summaries say the same words, such as the four that ended with "waiting on you: #94, #85 and #95
   v2", each say them under their own worktree. The look could say such words once, under ACROSS THE WORKTREES, with
   the sessions that say them.
   (2026-12-08: built, on the person's "Repeats said once". A summary that two or more sessions end with in the same
   words, up to case, spaces and a final period, is said once under ACROSS THE WORKTREES with the sessions that say it,
   in the spelling most of them use; each session's line says that its summary is blocked on the person in the same
   words as so many other sessions, and points there. Each worktree stays under WAITS FOR YOU, because the person chose
   that the summary counts and the matter is not settled for any of them until it is settled; prune still gives each
   worktree its reason whole, because a reason not to remove a worktree must stand on its own. Only the app's summary is
   folded: a question of a session's own is its own, even when another session asks the same.)

## 2026-12-09: what the sessions spent is counted, before anything about models or effort is changed

**The question.** The person asked whether bowline could "use higher effort and smarter models for doing plans or
messages etc. and switch to a executor less smart less effort model for the execution", in the background, so that
bowline and they could both "fire and forget", in order "to save tokens that are being spend without optimization"
and to "optimize the billing usage without compromising on any of results". They doubted it in the same message: "is
that even possible? since the messaging and thoughts are occuring during the tasks themselves."

**What was read.** Claude Code's page on the prompt cache and Anthropic's pricing page, both word for word on
2026-12-09; the rows of `facts.md` quote them. Through a subagent, so as its report and not word for word, Claude
Code's pages on models, subagents, skills, hooks and the advisor. Anthropic's guidance for those who build on its
API, as the `claude-api` skill of Claude Code 2.1.335 holds it (`shared/cost-optimization.md`). And this repository's
records: `decisions find` for "tokens cost", "transcript usage", "price dollars", "cache read" and "context size"
found no entry, so nothing about models, effort or cost had been decided here.

**What the documentation settles.** A session cannot change its model without paying for its whole conversation
again: "Each model has its own cache. Switching with `/model` means the next request reads the entire conversation
history with no cache hits, even though the content is identical." The setting made for this very idea, `opusplan`,
"resolves to Opus during plan mode and Sonnet during execution, so each plan-mode toggle is a model switch and starts
a fresh cache". A change of effort is different: it "keeps the cache on Fable 5.1 and later, Opus 5.5, Sonnet 5.5,
and Haiku 5.5". A subagent "starts its own conversation" and "warms a cache of its own", so it can run on another
model without touching its parent's cache. From the subagent's report: no hook can set a session's model or its
effort, a plugin may ship agents that name a `model` and an `effort`, and Claude Code has an experimental advisor, a
second model that the working model may consult.

**What was measured.** On the first user's machine, whose Claude Code is set to keep its transcripts, the 130 days to
2026-12-09 hold 73,890 requests, from 170 sessions and 284 subagent runs. Weighed at list prices, which a subscription
plan does not charge and which only show what is large:

- Reading the conversation again from the cache was 53% of the weight, and writing into the cache 28%. Thinking was
  7%, the arguments of tool calls (commands, and the contents of files written out) 11%, and the text written to the
  person 1%.
- A session's request carried 395,000 tokens at the median, and one in ten over 803,000. Reading what lay beyond the
  first 200,000 tokens of a request was 27% of everything. A session's first request, before any conversation,
  carried 81,000 at the median, and reading that much again at every request was 9%.
- One session that ran for five weeks, whose median request carried 538,000 tokens, was 56% of everything. In
  October, one of the two months the person named, it was 83% of the month; the month's median request carried
  548,000 tokens, and reading beyond the first 200,000 was 34% of the month.
- 538 requests found no cache and wrote the conversation into it again: 200 after a pause of over an hour (65.6
  million tokens), 283 after a compaction (17.4 million) and 22 after a change of model (7.8 million, about 355,000
  each). Of 4 changes of effort, 3 kept the cache.
- 92% of the weight ran at the effort `xhigh`: Claude Opus 5.5 at `xhigh` was 54% in the sessions and 8% in their
  subagents, and Claude Fable 5.1 at `xhigh` 22%.

A scratch script that is not kept, run before the tool existed and before a request that stands in two transcripts
was counted once, said three things the tool does not say. Of the thinking, 9% fell in a turn's first request, 2% in
the message that ended the turn, and 89% in the requests between, the ones that end in a tool call: the person's
doubt, measured. Replayed with every request's own tokens at Claude Sonnet 5.5's prices, the sessions weighed 58% less
wholly on that model. And with the smarter model kept for a turn's first request and its last message and the cheaper
one for the requests between, they weighed 20% less when both models' caches were taken to stay warm through every
switch, and 86% more when every switch found its cache cold. A replay takes the cheaper model to use the same tokens
and to do the same work, and neither was tried.

**The answer to the question, which is Claude's and not the person's.** Do not change the model inside a session. The
documentation says that each change reads the whole conversation with no cache. The 22 changes that did happen each
wrote about 355,000 tokens again. The replay gains a fifth only if two caches stay warm, which was not checked, and
loses heavily if they do not. And the requests between a plan and a message hold nine tenths of the thinking, so a
cheaper model there is a cheaper model for most of the thinking, which is not "without compromising". What a cheaper
model for the mechanical steps would lower is also the small part: all that the models thought and wrote is 20% of
the weight, and carrying the conversation is 80%. What can lower the use without a weaker model in the session lies on
that other side: how much every request carries, how often the cache is lost, and bulky steps given to a subagent that
has a small conversation of its own. None of it could be weighed before it was counted.

**The decision.** Asked "Shall I build the measuring report into bowline first, as a tool that reads the
transcripts?", the person answered "Yes, build it" (2026-12-09). That is all the person decided. Told that the first
measurement had covered one repository in a light month, they named October and November as the months to read: "you
can take a look there". The numbers above are the tool's, and hold those months.

**What was built**, each choice Claude's, after the nearest case bowline has, `bowline hooks`: a report a person runs
about their own machine, in numbers only, with no skill of its own.

- `bowline cost` reads the transcripts in Claude Code's project folders for the repository, the main checkout's and
  every worktree's with their subagents', for the last week, the stretch a subscription plan counts its weekly limit
  over. `--days`, or `--from` with `--to`, gives another stretch; `--all` reads every project on the machine and adds
  a table by repository; `--json` gives the same as data.
- It is named `cost` and not `tokens`, because in bowline a token is what the gate refuses in a commit.
- It weighs each kind of token at its list price (`cost.prices`, with the day they were read), because a count of
  tokens says little: a cache hit costs a fortieth to a tenth of plain input, and output five times plain input. The
  report says at its head that on a subscription plan this is not what one pays. A model the table does not name is
  counted, left out of the weights and named, never weighed as its neighbour.
- Of a transcript it takes numbers and names only: a request's time, model, effort and token counts, whether a
  subagent made it, how it ended, the lengths of its text and of its tool calls' arguments, the mark of a compaction,
  and the session's title. Never a prompt, a reply, a tool's input or its result, and a test holds it to that. It
  keeps nothing. `PRIVACY.md` says the same.
- A request is counted once: a message fills several lines of a transcript, and a session that carries another
  session's conversation on holds that session's requests too (2,741 of them on that machine).
- A request counts as having written the conversation into the cache again when it wrote at least 20,000 tokens and
  read under half of what the request before it carried (`cost.rewriteTokens`). Its cause is the first of these that
  holds: the model changed; a compaction's mark stands before it, or its prompt is under 60% of the one before; over
  an hour had passed; the effort changed; over five minutes had passed. On that machine 26 of the 538 had none.
- What a request carries before any conversation is taken from the first request of each session that began inside
  the stretch read; a session that began earlier, or was copied from another, shows no such request.
- Output whose thinking the transcript did not count apart (1,916 requests, nearly all from August) is said as that,
  never as no thinking.

**Every session, added the same day.** The person asked: "is the cost meter also monitoring each sessions cost? so
we cluld retroactively see?" Nothing is monitored: Claude Code writes each request's counts into the session's
transcript, and the report reads them afterwards, as far back as the transcripts are kept (`cleanupPeriodDays` in
Claude Code's settings). But the report named only the five sessions that weighed most. Asked "Shall I add a list
of every session to `bowline cost`, and commit the note with it?", the person answered "ok". So `--sessions` lists
every session of the stretch read, the heaviest first, each as the five were already said: its weight and share,
its title, its days, its requests with its subagents', what its own requests carried at the median, and where it
ran. `--json` then holds them as `everySession`. A session whose model has no price is listed too, and each
session says how many of its requests were not weighed. The flag's name and the list's form are Claude's choices.

**Not chosen.**

- Changing the model inside a session, by `opusplan`, by a skill's `model`, or by words from bowline that tell Claude
  to switch: for the reasons above.
- The advisor. There the cheaper model writes every message and every tool call and consults the smarter one, the
  opposite of what the person asked to keep ("won't compromise on the smartness and plans and session messaging
  smartly and collaboration"). Anthropic's guidance says of its own benchmark that "the flagship pairing landed about
  on the executor model's own effort curve". Not tried here.
- A count of tokens without weights, or a share of the plan's limit: how a subscription plan weighs a cache hit
  against output is not published, so bowline cannot say what part of a limit a request took.
- A record written as the requests are made: a hook is given no usage, and the transcripts already hold every
  request.
- What another model or another effort would have weighed: the replays above rest on what was not tried, so the tool
  prints only what happened.

**Not checked.** How a subscription plan weighs each kind of token against its limits. Whether two models' caches
both stay warm while a session alternates between them. Whether a cheaper model for the steps, or a lower effort,
keeps the quality of the person's work: that needs a trial in paid sessions. Why 200 pauses of over an hour each
wrote a whole conversation again, when Claude Code summarizes a quiet conversation of 200,000 tokens after about an
hour (`idleCompaction`, `facts.md`): which versions and which sessions that applies to was not read. What the 81,000
tokens of a session's first request are made of, and what bowline's own hooks add to them. Whether a hook before a
tool call may change the model that an Agent call names. The tool was run on Windows only.

**Left for later**, each open, and none decided by the person:

1. **Say when a conversation has grown expensive to carry.** Reading beyond the first 200,000 tokens of a request was
   27% of the weight, and a pause of over an hour wrote 328,000 tokens again on average. The doctor, or the hook
   before a prompt, could say how much the session now carries and what its next step weighs, and name what the
   repository already offers: the state written to memory before a round closes, and a fresh session at a finished
   item (`conventions.md`). Against it: a fresh session knows less than the conversation it replaces, and a
   compaction keeps a summary and not the conversation, so this trades against the person's "won't lose any bit of
   smartness". It is the person's call, and the hook would have to read the session's last usage within its time.
2. **A subagent for bulky, self-contained steps, shipped by the plugin.** A subagent has a cache of its own and may
   name a cheaper model and a lower effort; most of the saving would come from its small conversation, because what
   it reads never enters the session's. Anthropic's guidance for such a step: "Skip when the deciding model needs the
   intermediate context to judge well". What comes back is a summary, which can lose what the session needed. Not
   measured: on that machine subagents were 12% of the weight, and 95% of that ran on the smartest models at `xhigh`.
3. **Say what a session's first request is made of.** 81,000 tokens before any conversation, read again at every
   request, were 9% of the weight. Claude Code's `/context` shows the parts for one session; bowline could say which
   plugins' skills and which connectors a repository's sessions never used.
   (2026-12-09: measured, not built, after the person answered "ok" to "shall I look at what those 81,000 tokens at
   a session's start are made of?". A transcript written by Claude Code 2.1.319 or later keeps a record of each
   request: the system prompt, every tool's definition and the first messages. 146 sessions on the first user's
   machine hold one. Their sizes in characters were turned into tokens by a fit over those sessions, a token being
   about 2.6 characters of a tool's definition and 3.3 of text; counted so, a session's parts miss its real count by
   1.4% at the median. The 19 sessions the desktop app began from 2026-12-04 to 2026-12-09 carried 85,816 tokens in
   their first request at the median. Claude Code itself brought 46% of it: its own tools' definitions 28%, its
   system prompt 13%, its lists of built-in skills and of agents 5%. The desktop app brought 32%: its browser's
   tools 11%, its artifacts' tools 9%, and the rest in smaller parts. Plugins and the skills that come with the
   person's account brought 9%, of which bowline's nine skills were 1.9%, about 1,600 tokens. The repository's
   instructions and the memory index were 4%, the connectors of the person's account 2%, and the first message, the
   session's context and the hooks' lines 4%; what bowline's start hook adds was not sized apart from those. Held
   against the 104,081 tool calls of the 130 days: what was never called once, two plugins' skills, one plugin's
   server, three connectors and two of the app's own tool sets, is about 5,300 tokens, 6% of a first request, so
   about half a percent of the weight. The app's browser, called in 15 of the 136 sessions that called any tool,
   is another 11% of a first request, about 1% of the weight, and the app has a switch for it. Claude's reading,
   which is not the person's decision: this is a small lever, because four fifths of a first request is Claude Code
   and the app, which a person cannot trim; a report about it is not worth building into bowline, and bowline's own
   part is under 2%. Not checked: the skills the person typed as a command, since only Claude's calls through the
   Skill tool were counted; and the sessions written before 2.1.319, which keep no such record. Left out: the 19
   trial sessions of those days in scratch folders, which loaded 16 tools and carried 38,000 tokens at the median.)
4. **The effort.** 92% of the weight ran at `xhigh`. A change of effort keeps the cache on the current models, so a
   lower one can be tried inside a session, but what it does to the work can be priced only by a trial on the
   person's own work. bowline sets no effort and tells no session to change it.
5. **What the report does not say.** The thinking by its place in a turn, what the advisor was consulted for, and
   the weight by tool (in the scratch script Bash came first, then Write and Edit) are not in `bowline cost`.
6. **One session alone.** `--sessions` lists every session with its weight, but the report's other parts, by kind,
   by model, what was written again and why, are still said for the whole stretch. A report on one session, chosen
   by its title or its id, was left out when the list was built: nobody has asked for it.

## 2026-12-11: one long note is trimmed by a part of curate-memory, not by a skill of its own

**The question.** The doctor named one note of bowline's own memory, with 12 commits, and pointed to curate-memory.
That skill knew only the whole job: read every note, give each a verdict, show a table and wait for a map to be
approved, for a memory whose index was 13 lines of 200. The session trimmed the one note by hand instead, with the
person's yes. The person then asked: "do you need then a smaller skill too? or other skills too?"

**The decision.** No new skill. curate-memory begins with a part for one or two notes the doctor names: the backup,
the repository's record of each finished item, a few lines to the person and their yes, a claim where other sessions
work, the cut, and the doctor again. Three notes or more, or an index near its cap, is still the whole sort. Asked
"Shall I add that short section to `curate-memory`, or leave it as it is?", the person answered "Yes, add it"
(2026-12-11). The number three is the session's choice, not the person's.

**Why.** The doctor already sends Claude to curate-memory for this warning, so a skill of its own would be found no
sooner. A skill's description is read at the start of every session, about 180 tokens for each of bowline's nine by
the measurement in the entry of 2026-12-09, while a part of a skill costs something only when that skill is used: the
reason autosplit got no skill either (2026-11-28). For a skill of its own: a person finds it by its name, and it
would load without the 60 lines about the whole sort.

**Why the description and the index line are named.** The note trimmed that day had been released in two versions,
and its `description` still said "not released". A session goes by that line and by the one in the index when it
decides whether to open a note, so what is stale there can be believed without the note being read.

**Not built.** Any other new skill: the person asked, and the session saw no task that lacked one. That rests on a
count of the skills used on the first user's machine and on the work of that day, not on a search for gaps.

## 2026-12-11: the tests copy their first repository, because a process costs Windows far more

**The question.** On 2026-12-10 the person asked: "can you check why The Windows job takes four to six times as long
as the Linux one?" That week the Windows job in CI had been cut off at its ten-minute limit five times with no test
failed, and the limit had just been raised to twenty minutes on the person's "yes"
(`.github/workflows/tests.yml`).

**What was measured.** The time of every test on the three systems, from the timestamps of one CI run (run
48485152695): 94 seconds on Linux, 231 on macOS, 579 on Windows, and every test file slower on Windows by about the
same factor, eight at the median, so no single test was the cause. Then the suite was run on one machine under
Windows and under the Linux of its WSL, with a scratch tracer that wrote down every process a Python started. Both
systems started the same processes, about 9,800 for the 334 tests: 8,500 git, 950 Python and, on Windows, 143 lists
of the machine's processes. What differs is the cost of one. Starting a small program took 7 ms on Windows and 0.3 to
0.5 ms on Linux; a Python took 31 ms against 6; `wmic`, with which the crew lists processes on Windows, about 170 ms
a call against 3 ms for `ps`. The whole suite took 265 seconds on Windows and 76 on Linux. A fit of each test's CI
time to the processes it starts gives about 38 ms a git process on GitHub's Windows runner, 13 on its macOS one and
2 on its Linux one; of the 579 seconds, about 320 are git, 90 Python and 65 the lists of processes. Half of the git
processes were started by the tests themselves and half by the bowline commands under test.

**The decision.** Three ways to shorten it were put to the person, the first recommended: make the scratch
repository once and copy it for each test; split the Windows job in CI into two or three; or change the product, so
that it lists processes on Windows without `wmic` and starts fewer git processes for a command. Asked "Shall I make
the tests build their scratch repository once and copy it for each test?", the person answered: "Yes, do it". The
other two are not decided.

**What was built.** Every test began with six git commands for its repository: init, three settings, add and commit;
312 of the 334 tests, 1,872 of the 8,513 git processes. Now `first_repository()` in `tests/support.py` makes that
repository the first time a test asks, and `copy_first_repository()` gives each test a copy. Only the tests changed;
nothing of the plugin did.

**What a copy must keep, and why.** These are Claude's choices, not the person's.

- **It looks made this moment.** bowline reads the times of a git folder's index, of its HEAD and of HEAD's log,
  and the entries of that log, as signs of work, and tests say "a sign of work less than a minute ago (its git
  folder)". So a copy's files and folders are written now, and the entries of its two logs are given the present
  time. A copy that kept the first repository's times would be seconds old in the first test and minutes old in
  the last.
- **Its one commit carries a fixed day long past**, 2020-01-01, and not the day of the run. A commit dated when
  the first repository was made would age through the run, and a test that came to lean on its age would fail
  only on a slow machine; with a day long past such a test fails everywhere, at once. No test leaned on it: all
  pass.
- **A file keeps whether it can be written.** git's object files are read-only, and the tests of the scratch
  folder's removal need them so on Windows.
- **The first repository is removed when the run ends**, and that removal is registered when the tests' shared
  module is loaded, not where the folder is made: a test that stands in for the removal may be the one that makes
  the folder, and the end of the run would then call what stood in. The first trial left a folder in the temp
  folder in just that way.
- **Not chosen: a new commit in each copy**, which would keep one git command of the six for a commit dated now.
  It is the dearest of the six, and the two logs are what bowline reads, not the commit's own date.

**What was checked.** The whole suite, 338 tests with the four new ones in `tests/test_support.py`, passes on
Windows with Python 3.10 and on Linux (WSL, Python 3.12, five tests skipped as before). The new tests check that a
test's repository is whole (clean, one commit, its three settings, `git fsck`, a commit on top), that every file and
folder of it and the entry of HEAD's log are under a minute old while the commit says 2020-01-01, that the first
repository is made once and removed with its read-only objects, and, in a run of its own, that it is removed when
the run ends although a stand-in for the removal was in place when it was made. On that machine a copy took 30 to
36 ms on Windows where the six commands had taken 142 ms, and 3 ms against 7 to 11 on Linux, so the gain is on
Windows: about a tenth of the suite's time there. Not checked: the time of the whole suite, because other sessions
were working on the machine during the run and it took fifteen minutes; five test files run back to back with the
old and the new setup took less time with the new one, taken together. Not run on this machine: macOS, and Python
3.8, which CI runs.

**Left for later.**

1. **The other repositories the tests make.** After this change the tests still start about 2,300 git processes
   themselves: nine test files make a bare repository to push to (`git init --bare`, a remote, a push), and many
   make worktrees and further commits. A second repository made once, with its remote, could be copied the same
   way; the remote's path would have to be written into each copy's settings.
2. **The Windows job in CI, split.** Two or three jobs that each run a share of the test files would shorten the
   wait without changing a test. Not decided.
3. **The product on Windows.** `wmic` took about 170 ms a call on the measured machine and Windows no longer
   installs it everywhere; the crew falls back to PowerShell, which is slower still. And the bowline commands under
   test started 4,323 git processes, 1,825 of them `git rev-parse`, about five for a command, which every hook pays
   on Windows. Listing processes without starting a program, and asking git fewer questions for a command, would
   make the hooks faster for every Windows user. It is the largest of the three. Not decided. (2026-12-11: a hook with
   a budget now starts git without its wrapper, one process less for each question; see the next entry.)

**Not checked.** Why GitHub's Windows runner pays about 38 ms for a git process where the measured machine pays 12
to 14: a slower machine, antivirus scanning, or git found through its wrapper `cmd\git.exe`, which doubled the cost
on that machine (14 ms against 7). Whether that runner has `wmic`. How much Python 3.8 on Windows against 3.11 on
Linux adds.

## 2026-12-11: a hook's budget holds, and a hook speaks before it is cancelled

**The question.** Five days after the two entries of 2026-12-05 and 2026-12-06 the person asked "ok what do you
suggest?", and the record of the hooks' own time was read against the transcripts. The hooks still ran past their
limits. The person was told of three things to fix, with the case against fixing them (about 2 prompts in 100, and
most of what is lost is said at the next prompt), and answered "Yes, fix it" (2026-12-11): the hook before a prompt
looked at its budget only before its slowest part; the hook at a session's start ran far past its budget; and a
cancelled run left no line in the record, so `bowline hooks` showed no trouble where there was some.

**What was measured.** From noon UTC on 2026-12-08 to 2026-12-11, on the first user's machine:

- The hook before a prompt ended 207 times, the slowest in 7.2 seconds, and was cancelled 4 times, all on 2026-12-10
  in safe-simulator. The record holds nothing of those four, so where their time went is not known. In the slowest
  runs it does hold, the look into every worktree took 5.2 and 4.1 seconds by itself, past the point where it may no
  longer begin.
- The hook at a session's start ran out of its 10 seconds in 14 of 47 runs, and took up to 17.8 of its 20.
- A `git ls-files` of the hook after a reply ran 16.6 seconds in a run whose budget is 10. The `git` on the PATH of a
  program that Windows starts is a small one, `<Git>/bin/git.exe` or `<Git>/cmd/git.exe`, which starts the real git
  and waits for it. A test with a git that waits for its input showed what the budget did: asked to stop after 1
  second, the call came back after 8.0, when the input closed, with the real git running all that time. So where the
  PATH is that one, no budget had stopped a git since 2026-12-06. In Git Bash, where most checks were made, the PATH
  gives the real git, and the same test comes back after 1.0.
- Two starts at the same moment each spent 15.5 seconds on the line about the sessions that wait for the person, whose
  transcripts may be read for 3 seconds. That time was looked at between two transcripts and never inside one, and one
  of safe-simulator's is 216 MB. On a quiet machine the whole line takes 0.2 seconds, so a busy disk is the likely
  cause, an inference.
- 11 of the record's first 3,073 lines were broken: after a reply several hooks end together, and on Windows Python's
  append finds the file's end first and writes after, so two lines can be written over each other.

**The decision.**

- **A budget stops git itself.** A run with a budget starts the real git where Git for Windows keeps it
  (`common.git_program`), so the timeout stops what reads the disk. It is also one process less for each question: 10
  ms against 19 here. Only runs with a budget do this, because they only read: a person's command, and whatever
  commits or pushes, keeps the git on the PATH, since the small program also prepares what git's own hooks and ssh may
  need. The folder's name depends on the version: Git for Windows 2.56.0 moved the real git from `mingw64` to
  `ucrt64`. The measured machine has 2.35.1, so the first commit of this round knew only the old name, and CI's Windows
  machine, which has 2.56.1, failed the test before 0.25.1 was tagged. Its release notes promise that `cmd/git.exe`
  alone stays where it is. Should the folder move again, git is started as before, the last moment below still ends
  the hook, and the same test fails on CI.
- **A budget is looked at inside the slow parts.** The look into the worktrees before a prompt runs within the hook's
  5 seconds and ends between two worktrees. A transcript is left in its middle when the 3 seconds are over; it then
  says nothing, as one that was never begun, and the app's own marks still name the session. A start that ends early
  also keeps what an earlier look had read of the other transcripts. Until now it dropped that, so the next start had
  to read them again; the session in `crew-unread-waits-b44071`, which built that line, found it.
- **A hook of the doctor's ends itself 2 seconds before its limit** (`hooktimes.LastMoment`), counted from node's
  start, whatever it waits on. No check between two steps ends a step that waits on the disk, so a thread of its own
  does: it prints what the hook has, writes its line in the record, removes a lock the hook holds, and ends the
  process. Before a prompt, the reminder about a decision and the pending findings are printed before the slow part,
  so they arrive. At a session's start, the lines worked out by then are said, with the sentence that the measuring
  did not finish. After a reply nothing is said, and the next reply measures again.
- **A run near its limit has its line in the record**, marked `late`, with the part of its work it is in and the
  seconds git has taken so far. The other hooks get the line and go on: what they do, such as a push of the memory, is
  worth its last 2 seconds. `bowline hooks` counts the late runs.
- **The lines never mix**: on Windows the record is opened with the right to append alone, and Windows itself writes
  each line at the end.

**Not chosen.** Longer limits, for the reason of 2026-12-05. Ending every hook 2 seconds early: the others print
nothing until their work is done, so it would save nothing and could cost the work. Reading Claude Code's transcripts
for the cancelled runs: they name a hook only by a number in most sessions, and never say where the time went. Having
node write a line when it starts Python, so that a run cancelled before Python begins is seen too: node does not know
whether the repository keeps the record. Stopping the real git through a Windows job object: it would serve a git
installed in some other way as well, and needs far more code; such a git is still bounded by the last moment.

**Who chose.** The person chose to fix the three things. The session chose how: the 2 seconds before the limit, that
only the doctor's hooks end themselves, and that the limits and budgets of 2026-12-05 and 2026-12-06 stay. The longest
wait of the hook before a prompt for the crew's lock since then was 0.6 seconds, against the 2 it may take. The person
was told that the session would keep those numbers, and has not ruled on any of them. Asked with the checks, and with
what is not proven, whether to push this to main and release it as 0.25.1, or to push without a release, the person
answered "Yes, release 0.25.1" (2026-12-11).

**What was checked.** Fourteen tests on scratch repositories (`tests/test_hook_last_moment.py`). Thirteen fail on
0.25.0's scripts, and the one about where each Git for Windows keeps the real git fails on this round's first commit.
Not checked: a Git for Windows on an ARM machine, whose folder is taken from its installer's layout; and whether this
prevents the next cancellation before a prompt, since the four left no trace of their cause. The next late line will
say.

**Left for later**, each a concrete piece of work this round does not hold:

1. A run cancelled before Python begins leaves no line. Once on 2026-12-07 Python took 9.5 seconds to start.
2. The hook at a session's start opens every instruction file again at each start. The session in
   `survey-spinning-disk` found it and took it up on 2026-12-11. (Done in the next entry.)
3. What makes the machine busy, the second item of 2026-12-05: to be read from the late lines, with the person.

## 2026-12-11: what a session's start reads

**The question.** The record of the hooks' own time showed the hook at a session's start out of its 10 seconds in 17 of
57 starts since 0.25.0, against 1 of 20 in the two and a half days before it. Told so, and that the line about the
sessions that wait for the person, new in 0.25.0, was the likely cause and not proven, the person answered "yes, find
out why and fix it here" (2026-12-11). The entry above, begun the same day in another session, makes a hook keep to its
time. This one is about why the time was needed.

**What was measured.** The line was not the cause. On a quiet machine it takes 0.2 to 0.4 seconds, and 0.8 when no
transcript's facts are kept. Of the 18 starts that ran out since 2026-12-07, the largest share went to work no part of
the record named in 7, to the line about other sessions in 5, to the line about the waiting ones in 3, to the
survey of the instructions in 2 and to the links in 1. What they share is a disk that is cold or busy. The whole hook
was then run without a budget in safe-simulator (4,039 files, on the USB hard disk of the entry of 2026-12-06), after
16 GB read from another disk had emptied the file cache:

- It took 57 seconds, 51.5 of them in one `git ls-files --cached --others --exclude-standard`, which walks the whole
  working tree for files git does not track. Warm, the same command took 0.03 seconds and the hook 0.7. So a cold start
  there could never finish.
- The sentence about looking a decision up opened all 29 rules, one after another, because it stops at the first that
  has the section and that repository has none. Seen at 6.8, 9.6 and 9.0 seconds, and once at 1.0; read eight at a
  time, 0.4 and 1.4. It was not a part of its own in the record, and is likely most of the time that had no name.

Another fault came out on the way. When nobody closes the hook's standard input, the thread that reads it goes on
waiting, and on Windows every git that inherits that input waits with it: a start in an empty repository took 10.1
seconds and was cut short, against 0.4. Most recorded starts are quick, so Claude Code seems to close it as a rule;
whether this ever happened in a real session is not known.

**The decision.**

- **A start gives the full listing one second** (`budget.WALK_SECONDS`). When that is not enough it takes the files git
  tracks from the index, and the untracked ones only where a session's own instructions stand: the root CLAUDE.md
  files, the rules and the skills (`budget.start_listing`). A new CLAUDE.md deeper down that nobody added to git is
  then said by the check after the first reply, which lists everything and says what the start did not. Where the walk
  is quick, which is nearly always, a start says what it said before.
- **Instruction files are read eight at a time** (`budget.read_together`), by the sentence about decisions and by the
  survey. The entry of 2026-12-06 chose two at a time for the worktrees, whose `git status` each walks a whole tree;
  these are single small files. A reading that the budget stops still ends the hook's work there, so a file left
  unread never counts as a repository without the rule.
- **The sentence is a part of its own in the record** ("sentence").
- **A git that bowline's shared helper starts gets no standard input** (`common.run_git`, `common.repo_root`), nor do
  the three calls of `decisions.py`. Every other module already did this.

**Measured with it**, cold, under the hook's own budget, the version of the entry above and this one in turns, then
this one again beside the trial below:

| | Finished | Seconds |
|---|---|---|
| Before, safe-simulator three times, bowline twice | 0 of 5 | 10.0 to 10.4, cut short |
| After, safe-simulator five times, bowline four | 7 of 9 | 2.0 to 9.3; the two cut short 11.0 and 11.4 |

In the two that were cut short the disk was busy with something else: a small git command in a third repository took
up to 2.8 and 3.5 seconds beside them, against 0.1 to 1.2 beside the seven that finished. That command, which stands for another
session's git, was no slower beside the new start than beside the old: 0.04 to 0.08 seconds at the median in the seven
that finished, against 0.04 to 0.21.

**Not chosen.** Leaving the walk out of every start: three tests showed what it would cost, a new CLAUDE.md said one
reply later in every repository, to save time only on a cold disk. Looking into eight worktrees at a time for the links
and for the line about other sessions, the two largest steps left: built, measured in four pairs and taken out. It
saved 0.2 to 1.0 seconds, both starts of the last pair were cut short all the same, and the git command beside it was
slower at the median in three of the four. Keeping the rules' text or sizes between starts: a record more to keep true, for what reading
together already gives. A longer budget, for the reason of 2026-12-05.

**Who chose.** The person chose to have it found and fixed. The session chose the one second, the eight files and what
was taken out; the person has not ruled on them. Asked whether to push this round to main alone or also to release it
as 0.25.2, a fix only, the person answered "go with 2, push and release it as 0.25.2" (2026-12-11), typed in the
session that started this one, which passed the words on; asked again in this session, as a session's report cannot
approve a push, they answered "yes, push and release it as 0.25.2" (2026-12-12).

**What was checked.** Six tests on scratch repositories (`tests/test_start_reads.py`); on 0.25.1's scripts four fail,
two of them because what they set or call does not exist there, and the other two hold what must stay: a quick start says every file with one listing, and a reading past the budget ends
the work. `tests/measure_start.py` is the tool the cold starts were timed with, kept for the next time. Not checked: the
hook in a live session; Linux and macOS, beyond the tests in CI; a solid-state disk, cold.

**Left for later**, each a concrete piece of work this round does not hold:

1. A cold start still takes most of its ten seconds, in the line about other sessions and the links, which look into
   every worktree. Both repositories had 19 that day; fewer should make it shorter.
2. The check after a reply still walks the whole tree, and ran out of its 10 seconds in 11 of 242 replies over four days.
   It says nothing then, and the next reply measures again.

## 2026-12-26: the memory's backup may be a branch of its own in the repository's remote, and moves with its history

**What the person asked** (2026-12-25). "is it possible to make the memory-backup be on the same repository as being
worked on? so that it would be possible to embed the memory backup inside the same repo that the session is being
worked on? this can be useful for places where the repository is a mono repo. but if it is a multi repo - we would
also be wanting to be able to 'export' and migrate out the memory backup to a different repository or individual
memory-backup repository. so technically we should also support a 'import' and 'export' for the whole memory-backup
repo which could be done by git subtrees maybe?"

**What was found.** No entry here had decided where the backup may go; the skill, `PRIVACY.md` and the memory section
of the root `CLAUDE.md` each say "a private remote" or "a private repository of your own". The program had a fault
that nobody had met. `memory setup` given the repository's own remote refused when the memory folder held notes. When
the folder was empty, as on a new machine, it cloned the whole project into the memory folder and said "The notes are
backed up", and the next `memory push` committed the notes onto the project's `main` and pushed it. Both were
reproduced on scratch repositories on 2026-12-25.

**The two shapes put to the person**, with the first recommended:

1. A branch of its own in the repository's remote. The memory folder stays where Claude Code keeps it, outside the
   working tree, with its own git folder. Only its address changes: the repository's remote, and a branch that only
   the notes use and that shares no commit with the code.
2. A folder of notes in the working tree, committed on the branches people work on, which is what a subtree gives.

The reasons given for the first, each with its source. Every worktree of a repository shares one memory folder
(`facts.md`, the row "Claude Code's memory"; the entry of 2026-11-23 about a reply in a worktree), and each worktree is
on a branch of its own, so a folder in the tree would differ on every branch. The backup runs after every reply
(`PRIVACY.md`, "The memory backup"), which in the second shape is a commit on the working branch after every reply,
in every pull request and every rebase. The history of the notes stands alone, so import and export are a change of
address: on the scratch repositories, three commits went to a branch of the project's remote, then to a repository
of their own with the same last commit, then back, and `memory push` worked unchanged after each. A clone of that
branch alone fetched 13 of the remote's 22 objects, so a new machine does not download the code. Once notes are merged
into the history of `main`, no export takes them out again. `git subtree` is a contributed script; it is in Git for
Windows 2.35.1, and other systems were not checked.

The strongest argument against the first, as it was said to the person: someone who wants colleagues to see the notes
as files in the repository, and to review them, gets none of that from one person's own branch. bowline's way to share
what was learned is `/bowline:curate-memory`, which promotes a note into the repository.

**The decision.** The person's words (2026-12-26): "Build the branch", and "A branch of its own, memory move both
ways, and the guard; no subtree". What that approves, each in its own sentence:

- The backup may be a branch of its own in the repository's remote: `memory setup <remote> --branch <name>`, and
  `memory restore` with the same on a new machine.
- `memory move <remote> [--branch <name>]` carries the backup, with its whole history, out to a repository of its own
  and back into the repository's remote.
- A guard: the repository's own remote is refused without a branch, and a branch that holds the code is refused.
- No git subtree, and no folder of notes in the working tree.

**How the guard tells the code from the notes.** Without `--branch`, the place is the repository's own when its
address is one of the repository's remotes, two spellings of one address counted as one (`memory.place`). With
`--branch`, the branch is the code's when the commit it stands on there, or a branch of that name which the repository
itself has, shares history with what the repository has checked out. That the repository holds the commit says
nothing: a plain fetch of the repository's remote brings the notes' branch along, so a restore on a new machine would
have been refused. What only a clone can tell is checked after it: a clone into a folder that was missing or empty is
removed again when one of its first commits is an ancestor of what the repository has checked out. This catches a
copy of the repository under another address, and a branch of code that this repository never fetched.

**What `memory move` does, and what it leaves.** It commits what waits, pushes the history to the new place, and only
when that push went through changes the folder's remote and branch. The folder's branch takes the name it has in the
new place, because a plain `git push` refuses a branch whose name differs from its upstream's, and its remote fetches
that one branch, so that a fetch in the memory folder never brings the code. It refuses a branch that already holds
other commits, since bowline never writes over a branch. The old place keeps the notes as they were: bowline never
deletes a branch or a repository of the person's, and says so. Without `--branch`, the notes go to the branch the
remote's HEAD names, and to `main` in an empty repository.

**The rule about a private remote: the person has not ruled on it.** The question put to them said that in the
repository's remote everyone who can read the repository can read the notes and the plans kept beside them, and that
the skill's rule, "never push to a remote that is not private", would need their word. Their answer names the three
things to build and says nothing about the rule. So the rule stands as it was, and this is the session's reading, not
the person's: the repository's remote is a place for the notes only when the repository is private, and only once the
person has been told who can read them there and has said yes. The skill says so, and `memory setup`, `memory move`
and `memory status` each say who can read the notes when the place is the repository's own remote.

**Who chose.** The person chose the branch of its own, the move both ways, the guard, and no subtree. The session
chose the words `--branch` and `move`, the name the messages suggest (`bowline-memory/<your name>`), the branch a move
without `--branch` goes to, that the old place is never deleted, the fetch of one branch, and the removal of a clone
that holds the code; the person has not ruled on them. Asked whether to commit the round and push it to main, the
person answered "Commit and push" (2026-12-27); asked whether to release it as 0.26.0, a new command, they answered
"Release 0.26.0" (2027-01-01).

**What was checked.** Twelve tests on scratch repositories (`tests/test_memory_branch.py`), each of which fails on
0.25.2's scripts; the sixteen tests of the backup as it was pass unchanged. Not checked: a real host and its branch
rules, and a CI that builds every branch, under a push after every reply; a monorepo's size; a shallow or a partial
clone of the repository, where the check after a clone cannot see the repository's first commits; Linux and macOS,
beyond the tests in CI; the hook after a reply in a live session.

**Left for later**, each a concrete piece of work this round does not hold:

1. A memory folder that already holds the repository's own history, from the fault above, is not found: the doctor
   should say so, because its backup commits the notes onto the project's branch after every reply.
2. A branch in the repository's remote comes to every clone with a plain fetch. A ref outside `refs/heads/` would not;
   whether the hosts take a push to one was not checked.
3. bowline looks for the memory folder where Claude Code keeps it by default, and does not read
   `autoMemoryDirectory`, the setting that moves it.
4. The notes are pushed as Claude wrote them. A string shaped like a token is replaced in a kept plan, and nothing
   does the same for a note, which matters more where more people can read the remote.
