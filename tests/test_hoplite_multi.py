"""Offline tests: real local Git history, mocked network/authentication."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import hoplite_multi as M

A = "a" * 40
B = "b" * 40
TARGETS = {"alpha": "https://github.com/ExampleAlpha/work.git",
           "beta": "https://github.com/ExampleBeta/work.git"}


class RegistryTests(unittest.TestCase):
    def test_registry_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "targets.json"
            self.assertEqual(M.load_registry(path), {})
            M.save_registry(TARGETS, path)
            self.assertEqual(M.load_registry(path), TARGETS)
            path.write_text('{"alpha":"https://github.com/ExampleAlpha/work.git",'
                            '"beta":"https://github.com/examplealpha/work.git"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                M.load_registry(path)

    def test_bad_aliases_and_urls(self):
        for name in ("all", "../alpha", "Upper", "", "a:b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                M.alias_name(name)
        for url in ("https://user:token@github.com/a/b", "http://github.com/a/b",
                    "https://github.com/kh827y/btc-lab"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                M.B.target_url(url)

    def test_duplicate_and_unknown_aliases(self):
        for names in ([], ["alpha", "alpha"], ["all", "beta"], ["unknown"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                M.select_targets(TARGETS, names)

    def test_batch_sync_freezes_one_main(self):
        with patch.object(M.B, "fetch_tip", return_value=A) as fetch, \
             patch.object(M, "verified_push") as push, patch("builtins.input", return_value="SYNC"):
            self.assertEqual(M.sync(TARGETS, ["all"]), 0)
            fetch.assert_called_once_with("origin", M.B.MAIN_REF)
            self.assertEqual(push.call_count, 2)
            self.assertEqual({call.args[2:] for call in push.call_args_list}, {(A, M.B.MAIN_REF)})

    def test_push_verifies_remote_commit(self):
        with patch.object(M.B, "git"), patch.object(M.B, "push_tip") as push, \
             patch.object(M.B, "remote_tip", side_effect=[None, B]):
            with self.assertRaises(ValueError):
                M.verified_push("origin", None, A, "refs/heads/review/a")
            push.assert_called_once_with("origin", A, "refs/heads/review/a", None)


class LocalHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.root_patch = patch.object(M.B, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Synthetic Test")
        self.git("config", "user.email", "synthetic@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")
        self.main = self.commit_file("base.txt", "base", "base")
        self.git("checkout", "-b", "dev/research")
        self.head = self.commit_file("experiment.txt", "test result", "experiment")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True,
                              text=True, encoding="utf-8").stdout.strip()

    def commit_file(self, path, content, message):
        (self.root / path).write_text(content, encoding="utf-8")
        self.git("add", "--", path)
        self.git("commit", "-m", message)
        return self.git("rev-parse", "HEAD")

    def collect(self, head=None):
        head = head or self.head
        with patch.object(M.B, "fetch_tip", side_effect=[head, self.main]), \
             patch.object(M.B, "push_tip") as push:
            result = M.collect(TARGETS, "alpha", "dev/research", head)
            self.assertEqual(result, head)
            push.assert_not_called()

    def test_collect_creates_local_ref_and_patch_only(self):
        self.collect()
        self.assertEqual(M.staged_head("alpha", "dev/research"), self.head)
        files = list((self.root / "data" / "hoplite_review").glob("*.patch"))
        self.assertEqual(len(files), 1)
        self.assertIn("test result", files[0].read_text(encoding="utf-8"))
        self.assertEqual(self.git("rev-parse", "main"), self.main)

    def test_collect_rejects_unexpected_remote_sha(self):
        with patch.object(M.B, "fetch_tip", return_value=self.head):
            with self.assertRaises(ValueError):
                M.collect(TARGETS, "alpha", "dev/research", A)
        with self.assertRaises(ValueError):
            M.staged_head("alpha", "dev/research")

    def test_no_staged_rewind(self):
        self.collect()
        self.git("checkout", "-b", "dev/other", self.main)
        other = self.commit_file("other.txt", "other", "other")
        with self.assertRaises(ValueError):
            self.collect(other)
        self.assertEqual(M.staged_head("alpha", "dev/research"), self.head)

    def test_fast_forward_checkpoint(self):
        self.collect()
        new = self.commit_file("experiment.txt", "updated", "checkpoint")
        self.collect(new)
        self.assertEqual(M.staged_head("alpha", "dev/research"), new)

    def test_cancel_publication(self):
        self.collect()
        with patch.object(M.B, "fetch_tip", return_value=self.main), \
             patch.object(M, "verified_push") as push, patch("builtins.input", return_value=""):
            with self.assertRaises(ValueError):
                M.publish(TARGETS, "alpha", "dev/research", self.head)
            push.assert_not_called()

    def test_publish_exact_review_branch(self):
        self.collect()
        with patch.object(M.B, "fetch_tip", return_value=self.main), \
             patch.object(M, "verified_push") as push, patch("builtins.input", return_value="PUBLISH"):
            M.publish(TARGETS, "alpha", "dev/research", self.head)
            push.assert_called_once_with("origin", None, self.head,
                                         "refs/heads/review/hoplite/alpha/dev/research")

    def test_transfer_private_only(self):
        self.collect()
        with patch.object(M.B, "fetch_tip", return_value=self.main), \
             patch.object(M, "verified_push") as push, patch("builtins.input", return_value="TRANSFER"):
            self.assertEqual(M.transfer(TARGETS, "alpha", "dev/research", self.head, ["beta"]), 0)
            push.assert_called_once_with(TARGETS["beta"], "ExampleBeta", self.head,
                                         "refs/heads/shared/alpha/dev/research")

    def test_blocked_file_in_intermediate_history(self):
        self.commit_file(".env", "FAKE_TEST_ONLY", "transient restricted path")
        self.git("rm", ".env")
        self.git("commit", "-m", "remove restricted path")
        new = self.git("rev-parse", "HEAD")
        self.collect(new)
        with patch.object(M.B, "fetch_tip", return_value=self.main), \
             patch.object(M, "verified_push") as push:
            with self.assertRaises(ValueError):
                M.publish(TARGETS, "alpha", "dev/research", new)
            with self.assertRaises(ValueError):
                M.transfer(TARGETS, "alpha", "dev/research", new, ["beta"])
            push.assert_not_called()


if __name__ == "__main__":
    unittest.main()
