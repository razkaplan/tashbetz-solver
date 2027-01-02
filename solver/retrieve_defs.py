#!/usr/bin/env python3
"""Ranked retrieval over definition->answer pairs (lever 2, Berkeley-style QA).

Index: private_defs (note.co.il + mordo crawls) + our own train-split clue->answer pairs
and their crowd explanations. Dev/eval answers are NEVER indexed (held-out rule, same as
lexicon.py). Query = clue text; result = answers of the wanted length, ranked by BM25
over word tokens + de-prefixed stems.

CLI:
  python3 solver/retrieve.py candidates "<clue>" <len>     # ranked answers
  python3 solver/retrieve.py eval                          # dev-split hit-rate (honest)
  python3 solver/retrieve.py selftest                      # held_out() unit checks
"""
import json, math, os, re, sys, glob
from collections import defaultdict

_HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import heldout
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
norm = lambda s: re.sub(r'[^א-ת]', '', s or '').translate(FIN)
PREFIXES = ('וה','שה','כש','מה','לה','בה','ו','ב','ל','מ','ש','כ','ה')
STOP = set('של עם על אל את זה זו זאת הוא היא לא כמו או גם יש אין מי מה כך פי אם'.split())

def toks(s):
    out = []
    for w in re.findall(r'[א-ת]+', s or ''):
        if len(w) < 2 or w in STOP: continue
        out.append(w)
        for p in PREFIXES:
            if w.startswith(p) and len(w) - len(p) >= 2:
                out.append(w[len(p):]); break
    return out

def clean_definition(text):
    """mordo's blog titles are an SEO convention, not prose: 93% of crawled mordo posts
    (measured 2026-09-24, 7,836/8,400) are titled '<phrase> | <rephrased-or-duplicate
    phrase> תשחץ/תשבץ' -- e.g. 'תערובת ירקות | תערובת ירקות תשחץ' or the paraphrase form
    'מין דבורה | סוג של דבורה תשבץ'. Both halves get tokenized into the SAME doc, so any
    word the setter's clue shares with either phrasing is counted TWICE (or the paraphrase
    contributes near-duplicate tokens) before BM25 even sees it -- inflating tf independent
    of real relevance. Concretely: 'חרפה, אות קלון | אות קלון, חרפה תשחץ' let a 7-token doc
    outscore a 15-token doc genuinely defining a puzzle's gold answer (ברישניקוב, a real
    ballet dancer, via 'רקדן'), because 'אות' happened to appear twice in the short doc
    purely from this duplication, not because the doc is about anything the clue means.
    Keeping only the text before the first '|' removes the duplicate/paraphrase half (which
    across every sampled example restates the same phrase, never adds new information) and
    the generic trailing crossword-keyword with it. Text with no '|' passes through
    unchanged -- this is a mordo-specific convention; note.co.il's titles never contain it."""
    return text.split('|', 1)[0].strip()

def held_out(clues_path='data/dataset/clues.jsonl', by_date_dir='data/answers/by_date'):
    """Mirrors lexicon.held_out_answers()'s by_date expansion (queue item 7, fixed
    2026-08-21; item 7b flagged the identical gap here, fixed now). NOTE, checked directly
    while fixing this: build_index() below only ever adds a (tokens, answers, puzzle_id)
    doc for a clues.jsonl row explicitly marked split=='train' — an untranscribed dev/eval
    slot has NO clues.jsonl row of any split, so it could never reach `docs` in the first
    place, unlike lexicon.py's old bug (which filtered a bulk `answers_parsed.json` load
    covering every puzzle regardless of transcription). This function's row-only version
    was therefore not actually exploitable through today's build_index() call site — but
    it is still hardened to the by_date-expanded form here, both for defense-in-depth
    against a future caller that sources more broadly (as substitutions.py's
    explanations() already does, which is where the real, exploitable half of item 7b
    lived) and so this file keeps the same contract as lexicon.py/substitutions.py rather
    than a narrower one that happens to be safe only by the current call graph's luck.

    2026-12-05: the clues.jsonl scan this function's "known to be dev/eval" step relied
    on is itself empty until a puzzle is transcribed — the same gap PR #140 found by hand
    in a new, unrelated caller (`sweep.py`'s oracle harness, which only needs enums + gold
    answers, never clue text). `heldout.held_out_date_set()` now supplies the by-date-rank
    dev/eval set straight from `by_date_dir`, independent of transcription; the clues.jsonl
    scan stays as a UNIONed defense-in-depth layer, not the only source."""
    ho = set()
    dates = set(heldout.held_out_date_set(by_date_dir))
    if os.path.exists(clues_path):
        for line in open(clues_path):
            c = json.loads(line)
            if c.get('split') in ('dev', 'eval'):
                dates.add(c['puzzle_date'])
                if c.get('answer_raw'):
                    ho.add(norm(c['answer_raw']))
    for d in dates:
        af = os.path.join(by_date_dir, f'{d}.json')
        if not os.path.exists(af):
            continue
        for c in json.load(open(af)).get('clues', []):
            w = c.get('answer')
            if w:
                ho.add(norm(w))
    return ho

