---
name: memory-backup
description: Back up Claude Code's memory folder for this repository to a private git remote of the person's, after every reply, or restore it on a new machine, or report its state. The remote is a repository of the person's own, or a branch of its own in the repository's remote, and the backup moves from one to the other with its whole history. Use when the doctor says the memory is not backed up, when the person moves to a new machine, when they ask what Claude remembers and where it lives, or when they want the backup inside the repository's remote or out of it.
---

# The memory backup

Claude Code keeps its notes about this repository in a folder outside it, one per person per machine, and loses it with
the machine. bowline makes that folder a git repository tied to a private remote and pushes it after every reply. A
session started in a folder that holds several repositories keeps one memory for the whole folder, and the same steps
back that one up; run them from the folder.

## Where the backup goes

There are two places, and the person chooses.

- **A private repository of the person's own.** Only they read it. This is the usual choice, and the only one for a
  repository that is public.
- **A branch of its own in the repository's remote**, where one more repository is not wanted, a monorepo above all.
  The memory folder stays outside the working tree, and the branch holds the notes alone and shares no commit with the
  code, so no checkout, no pull request and no branch of the code changes. But everyone who can read the repository
  can read the notes there, and the plans bowline keeps beside them, and a plain fetch brings the branch to every
  clone. Offer it only when the repository is private, say who can read the notes, and go on only at the person's
  word. Each person takes a branch of their own, such as `bowline-memory/<their name>`.

## Setting it up

1. Explain in two sentences what the folder is and that the notes are personal (how they work, their machines, their
   links), so the remote must be private. Ask which of the two places they want.

   For a repository of their own, ask for its address. If they have none, offer to create one:

   ```
   gh repo create <name> --private --description "Claude Code's memory for <repository>"
   ```

   and use `git@github.com:<owner>/<name>.git`. Creating a repository on their account is outward-facing: do it only on
   their word.

   For a branch in the repository's remote, the address is the repository's own (`git remote get-url origin`), and
   the branch's name is theirs to choose. On GitHub, `gh repo view --json visibility` says whether the repository is
   private; elsewhere, ask.

2. Run the setup. The bowline plugin's own hook already pushes after every reply once the plugin is installed, so no
   per-machine hook is needed:

   ```
   node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory setup <remote> --no-hook
   node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory setup <remote> --branch <name> --no-hook
   ```

   It clones the remote when the folder is empty (a new machine), initializes and pushes a first backup when the folder
   holds notes and the remote is empty, and refuses when both hold content, saying how to merge by hand. With
   `--branch`, the same holds for that branch alone. It refuses the repository's own remote without a branch, and a
   branch that holds the code: the notes never go onto a branch of the code. If it says Claude Code has made no project
   folder yet, a session has to run in the repository, or in the folder, once first; this one counts, so run it again.

3. Show the result of `node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory status`: the index's size against its cap, the remote
   and the branch, the last commit, what is not yet pushed. When the backup is in the repository's own remote, the
   status says who can read it.

If the plugin's hook cannot run on this machine (Windows without Git Bash), run the setup without `--no-hook`: it then
writes a per-machine hook into Claude Code's settings with the absolute path of this Python.

## On a new machine

```
node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory restore <remote> --no-hook
node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory restore <remote> --branch <name> --no-hook
```

after one session has run in the repository; the second line is for a backup that is a branch. Then `/memory` in a
new session shows the notes read.

## Moving the backup to another place

When the person wants the backup out of the repository's remote, or in it, the notes move with their whole history:

```
node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory move <remote> --dry-run
node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory move <remote>
node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" memory move <remote> --branch <name>
```

The second line moves it to a repository of its own, the third to a branch of the remote it names. The move commits
what waits, pushes the history to the new place, and only then ties the folder to it, so a push that fails changes
nothing. It never writes over a branch that holds other commits. It never deletes the old place: say to the person
that the old branch, or the old repository, still holds the notes as they were. Removing it is theirs to do, or to
ask for in words; it cannot be undone, so never do it unasked.

## When asked what Claude remembers

`memory status` says where the folder is and how big the index is. The notes themselves are the person's to read; the
index `MEMORY.md` lists them one line each. If the index is near its cap, offer `/bowline:curate-memory`.

Never print the content of a note the person did not ask to see, and never push to a remote that is not private. The
repository's own remote is private only when the repository is, and is a place for the notes only once the person has
heard who can read them there and has said yes.
