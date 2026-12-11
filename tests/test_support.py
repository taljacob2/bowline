"""What the tests share, tested: a test's scratch folder is really removed when the test ends, with git's read-only
object files on Windows and also when the test's own setUp fails, and a test whose folder stays fails and says so. And
the repository a test starts from, which is a copy of one made once in a run: it is whole, it looks made this moment,
and the one it was copied from is removed when the run ends."""

import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import support
from support import ScratchRepo, remove_tree, write

import crew


def files_under(folder):
    return [os.path.join(where, name) for where, _, names in os.walk(folder) for name in names]


class Probe(ScratchRepo):
    """A test case that the tests below run by hand, to look at its folder afterwards. No method's name starts with
    "test", so the discovery of the suite finds nothing to run in it."""

    def looks_at_its_objects(self):
        self.objects = files_under(os.path.join(self.repo, ".git", "objects"))
        self.read_only = [path for path in self.objects if not os.access(path, os.W_OK)]
        self.home_inside = os.environ["HOME"]


class ProbeWithABrokenSetUp(Probe):
    def setUp(self):
        super().setUp()
        raise RuntimeError("this setUp fails after the scratch folder was made")


def run_by_hand(case):
    result = unittest.TestResult()
    case.run(result)
    return result


class RemoveTreeTests(unittest.TestCase):
    def test_a_folder_with_a_read_only_file_and_a_read_only_folder_is_removed(self):
        root = tempfile.mkdtemp(prefix="bowline-test-")
        self.addCleanup(remove_tree, root)
        locked = os.path.join(root, "objects", "ab", "cdef")
        write(locked, "an object\n")
        os.chmod(locked, stat.S_IREAD)
        if os.name == "nt":
            # Elsewhere a folder that cannot be written keeps its files whoever asks, so only Windows gets one.
            os.chmod(os.path.dirname(locked), stat.S_IREAD)
        self.assertEqual(remove_tree(root), [])
        self.assertFalse(os.path.lexists(root))

    def test_a_folder_that_is_already_gone_is_no_refusal(self):
        root = tempfile.mkdtemp(prefix="bowline-test-")
        os.rmdir(root)
        self.assertEqual(remove_tree(root, seconds=0), [])

    def test_a_folder_that_stays_is_reported(self):
        root = tempfile.mkdtemp(prefix="bowline-test-")
        self.addCleanup(remove_tree, root)
        with mock.patch.object(support.shutil, "rmtree", lambda *args, **kwargs: None):
            left = remove_tree(root, seconds=0)
        self.assertEqual(len(left), 1)
        self.assertIn(root, left[0])
        self.assertTrue(os.path.isdir(root))

    def test_a_refused_file_is_named_with_the_reason(self):
        root = tempfile.mkdtemp(prefix="bowline-test-")
        self.addCleanup(remove_tree, root)
        kept = os.path.join(root, "kept.txt")
        write(kept, "kept\n")

        def refuse(path, *args, **kwargs):
            raise PermissionError(13, "Access is denied", path)

        with mock.patch.object(support.os, "unlink", refuse), mock.patch.object(support.os, "remove", refuse):
            left = remove_tree(root, seconds=0)
        self.assertTrue(left)
        self.assertTrue(any("kept.txt" in line and "Access is denied" in line for line in left), left)
        self.assertTrue(os.path.isfile(kept))


class ScratchFolderTests(unittest.TestCase):
    def test_a_scratch_repository_is_removed_when_the_test_ends(self):
        environment = dict(os.environ)
        case = Probe("looks_at_its_objects")
        result = run_by_hand(case)
        self.addCleanup(remove_tree, case.root)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        self.assertTrue(case.objects, "the scratch repository has a commit, so it has object files")
        if os.name == "nt":
            # The reason this test exists: without a read-only file in the folder, it would not show what it claims.
            self.assertTrue(case.read_only, "on Windows git writes its object files read-only")
        self.assertFalse(os.path.lexists(case.root), f"{case.root} is still there after the test")
        self.assertEqual(case.home_inside, case.root)
        self.assertEqual(dict(os.environ), environment, "the environment is the one from before the test")

    def test_a_scratch_repository_is_removed_when_a_tests_own_set_up_fails(self):
        # unittest runs no tearDown after a setUp that failed, only the cleanups.
        environment = dict(os.environ)
        case = ProbeWithABrokenSetUp("looks_at_its_objects")
        result = run_by_hand(case)
        self.addCleanup(remove_tree, case.root)
        self.assertEqual(len(result.errors), 1, result.errors + result.failures)
        self.assertIn("this setUp fails", result.errors[0][1])
        self.assertFalse(os.path.lexists(case.root), f"{case.root} is still there after the test")
        self.assertEqual(dict(os.environ), environment, "the environment is the one from before the test")

    def test_a_scratch_folder_that_stays_fails_the_test(self):
        case = Probe("looks_at_its_objects")
        with mock.patch.object(support, "remove_tree", lambda path: [path + ": refused for the test"]):
            result = run_by_hand(case)
        self.addCleanup(remove_tree, case.root)
        self.assertTrue(os.path.isdir(case.root))
        said = "".join(text for _, text in result.failures + result.errors)
        self.assertEqual(len(result.failures) + len(result.errors), 1, said)
        self.assertIn(case.root, said)
        self.assertIn("refused for the test", said)