def build_index(exclude_puzzle=None):
    ho = held_out()
    docs = []                                   # (tokens, answers, source_puzzle)
    # private defs are independent external knowledge (like a crossword dictionary):
    # held-out does NOT apply. It applies only to our own corpus pairings below.
    for f in glob.glob('data/answers/private_defs/*.jsonl'):
        for line in open(f):
            r = json.loads(line)
            ans = [norm(a) for a in r.get('answers', []) if norm(a)]
            if ans:
                docs.append((toks(clean_definition(r.get('definition', ''))), ans, None))
    # data/dataset/clues.jsonl does not exist until at least one puzzle has been
    # transcribed+built (solver/build_dataset.py) -- genuinely absent in a fresh
    # checkout, not an error condition. Found 2026-10-29 the hard way: this
    # unconditional open() crashes candidates.py's OWN selftest (via
    # retrieval_candidates()'s lazy index build), which is supposed to be fully
    # synthetic-data-independent like every other selftest in this project. Treat a
    # missing file as "no train-split docs yet" -- private_defs above is unaffected,
    # and this changes nothing once the file exists.
    if os.path.exists('data/dataset/clues.jsonl'):
      for line in open('data/dataset/clues.jsonl'):
        c = json.loads(line)
        if c.get('split') != 'train': continue
        a = norm(c['answer_raw'])
        if a in ho: continue
        text = c['clue_text'] + ' ' + ' '.join(c.get('explanations_crowd', []))
        docs.append((toks(text), [a], c['puzzle_id']))
    df = defaultdict(int)
    for t, _, _ in docs:
        for w in set(t): df[w] += 1
    return docs, df

_IDX = None
def index():
    global _IDX
    if _IDX is None: _IDX = build_index()
    return _IDX

def candidates(clue, length, topk=25, docs_df=None, skip_puzzle=None):
    docs, df = docs_df or index()
    N = len(docs); q = set(toks(clue))
    avg = sum(len(t) for t, _, _ in docs) / max(N, 1)
    scored = defaultdict(float)
    for t, ans, pid in docs:
        if skip_puzzle and pid == skip_puzzle: continue
        tl = len(t) or 1
        s = 0.0
        for w in q:
            tf = t.count(w)
            if not tf: continue
            idf = math.log(1 + (N - df[w] + .5) / (df[w] + .5))
            s += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * tl / avg))
        if s <= 0: continue
        for a in ans:
            if len(a) == length: scored[a] = max(scored[a], s)
    return sorted(scored.items(), key=lambda x: -x[1])[:topk]

_ANS_IDX = None
def answer_index(docs_df=None):
    """answer -> [token lists] reverse index, built once from the same docs candidates()
    scores against. Lets score_answer() look up only the (typically few) documents that
    define a SPECIFIC word, instead of rescanning all ~65k docs per candidate."""
    docs, df = docs_df or index()
    by_ans = defaultdict(list)
    for t, ans, _pid in docs:
        for a in ans:
            by_ans[a].append(t)
    return by_ans

