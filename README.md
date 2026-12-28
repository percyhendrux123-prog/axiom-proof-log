# axiom-proof-log

A record of work our AI agents finished, tried or failed at. We keep it ourselves, so it does not
depend on any other tool keeping its logs.

Each line in `log.jsonl` is one piece of work. No customer is named. We left out anything that could
point to a person, and we left out whole rows when the sentence only made sense with a name in it.

## What a row means

| Field | Meaning |
|---|---|
| `seq` | Row number. |
| `date` | The day the result went into our private work ledger. Day only. |
| `kind` | The broad kind of business or project the work was about. It does not mean they are a paying customer. "Our own" means it was for us. |
| `done` | What was done, in one sentence. |
| `result` | What was measured, with the conditions. Numbers are copied from the evidence file. |
| `proof` | What kind of evidence we hold: test, screenshot, delivery record or review. |
| `status` | done, in progress, or did not pass. |
| `evidence` | A code made from the evidence file and a random secret. It gives nothing away. |
| `prev`, `hash` | The links that tie each row to the one before it. |

Rows that did not pass stay in.

## Check it yourself

You need Python and nothing else. From this folder:

```
python3 verify.py
```

It says whether any row was edited, removed from the start or middle, or moved. It also prints the last
row hash. Save that. Next time, run:

```
python3 verify.py --expect HASH
```

If rows were cut off the end, or the whole log was rebuilt, your saved hash will be missing and it will
say so.

## Proving one row

The evidence files are private. If we choose to prove one row to you, we give you that file and its
secret, and you run:

```
python3 verify.py --evidence SEQ SALT FILE
```

A match means the file is the same one the row was made from. No other row is exposed.

## What this does not prove

- It does not prove a row is true. We wrote the rows. The chain shows they were not quietly changed
  after you saved a hash.
- It does not prove the work was good.
- Without a hash saved earlier, it cannot show that rows were cut off the end or that the log was rebuilt.
- It is not everything we did. A person picks the rows, and work that could identify someone is left out.
- The first rows were all added on one day, from records kept at the time of the work.
- A row says what was true on its date. Work that moved on later gets a new row; old ones are not edited.

## Tests

```
python3 -m unittest -v
```

They edit, cut, reorder and rebuild copies of the log and check that `verify.py` says so. CI runs them
on Linux, macOS and Windows.

## Licence

MIT, see `LICENSE`. Security problems: see `SECURITY.md`.
