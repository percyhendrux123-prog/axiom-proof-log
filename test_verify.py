"""python3 -m unittest -v   (standard library only)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

import verify

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "log.jsonl")


def rows():
    with open(LOG, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def write(self, data, name="log.jsonl"):
        path = os.path.join(self.dir.name, name)
        if isinstance(data, list):
            data = "".join(json.dumps(r) + "\n" for r in data)
        with open(path, "wb") as handle:
            handle.write(data if isinstance(data, bytes) else data.encode())
        return path

    def run_it(self, *args):
        done = subprocess.run([sys.executable, os.path.join(HERE, "verify.py"), *args],
                              capture_output=True, text=True)
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode, done.stdout


class TheLog(Base):
    def test_the_published_log_is_whole(self):
        self.assertEqual(self.run_it()[0], 0)

    def test_every_edit_is_seen(self):
        for field in ("date", "kind", "done", "result", "proof", "status", "evidence", "prev", "hash"):
            changed = rows()
            changed[3][field] = changed[3][field][:-1] + "x"
            self.assertEqual(self.run_it(self.write(changed))[0], 1, field)

    def test_removed_moved_added_and_repeated_rows_are_seen(self):
        r = rows()
        for name, changed in {"first gone": r[1:], "middle gone": r[:4] + r[5:], "swapped": [r[1], r[0]] + r[2:],
                              "repeated": r + r[-1:], "empty": []}.items():
            self.assertEqual(self.run_it(self.write(changed))[0], 1, name)

    def test_an_edit_with_its_hash_redone_breaks_the_next_link(self):
        changed = rows()
        changed[3]["result"] = "Better."
        changed[3]["hash"] = verify.row_hash(changed[3])
        self.assertEqual(self.run_it(self.write(changed))[0], 1)


class SavedHash(Base):
    def test_rows_cut_off_the_end(self):
        r = rows()
        cut = self.write(r[:-2])
        self.assertEqual(self.run_it(cut)[0], 0, "cannot be seen without a saved hash, as the README says")
        self.assertEqual(self.run_it(cut, "--expect", r[-1]["hash"])[0], 1)
        self.assertEqual(self.run_it(LOG, "--expect", r[2]["hash"])[0], 0)

    def test_a_full_rebuild(self):
        saved, r, prev = rows()[-1]["hash"], rows(), verify.FIRST
        for row in r:
            row["result"], row["prev"] = "Perfect.", prev
            row["hash"] = prev = verify.row_hash(row)
        rebuilt = self.write(r)
        self.assertEqual(self.run_it(rebuilt)[0], 0)
        self.assertEqual(self.run_it(rebuilt, "--expect", saved)[0], 1)

    def test_an_empty_saved_hash_fails_instead_of_skipping_the_check(self):
        self.assertEqual(self.run_it("--expect", "")[0], 1)


class Evidence(Base):
    def test_only_the_right_file_and_salt_match(self):
        path, salt = self.write(b"proof", "e.txt"), "ab" * 32
        row, digest = rows()[0], __import__("hashlib").sha256(b"proof").hexdigest()
        row["evidence"] = verify.commitment(salt, digest)
        row["hash"] = verify.row_hash(row)
        log = self.write([row])
        self.assertEqual(self.run_it(log, "--evidence", "1", salt, path)[0], 0)
        for args in (("1", "cd" * 32, path), ("2", salt, path), ("1", salt, log), ("1", salt, "missing")):
            self.assertEqual(self.run_it(log, "--evidence", *args)[0], 1, args)


class BadInput(Base):
    def test_unreadable_logs_are_a_plain_problem_not_a_crash(self):
        for name, data in {"not text": b"\xff\xfe", "deep": "[" * 200000, "not json": "{", "a list": "[1]",
                           "two of a field": '{"seq":1,"seq":2}', "blank": "\n"}.items():
            self.assertEqual(self.run_it(self.write(data))[0], 1, name)
        self.assertEqual(self.run_it(os.path.join(self.dir.name, "missing"))[0], 1)


if __name__ == "__main__":
    unittest.main()