def score_answer(answer, clue, docs_df=None, ans_idx=None):
    """Definition-FIT score for one ALREADY-HYPOTHESIZED candidate (queue item 9: judging
    whether a candidate matches the clue's DEFINITION, not whether its wordplay executes).

    candidates()/end_candidates() answer 'which words of this LENGTH does the clue's text
    resemble a definition of' -- useful for GENERATING candidates, but every mechanism in
    candidates.py (anagram/hidden/reversal/homograph/substitution) also proposes candidates
    with no definition check at all: a real anagram is evidence the letters CAN form a word,
    never that this word is what the clue MEANS. This is the reverse query: given one
    candidate answer (from any mechanism), does an INDEPENDENT external source (private_defs)
    define that exact word in terms that overlap this clue's own words? If several docs
    define the answer, take the best (max) BM25 score against the clue, same formula
    candidates() uses, so the two scores are directly comparable.

    Returns 0.0 if the answer never appears as a definition target in the corpus at all
    (most coined/multi-word cryptic answers won't -- that is expected, not an error)."""
    docs, df = docs_df or index()
    idx = ans_idx if ans_idx is not None else answer_index(docs_df=(docs, df))
    toklists = idx.get(answer)
    if not toklists:
        return 0.0
    N = len(docs)
    q = set(toks(clue))
    avg = sum(len(t) for t, _, _ in docs) / max(N, 1)
    best = 0.0
    for t in toklists:
        tl = len(t) or 1
        s = 0.0
        for w in q:
            tf = t.count(w)
            if not tf: continue
            idf = math.log(1 + (N - df[w] + .5) / (df[w] + .5))
            s += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * tl / avg))
        best = max(best, s)
    return best

CREDIT_RE = re.compile(r'\((עפ["\']?י|מ|ח)[^)]*\)')

def end_candidates(clue, length, docs_df=None, skip_puzzle=None):
    """query each end of the clue separately (definition side is at one end).

    FIX (2026-12-03): strip the (עפ"י <contributor>) credit tag before splitting into
    words. Measured bug: for a clue ending "... רקדן (עפ"י צבי ויצמן)", the un-stripped
    last-4-words window was ['רקדן', 'עפ"י', 'צבי', 'ויצמן'] — 3 of 4 tokens are the
    CONTRIBUTOR'S NAME, not clue content (SOLVE_PROTOCOL.md: a (עפ"י X) credit at a
    clue's end is the reader who submitted it, never part of the wordplay or definition).
    Since most of this setter's credited clues put the credit at the very end, the
    end-span windows were disproportionately queried with the credit name instead of the
    actual definition/wordplay words they're meant to isolate — exactly backwards for a
    DEFINITION-span hypothesis mechanism. Reuses defspan.py's CREDIT_RE pattern/logic
    rather than importing it, to keep this file's existing zero-extra-import-surface."""
    words = re.findall(r'[א-ת"\']+', CREDIT_RE.sub(' ', clue))
    queries = {' '.join(words[:n]) for n in (2, 3, 4)} | \
              {' '.join(words[-n:]) for n in (2, 3, 4)}
    best = {}
    for q in queries:
        for a, sc in candidates(q, length, docs_df=docs_df, skip_puzzle=skip_puzzle):
            best[a] = max(best.get(a, 0), sc)
    return sorted(best.items(), key=lambda x: -x[1])[:25]

