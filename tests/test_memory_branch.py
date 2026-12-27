"""The memory backup inside the repository's own remote, on scratch repositories: the remote refused without a branch
of its own, a branch that holds the code refused, a clone of the repository's own history removed again, the notes on a
branch that shares no commit with the code, a new machine that brings back that branch alone, and the move of the
backup with its whole history out to a repository of its own and back."""

import os
import re
import subprocess
import sys
import unittest

from support import SCRIPTS, ScratchRepo, git, remove_tree, write

sys.path.insert(0, SCRIPTS)
import memory  # noqa: E402

BRANCH = "bowline-memory/test"


def said(folder, *args):
    """What git answers in a folder, without the line's end; an empty text when git refuses."""
    result = subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True, encoding="utf-8")
    return result.stdout.strip() if result.returncode == 0 else ""


class MemoryBranchTests(ScratchRepo):
    def setUp(self):
        super().setUp()
        # The scratch repository gets a remote of its own that holds its code on main, as a project's remote does.
        self.project = self.bare("project")
        git(self.repo, "remote", "add", "origin", self.project)
        git(self.repo, "push", "-q", "-u", "origin", "main")
        self.code = said(self.project, "rev-parse", "main")
        name = re.sub(r"[^A-Za-z0-9]", "-", os.path.normpath(self.repo))
        self.folder = os.path.join(self.config_dir, "projects", name, "memory")
        os.makedirs(os.path.dirname(self.folder))
        # The memory folder's own commits need a name; the scratch home folder has no git configuration.
        for who in ("AUTHOR", "COMMITTER"):
            os.environ[f"GIT_{who}_NAME"] = "Test"
            os.environ[f"GIT_{who}_EMAIL"] = "t@example.invalid"

    def bowline(self, *args):
        result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "bowline.py"), "memory", *args], cwd=self.repo,
                                capture_output=True, text=True, encoding="utf-8", env=dict(os.environ))
        return result.returncode, result.stdout, result.stderr

    def bare(self, name):
        bare = os.path.join(self.root, name + ".git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
        return bare

    def notes(self, **files):
        for name, text in files.items():
            write(os.path.join(self.folder, name), text)

    def in_the_projects_remote(self):
        """The notes backed up on a branch of their own in the project's remote, with one more backup after the first."""
        self.notes(**{"MEMORY.md": "- [a](a.md)\n", "a.md": "a fact\n"})
        code, out, err = self.bowline("setup", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 0, out + err)
        self.notes(**{"b.md": "another fact\n"})
        code, out, err = self.bowline("push")
        self.assertEqual(code, 0, out + err)
        return out

    def another_clone_pushes(self, branch="main"):
        """Someone else pushes a commit to the project's remote, on main or on a new branch, that this repository has
        not fetched: (the commit)."""
        other = os.path.join(self.root, "other-" + branch)
        subprocess.run(["git", "clone", "-q", self.project, other], check=True, capture_output=True)
        if branch != "main":
            git(other, "switch", "-q", "-c", branch)
        write(os.path.join(other, branch + ".txt"), "more code\n")
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "more code on " + branch)
        git(other, "push", "-q", "origin", branch)
        return said(other, "rev-parse", "HEAD")

    def test_the_repositorys_own_remote_without_a_branch_is_refused_and_nothing_is_cloned(self):
        for remote in (self.project, self.project + "/", "file://" + ("" if self.project.startswith("/") else "/") + self.project.replace("\\", "/")):
            code, out, err = self.bowline("setup", remote, "--no-hook")
            self.assertEqual(code, 1, out + err)
            self.assertIn("holds this repository itself", err)
            self.assertIn("--branch bowline-memory/<your name>", err)
            self.assertIn("Everyone who can read that repository can read the notes", err)
            self.assertFalse(os.path.exists(self.folder), remote)
        self.notes(**{"MEMORY.md": "- a note\n"})
        code, out, err = self.bowline("setup", self.project, "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn("holds this repository itself", err)
        self.assertFalse(os.path.isdir(os.path.join(self.folder, ".git")))
        self.assertEqual(said(self.project, "rev-parse", "main"), self.code)

    def test_a_copy_of_the_repository_under_another_address_is_cloned_and_removed_again(self):
        mirror = os.path.join(self.root, "mirror.git")
        subprocess.run(["git", "clone", "-q", "--bare", self.project, mirror], check=True, capture_output=True)
        code, out, err = self.bowline("restore", mirror, "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn("holds this repository itself", err)
        self.assertIn("The clone was removed again; nothing else was changed.", err)
        self.assertFalse(os.path.exists(self.folder))

    def test_the_notes_go_to_a_branch_that_shares_no_commit_with_the_code(self):
        self.notes(**{"MEMORY.md": "- [a](a.md)\n", "a.md": "a fact\n"})
        code, out, err = self.bowline("setup", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 0, out + err)
        self.assertIn("is this repository's own remote. Everyone who can read that repository can read the notes there", out)
        self.assertEqual(said(self.project, "for-each-ref", "--format=%(refname:short)", "refs/heads").split(), [BRANCH, "main"])
        self.assertEqual(said(self.project, "ls-tree", "-r", "--name-only", BRANCH).split(), ["MEMORY.md", "a.md"])
        self.assertEqual(subprocess.run(["git", "-C", self.project, "merge-base", "main", BRANCH], capture_output=True).returncode, 1)
        self.notes(**{"b.md": "another fact\n"})
        code, out, err = self.bowline("push")
        self.assertEqual(code, 0, out + err)
        self.assertIn("committed; pushed", out)
        self.assertEqual(said(self.project, "rev-list", "--count", BRANCH), "2")
        self.assertEqual(said(self.project, "rev-parse", "main"), self.code)             # the code's branch never moved
        code, out, err = self.bowline("status")
        self.assertEqual(code, 0, out + err)
        self.assertIn(f"branch: {BRANCH}, in this repository's own remote. Everyone who can read", out)
        self.assertIn("not yet pushed: 0 commit(s); uncommitted changes: 0 file(s)", out)
        # A fetch in the memory folder brings the notes' branch alone, never the code.
        self.assertEqual(said(self.folder, "config", "--get-all", "remote.origin.fetch"), f"+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}")

    def test_a_new_machine_brings_back_the_branch_of_the_notes_alone(self):
        self.in_the_projects_remote()
        self.assertEqual(remove_tree(self.folder), [])
        git(self.repo, "fetch", "-q", "origin")              # the repository's own fetch brings the notes' branch along
        self.assertTrue(said(self.repo, "rev-parse", "--verify", "refs/remotes/origin/" + BRANCH))
        code, out, err = self.bowline("restore", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(sorted(name for name in os.listdir(self.folder) if name != ".git"), ["MEMORY.md", "a.md", "b.md"])
        self.assertEqual(said(self.folder, "for-each-ref", "--format=%(refname)", "refs/remotes"), "refs/remotes/origin/" + BRANCH)
        code, out, err = self.bowline("status")
        self.assertIn("not yet pushed: 0 commit(s)", out)
        self.notes(**{"c.md": "a fact of the new machine\n"})
        code, out, err = self.bowline("push")
        self.assertIn("committed; pushed", out)
        self.assertEqual(said(self.project, "rev-list", "--count", BRANCH), "3")

    def test_a_branch_that_holds_the_code_is_refused_before_any_clone(self):
        code, out, err = self.bowline("setup", self.project, "--branch", "main", "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn("the branch main of", err)
        self.assertIn("holds the commits of this repository itself", err)
        self.assertFalse(os.path.exists(self.folder))
        # The remote's main has moved on to a commit this repository does not hold: its own main still says what main is.
        self.another_clone_pushes()
        code, out, err = self.bowline("restore", self.project, "--branch", "main", "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn("holds the commits of this repository itself", err)
        self.assertNotIn("clone", out)
        self.assertFalse(os.path.exists(self.folder))

    def test_a_branch_of_code_this_repository_never_fetched_is_cloned_and_removed_again(self):
        self.another_clone_pushes("release")
        code, out, err = self.bowline("restore", self.project, "--branch", "release", "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn("the branch release of", err)
        self.assertIn("The clone was removed again; nothing else was changed.", err)
        self.assertFalse(os.path.exists(self.folder))

    def test_a_branch_that_is_not_there_brings_nothing_back_and_a_first_backup_makes_it(self):
        code, out, err = self.bowline("restore", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"has no branch {BRANCH}, so there are no notes to bring back", err)
        self.assertFalse(os.path.exists(self.folder))
        code, out, err = self.bowline("setup", self.project, "--branch", BRANCH, "--no-hook", "--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(os.path.exists(self.folder))
        code, out, err = self.bowline("setup", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 0, out + err)
        self.assertIn("the first backup makes the branch", out)
        self.notes(**{"MEMORY.md": "- the first note\n"})
        code, out, err = self.bowline("push")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(said(self.project, "ls-tree", "-r", "--name-only", BRANCH), "MEMORY.md")
        self.assertEqual(said(self.project, "rev-parse", "main"), self.code)
        code, out, err = self.bowline("push")
        self.assertIn("nothing new; nothing to push", out)

    def test_notes_on_both_sides_are_left_to_the_person_and_a_bad_name_is_refused(self):
        self.in_the_projects_remote()
        self.assertEqual(remove_tree(self.folder), [])
        self.notes(**{"MEMORY.md": "- written before the backup was brought back\n"})
        code, out, err = self.bowline("setup", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"already holds notes and the branch {BRANCH} of", err)
        self.assertIn("Merge them by hand", err)
        self.assertFalse(os.path.isdir(os.path.join(self.folder, ".git")))
        code, out, err = self.bowline("setup", self.project, "--branch", "two words", "--no-hook")
        self.assertEqual(code, 1, out + err)
        self.assertIn("is not a name git takes for a branch", err)

    def test_the_backup_moves_out_to_a_repository_of_its_own_and_back_with_its_whole_history(self):
        self.in_the_projects_remote()
        own = self.bare("notes")
        self.notes(**{"c.md": "a fact that waits for the backup\n"})
        code, out, err = self.bowline("move", own, "--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertIn("dry run: nothing was changed.", out)
        self.assertEqual(said(own, "for-each-ref"), "")
        self.assertEqual(memory.place(said(self.folder, "remote", "get-url", "origin")), memory.place(self.project))
        code, out, err = self.bowline("move", own)
        self.assertEqual(code, 0, out + err)
        self.assertIn(f"from: {self.project}, the branch {BRANCH}", out)
        self.assertIn("the branch main, with its whole history: 3 commits.", out)
        self.assertIn(f"The old place keeps the notes as they were: {self.project}, the branch {BRANCH}.", out)
        self.assertEqual(said(own, "rev-parse", "main"), said(self.folder, "rev-parse", "HEAD"))
        self.assertEqual(said(own, "rev-list", "--count", "main"), "3")               # the two backups and what waited
        self.assertEqual(said(self.project, "rev-list", "--count", BRANCH), "2")      # the old place is left as it was
        self.assertEqual(said(self.folder, "symbolic-ref", "--short", "HEAD"), "main")
        self.assertEqual(said(self.folder, "rev-parse", "--abbrev-ref", "@{u}"), "origin/main")
        self.assertEqual(said(self.folder, "for-each-ref", "--format=%(refname)", "refs/remotes"), "refs/remotes/origin/main")
        code, out, err = self.bowline("status")
        self.assertIn("branch: main\n", out)
        self.assertIn("not yet pushed: 0 commit(s); uncommitted changes: 0 file(s)", out)
        self.notes(**{"d.md": "a fact after the move\n"})
        code, out, err = self.bowline("push")
        self.assertIn("committed; pushed", out)
        self.assertEqual(said(own, "rev-list", "--count", "main"), "4")
        self.assertEqual(said(self.project, "rev-list", "--count", BRANCH), "2")
        # And back in: the branch there holds an older part of the same history, so the push only adds to it.
        code, out, err = self.bowline("move", self.project, "--branch", BRANCH)
        self.assertEqual(code, 0, out + err)
        self.assertIn("That is this repository's own remote. Everyone who can read", out)
        self.assertEqual(said(self.project, "rev-parse", BRANCH), said(self.folder, "rev-parse", "HEAD"))
        self.assertEqual(said(self.project, "rev-list", "--count", BRANCH), "4")
        self.assertEqual(said(self.project, "rev-parse", "main"), self.code)
        self.notes(**{"e.md": "a fact after the way back\n"})
        code, out, err = self.bowline("push")
        self.assertIn("committed; pushed", out)
        self.assertEqual(said(self.project, "rev-list", "--count", BRANCH), "5")
        self.assertEqual(said(own, "rev-list", "--count", "main"), "4")

    def test_a_move_into_the_code_or_over_other_commits_is_refused_and_changes_nothing(self):
        own = self.bare("notes")
        self.notes(**{"MEMORY.md": "- a note\n"})
        code, out, err = self.bowline("setup", own, "--no-hook")
        self.assertEqual(code, 0, out + err)
        before = said(self.folder, "config", "--get-regexp", r"^(remote|branch)\.")
        code, out, err = self.bowline("move", self.project)
        self.assertEqual(code, 1, out + err)
        self.assertIn("holds this repository itself", err)
        self.assertIn(f"bowline memory move {self.project} --branch bowline-memory/<your name>", err)
        code, out, err = self.bowline("move", self.project, "--branch", "main")
        self.assertEqual(code, 1, out + err)
        self.assertIn("holds the commits of this repository itself", err)
        other = self.bare("other-notes")
        seed = os.path.join(self.root, "seed")
        subprocess.run(["git", "clone", "-q", other, seed], check=True, capture_output=True)
        write(os.path.join(seed, "MEMORY.md"), "- the notes of another project\n")
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "another project's notes")
        git(seed, "push", "-q", "origin", "HEAD:main")
        held = said(other, "rev-parse", "main")
        code, out, err = self.bowline("move", other)
        self.assertEqual(code, 1, out + err)
        self.assertIn("already holds other commits, and bowline never writes", err)
        self.assertEqual(said(other, "rev-parse", "main"), held)
        self.assertEqual(said(self.project, "rev-parse", "main"), self.code)
        self.assertEqual(said(self.folder, "config", "--get-regexp", r"^(remote|branch)\."), before)
        code, out, err = self.bowline("move", os.path.join(self.root, "gone.git"))
        self.assertEqual(code, 1, out + err)
        self.assertIn("could not be reached", err)
        self.assertEqual(said(self.folder, "config", "--get-regexp", r"^(remote|branch)\."), before)

    def test_a_folder_with_no_backup_has_nothing_to_move_and_one_with_a_backup_is_sent_to_move(self):
        self.notes(**{"MEMORY.md": "- a note\n"})
        code, out, err = self.bowline("move", self.bare("notes"))
        self.assertEqual(code, 1, out + err)
        self.assertIn("has no backup to move", err)
        code, out, err = self.bowline("setup", self.project, "--branch", BRANCH, "--no-hook")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.bowline("setup", self.bare("elsewhere"), "--no-hook")
        self.assertEqual(code, 0, out + err)
        self.assertIn("is already a git repository; left alone. To send its backup to another place: bowline memory move", out)
        code, out, err = self.bowline("move", self.project, "--branch", BRANCH)
        self.assertEqual(code, 0, out + err)
        self.assertIn("the backup goes there already; nothing to move", out)

    def test_two_spellings_of_one_address_are_one_place(self):
        for one, other in (("git@github.com:Me/Notes.git", "https://github.com/me/notes"),
                           ("ssh://git@host.example:22/group/sub/repo.git/", "host.example:group/sub/repo"),
                           (self.project, self.project + "/")):
            self.assertEqual(memory.place(one), memory.place(other), one)
        self.assertNotEqual(memory.place("git@github.com:me/notes.git"), memory.place("git@github.com:me/code.git"))


if __name__ == "__main__":
    unittest.main()