class FirstRepositoryTests(ScratchRepo):
    def said(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True, text=True).stdout

    def test_a_tests_repository_is_whole_with_one_commit_and_nothing_to_commit(self):
        self.assertEqual(self.said("status", "--porcelain", "--branch"), "## main\n")
        self.assertEqual(self.said("log", "--no-show-signature", "--format=%s"), "init\n")
        self.assertEqual(self.said("ls-files"), "README.md\n")
        self.assertEqual(support.read(os.path.join(self.repo, "README.md")), "# A scratch repository\n")
        self.assertEqual(self.said("config", "--local", "user.name"), "Test\n")
        self.assertEqual(self.said("config", "--local", "user.email"), "t@example.invalid\n")
        self.assertEqual(self.said("config", "--local", "core.autocrlf"), "false\n")
        self.assertEqual(self.said("fsck", "--strict"), "")
        # A commit on top of the copy works as on a repository git has just made.
        write(os.path.join(self.repo, "more.txt"), "more\n")
        self.said("add", "more.txt")
        self.said("commit", "-q", "-m", "more")
        self.assertEqual(self.said("log", "--no-show-signature", "--format=%s"), "more\ninit\n")

    def test_a_tests_repository_looks_made_this_moment(self):
        now = time.time()
        for folder, _, files in os.walk(self.repo):
            for path in [folder] + [os.path.join(folder, name) for name in files]:
                self.assertLess(now - os.path.getmtime(path), 60, f"{path} carries the time of the first repository")
        # bowline reads the git folder's times and the entries of HEAD's log as signs of work.
        self.assertLess(now - crew.git_written(self.repo), 60)
        entries = crew.head_entries(os.path.join(self.repo, ".git"))
        self.assertEqual(len(entries), 1)
        self.assertLess(abs(now - entries[0][0]), 60, "the entry of HEAD's log says the commit was made now")
        self.assertTrue(entries[0][1], "and that it moved HEAD")
        # The commit itself says a day long past, the same in every run, so that no test leans on its age.
        self.assertEqual(self.said("log", "--no-show-signature", "--format=%ct").strip(),
                         support.FIRST_COMMIT_DATE.split()[0])

    def test_the_first_repository_is_made_once_and_removed_when_asked(self):
        first = support.first_repository()
        self.assertEqual(support.first_repository(), first, "the second test to ask gets the same one")
        self.assertNotEqual(os.path.normcase(first), os.path.normcase(self.repo))
        self.assertEqual(support.remove_first_repository(), [])
        self.assertFalse(os.path.lexists(os.path.dirname(first)), "its folder is gone, read-only objects and all")
        self.assertEqual(support.remove_first_repository(), [], "a second removal has nothing to do")
        again = support.first_repository()
        self.assertNotEqual(again, first)
        self.assertTrue(os.path.isdir(os.path.join(again, ".git")), "the next test that asks gets a new one")

    def test_the_first_repository_is_removed_when_the_run_ends(self):
        # In a run of its own, and made while a test stands in for remove_tree, as the test above this class does:
        # the end of the run must still remove the folder.
        script = (
            "import os, sys\n"
            f"sys.path.insert(0, {os.path.dirname(os.path.abspath(__file__))!r})\n"
            "import support\n"
            "from unittest import mock\n"
            "with mock.patch.object(support, 'remove_tree', lambda path: [path + ': refused for the test']):\n"
            "    first = support.first_repository()\n"
            "print(os.path.dirname(first))\n"
        )
        result = subprocess.run([sys.executable, "-I", "-c", script], capture_output=True, text=True,
                                encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        folder = result.stdout.strip()
        self.assertTrue(os.path.basename(folder).startswith("bowline-test-first-"), result.stdout)
        self.assertFalse(os.path.lexists(folder), f"{folder} is still there after the run that made it")


if __name__ == "__main__":
    unittest.main()
