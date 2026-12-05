#!/usr/bin/env python3
"""Canonical dev/eval date assignment, shared by every held-out guard in this repo.

WHY THIS EXISTS (2026-12-05). `lexicon.held_out_answers()`, `retrieve_defs.held_out()`
and `substitutions.held_out()` each independently decided "is this puzzle held out?" by
scanning `data/dataset/clues.jsonl` for a row marked split in (dev, eval). But that file
only ever gets a row for a puzzle date once `build_dataset.py` has run against a
TRANSCRIBED clue file (`data/clues/<date>.json`) for it. A puzzle bootstrap.sh fetched a
gold answer key for but nobody has transcribed yet — which is the default state of
*every* freshly bootstrapped environment, before an agent transcribes anything, and the
steady state for the puzzles whose turn to be transcribed hasn't come up yet — has zero
clues.jsonl rows of ANY split. All three functions therefore blocked nothing for it:
every one of its gold answers sat fully exposed in the lexicon/retrieval/substitution
corpora the moment bootstrap finished, not just in some rare edge case. PR #140
(2026-12-04) found this by hand for one new diagnostic caller; this closes the actual
root cause instead of patching that one call site.

THE FIX. The dev/eval split is a property of the puzzle DATE: the 6 most recent dates
are eval, the next 4 are dev — a rule `build_dataset.py` already intends (see its own
`dates[:6]` / `dates[6:10]` split), but which it computes only over the dates that
happen to already be transcribed, so it can mis-rank (and therefore mis-protect) a
puzzle whenever fewer than 10 puzzles are transcribed at once — i.e. on every normal
day, since one agent transcribes roughly one puzzle per run. Ranking instead over EVERY
date we hold a gold answer key for (`data/answers/by_date/*.json`, independent of
transcription) gives a stable answer that cannot drift as transcriptions trickle in one
puzzle at a time. Transcription decides whether we can SOLVE a puzzle; it must never
decide whether we are allowed to leak it.
"""
import glob, os

def held_out_dates(by_date_dir='data/answers/by_date', n_eval=6, n_dev=4):
    """Return (eval_dates, dev_dates) — each a set of ISO date strings — ranked over
    every date present in by_date_dir, newest first. Mirrors build_dataset.py's own
    split rule, but over the full gold-answer universe rather than the transcribed
    subset."""
    dates = sorted(
        (os.path.basename(f)[:-len('.json')] for f in glob.glob(os.path.join(by_date_dir, '*.json'))),
        reverse=True,
    )
    eval_dates = set(dates[:n_eval])
    dev_dates = set(dates[n_eval:n_eval + n_dev])
    return eval_dates, dev_dates

def held_out_date_set(by_date_dir='data/answers/by_date', n_eval=6, n_dev=4):
    """eval_dates | dev_dates, for callers that only need "is this held out at all"."""
    eval_dates, dev_dates = held_out_dates(by_date_dir, n_eval, n_dev)
    return eval_dates | dev_dates

def selftest():
    import tempfile, shutil, json
    ok = True
    tmp = tempfile.mkdtemp()
    try:
        by_date_dir = os.path.join(tmp, 'by_date')
        os.makedirs(by_date_dir)
        # 12 dates, ranks 1 (newest) .. 12 (oldest) by filename; none transcribed.
        dates = [f'2026-{m:02d}-01' for m in range(12, 0, -1)]  # 2026-12-01 .. 2026-01-01
        for d in dates:
            with open(os.path.join(by_date_dir, f'{d}.json'), 'w') as f:
                json.dump({'clues': []}, f)

        eval_dates, dev_dates = held_out_dates(by_date_dir)
        ranked = sorted(dates, reverse=True)  # newest first
        want_eval, want_dev, want_train = set(ranked[:6]), set(ranked[6:10]), set(ranked[10:])

        print('--- rank 1-6 (newest) are eval, purely from by_date filenames ---')
        found = eval_dates == want_eval
        print(f'  eval_dates == {sorted(want_eval)}: {found}')
        ok &= found

        print('--- rank 7-10 are dev ---')
        found = dev_dates == want_dev
        print(f'  dev_dates == {sorted(want_dev)}: {found}')
        ok &= found

        print('--- rank 11-12 (oldest) are neither — no transcription needed to decide any of this ---')
        held = held_out_date_set(by_date_dir)
        found = not (want_train & held)
        print(f'  train-rank dates excluded: {found}')
        ok &= found

        print('--- a missing by_date dir yields no held-out dates, no crash ---')
        held2 = held_out_date_set(os.path.join(tmp, 'nonexistent'))
        found = held2 == set()
        print(f'  empty set, no crash: {found}')
        ok &= found
    finally:
        shutil.rmtree(tmp)

    print(f'\n{"ALL PASSED" if ok else "FAILURES ABOVE"}')
    return ok

if __name__ == '__main__':
    import sys
    sys.exit(0 if selftest() else 1)
