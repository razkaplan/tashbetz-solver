#!/usr/bin/env python3
"""Sweep worklist (lever 1, SweepClip-inspired; recalibrated by measurement 2026-08-08).

MEASURED on the two live puzzles: promoting a suggestion because it fits 2+ committed
crossings was 1/5 correct (e.g. קלינטון fit the crossings of gold קריפטון), and an as-if
promotion chain poisoned later patterns exactly as the precision rule predicts. So this
tool does NOT promote. It emits a RE-CRACK WORKLIST: every unsolved slot, ranked by how
many verified letters it now has, with its pattern, the surviving-or-dead status of the
engine's old suggestion, and any unique lexicon fit (flagged as a lead, not an answer).
The agent re-cracks the top slots WITH the letters and must pass prove.py as always.

[2026-11-30] MULTI-PART LEADS via candidates.pattern_segment_candidates(): this tool's
own lead field used to be a single whole-word regex scan over lex() for the slot's full
length — exactly `candidates.pattern_candidates()`'s logic, duplicated here by hand, and
structurally blind to a multi-part/charade answer (not itself one lex() member) no matter
how many crossing letters are known. That gap is exactly what 2026-11-28's offline ORACLE
diagnostic (candidates.py oracle, DAILY.md) measured and 2026-11-29's
pattern_segment_candidates() closed — but only inside that offline diagnostic, which
assumes every OTHER clue is already solved (an upper bound, never true mid-solve). This
is the disclosed next step from that run ("did not wire this into a live sweep.py
re-crack pass"): a real re-crack pass only ever has PARTIAL crossings, so this wires the
same mechanism into the tool a live solve session actually calls, using whatever
crossings are ACTUALLY on the board at the time, not an oracle's full set. Requires the
puzzle.json to carry `clues` (app/server.py's own puzzle.json shape: {'across': [{'num',
'clue','enum'}, ...], 'down': [...]}) to know each slot's enum; if that key is absent
(an older puzzle.json with only 'slots'), this degrades to the prior single-word-only
behavior, not a crash.

[2026-12-01] RANK-THEN-CAP: the lead field used to be all-or-nothing (show up to 5 fits,
or nothing at all once there were more). rank_leads()/scored_leads() now rank every
candidate by lexicon priority before capping, so a real lead is no longer silently
swallowed by a crowded pool.

[2026-12-02] MARGIN-ORDERED WORKLIST (Cruciform, arXiv:1611.02360, via RESEARCH.md's own
2026-12-01 disclosed next step): the worklist used to sort purely by -crossings, which
can rank a slot with five tied-priority leads above one with a single decisive lead and
fewer crossings. lead_margin() scores each slot by the gap between its best candidate and
the runner-up (see its own docstring); sweep_once() now sorts by (-margin, -crossings),
falling back to the old order exactly when no candidate-scoring signal exists to tell two
slots apart (margin -1 or a genuine tie). This changes WHICH slot the agent looks at
first, never what candidates a slot has.

CLI:
  python3 solver/sweep.py report <puzzle.json> <engine.json>
  python3 solver/sweep.py selftest
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(ROOT)
sys.path.insert(0, 'solver')
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
norm = lambda s: re.sub(r'[^א-ת]', '', s or '').translate(FIN)

_LEX = None
def lex():
    """word -> priority (0 dict/hwdb default via .get, 2 corpus/private_defs, 3 culture
    -- see lexicon.load()). Used to be `set(lexicon.load())`, discarding the priority
    values entirely; kept as a dict now so rank_leads() below can score candidates by
    it. Every existing caller (`for w in lex()`, `w in lex()`-style membership) is
    unaffected: dict iteration/containment over its keys behaves identically to a set."""
    global _LEX
    if _LEX is None:
        import lexicon
        _LEX = lexicon.load()
    return _LEX

def load(puzzle_path, engine_path):
    p = json.load(open(puzzle_path))
    e = json.load(open(engine_path))
    ents = e['entries'] if isinstance(e, dict) else e
    return p, ents

def key(c): return f"{c['clue_number']}-{c['direction']}"

def enum_lookup(p):
    """(clue_number, direction) -> enum (list[int]), from puzzle.json's own 'clues' key
    (app/server.py's shape: {'across': [{'num','clue','enum'}, ...], 'down': [...]}).
    {} if the puzzle.json predates that key -- callers must treat a miss as 'unknown',
    not as 'single-part', since a 1-element enum and no enum are different things
    (the former licenses pattern_segment_candidates with enum=[n], which is a harmless
    no-op per its own len(enum)<2 guard; the latter must skip it instead)."""
    out = {}
    for d, items in (p.get('clues') or {}).items():
        for c in items:
            if 'num' in c:
                out[(c['num'], d)] = c.get('enum')
    return out

def _segment_hits(pat, enum):
    """The raw candidates.pattern_segment_candidates() hit dicts (answer + split), or
    [] whenever it isn't applicable (no enum, single-part enum, or enum sum != pattern
    length). Factored out of segment_leads() so rank_leads() below can also reach the
    per-segment `split` field segment_leads() itself discards (it only ever needed the
    answer strings)."""
    if not enum or len(enum) < 2:
        return []
    sys.path.insert(0, HERE)
    import candidates
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        hits = candidates.pattern_segment_candidates(pat, enum)
    finally:
        os.chdir(cwd)
    return hits

def segment_leads(pat, enum):
    """Multi-part leads for a crossing pattern via candidates.pattern_segment_candidates
    -- the one capability the plain whole-word regex scan below structurally cannot
    reach (it has no notion of enum boundaries). Returns [] whenever it isn't
    applicable (no enum, single-part enum, or enum sum != pattern length) rather than
    raising, so a caller can always just union this into its own single-word fits."""
    return [h['answer'] for h in _segment_hits(pat, enum)]

def scored_leads(fits, pat, enum):
    """[2026-12-01, factored out 2026-12-02] The RANK half of RANK-THEN-CAP, split out
    of rank_leads() below so a caller can see the full ranked (score, word, is_multi)
    list before it is capped for display -- rank_leads() itself only ever needed the
    top `limit` of this, but a slot's MARGIN (see lead_margin() below) needs the full
    list, specifically its first two entries, which a pre-capped string throws away.
    Same scoring as before, unchanged: a whole-word fit by its own lexicon.load()
    priority; a multi-part combination by the MINIMUM of its parts' priorities (a
    charade is only as plausible as its weakest piece); ties break alphabetically for
    determinism. Sorted best-first; [] when nothing fires."""
    words = lex()
    scored, seen = [], set()
    for w in fits:
        if w in seen:
            continue
        seen.add(w)
        scored.append((words.get(w, 0), w, False))
    for h in _segment_hits(pat, enum):
        a = h['answer']
        if a in seen:
            continue
        seen.add(a)
        parts = h.get('split') or []
        score = min((words.get(part, 0) for part in parts), default=0)
        scored.append((score, a, True))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return scored

def lead_margin(scored):
    """[2026-12-02] Cruciform's (arXiv:1611.02360) variable-selection heuristic,
    adapted from "which clue to fill next" to "which unsolved slot is worth a human
    re-crack first": it picks by the SCORE GAP between a slot's best candidate and its
    runner-up, not by candidate count or crossing count alone -- a slot whose top lead
    decisively beats the next one is a more trustworthy re-crack target than a slot
    with more crossings but five tied-priority leads, which is exactly the RESEARCH.md
    2026-12-01 entry's own disclosed next step ("a worklist-ordering change, not a
    candidate-ranking one... queued separately"). This is that.

    Defined on the FULL scored_leads() list (pre-cap), since the gap between #1 and #2
    is thrown away the moment the old rank_leads() truncates to `limit`.
      - [] (nothing fires): margin = -1, the worst case -- strictly below every slot
        that has even one lead, whatever that lead's own priority. A slot sweep_once()
        couldn't even guess at belongs at the BOTTOM of a re-crack worklist, not
        wherever -1's arithmetic happens to sort it among ties.
      - one candidate (no runner-up to beat): margin = its own score + 1. Uncontested
        is the most decisive case there is, so it must outrank every tied, 2+-way
        case at the SAME top score (whose margin is capped at 0 below) -- +1 is the
        smallest bump that guarantees that ordering without depending on the lexicon's
        own priority scale staying small.
      - 2+ candidates: margin = top score - runner-up score (>= 0, since the list is
        sorted best-first). Two candidates tied for #1 -> margin 0, the bottom of the
        "has a lead at all" range, by design: tied-for-best is exactly the case this
        lever exists to rank BELOW a decisive single lead, per RESEARCH.md's own
        example (a slot with more crossings but five tied-priority leads)."""
    if not scored:
        return -1
    if len(scored) == 1:
        return scored[0][0] + 1
    return scored[0][0] - scored[1][0]

def rank_leads(fits, pat, enum, limit=5):
    """[2026-12-01] Replaces the old all-or-nothing '1<=len(fits|seg_fits)<=5 or show
    nothing' rule with RANK-THEN-CAP, closing 2026-11-30's own disclosed volume
    mismatch (PR #136/DAILY.md queue item 1(l)): pattern_segment_candidates() already
    produces 43-200 raw combinations every time it fires on a real oracle-crossing
    slot -- 9-40x the old display cap -- so every one of those firings was being
    suppressed back to '' regardless of whether a correct lead was sitting in there,
    including the exact slot (10 across, 2026-05-29) the offline oracle diagnostic
    credited with its one real hit. RESEARCH.md's own standing next-step note after
    that measurement was "a scoring signal... rank before capping"; this is that.

    [2026-12-02] Now a thin wrapper over scored_leads() (see above), unchanged in
    behavior -- the cap-and-format step only. Returns (lead_string, total_scored) so a
    caller can disclose how many candidates were ranked out rather than silently
    dropping them, the same disclosure discipline every capped mechanism in
    candidates.py already follows."""
    scored = scored_leads(fits, pat, enum)
    if not scored:
        return '', 0
    top = scored[:limit]
    any_multi = any(t[2] for t in scored)
    any_word_top = any(not t[2] for t in top)
    tag = '' if not any_multi else (' (incl. multi-part)' if any_word_top else ' (multi-part only)')
    lead = 'lexicon leads' + tag + ': ' + ', '.join(t[1] for t in top)
    if len(scored) > limit:
        lead += f' (+{len(scored) - limit} ranked out)'
    return lead, len(scored)

def sweep_once(p, ents):
    cells = {}
    for c in ents:
        if c.get('tier') == 'committed' and c.get('answer'):
            for (r, col), ch in zip(p['slots'][key(c)], norm(c['answer'])):
                cells[(r, col)] = ch
    out = []
    enum_by_key = enum_lookup(p)
    committed = {key(c) for c in ents if c.get('tier') == 'committed'}
    for c in ents:
        k = key(c)
        if k in committed or k not in p['slots']:
            continue
        slot = p['slots'][k]
        pat = ''.join(cells.get((r, col), '.') for r, col in slot)
        crossings = sum(ch != '.' for ch in pat)
        sugg = norm(c.get('answer', '')) if c.get('tier') == 'suggestion' else ''
        sugg_state = ''
        if sugg:
            alive = len(sugg) == len(slot) and all(pc in ('.', sc) for pc, sc in zip(pat, sugg))
            sugg_state = f'old suggestion {sugg} ' + ('still fits (weak evidence!)' if alive
                          else 'CONTRADICTED by crossings - discard')
        lead, margin = '', -1
        if crossings >= max(2, len(slot) // 2):
            rx = re.compile('^' + pat.replace('.', '[א-ת]') + '$')
            fits = [w for w in lex() if len(w) == len(slot) and rx.match(w)]
            enum = enum_by_key.get((c['clue_number'], c['direction']))
            # scored_leads() computed once, shared by rank_leads()'s own re-derivation
            # below and by lead_margin() -- a second, cheap re-scan of the same small
            # fits/segment lists, not a second lexicon pattern scan.
            margin = lead_margin(scored_leads(fits, pat, enum))
            lead, _ = rank_leads(fits, pat, enum)
        out.append({'slot': k, 'pattern': pat, 'crossings': crossings, 'margin': margin,
                    'suggestion': sugg_state, 'lead': lead, 'clue': c.get('clue', '')})
    # [2026-12-02] MARGIN first, crossings as the tiebreak -- see lead_margin()'s own
    # docstring for why. A decisive single lead (margin = score+1) now beats a slot
    # with more crossings but a crowded, tied-priority candidate pool (margin 0); two
    # slots with the same margin (most commonly two -1's, i.e. no lead at all, before
    # any candidate-scoring signal exists to tell them apart) still fall back to the
    # OLD -crossings order, so a puzzle with nothing but no-lead slots sorts exactly
    # as it always did -- this change can only ever REORDER among slots that already
    # differ on margin, never regress the no-lead case.
    return sorted(out, key=lambda x: (-x['margin'], -x['crossings']))

def oracle_worklist_eval(grid, gold_by_key, enum_by_key=None):
    """[2026-12-04] A COMMITTED, selftested replacement for the ad-hoc, never-committed
    "oracle-crossing-simulation" harness PRs #135-#139 each independently reimplemented
    (and never checked in -- "kept ad-hoc, same precedent as prior runs", PR #138's own
    words) to validate lead_margin()'s worklist-ordering lever. Re-deriving that script
    from its own PR prose this run reproduced a MATERIALLY DIFFERENT fire rate (28/28,
    not PR #138's reported 22/28) on an independent re-transcription of the SAME puzzle
    (2026-05-29) using the SAME committed sweep.py code -- see DAILY.md's 2026-12-04 log
    entry for the full investigation. Root cause, confirmed structurally (grid geometry
    alone, no gold data needed): under a LITERAL all-other-slots-known oracle, every slot
    in this setter's grid template has >=50% of its own cells double-checked (the
    alternating across/down check pattern guarantees it), so sweep_once()'s own
    `crossings >= max(2, len(slot)//2)` gate fires on EVERY slot, always -- this is a
    structural fact about the grid, not a data-dependent result, and is exactly what you
    would expect from a TRUE full oracle (maximum possible information). The prior 22/28
    number most likely came from a methodology that differed from its own prose
    description in some way this run could not recover (the script was never committed),
    not from a bug here. Shipping this one, committed and selftested, closes that gap for
    every future run.

    `grid`: list of row strings (grid_tools' representation). `gold_by_key`:
    {(clue_number, direction): normalized_answer}, covering EVERY slot in the grid (a
    KeyError on a missing one is deliberate -- a partial oracle is not this function's
    job). `enum_by_key`: optional {(clue_number, direction): [int, ...]}; a missing or
    None entry degrades that slot to single-part (matches enum_lookup()'s own contract).

    For each slot, runs ONE sweep_once() call with every OTHER slot committed to its real
    gold answer and this one alone unsolved (so sweep_once() itself returns exactly one
    row) -- then collects all those single-row results into one pseudo-worklist and sorts
    it two ways, OLD (-crossings only) and NEW (-margin, -crossings), to see where each
    slot WOULD rank if every slot were presented together. A slot's `top_hit` is whether
    rank_leads()'s own #1-ranked, #1-displayed candidate equals gold -- the live tool's
    actual on-screen answer, not an internal unranked candidate-set membership test (that
    question is already candidates.py's oracle_pattern_recall(), a different diagnostic).

    Returns {'rows': [...], 'fired': int, 'top_hit': int, 'any_hit': int,
    'avg_rank_old': float|None, 'avg_rank_new': float|None, 'n': int} -- the two
    avg_rank_* fields average OLD/NEW rank (0-indexed, lower = looked at sooner) over
    just the top_hit slots, matching PR #138's own reported metric, or None if no slot
    has a correct top lead.

    HELD-OUT SAFETY, found and closed while building this (see DAILY.md's 2026-12-04
    log entry): `lex()` is lexicon.load(), and lexicon.held_out_answers() only blocks a
    puzzle date once `data/dataset/clues.jsonl` already has a row for it with
    split in ('dev', 'eval') -- a date with ZERO transcribed rows (e.g. this function's
    own first real run, on a puzzle whose clue TEXT was deliberately never transcribed
    because this diagnostic needs only enums and gold answers, not clue text) is
    therefore NOT blocked at all, and every one of its gold answers sits in `lex()` at
    plain corpus priority from `data/answers/answers_parsed.json` (which covers all 52
    puzzles unconditionally). Measured directly before this fix: 0/28 of a fresh dev
    puzzle's gold answers were in lexicon.held_out_answers()'s block set, and all 28 were
    present in lex() at priority >=2 -- a real, currently-exploitable leak for exactly
    this function's own use case, not a hypothetical one. This function now defends
    itself locally rather than trusting the caller's clues.jsonl state: it strips every
    value THIS puzzle's own `gold_by_key` contains out of the `lex()` view used for the
    whole run, regardless of whether anything upstream has registered this date as
    held-out."""
    import grid_tools
    sl = grid_tools.slots(grid)
    missing = set(gold_by_key) - set(sl)
    if missing:
        raise KeyError(f'gold_by_key has slots absent from the grid: {sorted(missing)}')
    missing2 = set(sl) - set(gold_by_key)
    if missing2:
        raise KeyError(f'grid has slots absent from gold_by_key: {sorted(missing2)}')
    for k in sl:
        if len(sl[k]) != len(gold_by_key[k]):
            raise ValueError(f'{k}: slot length {len(sl[k])} != gold answer length '
                              f'{len(gold_by_key[k])} ({gold_by_key[k]!r})')

    enum_by_key = enum_by_key or {}
    all_keys = sorted(gold_by_key)
    p = {
        'slots': {f'{n}-{d}': sl[(n, d)] for (n, d) in all_keys},
        'clues': {
            'across': [{'num': n, 'clue': '', 'enum': enum_by_key.get((n, d))}
                       for (n, d) in all_keys if d == 'across'],
            'down': [{'num': n, 'clue': '', 'enum': enum_by_key.get((n, d))}
                     for (n, d) in all_keys if d == 'down'],
        },
    }
    global _LEX
    held = set(gold_by_key.values())
    full_lex = lex()  # populates/returns the module cache
    saved_lex = _LEX
    _LEX = {w: pr for w, pr in full_lex.items() if w not in held}
    blocked_count = len(full_lex) - len(_LEX)
    try:
        rows = []
        for target in all_keys:
            ents = []
            for (n, d) in all_keys:
                if (n, d) == target:
                    ents.append({'clue_number': n, 'direction': d, 'tier': 'blank', 'answer': '', 'clue': ''})
                else:
                    ents.append({'clue_number': n, 'direction': d, 'tier': 'committed',
                                 'answer': gold_by_key[(n, d)], 'clue': ''})
            wl = sweep_once(p, ents)
            assert len(wl) == 1, (target, len(wl))
            row = dict(wl[0])
            lead_words = []
            if row['lead']:
                body = row['lead'].split(':', 1)[1].split(' (+')[0]
                lead_words = [w.strip() for w in body.split(',')]
            row['target'] = target
            row['top_hit'] = bool(lead_words) and lead_words[0] == gold_by_key[target]
            row['any_hit'] = gold_by_key[target] in lead_words
            rows.append(row)
    finally:
        _LEX = saved_lex

    fired = sum(1 for r in rows if r['lead'])
    top_hits = [r for r in rows if r['top_hit']]
    any_hits = [r for r in rows if r['any_hit']]
    old_order = sorted(rows, key=lambda r: -r['crossings'])
    new_order = sorted(rows, key=lambda r: (-r['margin'], -r['crossings']))
    old_rank = {r['target']: i for i, r in enumerate(old_order)}
    new_rank = {r['target']: i for i, r in enumerate(new_order)}
    avg_old = (sum(old_rank[r['target']] for r in top_hits) / len(top_hits)) if top_hits else None
    avg_new = (sum(new_rank[r['target']] for r in top_hits) / len(top_hits)) if top_hits else None
    return {'rows': rows, 'n': len(rows), 'fired': fired, 'top_hit': len(top_hits),
            'any_hit': len(any_hits), 'avg_rank_old': avg_old, 'avg_rank_new': avg_new,
            'held_out_blocked': blocked_count}


def selftest():
    """Synthetic fixtures only -- same discipline lexicon.py/candidates.py enforce
    against embedding a dev/eval answer in tooling. Reuses candidates.py's own
    pattern_segment_candidates fixture (שלום+עולם, pattern 'של?ם?ולם', enum [4,4]) so a
    failure here is attributable to THIS file's wiring, not to that mechanism, which has
    its own selftest already."""
    ok = True

    print('--- enum_lookup(): reads app/server.py\'s puzzle.json shape, [] when absent ---')
    p_with = {'clues': {'down': [{'num': 1, 'clue': 'x', 'enum': [4, 4]}],
                         'across': [{'num': 2, 'clue': 'y', 'enum': [3]}]}}
    got = enum_lookup(p_with)
    want = {(1, 'down'): [4, 4], (2, 'across'): [3]}
    print(f'  {got} == {want}: {got == want} (expected True)')
    ok &= got == want
    empty = enum_lookup({'slots': {}})
    print(f'  no \'clues\' key -> {{}}: {empty == {}} (expected True)')
    ok &= empty == {}

    print('--- segment_leads(): delegates to candidates.pattern_segment_candidates, '
          '[] whenever not applicable rather than raising ---')
    hits = segment_leads('של?ם?ולם', [4, 4])
    combo = norm('שלום') + norm('עולם')
    print(f'  {combo} in segment_leads output: {combo in hits} (expected True)')
    ok &= combo in hits
    noop = segment_leads('של?ם', [4])
    print(f'  single-part enum -> []: {noop == []} (expected True)')
    ok &= noop == []
    noenum = segment_leads('של?ם?ולם', None)
    print(f'  no enum -> []: {noenum == []} (expected True)')
    ok &= noenum == []

    print('--- rank_leads(): RANKS by lexicon priority and caps at `limit`, closing '
          "2026-11-30's all-or-nothing rule that showed NOTHING once fits|seg_fits "
          'exceeded 5 candidates, no matter how good one of them was ---')
    global _LEX
    saved_lex = _LEX
    _LEX = {'זזזזז': 0, 'ווווו': 3, 'ממממם': 2, 'ננננן': 1, 'ססססס': 0,
            'עעעעע': 0, 'פפפפפ': 0}  # 7 fits, old rule shows nothing (>5)
    fits7 = list(_LEX)
    lead, total = rank_leads(fits7, '?????', None, limit=5)
    print(f'  7 fits (old rule: empty string) now yields a non-empty lead: '
          f'{bool(lead)} (expected True), got {lead!r}')
    ok &= bool(lead)
    print(f'  top-priority word ווווו (priority 3) is first: '
          f'{lead.split(": ", 1)[1].split(", ")[0] == "ווווו"} (expected True)')
    ok &= lead.split(': ', 1)[1].split(', ')[0] == 'ווווו'
    print(f'  disclosed total scored == 7, "+2 ranked out" shown: '
          f'{total == 7 and "+2 ranked out" in lead} (expected True), got {lead!r}')
    ok &= total == 7 and '+2 ranked out' in lead
    print(f'  no multi-part tag for a fits-only union: '
          f'{"multi-part" not in lead} (expected True)')
    ok &= 'multi-part' not in lead
    empty_lead, empty_total = rank_leads([], '?', None)
    print(f'  no fits and no enum -> (\'\', 0): '
          f'{(empty_lead, empty_total) == ("", 0)} (expected True)')
    ok &= (empty_lead, empty_total) == ('', 0)
    _LEX = saved_lex

    print('--- rank_leads(): a multi-part combination IS reachable and ranked alongside '
          'whole-word fits through the real lexicon (the cross-module scoring path -- '
          'candidates.py has its own separate lex() cache, not this one); NOT claiming '
          'it ranks #1 among dozens of other real-word combos sharing the same '
          'priority tier -- only that it is no longer suppressed to nothing ---')
    lead2, total2 = rank_leads([], 'של?ם?ולם', [4, 4], limit=200)
    strong_combo = norm('שלום') + norm('עולם')
    print(f'  the real שלום+עולם combo is present once enough are kept: '
          f'{strong_combo in lead2} (expected True)')
    ok &= strong_combo in lead2
    print(f'  tagged multi-part only (fits list was empty): '
          f'{"multi-part only" in lead2} (expected True)')
    ok &= 'multi-part only' in lead2

    print('--- sweep_once(): end-to-end -- a multi-part lead surfaces for an unsolved '
          'slot whose own letters (fully pinned by its crossings, oracle-style, to keep '
          'this fixture deterministic regardless of lexicon size) are two real words '
          'glued together -- not itself a lex() member, so the OLD whole-word-only lead '
          'would find nothing here, closing 2026-11-29\'s own disclosed gap '
          '("did not wire this into a live sweep.py re-crack pass") ---')
    # Pin ש ל ו מ ע ו ל מ (= שלום+עולם, fully known, 0 unknowns) via eight 1-cell
    # committed fillers. Zero unknown positions keeps both segments' own lexicon lookup
    # a plain exact-string membership test (0 or 1 match each), so the combo count is
    # deterministic however big lex() is -- unlike a partial pattern, where 2+ unknown
    # positions can combinatorially explode (measured while writing this fixture: an
    # earlier 6/8-known version of this same fixture produced 33 combos, correctly
    # suppressed by the same 1-5 cap real single-word leads are already held to).
    letters = 'שלומעולמ'
    p = {
        'slots': {'1-down': [(r, 0) for r in range(8)],
                  **{f'{900+i}-x': [(i, 0)] for i in range(8)}},
        'clues': {'down': [{'num': 1, 'clue': 'test', 'enum': [4, 4]}], 'across': []},
    }
    ents = [{'clue_number': 1, 'direction': 'down', 'tier': 'blank', 'clue': 'test'}]
    ents += [{'clue_number': 900 + i, 'direction': 'x', 'tier': 'committed', 'answer': ch}
             for i, ch in enumerate(letters)]
    rows = sweep_once(p, ents)
    row = next(r for r in rows if r['slot'] == '1-down')
    print(f"  pattern == 'שלומעולמ': {row['pattern'] == 'שלומעולמ'} (expected True), "
          f"got {row['pattern']!r}")
    ok &= row['pattern'] == 'שלומעולמ'
    print(f'  crossings == 8: {row["crossings"] == 8} (expected True)')
    ok &= row['crossings'] == 8
    print(f'  {combo} in lead: {combo in row["lead"]} (expected True), got {row["lead"]!r}')
    ok &= combo in row['lead']
    print(f'  lead is tagged multi-part only: {"multi-part only" in row["lead"]} '
          f'(expected True)')
    ok &= 'multi-part only' in row['lead']

    print('--- sweep_once(): a puzzle.json with no \'clues\' key degrades to the prior '
          'single-whole-word-only behavior instead of crashing ---')
    p_old = {'slots': p['slots']}  # no 'clues' key at all
    rows_old = sweep_once(p_old, ents)
    row_old = next(r for r in rows_old if r['slot'] == '1-down')
    print(f'  does not crash, multi-part combo absent: {combo not in row_old["lead"]} '
          f'(expected True), got {row_old["lead"]!r}')
    ok &= combo not in row_old['lead']

    print('--- lead_margin(): the Cruciform-style score-gap signal, on synthetic '
          '(score, word, is_multi) lists independent of any real puzzle ---')
    print(f'  no candidates -> -1 (worse than any real lead, however weak): '
          f'{lead_margin([]) == -1} (expected True)')
    ok &= lead_margin([]) == -1
    print(f'  one candidate, score 3 -> margin 4 (score+1, uncontested beats every '
          f'tie at score 3): {lead_margin([(3, "w", False)]) == 4} (expected True)')
    ok &= lead_margin([(3, 'w', False)]) == 4
    print(f'  two tied at score 3 -> margin 0: '
          f'{lead_margin([(3, "a", False), (3, "b", False)]) == 0} (expected True)')
    ok &= lead_margin([(3, 'a', False), (3, 'b', False)]) == 0
    print(f'  3 vs 1 -> margin 2: '
          f'{lead_margin([(3, "a", False), (1, "b", False)]) == 2} (expected True)')
    ok &= lead_margin([(3, 'a', False), (1, 'b', False)]) == 2
    print(f'  uncontested (margin 4) outranks a same-top-score tie (margin 0): '
          f'{lead_margin([(3, "w", False)]) > lead_margin([(3, "a", False), (3, "b", False)])} '
          '(expected True)')
    ok &= lead_margin([(3, 'w', False)]) > lead_margin([(3, 'a', False), (3, 'b', False)])

    print('--- sweep_once(): MARGIN reorders the worklist ahead of raw crossings -- '
          'the direct test of RESEARCH.md\'s own 2026-12-01 next step ("a slot whose '
          'top lead beats its runner-up by a wide margin is plausibly a better '
          're-crack target than one with more crossings but five tied-priority '
          'leads"). Slot 1-down has MORE crossings (4) but a TIED pool (margin 0); '
          'slot 2-down has FEWER crossings (3) but one DECISIVE lead (margin 2). The '
          'OLD -crossings-only order puts 1-down first; margin must reverse that ---')
    saved_lex2 = _LEX
    _LEX = {'אאאאב': 2, 'אאאאג': 2, 'דדד': 1}
    p2 = {
        'slots': {'1-down': [(r, 0) for r in range(5)],
                  '2-down': [(r, 1) for r in range(3)],
                  **{f'{900+i}-x': [(i, 0)] for i in range(4)},   # pins 4/5 of 1-down
                  **{f'{910+i}-x': [(i, 1)] for i in range(3)}},  # pins 3/3 of 2-down
        'clues': {'down': [{'num': 1, 'clue': 'a', 'enum': [5]},
                            {'num': 2, 'clue': 'b', 'enum': [3]}], 'across': []},
    }
    ents2 = [{'clue_number': 1, 'direction': 'down', 'tier': 'blank', 'clue': 'a'},
             {'clue_number': 2, 'direction': 'down', 'tier': 'blank', 'clue': 'b'}]
    ents2 += [{'clue_number': 900 + i, 'direction': 'x', 'tier': 'committed', 'answer': ch}
              for i, ch in enumerate('אאאא')]  # leaves 1-down's 5th cell '.'
    ents2 += [{'clue_number': 910 + i, 'direction': 'x', 'tier': 'committed', 'answer': ch}
              for i, ch in enumerate('דדד')]
    rows2 = sweep_once(p2, ents2)
    order = [r['slot'] for r in rows2]
    r1 = next(r for r in rows2 if r['slot'] == '1-down')
    r2 = next(r for r in rows2 if r['slot'] == '2-down')
    print(f'  1-down crossings=4, margin=0: {(r1["crossings"], r1["margin"]) == (4, 0)} '
          f'(expected True), got {(r1["crossings"], r1["margin"])}')
    ok &= (r1['crossings'], r1['margin']) == (4, 0)
    print(f'  2-down crossings=3, margin=2: {(r2["crossings"], r2["margin"]) == (3, 2)} '
          f'(expected True), got {(r2["crossings"], r2["margin"])}')
    ok &= (r2['crossings'], r2['margin']) == (3, 2)
    print(f'  plain -crossings would rank 1-down first (4 > 3); margin-first ranks '
          f'2-down first instead: {order.index("2-down") < order.index("1-down")} '
          f'(expected True), got order={order}')
    ok &= order.index('2-down') < order.index('1-down')
    _LEX = saved_lex2

    print("--- oracle_worklist_eval(): structural validation -- mismatched slot sets "
          "and wrong-length answers are rejected rather than silently mismeasured ---")
    tiny_grid = ['...', '.#.', '...']  # 4 slots, each length 3 (see function docstring)
    gold_ok = {(1, 'across'): 'אבג', (1, 'down'): 'אדה',
               (2, 'down'): 'גוח', (3, 'across'): 'הזח'}
    try:
        oracle_worklist_eval(tiny_grid, {k: v for k, v in gold_ok.items() if k != (3, 'across')})
        print('  missing-slot gold_by_key did not raise: FAIL'); ok = False
    except KeyError:
        print('  missing-slot gold_by_key -> KeyError: True (expected True)')
    try:
        bad = dict(gold_ok); bad[(1, 'across')] = 'אב'  # wrong length (2, not 3)
        oracle_worklist_eval(tiny_grid, bad)
        print('  wrong-length gold answer did not raise: FAIL'); ok = False
    except ValueError:
        print('  wrong-length gold answer -> ValueError: True (expected True)')

    print("--- oracle_worklist_eval(): end-to-end on a tiny real grid (not the "
          "synthetic 1-cell-filler trick above -- this function derives slots from an "
          "actual grid_tools.slots() grid, so it needs one) -- two slots (1-across, "
          "3-across) get a DECISIVE single lexicon fit, two (1-down, 2-down) get a "
          "TIED 2-way pool at the same crossings count (2, the max possible here: each "
          "slot has exactly one single-checked cell). Every _LEX entry here is a DECOY "
          "(none equals any of the 4 gold answers) so held-out blocking (tested "
          "separately below) cannot be the explanation for what follows. OLD order "
          "(-crossings alone) cannot distinguish any of the four (all crossings==2) and "
          "falls back to input order, which does NOT put the decisive pair ahead of the "
          "tied pair; NEW order (-margin, -crossings) must ---")
    saved_lex3 = _LEX
    _LEX = {'אזג': 5, 'אבה': 1, 'אזה': 1, 'גבח': 1, 'גזח': 1, 'הבח': 5}
    result = oracle_worklist_eval(tiny_grid, gold_ok)
    print(f"  all 4 slots fire (each has exactly 1 single-checked cell, crossings=2 "
          f">= threshold 2): {result['fired'] == 4} (expected True), got {result['fired']}")
    ok &= result['fired'] == 4
    margins = {r['target']: r['margin'] for r in result['rows']}
    print(f"  decisive slots (1-across, 3-across) score margin 6 (score 5 + 1, "
          f"uncontested): {margins[(1,'across')] == 6 and margins[(3,'across')] == 6} "
          f"(expected True), got {margins[(1,'across')], margins[(3,'across')]}")
    ok &= margins[(1, 'across')] == 6 and margins[(3, 'across')] == 6
    print(f"  tied slots (1-down, 2-down) score margin 0 (two candidates tied at "
          f"score 1): {margins[(1,'down')] == 0 and margins[(2,'down')] == 0} "
          f"(expected True), got {margins[(1,'down')], margins[(2,'down')]}")
    ok &= margins[(1, 'down')] == 0 and margins[(2, 'down')] == 0
    old_rank = {r['target']: i for i, r in enumerate(sorted(result['rows'], key=lambda r: -r['crossings']))}
    new_rank = {r['target']: i for i, r in enumerate(sorted(result['rows'], key=lambda r: (-r['margin'], -r['crossings'])))}
    decisive = [(1, 'across'), (3, 'across')]
    tied = [(1, 'down'), (2, 'down')]
    old_sep = max(old_rank[k] for k in decisive) < min(old_rank[k] for k in tied)
    new_sep = max(new_rank[k] for k in decisive) < min(new_rank[k] for k in tied)
    print(f"  OLD order does NOT cleanly separate the decisive pair before the tied "
          f"pair (crossings tie at 2 for all four): {not old_sep} (expected True), "
          f"old_rank={old_rank}")
    ok &= not old_sep
    print(f"  NEW order DOES put both decisive slots ahead of both tied slots: "
          f"{new_sep} (expected True), new_rank={new_rank}")
    ok &= new_sep
    _LEX = saved_lex3

    print("--- oracle_worklist_eval(): HELD-OUT PROTECTION -- the real leak found while "
          "building this (DAILY.md 2026-12-04): lex() legitimately contains EVERY "
          "puzzle's answers at corpus priority unless lexicon.held_out_answers() has "
          "been told that date is dev/eval via a data/dataset/clues.jsonl row, which "
          "requires that puzzle's clue TEXT to have been transcribed first -- a puzzle "
          "measured by enum/gold-answer alone (this function's own normal use) never "
          "gets that row, so without a local fix every gold answer sits exposed as a "
          "free, decisive lexicon hit. Here _LEX holds ONLY the four gold answers "
          "themselves (the worst case: no decoys at all) -- if held-out protection were "
          "not applied, all 4 slots would fire with a trivially correct top_hit; with it "
          "applied, the lexicon view used for scoring has nothing left to match against "
          "any of the four patterns, so none can fire ---")
    _LEX = {'אבג': 5, 'אדה': 5, 'גוח': 5, 'הזח': 5}  # == gold_ok's own 4 answers, nothing else
    saved_lex4 = _LEX
    result2 = oracle_worklist_eval(tiny_grid, gold_ok)
    print(f"  held_out_blocked == 4 (all 4 lex entries were this puzzle's own gold "
          f"answers): {result2['held_out_blocked'] == 4} (expected True), got "
          f"{result2['held_out_blocked']}")
    ok &= result2['held_out_blocked'] == 4
    print(f"  0 slots fire (the only lexicon word matching any pattern was that "
          f"slot's own held-out gold answer): {result2['fired'] == 0} (expected True), "
          f"got {result2['fired']}")
    ok &= result2['fired'] == 0
    print(f"  0 top hits, as a direct consequence: {result2['top_hit'] == 0} "
          f"(expected True), got {result2['top_hit']}")
    ok &= result2['top_hit'] == 0
    print(f"  the module-global lex cache is restored after the call, unmodified for "
          f"any other caller: {_LEX == saved_lex4} (expected True)")
    ok &= _LEX == saved_lex4
    _LEX = saved_lex4

    print('ALL OK' if ok else 'FAILED')
    return ok

def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        sys.exit(0 if selftest() else 1)
    if len(sys.argv) > 1 and sys.argv[1] == 'oracle':
        # python3 solver/sweep.py oracle <grid.json> <answers_by_date.json> [enums.json]
        # grid.json: {'grid': [...]} (grid_tools' shape). answers_by_date.json: the
        # bootstrap/14across shape {'clues': [{'clue_number','direction','answer',...}]}.
        # enums.json (optional): {'across': [{'num','enum'}], 'down': [...]}, the same
        # shape grid_tools.py validate takes -- run that first; oracle_worklist_eval
        # raises on a length mismatch anyway, but validate's error is clearer.
        grid = json.load(open(sys.argv[2]))['grid']
        gold = json.load(open(sys.argv[3]))
        gold_by_key = {(c['clue_number'], c['direction']): norm(c['answer']) for c in gold['clues']}
        enum_by_key = {}
        if len(sys.argv) > 4:
            enums = json.load(open(sys.argv[4]))
            for d in ('across', 'down'):
                for c in enums.get(d, []):
                    enum_by_key[(c['num'], d)] = c['enum']
        result = oracle_worklist_eval(grid, gold_by_key, enum_by_key)
        summary = {k: v for k, v in result.items() if k != 'rows'}
        print(json.dumps(summary, ensure_ascii=False, indent=1))
        sys.exit(0)
    p, ents = load(sys.argv[2], sys.argv[3])
    print(json.dumps({'recrack': sweep_once(p, ents)}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
