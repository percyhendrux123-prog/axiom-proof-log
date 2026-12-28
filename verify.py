"""Check log.jsonl. Python standard library only, no network.

  python3 verify.py                         check the whole log
  python3 verify.py --expect HASH           also check that a row hash you saved earlier is still in it
  python3 verify.py --evidence SEQ SALT FILE
                                            check one row against a file and salt its owner gave you

What this can tell you: whether a row was edited, removed from the start or middle, or moved.
What it cannot tell you by itself: whether rows were cut off the end, or whether someone rebuilt
the whole log from scratch with new hashes. Save the last row hash today and use --expect later;
that catches both. It also cannot tell you that a row is true.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

FIELDS = ["seq", "date", "kind", "done", "result", "proof", "status",
          "evidence", "prev", "hash"]
PROOF = {"test", "screenshot", "delivery record", "review"}
STATUS = {"done", "in progress", "did not pass"}
HEX = re.compile(r"[0-9a-f]{64}")
FIRST = "0" * 64


def row_hash(row):
    body = {k: v for k, v in row.items() if k != "hash"}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def commitment(salt_hex, file_sha256_hex):
    return hashlib.sha256((salt_hex + file_sha256_hex).encode("ascii")).hexdigest()


def no_repeats(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("a field appears twice")
    return dict(pairs)


def check(path):
    """Return (rows, problems)."""
    rows, problems, prev = [], [], FIRST
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeDecodeError) as error:
        return rows, ["the log cannot be read (%s)" % error]
    for number, line in enumerate(lines, 1):
        where = "line %d" % number
        try:
            row = json.loads(line, object_pairs_hook=no_repeats)
            if not isinstance(row, dict):
                raise ValueError("not a row")
        except (ValueError, RecursionError) as error:
            problems.append("%s: cannot be read (%s)" % (where, error))
            prev = None
            continue
        rows.append(row)
        if list(row) != FIELDS:
            problems.append("%s: fields are missing, extra or out of order" % where)
            prev = row.get("hash")
            continue
        if type(row["seq"]) is not int or row["seq"] != number:
            problems.append("%s: says it is row %r, so a row was removed, added or moved" % (where, row["seq"]))
        if row["prev"] != prev:
            problems.append("%s: does not link to the row before it" % where)
        if row["hash"] != row_hash(row):
            problems.append("%s: the text does not match its hash, so it was edited" % where)
        try:
            datetime.datetime.strptime(row["date"], "%Y-%m-%d")
        except (TypeError, ValueError):
            problems.append("%s: bad date" % where)
        if row["proof"] not in PROOF or row["status"] not in STATUS:
            problems.append("%s: unknown proof type or status" % where)
        if not HEX.fullmatch(str(row["evidence"])):
            problems.append("%s: bad evidence code" % where)
        prev = row["hash"]
    if not rows:
        problems.append("the log is empty")
    return rows, problems


def main():
    parser = argparse.ArgumentParser(description="Check log.jsonl.")
    here = os.path.dirname(os.path.abspath(__file__))
    parser.add_argument("log", nargs="?", default=os.path.join(here, "log.jsonl"))
    parser.add_argument("--expect", metavar="HASH")
    parser.add_argument("--evidence", nargs=3, metavar=("SEQ", "SALT", "FILE"))
    args = parser.parse_args()

    rows, problems = check(args.log)
    # "is not None": an empty value (an unset variable in a script) must fail, not skip the check.
    if args.expect is not None and args.expect not in [r.get("hash") for r in rows]:
        problems.append("the hash you saved is not in this log: rows were cut off or the log was rebuilt")
    if args.evidence and not problems:
        seq, salt, path = args.evidence
        try:
            with open(path, "rb") as handle:
                digest = hashlib.sha256(handle.read()).hexdigest()
        except OSError as error:
            print("PROBLEM FOUND\n  the evidence file cannot be read (%s)" % error)
            return 1
        match = [r for r in rows if str(r["seq"]) == seq]
        if not match or commitment(salt, digest) != match[0]["evidence"]:
            problems.append("that file and salt do not match row %s" % seq)
        else:
            print("Row %s: this is the file the row was made from." % seq)
    if problems:
        print("PROBLEM FOUND")
        for problem in problems:
            print("  " + problem)
        return 1
    print("OK: %d rows. None edited, removed from the start or middle, or moved." % len(rows))
    print("Last row hash: %s" % rows[-1]["hash"])
    if args.expect is None:
        print("Not checked: rows cut off the end, or a full rebuild. Save the hash above and use --expect next time.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