def selftest():
    """Unit-level check on synthetic fixture files in a temp dir — never touches real
    puzzle data, same discipline lexicon.py/substitutions.py enforce for theirs."""
    import tempfile, shutil
    ok = True
    tmp = tempfile.mkdtemp()
    try:
        clues_p = os.path.join(tmp, 'clues.jsonl')
        by_date_dir = os.path.join(tmp, 'by_date')
        os.makedirs(by_date_dir)
        with open(clues_p, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'puzzle_date': '2099-01-01', 'clue_number': 1,
                                 'direction': 'across', 'split': 'dev',
                                 'answer_raw': 'שלום'}, ensure_ascii=False) + '\n')
            f.write(json.dumps({'puzzle_date': '2099-06-01', 'clue_number': 1,
                                 'direction': 'across', 'split': 'train',
                                 'answer_raw': 'תפוח'}, ensure_ascii=False) + '\n')
        with open(os.path.join(by_date_dir, '2099-01-01.json'), 'w', encoding='utf-8') as f:
            json.dump({'clues': [
                {'clue_number': 1, 'direction': 'across', 'answer': 'שלום'},
                {'clue_number': 2, 'direction': 'across', 'answer': 'ערב'},  # untranscribed slot
            ]}, f, ensure_ascii=False)
        # dev/eval-by-rank with ZERO clues.jsonl rows at all — the 2026-12-05 gap.
        with open(os.path.join(by_date_dir, '2099-12-01.json'), 'w', encoding='utf-8') as f:
            json.dump({'clues': [
                {'clue_number': 1, 'direction': 'across', 'answer': 'גפרור'},
            ]}, f, ensure_ascii=False)

        ho = held_out(clues_p, by_date_dir)
        print('--- transcribed dev-puzzle answer is blocked ---')
        found = norm('שלום') in ho
        print(f'  שלום blocked: {found} (expected True)')
        ok &= found

        print('--- untranscribed dev-puzzle SLOT answer is ALSO blocked (the fix) ---')
        found = norm('ערב') in ho
        print(f'  ערב blocked even with no clues.jsonl row: {found} (expected True)')
        ok &= found

        print('--- train-split puzzle answer is NOT blocked ---')
        found = norm('תפוח') not in ho
        print(f'  תפוח left unblocked: {found} (expected True)')
        ok &= found

        print('--- UNTRANSCRIBED dev/eval-by-rank puzzle is blocked with no clues.jsonl row (the 2026-12-05 fix) ---')
        found = norm('גפרור') in ho
        print(f'  גפרור blocked purely by by_date filename rank: {found} (expected True)')
        ok &= found
    finally:
        shutil.rmtree(tmp)

    print('--- clean_definition: drops mordo\'s duplicate/paraphrase SEO half after "|" ---')
    # real example (2026-09-24): a 7-token doc padded by exact repetition of its own
    # phrase outscored a genuine 15-token definition for a puzzle's gold answer, purely
    # from the artificial extra term frequency -- see this function's own docstring.
    cleaned = clean_definition('חרפה, אות קלון | אות קלון, חרפה תשחץ')
    print(f'  kept only the phrase before "|": {cleaned!r} (expected \'חרפה, אות קלון\')')
    ok &= cleaned == 'חרפה, אות קלון'
    print('--- clean_definition: a paraphrase (not an exact duplicate) is also dropped ---')
    cleaned2 = clean_definition('מין דבורה | סוג של דבורה תשבץ')
    ok &= cleaned2 == 'מין דבורה'
    print(f'  kept only the phrase before "|": {cleaned2!r} (expected \'מין דבורה\')')
    print('--- clean_definition: text with no "|" (e.g. every note.co.il title) passes '
          'through unchanged ---')
    unchanged = clean_definition('אביו של יונה הנביא')
    ok &= unchanged == 'אביו של יונה הנביא'
    print(f'  unchanged: {unchanged!r} (expected \'אביו של יונה הנביא\')')

    print('--- build_index: a mordo-shaped duplicate-title doc is tokenized from the '
          'cleaned definition, not the raw doubled title -- the fix applies before tf is '
          'counted, not after ---')
    tmp2 = tempfile.mkdtemp()
    try:
        pd_dir = os.path.join(tmp2, 'data', 'answers', 'private_defs')
        os.makedirs(pd_dir)
        os.makedirs(os.path.join(tmp2, 'data', 'dataset'), exist_ok=True)
        open(os.path.join(tmp2, 'data', 'dataset', 'clues.jsonl'), 'w').close()
        with open(os.path.join(pd_dir, 'mordo.jsonl'), 'w', encoding='utf-8') as f:
            f.write(json.dumps({'definition': 'חרפה, אות קלון | אות קלון, חרפה תשחץ',
                                 'answers': ['חרפה נצחית']}, ensure_ascii=False) + '\n')
        cwd = os.getcwd()
        os.chdir(tmp2)
        try:
            docs, df = build_index()
        finally:
            os.chdir(cwd)
        toks_got = docs[0][0]
        expected = toks('חרפה, אות קלון')
        print(f'  tokens: {toks_got} (expected {expected}, not the doubled 7-token form)')
        ok &= toks_got == expected
    finally:
        shutil.rmtree(tmp2)

    print('--- score_answer: a candidate matching an independent def gets a positive score ---')
    docs_df = ([
        (['נשיא', 'ראשון', 'מדינה'], [norm('וייצמן')], None),
        (['פרח', 'לאומי', 'ישראל'], [norm('כלנית')], None),
    ], {'נשיא': 1, 'ראשון': 1, 'מדינה': 1, 'פרח': 1, 'לאומי': 1, 'ישראל': 1})
    s = score_answer(norm('וייצמן'), 'מי היה הנשיא הראשון של המדינה', docs_df=docs_df)
    print(f'  score for the matching def: {s:.2f} (expected > 0)')
    ok &= s > 0
    print('--- score_answer: a candidate with NO matching def scores exactly 0 ---')
    s0 = score_answer(norm('משהו'), 'מי היה הנשיא הראשון של המדינה', docs_df=docs_df)
    print(f'  score for an answer absent from the index: {s0} (expected 0.0)')
    ok &= s0 == 0.0
    print('--- score_answer: an unrelated def for the SAME-length answer scores lower ---')
    s2 = score_answer(norm('כלנית'), 'מי היה הנשיא הראשון של המדינה', docs_df=docs_df)
    print(f'  matching-def score {s:.2f} > unrelated-def score {s2:.2f}: {s > s2} (expected True)')
    ok &= s > s2

    print('--- end_candidates strips the (עפ"י <contributor>) credit before windowing '
          '(2026-12-03 fix) ---')
    docs_df = ([
        (toks('רקדן מקצועי'), [norm('ברישניקוב')], None),
    ], None)
    docs, _ = docs_df
    df = __import__('collections').defaultdict(int)
    for t, _, _ in docs:
        for w in set(t): df[w] += 1
    docs_df = (docs, df)
    clue = 'באות לפני דקירת רקדן (עפ"י צבי ויצמן)'
    hits = end_candidates(clue, len(norm('ברישניקוב')), docs_df=docs_df)
    found = any(a == norm('ברישניקוב') for a, _ in hits)
    print(f'  found ברישניקוב via the real "רקדן" end-word, not the credit name: '
          f'{found} (expected True)')
    ok &= found

    print(f'\n{"ALL PASSED" if ok else "FAILURES ABOVE"}')
    return ok

def main():
    if sys.argv[1] == 'selftest':
        sys.exit(0 if selftest() else 1)
    elif sys.argv[1] == 'candidates':
        for a, s in candidates(sys.argv[2], int(sys.argv[3])):
            print(f'[{s:.2f}] {a}')
    elif sys.argv[1] == 'score':
        print(f'{score_answer(norm(sys.argv[2]), sys.argv[3]):.3f}')
    elif sys.argv[1] == 'eval':
        docs_df = build_index()
        tot = hit1 = hit25 = 0
        for line in open('data/dataset/clues.jsonl'):
            c = json.loads(line)
            if c.get('split') != 'dev': continue
            a = norm(c['answer_raw'])
            cands = end_candidates(c['clue_text'], len(a), docs_df=docs_df,
                                   skip_puzzle=c['puzzle_id'])
            tot += 1
            ranked = [x for x, _ in cands]
            hit25 += a in ranked
            hit1 += bool(ranked) and ranked[0] == a
        print(f'dev clues: {tot}; gold@1: {hit1} ({hit1/max(tot,1):.1%}); '
              f'gold@25: {hit25} ({hit25/max(tot,1):.1%})')

if __name__ == '__main__':
    main()
