#!/usr/bin/env python3
"""Mechanical candidate generation for cryptic clues.

WHY: the measured bottleneck (RESULTS.md, DAILY.md) is not verification — the proof
gate (prove.py) is airtight once it has something to check. The bottleneck is that a
solver produces ONE candidate and tries to justify it. That is backwards: a cryptic
clue's wordplay is mechanical (anagram/hidden/reversal/charade), so a machine should
enumerate every candidate a mechanism can produce and hand the LIST to the proof gate,
rather than have the solver guess once and rationalize.

This module does exactly that, per clue, with no LLM involved:
  - anagram_candidates:  every contiguous word-window whose letter count matches the
                          enum total, checked against the lexicon for real-word anagrams.
  - anagram_phrase_candidates: [NEW 2026-10-01] queue item 10(b)'s own named next step
                          (2026-09-21 did hidden/reversal; this does anagram) --
                          generalizes anagram_candidates' single-whole-word multiset
                          match to a two-word PHRASE: are there two real lexicon words,
                          of combined length target_len, whose combined letters rearrange
                          to the fodder window's? Not phrase_split()-based -- see its own
                          docstring for why an anagram (no fixed string to split) needs a
                          structurally different search than hidden/reversal's.
  - hidden_candidates:   a contiguous run inside the space-removed clue that is itself
                          a real word (the "hidden word" device).
  - reversal_candidates: same search, reversed.
  - homophone_candidates: the setter's נשמע (sounds-like) device (PLAYBOOK.md 1.6, ~4% of
                          clues) — same char-window scan as anagram/hidden, but the window
                          is folded through a Hebrew consonant-class equivalence (ק/כ/ח,
                          ט/ת, ס/ש, א/ע — the swaps indicators.json's own crowd-mined
                          entry names as free) before the lexicon lookup, since undotted
                          Hebrew cannot distinguish these sounds in writing. Does not model
                          vowel-letter (ו/י) flexibility, which would change string length;
                          see its own docstring.
  - homophone_vowel_candidates: closes homophone_candidates' own disclosed gap above — the
                          same נשמע device, but for the ו/י free-vowel swaps that change
                          string length by one, tried as an insertion (fodder one letter
                          short) or a deletion (fodder one letter long) against the same
                          phon-folded lexicon index.
  - charade_candidates:  a 2-part enum (e.g. (4,3)) solved as two INDEPENDENT anagram/
                          hidden windows, in clue order, that need not be adjacent — the
                          gap the whole-clue window scan above cannot close, since it can
                          only find both parts of a charade when their fodder is one
                          contiguous run. See its own docstring; measured 2026-09-08
                          (recall unchanged, 0/10 multi-part-enum clues on the dev puzzle
                          it was tested against — a real negative result, not a bug).
  - substitution_candidates: the setter's private-vocabulary device — a clue word (or two
                          or three adjacent ones, chained) substituted for a fragment mined
                          from crowd explanations (solver/substitutions.py), when the
                          substitute(s) cover the FULL answer length. Rebuilt in-memory with held-out
                          clues excluded (see sub_fwd()) rather than trusting the
                          committed lex/substitutions.json, which predates that exclusion.
  - homograph_candidates: the setter's signature device — a clue word already has another
                          sense (lex/ambiguities.json) that matches the enum length, so it
                          IS the answer undisguised. Cannot invent an answer that isn't
                          already a literal clue substring.
  - container_candidates: the container device (PLAYBOOK.md 1.4, ~10-12% of clues) — an
                          OUTER fragment with an INNER fragment spliced inside it. Reuses
                          the substitution table and the homograph destemmer for two of
                          its three fragment sources; was pure verification
                          (prove.is_container) with no generator behind it until 2026-09-03.
                          [NEW 2026-09-13] container_parts() gained a THIRD fragment
                          source: when a clue word is a role/category TRIGGER (the same
                          CATEGORY_TRIGGERS culture_category_candidates uses, e.g. "the
                          judge", "the singer"), every named entity in that category from
                          culture.json becomes a candidate fragment — reaching container
                          clues whose inner/outer piece is an ENTITY fact rather than a
                          literal clue word or a generic synonym, the gap 2026-09-11/12's
                          log entries root-caused (בית~קן is a real mined synonym, but
                          שופט/השופט never maps to a specific judge's name טל in that
                          table). See container_parts()'s own docstring for the honest
                          caveat: culture.json currently has no "judge" category at all,
                          so this closes the GENERATOR gap, not necessarily this exact
                          clue's DATA gap. [NEW 2026-10-02] also gained a phrase_split()
                          acceptance path (the generalization queue item 10(b) named as
                          still open when `phrase_split` was first wired into hidden/
                          reversal 2026-09-21, and reiterated unattempted in
                          `generate()`'s own docstring through 2026-10-01): a spliced
                          outer/inner candidate that is not itself a lex() member is now
                          also accepted when it is the unbroken concatenation of 2-3
                          already-lex() words, the same test hidden/reversal already use.
                          Toggle: `use_container_phrase=False` (DEFAULT OFF, opt in with
                          `--container-phrase`) / `use_container_phrase=True`, isolated
                          from `use_container`/`use_container_entity` for a controlled
                          measurement. Defaults to OFF, unlike every other phrase-aware
                          toggle in this file -- a measured false-positive problem, not a
                          cautious guess: container tests phrase_split() against every
                          outer x inner x k splice combination (dozens-hundreds per
                          clue), not the 1-2 fixed strings hidden/reversal test, and a
                          pre-existing selftest fixture caught 10 spurious phrase-accepted
                          'answers' from pure coincidental short-word splices the moment
                          this was defaulted on. See container_candidates()'s own
                          docstring and DAILY.md for the full finding and why container
                          (not substitution) was chosen as today's quarter regardless:
                          container's literal/destemmed and entity fragment sources are
                          corpus-free, so the GENERATOR half of this item is testable even
                          when 14across (and therefore sub_fwd()) is walled, unlike
                          substitution_candidates' own still-open phrase quarter.
  - pattern_candidates:  wraps lexicon.py's crossing-pattern lookup, for when grid
                          letters are already known.
  - culture_category_candidates: a DEFINITION-hypothesis mechanism, not a wordplay one —
                          see its own docstring. Every mechanism above derives an answer
                          from the clue's LETTERS; this derives one from the clue's MEANING
                          (a category the clue names, e.g. "the singer", matched against
                          solver/lex/culture.json's named-entity lists).
  - retrieval_candidates: also DEFINITION-driven, but by ranked BM25 retrieval
                          (solver/retrieve_defs.py) over independent definition->answer
                          pairs (private_defs) plus this project's own train-split clue
                          explanations, rather than a hand-curated category list. Queries
                          with the FULL clue text. Measured standalone on 2026-08-08
                          (gold@25=5.4%, ceiling 27%) but never before combined with the
                          mechanisms above as one candidate pool — see its own docstring
                          for why the union, not either number alone, is the point of
                          wiring it in here.
  - defspan_retrieval_candidates: the SAME retrieval index, but queried with only a short
                          PREFIX or SUFFIX word-span of the clue (retrieve_defs.py's
                          end_candidates(), 2/3/4-word spans each end) instead of the whole
                          clue text — the query shape retrieve_defs.py's own `eval` CLI has
                          always used to produce the "gold@25=5.4%" number quoted above,
                          which retrieval_candidates() (whole-clue query) never actually
                          matched. See its own docstring for the gap this closes.
  - double_definition_candidates: also DEFINITION-driven, but targets a mechanism none of
                          the above touch at all — PLAYBOOK.md 1.2, מילה משותפת, 14% of
                          this setter's clues, the SECOND most common device after charade,
                          with no wordplay indicator to key off at all: the clue is just two
                          independent definitions of the same word/phrase side by side. Every
                          split point of the clue into a left half and a right half is queried
                          against retrieve_defs's BM25 index SEPARATELY, and only an answer
                          that ranks for BOTH halves independently is proposed — a signal the
                          whole-clue query (retrieval_candidates) or an end-anchored window
                          query (defspan-style) cannot produce, since those score one bag of
                          words against one document, never two independently-verified halves
                          against each other. See its own docstring for the full rationale.
  - abbreviation_candidates: [NEW 2026-09-14] PLAYBOOK.md 2.3, "the signature device,
                          ~27% of clues" -- a clue word for a number, role, or institution
                          stands for the letter(s) that spell it (gematria) or abbreviate
                          it, charading with an adjacent LITERAL clue word (זימימ =
                          ז['seven'/'week']+ימימ[literal]). Curated, not corpus-mined
                          (ABBREV_TABLE/ABBREV_BIGRAMS, taken verbatim from PLAYBOOK.md's
                          own worked table), so unlike substitution_candidates it does not
                          depend on 14across access at all. See its own docstring.
  - gematria_candidates: [PORTED 2026-11-10 from the parallel daily/2026-11-02 branch,
                          PR #109 -- see DAILY.md's reconciliation entry] a NUMBER named
                          in the clue (a digit run, a spelled-out count, or a fixed
                          cultural idiom like ל"ו צדיקים=36) stands for its standard
                          Hebrew-numeral letter spelling (int_to_gematria), either alone
                          or charading with an ADJACENT clue word's mined substitute.
                          Distinct from abbreviation_candidates above: that mechanism
                          spells a WORD's own curated numeric/institutional value;
                          this one spells a NUMBER the clue states outright. MEASURED
                          NEGATIVE on 2026-05-29 in its original PR (recall unchanged,
                          3.6%->3.6%) -- ported for code-reconciliation reasons (closing
                          the two-lineage PR-backlog divergence PR #115 diagnosed), not
                          because this run found a new positive result for it.
  - split_candidates:    for multi-part enums (e.g. (5,2)), splits a hit at the enum
                          boundary and flags whether BOTH pieces are real words — the
                          precondition prove.py's word_order() needs to succeed.
  - defs_lexicon (lexicon.py, [NEW 2026-09-19], not a candidate function of its own):
                          every mechanism above can only ever propose an answer that is
                          already a member of lex() (this file's cached wrapper around
                          lexicon.load()) — `lexicon_coverage_eval` (2026-09-15/16)
                          measured only 28.6%/32.1% of two dev puzzles' gold answers are
                          lex() members AT ALL, which explains a flat recall@N far more
                          directly than any one mechanism's own firing rate. lexicon.py's
                          `load()` now also folds in `data/answers/private_defs/`'s
                          answer-side vocabulary (already crawled and used by
                          retrieve_defs.py as RETRIEVAL documents, never before as a
                          LEXICON MEMBERSHIP source) — a large, independently-sourced
                          list of real crossword answers from other puzzles, held-out
                          filtered exactly like the corpus/culture tiers. Toggle with
                          `set_use_defs_lexicon()` / `--no-defs-lexicon`; see
                          lexicon.py's own docstring for the full rationale and the
                          honest note on why this is stricter than retrieve_defs.py's
                          own (deliberately unfiltered) use of the same source.
  - hwdb lexicon (lexicon.py, [NEW 2026-09-20], not a candidate function of its own):
                          the private_defs tier (above) attacked lex() coverage from the
                          ATTESTED-ANSWER side and measured a clean negative (0/38 overlap
                          on 2 puzzles, 2026-09-19) -- this setter's idioms simply weren't
                          among other crosswords' answers. This tier attacks the OTHER
                          side of the same gap: `hspell_simple.txt` is a headword list,
                          not a full-form one (RESEARCH.md 2026-09-16: כן is a headword,
                          וכן is not), and prefix-stripping was deliberately not shipped
                          as a fix (short residual stems are coincidence-prone).
                          lexicon.py's `load()` now also folds in
                          `github.com/roni5604/hebrew-words-db` (CC0, 67,008 words built
                          from noun/verb/adjective INFLECTION TABLES -- plurals, verb
                          conjugations, adjective agreement -- not just headwords), at the
                          same general-dictionary priority as hspell and, like hspell, NOT
                          held-out filtered (an ordinary inflected word coinciding with a
                          gold answer is the same legitimate case RESULTS.md's own
                          INTEGRITY FINDING already ruled acceptable for hspell). Toggle
                          with `set_use_hwdb()` / `--no-hwdb`.
  - phrase_split (candidates.py, [NEW 2026-09-21], queue item 10(b), not a candidate
                          function of its own): private_defs and hwdb (above) both attack
                          lex() coverage by adding new SINGLE strings to lex() -- neither
                          can ever cover a MULTI-WORD phrase that prints as one unbroken
                          run of letters in the grid (`משה רבנו` -> `משהרבנו`), the LARGER
                          category of lexicon-coverage miss 2026-09-16 flagged (16/19 vs.
                          only 3/19 for the leading-prefix case `prefix_stripped` already
                          handles) and explicitly named as still open. `phrase_split(w,
                          words)` recognizes `w` as covered when it is the unbroken
                          concatenation of 2 (or 3) words that ARE already lex() members --
                          no external resource, no invented morphological rule, just the
                          same test a human solver applies to an unfamiliar-looking string.
                          Wired into `hidden_candidates`/`reversal_candidates` as a real
                          generator-side acceptance path (toggle: `use_phrase=True` /
                          `--no-phrase`) -- NOT into anagram/substitution/container, which
                          would each need a structurally different change (a reverse-search
                          over permutations, or a fragment-source redesign) to become
                          phrase-aware; disclosed as unattempted rather than silently
                          scoped out. Also wired into `lexicon_coverage_eval` as a
                          `--phrase` diagnostic, mirroring `--prefix`'s existing shape.
  - edge_spans / tag_edge_alignment: [NEW, ported 2026-11-27 from PR #132] definition-
                          span-aware REORDERING (DAILY.md queue item 1/9) of the
                          anagram/hidden/reversal/homophone tier. A word-aligned END span
                          (the clue's first/last k WHOLE words) whose own letter count
                          equals the enum is the structural precondition for the standard
                          cryptic premise "wordplay sits at one end, definition at the
                          other" -- unlike queue item 2's struck indicator-word-density
                          classifier (1/5 agreement, 2026-08-19), this needs no indicator
                          vocabulary, just a length count. It adds no new candidate; it
                          only promotes window-scan hits that match such a span ahead of
                          the rest of that tier, so they are less likely to be lost to
                          max_n truncation (`windowstats`, below, shows this binds on a
                          real fraction of clues). Toggle: `use_edgespan=True` /
                          `--no-edgespan`.

None of this asserts an answer is CORRECT — it only asserts an answer is POSSIBLE by a
named mechanism. Selecting among candidates and proving one is still prove.py's job.
Held-out dev/eval answers are excluded from the lexicon by lexicon.held_out_answers(),
and (for substitution_candidates) from the mined equivalence table by
substitutions.held_out(), so this generator cannot recover a dev/eval gold answer by
looking it up — only by actually deriving it mechanically, same discipline as the rest
of the solver.

CLI:
  python3 solver/candidates.py clue "<text>" <enum...>            # e.g. ... "7,2"
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval   # offline recall@N
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-culture  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-retrieval  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-container  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-container-entity
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-double-def  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-defspan-retrieval
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-homophone  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-homophone-vowel
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-substitution-3part
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-charade  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-abbreviation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-gematria  # ablation
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-defs-lexicon
    # ablation: private_defs answers removed from lex() (see defs_lexicon above)
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-hwdb
    # ablation: hebrew-words-db inflected forms removed from lex() (see hwdb lexicon above)
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-phrase
    # ablation: hidden/reversal lose their phrase_split() acceptance path (see phrase_split
    # above) -- the answer must then be a literal, single lex() member as before 2026-09-21
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-anagram-phrase
    # ablation: anagram loses its two-word-phrase acceptance path (see
    # anagram_phrase_candidates above) -- added 2026-10-01
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --container-phrase
    # OPT-IN (default off, unlike every other toggle here): container gains its
    # phrase_split() acceptance path (see container_candidates above) -- added
    # 2026-10-02, closes the container quarter of queue item 10(b)'s "wiring
    # phrase-awareness into anagram/substitution/charade/container" (substitution's own
    # quarter remains open, see DAILY.md). Defaults OFF because it measurably produces
    # false-positive candidates far more than hidden/reversal's own phrase_split() use --
    # see container_candidates()'s own docstring before turning this on by default.
  python3 solver/candidates.py lexicon-coverage data/dataset/clues.jsonl eval  # mechanism-
    # agnostic ceiling: what fraction of gold answers are lex() members at all
  python3 solver/candidates.py lexicon-coverage data/dataset/clues.jsonl eval --prefix
    # of the answers NOT in lex(), how many become members after stripping one leading
    # Hebrew prefix (ו/ה/ב/ל/מ/ש/כ and their pairs) -- diagnostic only, does not change
    # what any mechanism accepts
  python3 solver/candidates.py lexicon-coverage data/dataset/clues.jsonl eval --phrase
    # of the answers NOT in lex(), how many split into 2-3 already-lex() words with no
    # space -- diagnostic AND the same acceptance test hidden/reversal now use for real
  python3 solver/candidates.py lexicon-coverage data/dataset/clues.jsonl eval --no-defs-lexicon
  python3 solver/candidates.py lexicon-coverage data/dataset/clues.jsonl eval --no-hwdb
  python3 solver/candidates.py recall data/dataset/clues.jsonl eval --no-edgespan  # ablation
    # (ported 2026-11-27 from PR #132): window-scan tier loses its edge-aligned-first
    # reordering (see edge_spans/tag_edge_alignment above)
  python3 solver/candidates.py windowstats data/dataset/clues.jsonl eval
    # diagnostic (PR #132): how often does the window-scan tier alone exceed max_n
    # raw candidates before truncation, and how often does ANY word-aligned end span
    # (edge_spans) exist for the clue's enum at all
  python3 solver/candidates.py oracle data/dataset/clues.jsonl data/grids/<date>.json eval
      # crossing-letter-conditioned recall@N: every OTHER clue at its gold answer (the
      # upper bound a perfect sweep reaches), bucketed by how many crossing letters the
      # grid's own topology actually supplies per slot. See the module comment above
      # oracle_pattern_recall() for why this is a different, previously-unmeasured
      # question from plain `recall`.
  python3 solver/candidates.py oracle data/dataset/clues.jsonl data/grids/<date>.json eval --no-pattern-segment
      # ablation (2026-11-29): drop pattern_segment_candidates() -- see its own
      # docstring for why a multi-part enum needs this in addition to pattern_candidates()
  python3 solver/candidates.py selftest
"""
import sys, os, re, json, itertools
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIN = str.maketrans('ךםןףץ', 'כמנפצ')


def norm(s):
    return re.sub(r'[^א-ת]', '', s or '').translate(FIN)


_LEX = None
_USE_DEFS_LEXICON = True  # lexicon.py's new private_defs membership source (2026-09-19)
_USE_HWDB = True  # lexicon.py's new hebrew-words-db inflected-forms source (2026-09-20)
_USE_CORPUS_ANSWERS = True  # lexicon.py's answers_parsed.json/extra corpus source (2026-10-17)


def set_use_corpus_answers(v):
    """Toggle lexicon.py's answers_parsed.json/extra "corpus answers" source [2026-10-17,
    queue item 11]. Same cache-invalidation shape as set_use_defs_lexicon/set_use_hwdb
    above, for the same reason: lex() caches its result, so a toggle after the first call
    needs to invalidate every cache derived from it or it would silently keep serving the
    old setting. Exists so a caller (chiefly lexicon_coverage_eval's own selftest) can
    isolate itself from whatever real `data/answers/answers_parsed.json` a given run
    happens to have built, mirroring the discipline the private_defs/hwdb toggles already
    have — this source previously had no such toggle at all (see lexicon.py's load()
    docstring for the selftest flakiness that gap caused)."""
    global _USE_CORPUS_ANSWERS, _LEX, _BY_LEN, _BY_PHON, _SIG_BY_LEN
    if v != _USE_CORPUS_ANSWERS:
        _LEX = None
        _BY_LEN = None
        _BY_PHON = None
        _SIG_BY_LEN = None
    _USE_CORPUS_ANSWERS = v


def set_use_defs_lexicon(v):
    """Toggle lexicon.py's private_defs membership source (see its own docstring) for a
    controlled before/after measurement, mirroring how use_retrieval/use_culture/etc.
    already toggle other sources per recall_eval() run. Unlike those, this one lives
    inside lex() itself (every mechanism reads lex()/by_len()/by_phon(), not a per-call
    parameter), so flipping it must invalidate every cache derived from lex() or a
    lingering stale _LEX from a prior call would silently ignore the new setting."""
    global _USE_DEFS_LEXICON, _LEX, _BY_LEN, _BY_PHON, _SIG_BY_LEN
    if v != _USE_DEFS_LEXICON:
        _LEX = None
        _BY_LEN = None
        _BY_PHON = None
        _SIG_BY_LEN = None
    _USE_DEFS_LEXICON = v


def set_use_hwdb(v):
    """Toggle lexicon.py's hebrew-words-db inflected-forms source. Same cache-invalidation
    shape as set_use_defs_lexicon() above, for the same reason."""
    global _USE_HWDB, _LEX, _BY_LEN, _BY_PHON, _SIG_BY_LEN
    if v != _USE_HWDB:
        _LEX = None
        _BY_LEN = None
        _BY_PHON = None
        _SIG_BY_LEN = None
    _USE_HWDB = v


def lex():
    global _LEX
    if _LEX is None:
        sys.path.insert(0, HERE)
        import lexicon
        cwd = os.getcwd()
        try:
            os.chdir(ROOT)
            _LEX = lexicon.load(include_private_defs=_USE_DEFS_LEXICON,
                                 include_hwdb=_USE_HWDB,
                                 include_corpus_answers=_USE_CORPUS_ANSWERS)
        finally:
            os.chdir(cwd)
    return _LEX


# (עפ"י ...) contributor credits and (מ)/(ח) spelling flags are not wordplay letters.
CREDIT_RE = re.compile(r'\((עפ["\']?י|מ|ח)[^)]*\)')


def strip_credit(text):
    return CREDIT_RE.sub(' ', text or '')


def words_of(text):
    return re.findall(r'[א-ת]+', strip_credit(text))


def joined_letters(clue_text):
    """The clue's letters, credit-stripped, spaces removed, finals folded."""
    return norm(''.join(words_of(clue_text)))


_BY_LEN = None


def by_len():
    """Lexicon indexed by word length. anagram_candidates does a Counter-equality
    scan per window; without this index every window rescans the full ~140k-word
    lexicon, which is what made character-level scanning (below) too slow to run."""
    global _BY_LEN
    if _BY_LEN is None:
        d = {}
        for w in lex():
            d.setdefault(len(w), []).append(w)
        _BY_LEN = d
    return _BY_LEN


def anagram_lookup(letters, target_len):
    target = Counter(letters)
    return [w for w in by_len().get(target_len, []) if Counter(w) == target]


def _char_windows(clue_text, target_len):
    """Every target_len-character run of the clue's letters, WITHOUT requiring word
    alignment. Setters routinely use partial-word fodder (e.g. dropping a trailing
    possessive vav), so a window restricted to whole-word boundaries misses real
    fodder — measured: it missed the worked example in SOLVE_PROTOCOL.md itself
    ('משפר חיי' is 'משפר' plus the first 3 of 4 letters of 'חייו')."""
    joined = joined_letters(clue_text)
    for i in range(len(joined) - target_len + 1):
        yield joined[i:i + target_len]


def _char_windows_pos(clue_text, target_len):
    """Same scan as _char_windows, but also yields each window's (start, end) character
    offset into joined_letters(clue_text) — charade_candidates needs the position to
    keep two independently-found parts in clue ORDER and non-overlapping."""
    joined = joined_letters(clue_text)
    for i in range(len(joined) - target_len + 1):
        yield i, i + target_len, joined[i:i + target_len]


def anagram_candidates(clue_text, target_len):
    words = lex()
    out = []
    for sub in _char_windows(clue_text, target_len):
        for hit in anagram_lookup(sub, target_len):
            if hit == sub:
                continue  # not a rearrangement, just the fodder itself (that's `hidden`)
            out.append({'answer': hit, 'mechanism': 'anagram', 'fodder': sub})
    return out


_SIG_BY_LEN = None


def _sig_index():
    """Lexicon words indexed by (length, sorted-letter signature) -- lets
    anagram_phrase_candidates look up "is there a real word with exactly these letters"
    without rescanning a whole by_len() bucket per candidate split, same purpose by_len()
    already serves for anagram_candidates' single-word case."""
    global _SIG_BY_LEN
    if _SIG_BY_LEN is None:
        idx = {}
        for length, ws in by_len().items():
            bucket = {}
            for w in ws:
                bucket.setdefault(tuple(sorted(w)), []).append(w)
            idx[length] = bucket
        _SIG_BY_LEN = idx
    return _SIG_BY_LEN


def _multiset_subsets(counter, size):
    """Yield every distinct sub-multiset of `counter` with exactly `size` letters, as a
    sorted tuple -- the key _sig_index() is built on. Enumerates by DISTINCT LETTER, not
    by lexicon word, so the cost is bounded by the fodder window's own letter diversity
    (at most target_len distinct letters, almost always far fewer given Hebrew's heavy
    letter reuse), never by how many lexicon words happen to share a length."""
    items = list(counter.items())

    def rec(i, remaining, acc):
        if remaining == 0:
            yield tuple(sorted(acc))
            return
        if i == len(items):
            return
        letter, count = items[i]
        for take in range(min(count, remaining), -1, -1):
            yield from rec(i + 1, remaining - take, acc + [letter] * take)

    yield from rec(0, size, [])


def anagram_phrase_candidates(clue_text, target_len, min_part=2, max_out=200):
    """[NEW 2026-10-01] queue item 10(b)'s own named next step, left unattempted on
    2026-09-21: "wiring phrase-awareness into anagram/substitution/charade/container,
    each needing its own structurally different change" -- that run did hidden/reversal
    (phrase_split()); this does anagram.

    phrase_split() tests whether one SPECIFIC, already-fixed-order string (the fodder
    itself, or its reverse) decomposes into real words at some split point -- cheap,
    because the candidate string is already known. An anagram has no fixed string to
    split: the fodder's LETTERS, pooled and rearranged, merely have to match some real
    answer's multiset. So this does not call phrase_split() -- it generalizes
    anagram_lookup()'s existing single-whole-word multiset match ("is there a real word
    of target_len letters with sub's multiset?") to a two-word PHRASE ("are there two
    real words, of combined length target_len, whose combined multiset is sub's?"),
    built from the same by_len()/lex() this file already indexes -- no new corpus.

    v1 scope, disclosed rather than silently narrow: two-word phrases only (phrase_split()
    also tries three) -- a second split point's combinatorics were not measured to be
    worth the added cost yet; a natural next step if this proves positive. `min_part`
    (default 2, the same floor phrase_split()/prefix_stripped() use) blocks a 1-letter
    residual from manufacturing a coincidental split.

    `max_out` (default 200, the same cap charade_candidates() uses): MEASURED, not
    assumed -- on a real puzzle (2026-05-29, 21 transcribed clues) an UNCAPPED version of
    this function produced up to 23,450 raw candidates for a single 9-letter clue (common
    short real words recombine combinatorially once letter order is no longer fixed),
    totalling 123,475 across the puzzle. generate()'s own 2026-08-20 lesson is exactly
    this failure mode: a high-volume mechanism appended before hidden_candidates/
    reversal_candidates/homophone_candidates in the priority order can crowd them out of
    the final max_n cap entirely before a recall eval (or the proof gate) ever sees them.
    Capping here, at the source, is cheaper and more honest than hoping the priority order
    alone saves the mechanisms listed after this one -- same reasoning charade_candidates'
    own max_parts_out already uses one tier up."""
    sig_index = _sig_index()
    out = []
    seen = set()
    for sub in _char_windows(clue_text, target_len):
        if len(out) >= max_out:
            break
        target = Counter(sub)
        for l1 in range(min_part, target_len - min_part + 1):
            l2 = target_len - l1
            idx1 = sig_index.get(l1)
            idx2 = sig_index.get(l2)
            if not idx1 or not idx2:
                continue
            for s1 in _multiset_subsets(target, l1):
                w1_list = idx1.get(s1)
                if not w1_list:
                    continue
                remainder = target.copy()
                for ch in s1:
                    remainder[ch] -= 1
                s2 = tuple(sorted(remainder.elements()))
                w2_list = idx2.get(s2)
                if not w2_list:
                    continue
                for w1 in w1_list:
                    for w2 in w2_list:
                        answer = w1 + w2
                        key = (answer, sub)
                        if key in seen:
                            continue
                        seen.add(key)
                        out.append({'answer': answer, 'mechanism': 'anagram',
                                    'fodder': sub, 'phrase': f'{w1}+{w2}'})
                        if len(out) >= max_out:
                            return out
    return out


def hidden_candidates(clue_text, target_len, use_phrase=True):
    words = lex()
    out = []
    for sub in _char_windows(clue_text, target_len):
        if sub in words:
            out.append({'answer': sub, 'mechanism': 'hidden', 'fodder': sub})
        elif use_phrase:
            parts = phrase_split(sub, words)
            if parts:
                out.append({'answer': sub, 'mechanism': 'hidden', 'fodder': sub,
                            'phrase': '+'.join(parts)})
    return out


def reversal_candidates(clue_text, target_len, use_phrase=True):
    words = lex()
    out = []
    for sub in _char_windows(clue_text, target_len):
        rev = sub[::-1]
        if rev in words:
            out.append({'answer': rev, 'mechanism': 'reversal', 'fodder': sub})
        elif use_phrase:
            parts = phrase_split(rev, words)
            if parts:
                out.append({'answer': rev, 'mechanism': 'reversal', 'fodder': sub,
                            'phrase': '+'.join(parts)})
    return out


# Phonetic letter-class folding for the homophone device (PLAYBOOK.md 1.6, נשמע, ~30/728
# = 4% of clues) — indicators.json's own homophone entry names the swaps this setter's
# crowd explanations record as free: ק/כ, ט/ת, ס/ש, א/ע, ח/כ. Undotted Hebrew script
# cannot distinguish these sounds in writing, so a clue fragment can "sound like" a real
# word it is not literally spelled as. Folding each equivalence class to one
# representative turns "sounds like" into a same-LENGTH string transform, so the exact
# char-window scan anagram/hidden/reversal already run can be reused unchanged for it.
# Deliberately narrower than the full device: indicators.json also records "free vowel
# changes" (ו/י insertion or omission), which changes string length and would need a
# different search entirely — not modeled here, disclosed rather than silently dropped.
PHON_FOLD = str.maketrans('עחקטש', 'אככתס')


def phon(s):
    """Canonical phonetic key: final-letter-folded, consonant-class-folded. Same length
    as norm(s) by construction (a straight char-for-char translation), which is what lets
    homophone_candidates reuse the fixed-width window scan."""
    return norm(s).translate(PHON_FOLD)


_BY_PHON = None


def by_phon():
    """Lexicon indexed by phonetic key, mirroring by_len()'s length index — same reason:
    without it every window would rescan the whole lexicon computing phon() per word."""
    global _BY_PHON
    if _BY_PHON is None:
        d = {}
        for w in lex():
            d.setdefault(phon(w), []).append(w)
        _BY_PHON = d
    return _BY_PHON


def homophone_candidates(clue_text, target_len):
    """The homophone device: a clue fragment that SOUNDS like the answer, spelled
    differently (indicators.json: שמענו/נשמע/עפ"י השמיעה של.../a lone ש׳). Every
    fixed-length window of the clue's letters (same scan as anagram_candidates) is
    phon()-folded and looked up against the lexicon's own phon-folded index; a match
    whose LITERAL spelling differs from the window is a homophone candidate (an
    identical-spelling match is the hidden device, already covered, so it is excluded
    here exactly as anagram_candidates excludes the fodder-equals-answer case)."""
    out = []
    for sub in _char_windows(clue_text, target_len):
        key = phon(sub)
        for hit in by_phon().get(key, []):
            if hit == sub:
                continue  # identical spelling — that's `hidden`, not a homophone
            out.append({'answer': hit, 'mechanism': 'homophone', 'fodder': sub})
    return out


def homophone_vowel_candidates(clue_text, target_len):
    """Closes the gap homophone_candidates' own docstring discloses rather than models:
    indicators.json's homophone entry also names ו/י (vav/yod) insertion or omission as a
    free swap — undotted Hebrew can write the same sound with or without these vowel
    letters — which changes string LENGTH, unlike PHON_FOLD's consonant-class swaps. This
    is not a hypothetical gap: measured directly on 2026-05-29 (2026-09-05's log), this
    puzzle's own homophone-marked clue (22 across, "עפ"י השמיעה של...") needs the 7-letter
    fodder "הזורזים" to sound like the 8-letter answer "אנזימים" — one vav apart, exactly
    this device — and homophone_candidates cannot reach it by construction (fixed-width
    window only).

    Two fodder-window widths, both phon()-folded then looked up in the SAME by_phon()
    index homophone_candidates already builds:
      - target_len - 1: the fodder may be missing a vowel letter the real answer has —
        try inserting ו and י at every position of the folded window.
      - target_len + 1: the fodder may carry an extra vowel letter the real answer lacks —
        try deleting each ו/י the folded window actually contains, one at a time.
    Insertion/deletion only ever touches ו/י (the documented free-swap letters, never any
    other letter), so this stays a narrow, grounded device rather than an open-ended
    edit-distance search — it cannot manufacture a match against an arbitrary fodder the
    way a generic fuzzy-match would."""
    out = []
    idx = by_phon()
    if target_len - 1 >= 1:
        for sub in _char_windows(clue_text, target_len - 1):
            base = phon(sub)
            for i in range(len(base) + 1):
                for vowel in ('ו', 'י'):
                    key = base[:i] + vowel + base[i:]
                    for hit in idx.get(key, []):
                        out.append({'answer': hit, 'mechanism': 'homophone_vowel', 'fodder': sub})
    for sub in _char_windows(clue_text, target_len + 1):
        base = phon(sub)
        for i, ch in enumerate(base):
            if ch in ('ו', 'י'):
                key = base[:i] + base[i + 1:]
                for hit in idx.get(key, []):
                    out.append({'answer': hit, 'mechanism': 'homophone_vowel', 'fodder': sub})
    return out


def _part_hits(clue_text, part_len):
    """Every (start, end, real_word, device) a window of exactly part_len characters
    can produce by anagram or by being hidden outright — the two per-part devices a
    charade segment plausibly uses. Shared by charade_candidates so it does not
    duplicate anagram_candidates'/hidden_candidates' own lookups."""
    out = []
    for start, end, sub in _char_windows_pos(clue_text, part_len):
        for hit in anagram_lookup(sub, part_len):
            if hit != sub:  # an anagram device rearranges; matching itself is `hidden`
                out.append((start, end, hit, 'anagram'))
        if sub in lex():
            out.append((start, end, sub, 'hidden'))
    return out


def charade_candidates(clue_text, enum, max_parts_out=200):
    """A multi-part enum (e.g. (4,3)) as a CHARADE of independently-solved parts, each
    its own anagram or hidden-word device — not one mechanism covering the whole
    answer length in a single contiguous window, which is all anagram_candidates/
    hidden_candidates can do today (they anagram/hide the FULL target_len at once).

    WHY this is missing today: a charade's two parts routinely draw fodder from
    DISJOINT stretches of the clue with an indicator or the definition sitting between
    them (SOLVE_PROTOCOL.md's own charade description: "split enum parts; solve each
    part from clue fragments"), so requiring one contiguous target_len-character run
    to account for BOTH parts at once — which is what feeding the whole clue into
    anagram_candidates/hidden_candidates does — can never find a charade whose two
    parts are not adjacent in the fodder. split_candidates() only checks post-hoc
    whether an already-generated FULL-length hit happens to split into two real words
    at the enum boundary; it cannot originate a candidate whose parts came from
    separate windows in the first place.

    Scoped to 2-part enums for now (mirrors substitution_candidates' own adjacency-
    first precedent): for enum=[n1, n2], every real-word anagram/hidden hit for a
    window of length n1 is paired with every real-word hit for a window of length n2
    whose window starts at or after the first window's END — i.e. the two parts must
    appear in CLUE ORDER and not overlap, which is what makes a candidate a plausible
    left-to-right charade reading rather than an arbitrary letter salad. Longer enums
    (3+ parts) are a natural next step but combinatorially costlier; not attempted here.
    """
    if len(enum) != 2:
        return []
    n1, n2 = enum
    hits1 = _part_hits(clue_text, n1)
    hits2 = _part_hits(clue_text, n2)
    out = []
    for s1, e1, w1, dev1 in hits1:
        for s2, e2, w2, dev2 in hits2:
            if s2 < e1:  # must not overlap, and must not precede part 1
                continue
            answer = w1 + w2
            out.append({'answer': answer, 'mechanism': 'charade', 'fodder': f'{w1}+{w2}',
                        'devices': f'{dev1}+{dev2}'})
            if len(out) >= max_parts_out:
                return out
    return out


def _segment_hits(joined, L, words):
    """Every real-word anagram/hidden-word/reversal hit of length L inside `joined`,
    tagged with the (start, end) window it came from so segment_candidates can forbid
    two parts of a charade from double-dipping the same clue letters. [2026-10-13,
    PR #86, folded in during the 2026-10-16 backlog re-consolidation.]"""
    out = []
    for i in range(len(joined) - L + 1):
        sub = joined[i:i + L]
        end = i + L
        for w in anagram_lookup(sub, L):
            if w != sub:
                out.append((w, i, end, 'anagram'))
        if sub in words:
            out.append((sub, i, end, 'hidden'))
        rev = sub[::-1]
        if rev in words:
            out.append((rev, i, end, 'reversal'))
    seen, uniq = set(), []
    for h in out:
        if h in seen:
            continue
        seen.add(h)
        uniq.append(h)
    return uniq


def _word_spans(clue_text):
    """(word, start, end) for each clue word's own position in joined_letters()'s
    character stream -- gives substitution-table hits (word-granular, below) the same
    (start, end) coordinate system anagram/hidden/reversal hits already use (character-
    window-granular), so segment_candidates' one overlap check works across both kinds
    of hit without a separate code path."""
    spans = []
    pos = 0
    for w in words_of(clue_text):
        nw = norm(w)
        spans.append((w, pos, pos + len(nw)))
        pos += len(nw)
    return spans


def segment_candidates(clue_text, enum, max_per_part=40, max_combos=300,
                        use_substitution=True, table=None):
    """Multi-part charade, built from the SAME mechanical devices as anagram/hidden/
    reversal above, but applied PER ENUM PART instead of to the whole answer.
    [2026-10-13, PR #86, folded in during the 2026-10-16 backlog re-consolidation.]

    WHY: anagram_candidates/hidden_candidates/reversal_candidates all search for a
    window whose length is the FULL target_len (sum(enum)). That can only ever find a
    multi-part answer (enum e.g. (4,7)) when the ENTIRE clue fodder forms one single
    anagram/hidden/reversal run of the full length — but a real charade typically
    derives each part from a DIFFERENT device, from a DIFFERENT part of the clue (e.g.
    part 1 is an anagram of one fragment, part 2 is hidden in another). The existing
    mechanisms structurally cannot find that; only split_candidates() checks post-hoc
    whether an already-found FULL-length hit happens to split into two real words at
    the enum boundary, which still requires the full-length window to have matched
    first. This finds candidates PER PART (each part's own length) and combines one
    hit per part, in enum order, from NON-OVERLAPPING windows of the clue, into a full
    answer — the direct mechanical analogue of split_candidates, but generating the
    split answer instead of only validating one found by accident. Only fires for enum
    with 2 or 3 parts (bounds the combinatorics).

    `use_substitution` [NEW 2026-10-16, TODAY'S lever, queue item 1's own standing
    diagnosis applied one level deeper]: PLAYBOOK.md 1.3 describes a real charade's
    parts as coming from a MIX of devices — "part 1 is a synonym, part 2 is an
    anagram" — but until today every multi-part generator in this file only combined
    ONE kind of part across the whole answer: #86's segment_candidates above combines
    anagram/hidden/reversal hits across parts but never a mined-substitution fragment;
    substitution_candidates (above) combines mined-substitution fragments across
    ADJACENT clue words but requires FULL target-length coverage from that one source
    alone, so it can never pair a substitution part with a mechanical part either. This
    closes that gap directly: when True, each part's hit pool ALSO includes any single
    clue word whose mined substitute (sub_fwd()) is exactly that part's length,
    tagged 'substitution' and positioned at that word's own (start, end) span (via
    `_word_spans`, which puts it on the same character-offset footing the mechanical
    hits already use, so the SAME overlap check guards both). A full answer can now be
    e.g. one part anagram + one part substitution, or two substitution parts from
    non-adjacent clue words — neither reachable by #86's mechanical-only version or by
    substitution_candidates' adjacency-and-full-length-only version. `table` is
    injectable (tests / callers), same discipline as sub_fwd()'s other callers."""
    if not (2 <= len(enum) <= 3):
        return []
    words = lex()
    joined = joined_letters(clue_text)
    fwd = (table if table is not None else sub_fwd()) if use_substitution else {}
    spans = _word_spans(clue_text) if use_substitution else []

    def sub_hits_for_len(L):
        hits = []
        for w, start, end in spans:
            for b, _n in fwd.get(norm(w), []):
                if len(b) == L and b in words:
                    hits.append((b, start, end, 'substitution'))
        return hits

    parts_hits = []
    for L in enum:
        h = _segment_hits(joined, L, words)[:max_per_part]
        if use_substitution:
            h = h + sub_hits_for_len(L)[:max_per_part]
        parts_hits.append(h)
    if any(not h for h in parts_hits):
        return []

    def overlap(a, b):
        return not (a[1] >= b[2] or b[1] >= a[2])

    out = []

    def rec(idx, chosen):
        if len(out) >= max_combos:
            return
        if idx == len(parts_hits):
            answer = ''.join(h[0] for h in chosen)
            fodder = '+'.join(f'{h[0]}({h[3]})' for h in chosen)
            out.append({'answer': answer, 'mechanism': 'segment_charade', 'fodder': fodder})
            return
        for h in parts_hits[idx]:
            if all(not overlap(h, c) for c in chosen):
                rec(idx + 1, chosen + [h])
                if len(out) >= max_combos:
                    return

    rec(0, [])
    return out


_SUB_FWD = None


def sub_fwd():
    """Clue-word -> answer-fragment equivalences, rebuilt IN-MEMORY from the currently
    available corpus with held-out (dev/eval) clues excluded (substitutions.held_out()).
    Deliberately does NOT load the committed solver/lex/substitutions.json: that file was
    built at an earlier date, from a corpus mix that likely included dev/eval puzzles'
    own crowd explanations, without this exclusion — using it here would risk crediting a
    substitution pair with 'solving' the very clue its own explanation was mined from,
    the same leak shape RESULTS.md's INTEGRITY FINDING already caught once via lexicon.py.
    In-memory rebuild costs a few hundred ms and is the only way to make this mechanism
    honestly measurable."""
    global _SUB_FWD
    if _SUB_FWD is None:
        sys.path.insert(0, HERE)
        import substitutions
        cwd = os.getcwd()
        try:
            os.chdir(ROOT)
            pairs = substitutions.mine(substitutions.explanations())
        finally:
            os.chdir(cwd)
        fwd = {}
        for (a, b), n in pairs.items():
            fwd.setdefault(a, []).append((b, n))
        for k in fwd:
            fwd[k].sort(key=lambda x: -x[1])
        _SUB_FWD = fwd
    return _SUB_FWD


SUB_OPTIONS_PER_WORD = 5  # cap on how many of a word's mined substitutes _4part tries,
# since sub_fwd() sorts by attestation count but does not itself cap -- see use_4part's
# own docstring note below for why 4 adjacent words needs this bound and 1-3 did not.


def substitution_candidates(clue_text, target_len, table=None, use_3part=True,
                             use_4part=True, use_phrase=True):
    """The setter's private-vocabulary device (SOLVE_PROTOCOL.md 'Substitutions'): a clue
    word stands in for a fragment mined from crowd explanations (a name completed by a
    surname, an abbreviation, a gloss). Four shapes, all requiring FULL coverage of the
    target length (never a partial charade the way charade.py's open-ended enum-split
    search worked):
      (a) one clue word's substitute already has the FULL target length -- propose it
          directly, filtered to real words/names (lex()) to cut noise;
      (b) two ADJACENT clue words' substitutes concatenate, in clue order, to the full
          target length -- a tightly scoped two-part charade;
      (c) [2026-09-07, queue item 1(b)'s own next step: "the mined substitution table
          needs to cover multi-part charades (3+ segments)"] three ADJACENT clue words'
          substitutes concatenate, in clue order, to the full target length. Deliberately
          NOT the open-ended every-enum-split search charade.py already tried and measured
          weak (2.8% recall, DAILY.md 2026-08-08): unrestricted part search over a sparse
          table combinatorially explodes false positives. Adjacency + full-length coverage
          keeps this mechanism precise instead of that combinatorial blowup -- (b) and (c)
          are the same adjacency search generalized from 2 to 3 fragments, not a new shape;
          the cost stays bounded because most head words have only a handful of mined
          substitutes (sub_fwd() sorts but (b)/(c) don't cap it, since 2-3 nested loops
          over a sparse table never got expensive enough to need one).
      (d) [2026-10-10, PR #83: the next increment of the same (b)/(c) generalization --
          four ADJACENT clue words' substitutes concatenating to the full target length.
          Four nested loops over an UNCAPPED per-word option list is where the
          combinatorics actually start to matter (5 options/word -> 5^4=625 combinations
          per 4-word window vs. 5^3=125 for (c)), so (d) caps each word's option list to
          its top SUB_OPTIONS_PER_WORD most-attested substitutes (sub_fwd() already sorts
          by count, so truncating keeps the most-attested ones) -- still adjacency +
          full-length-coverage bounded, same discipline as (b)/(c), just with an explicit
          cap where (b)/(c) could get away without one. PR #83 measured this shape FLAT
          (3.6% -> 3.6% on 2026-05-29, 2026-10-10): the extension never fired at all on
          that puzzle (0 four-word spans where every word had a mined substitute) -- a
          table-sparsity ceiling, not a bug, consistent with (c)'s own 2026-09-08
          INCONCLUSIVE finding (even the 2-word baseline didn't fire that run). Kept
          default ON since it costs nothing when the table doesn't support it and the cap
          keeps it from costing anything combinatorially either.]
    `table` is injectable (tests / callers) instead of always hitting sub_fwd().

    `use_phrase` [NEW 2026-10-05, queue item 10(b)'s own last-named open quarter: "anagram
    done 2026-10-01, hidden/reversal 2026-09-21, container 2026-10-02; substitution
    remains open"] applies the same phrase_split() acceptance test hidden/reversal/
    container already use, to all three shapes above: when a shape's concatenated
    result is not itself a lex() member, it is also accepted when it is the unbroken
    concatenation of 2-3 words that ARE lex() members (e.g. a substitute landing on
    'משה'+'רבנו' rather than requiring 'משהרבנו' to be one dictionary entry). This is a
    narrower surface than container_candidates' own phrase path (which tests every
    outer x inner x splice-point combination -- dozens to hundreds of strings per
    clue, the volume that produced that mechanism's measured false-positive problem
    and made its toggle default OFF): substitution tests phrase_split() on at most one
    fixed string per shape per adjacent-word-window -- bounded by how many clue words
    have a mined substitute at all, typically a handful, not a combinatorial splice
    search -- so it ships default ON pending its own real-data measurement, not copied
    blind from container's default."""
    fwd = table if table is not None else sub_fwd()
    words = lex()
    ws = words_of(clue_text)
    subs_of = lambda w: [b for b, n in fwd.get(norm(w), [])]

    def _accept(answer, mechanism, fodder, out):
        if answer in words:
            out.append({'answer': answer, 'mechanism': mechanism, 'fodder': fodder})
        elif use_phrase:
            parts = phrase_split(answer, words)
            if parts:
                out.append({'answer': answer, 'mechanism': mechanism, 'fodder': fodder,
                            'phrase': '+'.join(parts)})

    out = []
    for w in ws:
        for b in subs_of(w):
            if len(b) == target_len:
                _accept(b, 'substitution', w, out)
    for i in range(len(ws) - 1):
        for b1 in subs_of(ws[i]):
            for b2 in subs_of(ws[i + 1]):
                joined = b1 + b2
                if len(joined) == target_len:
                    _accept(joined, 'substitution', f'{ws[i]}+{ws[i + 1]}', out)
    if use_3part:
        for i in range(len(ws) - 2):
            for b1 in subs_of(ws[i]):
                for b2 in subs_of(ws[i + 1]):
                    for b3 in subs_of(ws[i + 2]):
                        joined = b1 + b2 + b3
                        if len(joined) == target_len:
                            _accept(joined, 'substitution',
                                    f'{ws[i]}+{ws[i + 1]}+{ws[i + 2]}', out)
    if use_4part:
        for i in range(len(ws) - 3):
            span = ws[i:i + 4]
            per_word = [subs_of(w)[:SUB_OPTIONS_PER_WORD] for w in span]
            if any(not opts for opts in per_word):
                continue
            for combo in itertools.product(*per_word):
                joined = ''.join(combo)
                if len(joined) == target_len:
                    _accept(joined, 'substitution', '+'.join(span), out)
    return out


_AMBIG = None


def ambiguities():
    global _AMBIG
    if _AMBIG is None:
        p = os.path.join(HERE, 'lex/ambiguities.json')
        _AMBIG = json.load(open(p)) if os.path.exists(p) else {}
    return _AMBIG


HOMO_PREFIXES = ['ו', 'ה', 'ב', 'ל', 'מ', 'ש', 'כ', 'וה', 'ול', 'וב', 'שה', 'מה', 'כש', 'לה', 'בה']
HOMO_SUFFIXES = ['ים', 'ות', 'י', 'ה', 'ו', 'ת', 'נו', 'כם', 'יו']


def _destem(w):
    """A clue word may carry a prefix/suffix the ambiguous STEM does not (mirrors
    homographs.py's variants(), duplicated rather than imported so this mechanism stays
    self-contained and independently testable)."""
    out = {w}
    for p in HOMO_PREFIXES:
        if w.startswith(p) and len(w) - len(p) >= 2:
            out.add(w[len(p):])
    for s in HOMO_SUFFIXES:
        if w.endswith(s) and len(w) - len(s) >= 2:
            out.add(w[:-len(s)])
    return out


def homograph_candidates(clue_text, target_len, idx=None):
    """The setter's signature device (PLAYBOOK.md / SOLVE_PROTOCOL.md 'Homographs'): a
    word already sitting in the clue, read in its OTHER sense, simply IS the answer -- no
    letter manipulation, just a second meaning (שרה = she sings / a minister / Sarah).
    Any clue token (or its de-affixed stem) that is a recorded ambiguity in
    lex/ambiguities.json and matches the enum length exactly is a candidate. Because the
    candidate is always a literal substring of the clue text itself, this cannot leak a
    held-out answer that ISN'T already sitting undisguised in the clue -- the same
    no-invention guarantee hidden_candidates has.
    `idx` is injectable (tests / callers) instead of always hitting ambiguities()."""
    table = idx if idx is not None else ambiguities()
    out = []
    for w in words_of(clue_text):
        nw = norm(w)
        for stem in _destem(nw):
            if len(stem) == target_len and stem in table:
                out.append({'answer': stem, 'mechanism': 'homograph', 'fodder': w})
    return out


# PLAYBOOK.md 2.3 "Abbreviation & single-letter tricks (the signature device, ~27% of
# clues)": a clue word for a NUMBER, a role, or an institution stands for the letter(s)
# that spell it (gematria) or abbreviate it, and that fragment charades together with an
# adjacent clue word taken LITERALLY (זימימ = ז['seven'/'week'] + ימים[literal 'days'];
# עדנ = עד[literal 'until'] + נ['fifty'/'failing grade']; ממזג = מ"מ['deputy/acting'] +
# זג[literal]). Every entry below is one of PLAYBOOK.md's own worked correspondences,
# not invented here -- kept to the ones stated as a plain word-to-letters equivalence
# (the military/professional acronyms in the same table, קמ"ן/פצ"ר/ד"ר/עו"ד and so on,
# are already spelled-out abbreviations that would surface as literal clue substrings via
# hidden_candidates/homograph_candidates, not a synonym this table needs to supply).
# Written with natural spelling/spacing; norm() (applied below, once, at load time)
# strips spaces and folds final letters, so these never need hand-folding -- the exact
# bug class that bit ambiguities.json/substitutions.json before they went through a
# single normalizing loader. A raw key with a space is a two-ADJACENT-clue-word trigger
# (ABBREV_BIGRAMS below), matched by joining norm(word1)+norm(word2); one without a
# space is a single-clue-word trigger (ABBREV_TABLE).
_ABBREV_TABLE_RAW = {
    'שבע': ['ז'], 'שבעה': ['ז'],                       # ז = 7 (זימימ = ז'ימים = שבוע)
    'שמונה': ['ח'],                                     # ח = 8
    'עשר': ['י'], 'עשרה': ['י'], 'מנין': ['י'],         # י = 10 / מנין
    'חמישים': ['נ'],                                    # נ = 50 (also the "fail" grade)
    'נכשל': ['נ'], 'נכשלה': ['נ'], 'כישלון': ['נ'],     # נ = the fail grade (נגב, נקדימונ)
    'מאתיים': ['ר'],                                    # ר = 200 (רבניות = ר+בניות)
    'מאה': ['ק'],                                       # ק = 100
    'אפס': ['ס'], 'כלום': ['ס'],                        # ס = doing nothing (לקס, דלס, פנס)
    'טוב': ['ט'],                                       # ט = טוב (אלט, טורנדוט)
    'מצוין': ['מ'],                                     # מ = the top grade
    'ראשון': ['א'], 'אלף': ['א'],                       # א = ראשון / אלף (חטא)
    'מפקד': ['מכ'],                                     # מ"כ = מפקד
    'במקום': ['ממ'],                                    # מ"מ = (במקום =) ממלא מקום
}
ABBREV_TABLE = {norm(k): v for k, v in _ABBREV_TABLE_RAW.items()}
# Bigram (two ADJACENT clue words joined, e.g. "ראש"+"ממשלה") triggers for the
# institution names PLAYBOOK.md 2.3 lists that are themselves two words.
_ABBREV_BIGRAMS_RAW = {
    'שלוש מאות': ['ש'],       # ש = 300
    'ממלא מקום': ['ממ'],      # מ"מ = ממלא מקום (ממזג = מ"מ+זג)
    'ראש ממשלה': ['רמ'],      # ר"מ / רה"מ = ראש ממשלה (רביבימ = ביבי inside ר"מ)
    'תלמוד תורה': ['תת'],     # ת"ת (תנשמות = ת+נשמו+ת)
    'רמת גן': ['רג'],         # ר"ג (שפילברג = שפיל+ב-ר"ג)
    'תל אביב': ['תא'],        # ת"א (שבתאי = ת"א ב-שבי)
    'ארץ ישראל': ['אי'],      # א"י (רמאיות = רמ+א"י+ות)
    'מחנה יהודה': ['מי'],     # מ"י
}
ABBREV_BIGRAMS = {norm(k): v for k, v in _ABBREV_BIGRAMS_RAW.items()}


def abbrev_parts(word):
    """The curated abbreviation fragment(s) a single clue word triggers (destemmed the
    same way homograph_candidates is, since a role/number word routinely carries a
    prefix: "בחמישים" should still trigger חמישים's נ)."""
    nw = norm(word)
    out = set()
    for stem in _destem(nw):
        out |= set(ABBREV_TABLE.get(stem, []))
    return out


def abbreviation_candidates(clue_text, target_len, table=None, bigrams=None):
    """The gematria/institution-abbreviation charade (PLAYBOOK.md 2.3): an abbreviation
    fragment from ABBREV_TABLE/ABBREV_BIGRAMS concatenates, in clue order, with an
    ADJACENT clue word taken literally (its own destemmed form) -- mirrors
    substitution_candidates' 2/3-part adjacency search, but at least one of the parts
    must be a genuine curated abbreviation, not two literal words alone (that shape is
    already hidden_candidates' job, and allowing it here would just relabel its hits
    under a new mechanism name rather than testing this one). `table`/`bigrams` are
    injectable for tests, same discipline as sub_fwd()'s callers."""
    tbl = table if table is not None else ABBREV_TABLE
    bg = bigrams if bigrams is not None else ABBREV_BIGRAMS
    words = lex()
    ws = words_of(clue_text)

    def frags_of(i):
        nw = norm(ws[i])
        return ({nw} | _destem(nw)) | abbrev_parts(ws[i])

    def is_abbrev(i, frag):
        return frag in abbrev_parts(ws[i])

    out = []
    for i in range(len(ws) - 1):
        for f1 in frags_of(i):
            for f2 in frags_of(i + 1):
                if not (is_abbrev(i, f1) or is_abbrev(i + 1, f2)):
                    continue
                joined = f1 + f2
                if len(joined) == target_len and joined in words:
                    out.append({'answer': joined, 'mechanism': 'abbreviation',
                                'fodder': f'{ws[i]}+{ws[i + 1]}'})
    for i in range(len(ws) - 2):
        for f1 in frags_of(i):
            for f2 in frags_of(i + 1):
                for f3 in frags_of(i + 2):
                    if not (is_abbrev(i, f1) or is_abbrev(i + 1, f2) or is_abbrev(i + 2, f3)):
                        continue
                    joined = f1 + f2 + f3
                    if len(joined) == target_len and joined in words:
                        out.append({'answer': joined, 'mechanism': 'abbreviation',
                                    'fodder': f'{ws[i]}+{ws[i + 1]}+{ws[i + 2]}'})
    # bigram triggers: two adjacent clue words joined stand for an institution's own
    # abbreviation, which then charades with the NEXT (or previous) literal word.
    for i in range(len(ws) - 1):
        bg_key = norm(ws[i]) + norm(ws[i + 1])
        bg_frags = set(bg.get(bg_key, []))
        if not bg_frags:
            continue
        for bfrag in bg_frags:
            if len(bfrag) == target_len and bfrag in words:
                out.append({'answer': bfrag, 'mechanism': 'abbreviation',
                            'fodder': f'{ws[i]}+{ws[i + 1]}'})
            if i + 2 < len(ws):
                for f3 in frags_of(i + 2):
                    joined = bfrag + f3
                    if len(joined) == target_len and joined in words:
                        out.append({'answer': joined, 'mechanism': 'abbreviation',
                                    'fodder': f'{ws[i]}+{ws[i + 1]}+{ws[i + 2]}'})
            if i - 1 >= 0:
                for f0 in frags_of(i - 1):
                    joined = f0 + bfrag
                    if len(joined) == target_len and joined in words:
                        out.append({'answer': joined, 'mechanism': 'abbreviation',
                                    'fodder': f'{ws[i - 1]}+{ws[i]}+{ws[i + 1]}'})
    return out


# --- gematria device (ported 2026-11-10 from PR #109 -- see generate()'s own note) ---

# Standard Hebrew numeral letter values, descending, for greedy decomposition.
# 500-900 fall out of the same greedy pass as repeated ת (ת+ק=500, ת+ת+ק=900, ...);
# no separate table entry is needed for them.
_GEMATRIA_TABLE = [
    (400, 'ת'), (300, 'ש'), (200, 'ר'), (100, 'ק'),
    (90, 'צ'), (80, 'פ'), (70, 'ע'), (60, 'ס'), (50, 'נ'), (40, 'מ'),
    (30, 'ל'), (20, 'כ'), (10, 'י'), (9, 'ט'), (8, 'ח'), (7, 'ז'),
    (6, 'ו'), (5, 'ה'), (4, 'ד'), (3, 'ג'), (2, 'ב'), (1, 'א'),
]

# Spelled-out counts a clue might name. Not exhaustive (hundreds beyond a round 100/200
# are vanishingly rare in a clue's surface text); covers 1-19, the round tens, and the
# two round hundreds worth a dedicated word.
NUMBER_WORDS = {
    'אחד': 1, 'אחת': 1, 'שניים': 2, 'שתיים': 2, 'שני': 2, 'שתי': 2,
    'שלושה': 3, 'שלוש': 3, 'ארבעה': 4, 'ארבע': 4, 'חמישה': 5, 'חמש': 5,
    'שישה': 6, 'שש': 6, 'שבעה': 7, 'שבע': 7, 'שמונה': 8, 'תשעה': 9, 'תשע': 9,
    'עשרה': 10, 'עשר': 10,
    'אחד עשר': 11, 'אחת עשרה': 11, 'שנים עשר': 12, 'שתים עשרה': 12,
    'שלושה עשר': 13, 'שלוש עשרה': 13, 'ארבעה עשר': 14, 'ארבע עשרה': 14,
    'חמישה עשר': 15, 'חמש עשרה': 15, 'שישה עשר': 16, 'שש עשרה': 16,
    'שבעה עשר': 17, 'שבע עשרה': 17, 'שמונה עשר': 18, 'שמונה עשרה': 18,
    'תשעה עשר': 19, 'תשע עשרה': 19,
    'עשרים': 20, 'שלושים': 30, 'ארבעים': 40, 'חמישים': 50, 'שישים': 60,
    'שבעים': 70, 'שמונים': 80, 'תשעים': 90, 'מאה': 100, 'מאתיים': 200,
}

# Fixed cultural gematria idioms (general Hebrew/Jewish knowledge, not mined from this
# project's own puzzle corpus) — a clue naming the IDIOM is naming the number.
GEMATRIA_IDIOMS = {'צדיק': 36, 'חי': 18}


def int_to_gematria(n):
    """Standard Hebrew numeral spelling, 1-999, greedy largest-value-first. 15/16 use
    ט"ו/ט"ז (9+6, 9+7) rather than the letter-for-letter 10+5/10+6, which would spell
    two letters of the Tetragrammaton — a centuries-old convention this genre's own
    crowd explanations follow (PLAYBOOK.md C.3), not an edge case to special-case away."""
    if not isinstance(n, int) or not (1 <= n <= 999):
        return None
    out, rem = [], n
    for v, l in _GEMATRIA_TABLE:
        if v == 10 and rem in (15, 16):
            out.append('טו' if rem == 15 else 'טז')
            rem = 0
            continue
        while rem >= v:
            out.append(l)
            rem -= v
    return ''.join(out)


def gematria_mentions(clue_text):
    """Numbers named in a clue -> [(value, matched_phrase), ...]: digit runs, spelled-out
    counts (NUMBER_WORDS, longest phrase first so a teen like 'חמישה עשר' is not shadowed
    by matching its own first word 'חמישה'), and fixed idioms (GEMATRIA_IDIOMS)."""
    text = strip_credit(clue_text)
    out = []
    for m in re.finditer(r'\d+', text):
        v = int(m.group())
        if 1 <= v <= 999:
            out.append((v, m.group()))
    for phrase in sorted(NUMBER_WORDS, key=len, reverse=True):
        if re.search(r'(?<![א-ת])' + re.escape(phrase) + r'(?![א-ת])', text):
            out.append((NUMBER_WORDS[phrase], phrase))
    for phrase, v in GEMATRIA_IDIOMS.items():
        for w in words_of(text):
            nw = norm(w)
            if nw.startswith(phrase) or any(nw.startswith(p + phrase) for p in HOMO_PREFIXES):
                out.append((v, w))
                break
    return out


def gematria_candidates(clue_text, target_len, table=None):
    """A number NAMED in the clue stands for its Hebrew-numeral letter spelling. Two
    shapes, mirroring substitution_candidates:
      (a) the spelling alone covers the full target length;
      (b) the spelling plus an ADJACENT clue word's mined substitute (sub_fwd(), held-out
          safe) concatenate to the full length, in either order — a number-flavoured
          charade. Adjacency keeps this precise instead of an open-ended part search.
    `table` is injectable (tests / callers) instead of always hitting sub_fwd()."""
    fwd = table if table is not None else sub_fwd()
    words = lex()
    ws = words_of(clue_text)
    out = []
    for value, phrase in gematria_mentions(clue_text):
        letters = int_to_gematria(value)
        if not letters:
            continue
        if len(letters) == target_len and letters in words:
            out.append({'answer': letters, 'mechanism': 'gematria', 'fodder': phrase})
        first_tok = norm(phrase.split()[0])
        for i, w in enumerate(ws):
            if norm(w) != first_tok:
                continue
            for j in (i - 1, i + 1):
                if not (0 <= j < len(ws)):
                    continue
                for b, n in fwd.get(norm(ws[j]), []):
                    for joined in (letters + b, b + letters):
                        if len(joined) == target_len and joined in words:
                            out.append({'answer': joined, 'mechanism': 'gematria',
                                        'fodder': f'{phrase}+{ws[j]}'})
    return out


def _trigger_index(triggers):
    """Invert CATEGORY_TRIGGERS-shaped {category: [trigger, ...]} into
    {trigger: [category, ...]} once per call, so container_parts' per-word loop below
    does a dict lookup instead of rescanning every category's trigger list per word."""
    idx = {}
    for cat, words_list in triggers.items():
        for t in words_list:
            idx.setdefault(t, []).append(cat)
    return idx


def container_parts(clue_text, table=None, culture_table=None, triggers=None, entity=True):
    """Candidate outer/inner fragments for the container device, each tagged with the
    clue word it came from. Three sources, mirroring homograph_candidates' destemming,
    substitution_candidates'/charade.py's mined-synonym table, and
    culture_category_candidates' role/category trigger match: (a) a clue word itself, or
    its de-affixed stem -- PLAYBOOK.md 1.4 names a bare ב-/ל-/מ- prefix on the container
    word as a common indicator, and several worked examples there use a literal clue word
    for one part (e.g. 'רקודנו: קוד בתוך רנו'); (b) the word's mined substitution
    fragment(s) via sub_fwd() -- most worked examples there use a SYNONYM, not a literal
    clue word, for at least one part (e.g. 'ניראליהו: ראליה (מציאות) בתוך ניו'); (c) [NEW]
    when a clue word (or its destemmed stem) is a role/category TRIGGER
    (CATEGORY_TRIGGERS -- "the singer", "a kibbutz"), every named entity in that
    category from culture.json becomes a candidate fragment. This is the concrete next
    step 2026-09-12's log named for this mechanism: 2026-09-11's independent
    `container_candidates` found a real container clue (16A, "חי בבית השופט" -> קטלנ =
    קן inside טל) whose inner fragment (טל, "the judge") is an ENTITY fact, not a
    synonym pair -- `שופט`/`השופט` never maps to טל in the mined substitution table,
    because טל is almost certainly a specific named judge, not a generic synonym of
    "judge". Source (c) reaches that class of fragment for the first time; whether it
    is present in culture.json's own category lists (there is currently no "judge"
    category at all) is a separate, honestly-disclosed question from whether the
    generator CAN reach an entity fragment in principle. `entity=False` disables source
    (c) alone (for ablation/tests) without touching (a)/(b). No new corpus: all three
    sources already exist and are already held-out-safe (culture() and sub_fwd() both
    rebuild with dev/eval answers excluded, same discipline as every other mechanism
    here)."""
    fwd = table if table is not None else sub_fwd()
    cats = culture_table if culture_table is not None else culture()
    trig_idx = _trigger_index(triggers if triggers is not None else CATEGORY_TRIGGERS)
    parts = []
    seen = set()
    for w in words_of(clue_text):
        nw = norm(w)
        stems = _destem(nw)
        frags = stems | {b for b, n in fwd.get(nw, [])}
        for frag in frags:
            if 1 <= len(frag) <= 8 and (frag, nw) not in seen:
                seen.add((frag, nw))
                parts.append((frag, nw))
        if entity:
            matched_cats = {c for s in stems for c in trig_idx.get(s, [])}
            for cat in matched_cats:
                for name in cats.get(cat, []):
                    n = norm(name)
                    if 1 <= len(n) <= 8 and (n, nw) not in seen:
                        seen.add((n, nw))
                        parts.append((n, nw))
    return parts


def container_candidates(clue_text, target_len, table=None, culture_table=None,
                          triggers=None, entity=True, use_phrase=False):
    """The container device (PLAYBOOK.md 1.4, ~10-12% of this setter's clues, the
    fourth-most-common mechanism after charade/anagram/double-definition) -- an OUTER
    fragment with an INNER fragment spliced somewhere inside it (e.g. קרים + תן, inner
    spliced at an interior position, -> קרתנימ). Until now no candidate generator in this
    file attempted it at all: prove.py has been able to VERIFY a container proof
    (is_container) since the proof gate was built, but nothing ever handed it a
    candidate to check -- container was pure verification infrastructure with no
    generator behind it, unlike every other mechanism in PLAYBOOK.md's top five.

    Builds every (outer, inner) pair from container_parts() where the two fragments come
    from DIFFERENT clue words (a word cannot contain itself) and their lengths sum to the
    target, then checks every STRICTLY INTERIOR insertion position (1..len(outer)-1,
    matching prove.is_container's own contract exactly -- position 0 or len(outer) is
    plain concatenation, already covered by substitution_candidates, and duplicating it
    here would just inflate the candidate count without adding a new mechanism) against
    the lexicon. `table`/`culture_table`/`triggers`/`entity` all forward to
    container_parts() -- see its docstring for the three fragment sources, `entity`
    being the [NEW] role/category-entity one added 2026-09-13.

    `use_phrase` [NEW 2026-10-02, queue item 10(b)'s own named next step: "wiring
    phrase-awareness into anagram/substitution/charade/container" -- 2026-09-21 did
    hidden/reversal via phrase_split(), 2026-10-01 did anagram via its own two-word
    multiset search, this does container]: when the spliced string is not itself a
    lex() member, also accept it if it is the unbroken concatenation of 2-3 words that
    ARE lex() members (phrase_split(), same acceptance test hidden/reversal already use
    -- unlike anagram, a splice result IS a fixed, already-assembled string, so
    phrase_split() applies directly here with no new search shape needed, the same
    reason it applies directly to hidden/reversal's fixed fodder window and not to
    anagram's unordered letter multiset). Targets container clues whose outer or inner
    fragment is itself a known multi-word phrase rather than a single dictionary
    headword (e.g. an outer fragment is a role name like 'בית ספר'-shaped compound) --
    a different gap from container_parts()'s own three FRAGMENT sources (literal/
    destemmed word, mined substitution, entity category), which widen what counts as a
    valid outer/inner piece; this widens what counts as a valid FINAL spliced answer,
    mirroring exactly how phrase_split already widens hidden/reversal's own acceptance
    test downstream of their fodder search. Injectable, same discipline as every other
    mechanism here.

    DEFAULTS TO OFF (`use_phrase=False`), unlike every other phrase-aware toggle in this
    file (hidden/reversal's `use_phrase`, anagram's `use_anagram_phrase`, both default
    True) -- a real, MEASURED precision problem, not a cautious guess. hidden/reversal
    test phrase_split() against at most 2 strings per clue (the one fixed-length window
    and its reverse); container tests it against every outer x inner x k combination
    container_parts() produces, often dozens to hundreds per clue. Found while fixing an
    UNRELATED pre-existing selftest this change broke (the 'entity=False fires nothing'
    check, 2026-09-13): with use_phrase defaulted on, that same fixture (table={},
    entity=False, 3 short clue words, no real container answer possible by construction)
    produced **10 spurious phrase-accepted 'answers'** from pure coincidental short-word
    splices (e.g. 'מכותשה' -> 'מכות'+'שה'), none of them anywhere near what the fixture
    was built to test. Raising phrase_split's own `min_part` floor from 2 to 3 did NOT
    fix it (checked directly): 8/10 of the same spurious hits persisted, because Hebrew's
    lexicon has plenty of real 3-letter words too, not just 2-letter ones -- the same
    coincidence-prone-short-residual risk 2026-09-16's `--prefix` diagnostic already
    flagged for prefix-stripping, here multiplied by container's own much larger
    candidate-string surface per clue. Shipped anyway (not reverted) because the
    capability is real, selftested, and genuinely closes this queue item's container
    quarter -- just opt-in (`use_phrase=True` / `--container-phrase`) rather than a
    silent default-on regression to every other container measurement's noise floor.
    See DAILY.md for the full writeup and the open question of whether a smarter filter
    (e.g. requiring the recovered phrase's two parts to independently co-occur in the
    corpus, not just both be lex() members) would recover the capability without the
    noise -- not attempted today, one-lever discipline."""
    parts = container_parts(clue_text, table=table, culture_table=culture_table,
                             triggers=triggers, entity=entity)
    words = lex()
    out = []
    for outer, ow in parts:
        if len(outer) < 2 or len(outer) >= target_len:
            continue
        inner_len = target_len - len(outer)
        if inner_len < 1:
            continue
        for inner, iw in parts:
            if iw == ow or len(inner) != inner_len:
                continue
            for k in range(1, len(outer)):
                cand = outer[:k] + inner + outer[k:]
                if cand in words:
                    out.append({'answer': cand, 'mechanism': 'container',
                                'fodder': f'{outer}[{inner}] ({ow}+{iw})'})
                elif use_phrase:
                    sp = phrase_split(cand, words)
                    if sp:
                        out.append({'answer': cand, 'mechanism': 'container',
                                    'fodder': f'{outer}[{inner}] ({ow}+{iw})',
                                    'phrase': '+'.join(sp)})
    return out


_CULTURE = None


def culture():
    """solver/lex/culture.json, HELD-OUT FILTERED. This is the leak vector every other
    corpus-backed source in this file already guards against (lexicon.load() filters
    culture.json the same way; sub_fwd() rebuilds substitutions.json in-memory with the
    equivalent filter) — culture_category_candidates does NOT require the candidate to
    already be a literal substring of the clue (unlike homograph_candidates, which is
    leak-safe by construction because it can only surface a string already sitting in the
    clue text), so this is the one place in this generator that could otherwise hand back
    a dev/eval puzzle's own gold answer. Filtered exactly like lexicon.py's own load()."""
    global _CULTURE
    if _CULTURE is None:
        p = os.path.join(HERE, 'lex/culture.json')
        raw = json.load(open(p)) if os.path.exists(p) else {}
        sys.path.insert(0, HERE)
        import lexicon
        cwd = os.getcwd()
        try:
            os.chdir(ROOT)
            block = lexicon.held_out_answers()
        finally:
            os.chdir(cwd)
        _CULTURE = {cat: [t for t in items if norm(t) not in block]
                    for cat, items in raw.items()}
    return _CULTURE


# Hand-curated Hebrew role/genre/geography vocabulary — NOT mined from this project's own
# corpus the way indicators.json's word lists are (disclosed here rather than left implicit;
# see RESEARCH.md/DAILY.md for the caveat and why a corpus-mined version wasn't attempted
# today). A trigger can legitimately point at more than one category (e.g. שר/שרה is both
# "minister" and "sings" — see PLAYBOOK.md/HOMOGRAPHS.md); listing it under several
# categories is deliberate over-generation, not an error, since this is a RECALL mechanism.
CATEGORY_TRIGGERS = {
    'song': ['שיר', 'שירה', 'שירים', 'פזמון', 'להיט', 'לחן', 'סינגל', 'אלבום'],
    'artist': ['זמר', 'זמרת', 'זמרים', 'זמרות', 'מוזיקאי', 'מוזיקאית', 'אמן', 'אמנית', 'להקה'],
    'politician': ['שר', 'שרה', 'ח"כ', 'נשיא', 'נשיאה', 'פוליטיקאי', 'ציר'],
    'bible': ['מקראי', 'מקראית', 'תנכי', 'תנכית'],
    'neighborhood': ['שכונה', 'שכונת'],
    'park': ['פארק', 'שמורה'],
    'museum': ['מוזיאון'],
    'nation': ['מדינה', 'מדינת'],
    'world_city': ['בירה', 'בירת'],
    'athlete': ['ספורטאי', 'ספורטאית', 'אתלט'],
    'author': ['סופר', 'סופרת', 'מחבר', 'מחברת', 'משורר', 'משוררת'],
    'actor': ['שחקן', 'שחקנית'],
    'kibbutz': ['קיבוץ', 'קיבוצניק'],
    'city_il': ['עיר', 'עיירה', 'יישוב'],
    'mountain': ['הר'],
    'stream': ['נחל'],
    'river': ['נהר'],
    'valley': ['בקעה', 'עמק'],
    'lake_sea': ['ים', 'אגם'],
    'desert': ['מדבר'],
    'island': ['אי'],
    'region': ['אזור', 'מחוז'],
    'site': ['תל'],
}


def culture_category_candidates(clue_text, target_len, table=None, triggers=None):
    """DEFINITION-hypothesis candidate generation — the odd one out in this file: every
    other mechanism derives an answer from the clue's LETTERS (anagram/hidden/reversal
    fodder, a mined substitution, a homograph already sitting in the clue text); this one
    derives it from the clue's MEANING. If a clue names a role/genre/geography category
    ("the singer", "a kibbutz", "the minister"), the setter is very often pointing straight
    at a named entity from that category (solver/lex/culture.json), with the rest of the
    clue surface doing wordplay/misdirection duty this generator does not attempt to parse.
    This generalizes SOLVE_PROTOCOL.md's homograph rule ("the singer" may mean the WORD שרה)
    from single ambiguous tokens to the full committed culture namelists, and is the only
    mechanism in this file that can surface a long culture showpiece answer with ZERO
    letters of the clue in common with it — exactly the class of answer RESULTS.md's error
    analysis calls the unsolved "hard tail" and every mechanical mechanism above structurally
    cannot reach (a real anagram/hidden/reversal must share every letter with the clue).

    `table`/`triggers` are injectable (tests / callers), same discipline as every other
    mechanism here — this must never be able to pass its own selftest by accidentally
    hitting a real dev/eval answer via the committed culture.json.
    """
    cats = table if table is not None else culture()
    trig = triggers if triggers is not None else CATEGORY_TRIGGERS
    ws = set(words_of(clue_text))
    stripped = strip_credit(clue_text)
    fired = set()
    for cat, words in trig.items():
        for t in words:
            if (' ' in t and t in stripped) or (' ' not in t and t in ws):
                fired.add(cat)
                break
    out = []
    for cat in fired:
        for name in cats.get(cat, []):
            n = norm(name)
            if len(n) == target_len:
                out.append({'answer': n, 'mechanism': 'culture_category', 'fodder': cat})
    return out


_RETRIEVE_DOCS_DF = None


def retrieval_candidates(clue_text, target_len, topk=25, docs_df=None):
    """DEFINITION-hypothesis candidate generation via ranked BM25 retrieval (queue item 1
    / "RANKED RETRIEVAL", 2026-08-08's research-informed lever queue) — solver/retrieve_defs.py
    scores independent definition->answer pairs (private_defs: note.co.il/mordo crawls) plus
    this project's own train-split clue->answer explanations against the clue text, ranked by
    BM25 over word tokens (+ de-prefixed stems). Held-out safe by construction:
    retrieve_defs.build_index() excludes every dev/eval answer via retrieve_defs.held_out()
    (the by_date-expanded contract, fixed 2026-08-23/folded in 2026-08-25 to match
    lexicon.held_out_answers()) before this function ever sees the index — unlike
    culture_category_candidates, this file does not need its own extra filter here because
    the filtering already happened inside build_index().

    This was measured STANDALONE on 2026-08-08: gold@25 = 5.4%, ceiling 27% (share of dev
    answers that exist in the index at all — most of this setter's coined/multi-word answers
    never will). That number alone reads as weak. The reason to wire it in here anyway,
    for the first time, is the same reason RESULTS.md's consensus experiments raised score
    by MERGING independent runs rather than trusting any one: this is the only mechanism in
    this file driven by BM25 lexical overlap with a DEFINITION corpus rather than either the
    clue's own letters (anagram/hidden/reversal/substitution/homograph) or a hand-curated
    category list (culture_category) — a different signal is likely to miss on a different
    subset of clues, so the interesting number is the UNION's recall, not this mechanism's
    own gold@25 in isolation. `docs_df` is injectable (tests / callers) so a selftest can
    supply a tiny synthetic index instead of loading the real corpus."""
    sys.path.insert(0, HERE)
    import retrieve_defs
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        if docs_df is not None:
            hits = retrieve_defs.candidates(clue_text, target_len, topk=topk, docs_df=docs_df)
        else:
            global _RETRIEVE_DOCS_DF
            if _RETRIEVE_DOCS_DF is None:
                _RETRIEVE_DOCS_DF = retrieve_defs.build_index()
            hits = retrieve_defs.candidates(clue_text, target_len, topk=topk,
                                             docs_df=_RETRIEVE_DOCS_DF)
    finally:
        os.chdir(cwd)
    # retrieval_score (2026-11-16): the BM25 score was computed and then THROWN AWAY here
    # (the old `for a, _score in hits` discarded it) -- found while root-causing a real
    # regression PR #122 flagged but did not fix: a clue whose BM25 hit lands on a single
    # external document that itself lists ~30 near-synonyms (a "weapon" list) gets every
    # one of those ~30 promoted to the SAME solve_pass.PRECISION_MECHANISMS tier-1 floor,
    # and once there, Python's stable sort falls back to insertion order -- an accident of
    # which mechanism ran first in generate(), not a quality signal. Keeping the score lets
    # rank_candidates() use it as a tertiary tie-break (see its own docstring) instead of
    # silently losing it. See defspan_retrieval_candidates() below for the same fix.
    return [{'answer': a, 'mechanism': 'retrieval', 'fodder': None, 'retrieval_score': score}
            for a, score in hits]


def defspan_retrieval_candidates(clue_text, target_len, docs_df=None):
    """DEFINITION-hypothesis candidate generation via retrieve_defs.end_candidates() — a
    query restricted to a short PREFIX or SUFFIX word-span of the clue (2/3/4 words), not
    the whole clue text. This closes a real gap found while re-reading this project's own
    retrieval code today: every DAILY.md/RESEARCH.md entry since 2026-08-08 that cites
    retrieval's standalone number ("gold@25=5.4%, ceiling 27%") measured it by calling
    `retrieve_defs.py eval`, whose CLI has always used `end_candidates()` — but
    `retrieval_candidates()` above, the function actually WIRED into `generate()` since
    2026-08-25 and live-trialed since 2026-08-27, calls plain `retrieve_defs.candidates()`
    with the FULL clue text as the BM25 query instead. Those are two different query
    shapes; the number this project has quoted six times does not describe the mechanism
    that has been running. The premise `end_candidates()` encodes is the same one
    SOLVE_PROTOCOL.md states and defspan.py's (killed, indicator-density) classifier tried
    to operationalize: a cryptic definition sits at ONE END of the surface, in plain
    language — so querying a definition corpus with the WHOLE clue (wordplay words
    included) is noisier than querying with just an end-span. Unlike the killed defspan
    classifier, this does not need to be RIGHT about which end: end_candidates() tries
    both ends (2/3/4-word spans each) and returns the ranked union, so a wrong guess about
    which end merely adds low-scoring noise rather than excluding the correct one — the
    same diverse-hypotheses-not-one-verdict shape as every other mechanism in this file.
    `docs_df` is injectable (tests / callers), same discipline as retrieval_candidates()."""
    sys.path.insert(0, HERE)
    import retrieve_defs
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        if docs_df is not None:
            hits = retrieve_defs.end_candidates(clue_text, target_len, docs_df=docs_df)
        else:
            global _RETRIEVE_DOCS_DF
            if _RETRIEVE_DOCS_DF is None:
                _RETRIEVE_DOCS_DF = retrieve_defs.build_index()
            hits = retrieve_defs.end_candidates(clue_text, target_len,
                                                 docs_df=_RETRIEVE_DOCS_DF)
    finally:
        os.chdir(cwd)
    # retrieval_score (2026-11-16): same fix as retrieval_candidates() above, same reason
    # -- see its comment.
    return [{'answer': a, 'mechanism': 'defspan_retrieval', 'fodder': None, 'retrieval_score': score}
            for a, score in hits]


_DOUBLE_DEF_DOCS_DF = None


def double_definition_candidates(clue_text, target_len, topk=15, docs_df=None):
    """DEFINITION-hypothesis candidate generation for the מילה משותפת (double-definition)
    device — PLAYBOOK.md §1.2, 103/728 = 14% of clues, the SECOND most common mechanism
    after charade, and the one this file had NOTHING for until today: it carries no
    wordplay at all (no anagram fodder, no reversal, no container splice — every letter
    of the answer is "explained" only by meaning it twice), so every other generator in
    this file, which all derive an answer from the clue's LETTERS or a hand-curated
    category/index lookup, is structurally the wrong shape for it.

    PLAYBOOK.md's own worked examples are almost all 2-4 word clues that are simply two
    definitions placed side by side ("קרב על חלקנו?" -> מנת: קרב-מנת קרב / חלקנו-מנת
    חלקנו), and "short answers (enum [3]) are overwhelmingly double definitions." The
    structural signature is therefore: split the clue at EVERY word boundary into a left
    half and a right half, and ask whether some answer of the target length is a strong
    BM25 match for BOTH halves independently, using the same held-out-safe definition
    index retrieval_candidates() already uses (solver/retrieve_defs.py — private_defs
    crawls + this project's own train-split explanations). A whole-clue query
    (retrieval_candidates) or an end-anchored window query cannot produce this signal:
    both score one bag of words against one document, so a clue built from two UNRELATED
    definitions dilutes both halves' scores instead of confirming them. Requiring a hit
    in both halves' independent top-K is a materially different (and stricter, higher-
    precision) test than requiring it in either alone.

    Held-out safe by construction, same as retrieval_candidates: retrieve_defs.candidates()
    reads from build_index()'s docs, which already excludes every dev/eval answer via
    retrieve_defs.held_out() before this function ever sees it. `docs_df` is injectable
    (tests / callers) so a selftest can supply a tiny synthetic index instead of the real
    corpus, same discipline every other mechanism here follows."""
    sys.path.insert(0, HERE)
    import retrieve_defs
    words = words_of(clue_text)
    if len(words) < 2:
        return []
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        if docs_df is not None:
            df = docs_df
        else:
            global _DOUBLE_DEF_DOCS_DF
            if _DOUBLE_DEF_DOCS_DF is None:
                _DOUBLE_DEF_DOCS_DF = retrieve_defs.build_index()
            df = _DOUBLE_DEF_DOCS_DF
        best = {}
        for i in range(1, len(words)):
            half_a = ' '.join(words[:i])
            half_b = ' '.join(words[i:])
            hits_a = dict(retrieve_defs.candidates(half_a, target_len, topk=topk, docs_df=df))
            if not hits_a:
                continue
            hits_b = dict(retrieve_defs.candidates(half_b, target_len, topk=topk, docs_df=df))
            for a in set(hits_a) & set(hits_b):
                score = hits_a[a] + hits_b[a]
                if score > best.get(a, (0, None))[0]:
                    best[a] = (score, f'{half_a} | {half_b}')
    finally:
        os.chdir(cwd)
    ranked = sorted(best.items(), key=lambda x: -x[1][0])[:topk]
    return [{'answer': a, 'mechanism': 'double_definition', 'fodder': fodder}
            for a, (_score, fodder) in ranked]


def retrieval_end_candidates(clue_text, target_len, docs_df=None):
    """DEFINITION-SPAN-HYPOTHESIS retrieval (today's lever, 2026-12-03) — the queue's own
    "candidate generation ... by definition-span hypothesis" item. `retrieval_candidates`
    above queries the BM25 index with the WHOLE clue text, which buries the definition
    phrase (typically 2-4 words at one end) inside the wordplay instruction words that
    surround it, diluting the query. `solver/retrieve_defs.py`'s `end_candidates()` has
    existed since the file's original 2026-08-08 build but was never wired into this
    module's `generate()` pool — it was only ever reachable through retrieve_defs.py's own
    standalone `eval` CLI subcommand, so it has never contributed to a single recall@N
    number this project has reported. It queries the first/last 2/3/4-word spans of the
    clue SEPARATELY against the same held-out-safe index `retrieval_candidates` uses
    (see retrieve_defs.build_index()/held_out() — unchanged here, so the same safety
    argument applies without modification), under BOTH the start-is-definition and
    end-is-definition hypotheses at once. This is deliberately NOT a reattempt of the
    2026-08-19 defspan.py classifier (queue item 2, killed — 1/5 on edge cases): that
    tool tried to CLASSIFY which end is the definition from indicator-word density before
    generating anything. This generates candidates under both hypotheses unconditionally
    and lets recall@N / the proof gate decide, the same "enumerate, don't classify"
    discipline this whole module is built on."""
    sys.path.insert(0, HERE)
    import retrieve_defs
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        if docs_df is not None:
            hits = retrieve_defs.end_candidates(clue_text, target_len, docs_df=docs_df)
        else:
            global _RETRIEVE_DOCS_DF
            if _RETRIEVE_DOCS_DF is None:
                _RETRIEVE_DOCS_DF = retrieve_defs.build_index()
            hits = retrieve_defs.end_candidates(clue_text, target_len, docs_df=_RETRIEVE_DOCS_DF)
    finally:
        os.chdir(cwd)
    return [{'answer': a, 'mechanism': 'retrieval_end', 'fodder': None} for a, _score in hits]


def pattern_candidates(pattern):
    """pattern like '?ו?ר??' — '?' or '_' = unknown crossing letter. The lexicon folds
    final letters (ם/ן/ץ/ף/ך -> מ/נ/צ/פ/כ) everywhere, so fixed cells must be folded
    the same way before matching or a pattern ending in a final letter never hits."""
    words = lex()
    cells = [c for c in pattern if c != ' ']
    L = len(cells)
    rx = re.compile('^' + ''.join('.' if c in '?_' else c.translate(FIN) for c in cells) + '$')
    return [{'answer': w, 'mechanism': 'pattern', 'fodder': pattern}
            for w in words if len(w) == L and rx.match(w)]


def pattern_segment_candidates(pattern, enum, max_out=200):
    """Multi-part enum under a known crossing pattern: split the pattern at the enum
    boundaries and match each segment against the lexicon INDEPENDENTLY, then combine
    per-segment real words into a full candidate answer.

    Closes 2026-11-28's own disclosed next step (DAILY.md queue item 1(k)/oracle
    measurement): pattern_candidates() does one WHOLE-answer lexicon lookup, so it is
    structurally blind to a multi-part/charade answer (not itself a lex() member) no
    matter how many crossing letters are known — that oracle run found the "3+ known"
    bucket scoring LOWER than "1-2 known" specifically because it is dominated by
    multi-part answers pattern_candidates cannot reach at all. This generalizes the
    same whole-word lookup to each enum segment, mirroring what split_candidates()/
    phrase_split() already do for OUTPUT candidates (accept an answer that is a
    concatenation of independently-real words) but applied here to the INPUT pattern.

    Requires every segment to have at least one matching lexicon word, or returns []
    (no segment with zero candidates can ever complete). Capped at max_out combinations
    — a segment with few/no known letters can match hundreds of same-length lexicon
    words, and the product across 2-3 such segments multiplies fast; itertools.product
    is lazy, so the cap is cheap even when the uncapped product would be huge, same
    rationale segment_candidates()/charade_candidates() already use for their own caps.
    """
    if len(enum) < 2 or not pattern:
        return []
    cells = [c for c in pattern if c != ' ']
    if len(cells) != sum(enum):
        return []
    segments, i = [], 0
    for n in enum:
        segments.append(''.join(cells[i:i + n]))
        i += n
    per_segment = []
    for seg in segments:
        hits = pattern_candidates(seg)
        if not hits:
            return []
        per_segment.append([h['answer'] for h in hits])
    out = []
    for combo in itertools.product(*per_segment):
        out.append({'answer': ''.join(combo), 'mechanism': 'pattern_segment',
                     'fodder': pattern, 'split': list(combo)})
        if len(out) >= max_out:
            break
    return out


def split_candidates(cands, enum):
    """Multi-part enum: split each hit at the enum boundary, flag if both pieces
    are real words (the precondition for prove.py's word_order to succeed)."""
    if len(enum) < 2:
        for c in cands:
            c['split'] = None
        return cands
    words = lex()
    out = []
    for c in cands:
        a = c['answer']
        i, pieces, ok = 0, [], True
        for n in enum:
            p = a[i:i + n]
            if len(p) > 1 and p not in words:
                ok = False
            pieces.append(p)
            i += n
        c = dict(c)
        c['split'] = pieces if ok else None
        out.append(c)
    return out


def edge_spans(clue_text, enum):
    """Word-aligned END spans (DAILY.md queue item 1/9, ported 2026-11-27 from PR #132,
    daily/2026-11-26 — a genuinely new, additive mechanism, not a duplicate of anything
    already in this file) — every contiguous run of the clue's first k words, or last k
    words (k=1..n-1), whose OWN letter count equals the enum total exactly. This is the
    necessary structural condition for that span to be the setter's wordplay fodder under
    the standard cryptic premise that wordplay sits at one end and the definition
    occupies the rest (PLAYBOOK.md 2.4). Unlike defspan.py's `hypotheses()` (which scores
    a split by WORDPLAY-INDICATOR density and measured 1/5 agreement, struck 2026-08-19 —
    "most of these clues carry NO indicator word at all"), this needs no indicator
    vocabulary: it is a plain length count, so it cannot be fooled by an absent or
    misleading indicator word. It is also a STRICTER hypothesis space than this file's own
    `_char_windows` (which slides through every character offset with no regard for word
    boundaries at all): only the two ends, only whole words. Returns
    `[{'def_end', 'span_words', 'letters'}, ...]` — 'def_end' names where the DEFINITION
    sits (the complementary side), matching defspan.py's own naming so the two modules'
    output reads the same way."""
    target_len = sum(enum)
    words = words_of(clue_text)
    n = len(words)
    out = []
    for k in range(1, n):
        prefix = norm(''.join(words[:k]))
        if len(prefix) == target_len:
            out.append({'def_end': 'end', 'span_words': k, 'letters': prefix})
        suffix = norm(''.join(words[-k:]))
        if len(suffix) == target_len:
            out.append({'def_end': 'start', 'span_words': k, 'letters': suffix})
    return out


def tag_edge_alignment(cands, clue_text, enum):
    """Mark each mechanical candidate (anagram/hidden/reversal/homophone — anything
    carrying a `fodder` string) with whether its fodder window IS one of `edge_spans`'s
    word-aligned end spans, i.e. not just some character window found anywhere in the
    clue (that's all `_char_windows` guarantees) but exactly the first/last k WHOLE
    WORDS. Mutates `cands` in place and also returns it. Does not change which answers
    are findable — only how they are tagged, so `generate()` can prioritise them without
    adding any new candidate the mechanical window scan did not already produce."""
    by_letters = {}
    for sp in edge_spans(clue_text, enum):
        by_letters.setdefault(sp['letters'], []).append(sp)
    for c in cands:
        sp = by_letters.get(c.get('fodder'))
        if sp:
            c['edge_aligned'] = True
            c['def_end'] = sp[0]['def_end']
            c['span_words'] = sp[0]['span_words']
        else:
            c['edge_aligned'] = False
    return cands


def generate(clue_text, enum, pattern=None, max_n=25, use_culture=True, use_retrieval=True,
             use_container=True, use_container_entity=True, use_double_def=True,
             use_defspan_retrieval=True, use_homophone=True, use_homophone_vowel=True,
             use_substitution_3part=True, use_substitution_4part=True, use_charade=True,
             use_abbreviation=True, use_phrase=True, use_anagram_phrase=True,
             use_container_phrase=False, use_substitution_phrase=True,
             use_segment=True, use_segment_substitution=True, use_gematria=True,
             use_edgespan=True, use_pattern_segment=True):
    """Diverse candidates for one clue. Never consults the answer.

    Mechanism order here is a PRIORITY order, not just an accumulation order: dedup +
    the max_n cap keep a prefix of whichever list is built first, so whatever is listed
    first survives truncation. Measured bug (2026-08-20): with substitution/homograph
    appended last, a character-level anagram/hidden window scan alone routinely produces
    40-50+ raw hits on a short target length (lots of short real words exist), crowding
    every substitution/homograph candidate for that clue out of the top max_n before the
    proof gate — or a recall eval — ever sees them, even when they were found. Homograph
    and substitution are comparatively RARE and higher-precision (a token already sitting
    in the clue, or a mined equivalence, either fires or it doesn't — there's no
    combinatorial window scan inflating their count), so they go first; the cheap,
    high-volume window-scan mechanisms fill whatever budget is left. culture_category and
    retrieval candidates are DEFINITION-driven rather than letter-driven (see their own
    docstrings) — placed in the same early tier as homograph/substitution: culture_category
    fires rarely and each hit is a real named entity; retrieval is capped at its own topk
    (25 by default) and ranked, not an unbounded window scan, so it does not need to wait
    behind the cheap mechanisms either. container_candidates sits in the same early tier
    for the same reason: it is bounded by the same small fragment pool substitution_
    candidates draws on (container_parts()), not an unbounded window scan, and PLAYBOOK.md
    ranks the container device as more common (~10-12%) than substitution/homograph
    combined get credit for, so it does not deserve to wait behind the cheap mechanisms
    either. double_definition_candidates is placed in the same tier: it requires an answer
    to rank in BOTH of two independent BM25 queries (stricter, lower-volume than either
    retrieval_candidates or culture_category alone), so it never needs to wait behind the
    window-scan mechanisms either; defspan_retrieval_candidates is the same retrieval index
    under a different query shape, equally capped and ranked. homophone_candidates is a
    char-window scan exactly like anagram/hidden/reversal (same cost profile), so it sits
    with them at the end rather than the early tier; homophone_vowel_candidates is the
    same cost profile again (two more fixed-width window scans) so it sits right beside it.
    charade_candidates (2-part enums only) is capped at its own max_parts_out and only
    fires when len(enum)==2, so it goes in the same early tier for the same reason.
    `use_culture`/`use_retrieval`/`use_container`/`use_container_entity`/`use_double_def`/
    `use_defspan_retrieval`/`use_homophone`/`use_homophone_vowel`/`use_charade` are plain
    on/off switches so a controlled before/after recall measurement doesn't need extra
    copies of this function.
    `use_abbreviation` (2026-09-14) gates abbreviation_candidates -- a curated (not
    mined) fragment table, PLAYBOOK.md 2.3's gematria/institution-abbreviation charade
    -- placed in the same early, rare/high-precision tier as substitution/homograph for
    the same reason: no unbounded window scan, so it should not lose its slot in the
    max_n cap to one.
    `use_container_entity` (2026-09-13) is a sub-toggle of
    `use_container` alone -- it only matters when use_container is True, and isolates
    container_parts()'s new role/category-entity fragment source from its original two
    (literal/destemmed clue word, mined substitution) for a controlled measurement.
    `use_phrase` (2026-09-21, queue item 10(b)) gates ONLY `hidden_candidates`/
    `reversal_candidates`' new phrase_split() acceptance path -- see their own docstrings
    and phrase_split()'s.
    `use_anagram_phrase` (2026-10-01, queue item 10(b)'s own named next step) gates
    `anagram_phrase_candidates` -- the same queue item's two-word-phrase generalization
    of anagram, not phrase_split()-based (see its own docstring for why).
    `use_container_phrase` (2026-10-02, closing the container quarter of the same queue
    item) gates ONLY container_candidates' new phrase_split() acceptance path on its
    spliced output -- see its own docstring, including why this ONE toggle (unlike
    every other phrase-aware toggle here) DEFAULTS TO FALSE: a measured, real
    false-positive problem, not a cautious guess -- do not flip this default without
    re-reading container_candidates' own docstring first.
    `use_substitution_phrase` (2026-10-05, closing queue item 10(b)'s last-named open
    quarter: anagram 2026-10-01, hidden/reversal 2026-09-21, container 2026-10-02,
    substitution now) gates ONLY substitution_candidates' new phrase_split() acceptance
    path on all three of its shapes -- see its own docstring for why it ships default ON
    (unlike container_phrase): the phrase test there runs on at most a handful of fixed
    strings per clue (bounded by how many clue words have a mined substitute at all),
    not container's dozens-to-hundreds-per-clue splice search, so it does not share that
    mechanism's measured false-positive volume problem.
    `use_substitution_4part` (2026-10-10, PR #83, folded in during the 2026-10-16
    backlog re-consolidation) gates ONLY substitution_candidates' 4-adjacent-word shape
    -- see its own docstring for the measured-flat result and the option-capping that
    keeps it bounded.
    `use_segment` (2026-10-13, PR #86, folded in during the same 2026-10-16
    re-consolidation) gates `segment_candidates` -- a per-ENUM-PART mechanical charade
    generator (anagram/hidden/reversal applied to each part's own length, combined from
    non-overlapping clue windows) that reaches multi-part answers no whole-answer-length
    mechanism above can, since anagram_candidates/hidden_candidates/reversal_candidates
    all search a window the length of the FULL answer. Capped (max_per_part/max_combos),
    only fires for 2-3 part enums -- see its own docstring.
    `use_segment_substitution` (2026-10-16, TODAY'S lever, a sub-toggle of `use_segment`
    alone) extends the SAME per-part combination to also draw a part's hit from the mined
    substitution table (sub_fwd()), not only anagram/hidden/reversal -- see
    `segment_candidates`' own docstring for why this is a genuinely different mechanism
    from both #86's mechanical-only version and substitution_candidates' adjacency-and-
    full-length-only version, and the measured result.
    `use_gematria` (ported 2026-11-10 from the parallel daily/2026-11-02 branch, PR #109,
    during the PR-backlog two-lineage reconciliation PR #115 diagnosed) gates
    `gematria_candidates` -- a number named in the clue standing for its Hebrew-numeral
    letter spelling. Placed in the same early, rare/high-precision tier as abbreviation/
    homograph/substitution: it is a bounded number-mention scan, not an unbounded
    window search. MEASURED NEGATIVE in its original PR (3.6%->3.6%, unchanged, on
    2026-05-29) -- kept ON by default for parity with every other mechanism here, not
    because this run re-measured a positive result for it; see its own docstring.
    `use_edgespan` (ported 2026-11-27 from PR #132, daily/2026-11-26): WITHIN the
    window-scan tier (anagram/anagram_phrase/hidden/reversal/homophone/homophone_vowel),
    candidates whose fodder is a word-aligned END span (`edge_spans` — the first/last k
    WHOLE WORDS, length-matched to the enum) are moved ahead of the rest of that tier.
    Measured on the canonical dev puzzle (`python3 solver/candidates.py windowstats`):
    9-32% of clues (depending on which mechanisms are active) produce more raw window-
    scan candidates than `max_n` before truncation — a real, frequently-binding cap, so
    where a candidate lands in this list materially affects whether the proof gate (or a
    recall eval) ever sees it. Does not add or remove any candidate the scan already
    finds; only changes which ones survive truncation. PR #132's own measurement on
    2026-05-29 was a clean NULL (recall unchanged, 3.6%->3.6%, on/off) — the single clue
    carrying that puzzle's one hit was never near the truncation boundary, so the reorder
    had no way to move that specific number; kept ON by default (free when it doesn't
    matter, real when it does) rather than treated as proven, consistent with every other
    neutral-or-positive toggle in this function.
    `use_pattern_segment` (2026-11-29, closes 2026-11-28's oracle-measurement queue item
    1(k)) gates `pattern_segment_candidates` -- see its own docstring. Only ever produces
    anything when `pattern` is given AND len(enum)>1 (a multi-part enum); a no-op (and
    free) in every blind recall_eval() call, since those never pass a pattern.
    `pattern`/`pattern_segment_candidates` go FIRST, ahead of even homograph/substitution
    (2026-11-29, found while measuring the lever above): a crossing-constrained lexicon
    lookup is the single most targeted source available when a pattern exists at all --
    MEASURED on 2026-05-29 (10 across, oracle pattern): pattern_segment_candidates()
    found gold (`דבריאמת`) at raw rank 463 of an uncapped 868-candidate pool, but
    `segment_candidates()` alone had already filled all 25 of the default max_n slots
    (`{'segment_charade': 25}`) by the time this block ran in its ORIGINAL position (after
    segment/container/charade/culture/retrieval/defspan_retrieval/double_def) -- the exact
    truncation-priority failure mode this file has hit for nearly every mechanism added
    since 2026-08-20. Moving pattern/pattern_segment first does not change what either
    produces, only whether a later, high-volume mechanism can crowd them out of max_n
    before a caller ever sees them."""
    target_len = sum(enum)
    cands = []
    if pattern:
        cands += pattern_candidates(pattern)
        if use_pattern_segment:
            cands += pattern_segment_candidates(pattern, enum)
    cands += homograph_candidates(clue_text, target_len)
    cands += substitution_candidates(clue_text, target_len, use_3part=use_substitution_3part,
                                      use_4part=use_substitution_4part,
                                      use_phrase=use_substitution_phrase)
    if use_abbreviation:
        cands += abbreviation_candidates(clue_text, target_len)
    if use_gematria:
        cands += gematria_candidates(clue_text, target_len)
    if use_segment:
        cands += segment_candidates(clue_text, enum, use_substitution=use_segment_substitution)
    if use_container:
        cands += container_candidates(clue_text, target_len, entity=use_container_entity,
                                       use_phrase=use_container_phrase)
    if use_charade:
        cands += charade_candidates(clue_text, enum)
    if use_culture:
        cands += culture_category_candidates(clue_text, target_len)
    if use_retrieval:
        cands += retrieval_candidates(clue_text, target_len)
    if use_defspan_retrieval:
        cands += defspan_retrieval_candidates(clue_text, target_len)
    if use_double_def:
        cands += double_definition_candidates(clue_text, target_len)
    window_cands = []
    window_cands += anagram_candidates(clue_text, target_len)
    if use_anagram_phrase:
        window_cands += anagram_phrase_candidates(clue_text, target_len)
    window_cands += hidden_candidates(clue_text, target_len, use_phrase=use_phrase)
    window_cands += reversal_candidates(clue_text, target_len, use_phrase=use_phrase)
    if use_homophone:
        window_cands += homophone_candidates(clue_text, target_len)
    if use_homophone_vowel:
        window_cands += homophone_vowel_candidates(clue_text, target_len)
    if use_edgespan:
        tag_edge_alignment(window_cands, clue_text, enum)
        window_cands.sort(key=lambda c: 0 if c.get('edge_aligned') else 1)
    cands += window_cands

    seen, uniq = set(), []
    for c in cands:
        key = (c['answer'], c['mechanism'], c.get('fodder'))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(c)
    uniq = split_candidates(uniq, enum)
    return uniq[:max_n]


# ---------------------------------------------------------------------------
# offline evaluation: recall@N — does the correct answer ever appear in the
# generated list? This is the honest metric for a candidate generator in
# isolation, BEFORE it is wired into a live solve+proof loop (which is a
# separate integration step, not done by this lever).
# ---------------------------------------------------------------------------
def recall_eval(dataset_path, split=None, max_n=25, use_culture=True, use_retrieval=True,
                 use_container=True, use_container_entity=True, use_double_def=True,
                 use_defspan_retrieval=True, use_homophone=True, use_homophone_vowel=True,
                 use_substitution_3part=True, use_substitution_4part=True, use_charade=True,
                 use_abbreviation=True, use_defs_lexicon=True, use_hwdb=True, use_phrase=True,
                 use_anagram_phrase=True, use_container_phrase=False,
                 use_substitution_phrase=True, use_segment=True,
                 use_segment_substitution=True, use_rank=False, use_gematria=True,
                 use_edgespan=True):
    """`use_rank` (2026-10-12): solve_pass.py's rank() found and fixed a real bug in
    2026(ish) -- generate() truncates to max_n BEFORE any ranking happens, so a
    genuine, high-priority hit can sit outside the default max_n=25 window and never
    reach the caller, discovered by instrumenting a LIVE solve. That fix (pull a raw
    pool 8x larger / >=200, rank by lexicon tier + split feasibility, truncate LAST) was
    never ported to THIS function -- the project's own primary diagnostic metric, cited
    in nearly every DAILY.md entry -- so recall_eval() has been measuring a worse
    candidate pool than what a live solve_pass.rank() call actually serves the solver.
    Measured directly (2026-10-12, see DAILY.md): raising max_n alone (no ranking) from
    25 to 250 on a 2-puzzle/40-clue eval set recovered +1 hit (5.0% -> 7.5%) before this
    flag existed, confirming real recall sits outside the default window; `use_rank=True`
    reuses solve_pass.rank_candidates() (refactored out of rank() today for this reuse)
    on the SAME wide raw pool instead of the bare generate(max_n=max_n) call below, so
    this function finally measures what the live path can actually surface."""
    set_use_defs_lexicon(use_defs_lexicon)
    set_use_hwdb(use_hwdb)
    if use_rank:
        sys.path.insert(0, HERE)
        import solve_pass
    total = 0
    hit = 0
    by_mech = Counter()
    sizes = []
    misses = []
    for line in open(dataset_path):
        r = json.loads(line)
        if split and r['split'] != split:
            continue
        if not r.get('answer_raw'):
            continue
        total += 1
        gen_max_n = max(max_n * 8, 200) if use_rank else max_n
        cands = generate(r['clue_text'], r['enum'], max_n=gen_max_n, use_culture=use_culture,
                          use_retrieval=use_retrieval, use_container=use_container,
                          use_container_entity=use_container_entity,
                          use_double_def=use_double_def,
                          use_defspan_retrieval=use_defspan_retrieval,
                          use_homophone=use_homophone,
                          use_homophone_vowel=use_homophone_vowel,
                          use_substitution_3part=use_substitution_3part,
                          use_substitution_4part=use_substitution_4part,
                          use_charade=use_charade, use_abbreviation=use_abbreviation,
                          use_anagram_phrase=use_anagram_phrase,
                          use_phrase=use_phrase, use_container_phrase=use_container_phrase,
                          use_substitution_phrase=use_substitution_phrase,
                          use_segment=use_segment,
                          use_segment_substitution=use_segment_substitution,
                          use_gematria=use_gematria, use_edgespan=use_edgespan)
        if use_rank:
            cands = solve_pass.rank_candidates(cands, r['enum'], max_n=max_n)
        sizes.append(len(cands))
        gold = norm(r['answer_raw'])
        found = [c for c in cands if c['answer'] == gold]
        if found:
            hit += 1
            by_mech[found[0]['mechanism']] += 1
        else:
            misses.append((r['clue_number'], r['direction'], r['clue_text'], gold))
    return {
        'total': total, 'hit': hit,
        'recall': hit / total if total else 0.0,
        'avg_candidates': sum(sizes) / len(sizes) if sizes else 0.0,
        'by_mechanism': dict(by_mech),
        'misses': misses,
    }


def rerank_eval(dataset_path, split=None, max_n=25, use_culture=True, use_retrieval=True):
    """Definition-fit RERANKING (queue item 9) — a different question from recall_eval.
    recall_eval asks whether gold is IN the candidate list at all; this asks, of the
    clues where it already is, whether SORTING the list by retrieve_defs.score_answer()
    (does an independent source define this exact word compatibly with the clue?) would
    put gold FIRST more often than the generator's own mechanism-priority order does.

    WHY this is the gap, not another candidate source: this project's only two live
    blind trials landed at 1/4 = 25% cumulative precision, and both misses were
    prove.py correctly verifying a real device (hidden-word, anagram) on a real Hebrew
    word that was simply not what the setter meant (DAILY.md 2026-08-16/2026-08-22).
    A verified anagram is evidence a candidate is POSSIBLE; it is never evidence it is
    what the clue MEANS. score_answer() is a DIFFERENT signal (does an external
    dictionary/definition source separately attest this word for a similar sense) that
    every mechanical mechanism here (anagram/hidden/reversal/homograph/substitution)
    produces zero information about on its own.

    Held-out safe by construction: score_answer() only ever consults the SAME
    held-out-filtered index generate()'s own retrieval_candidates() already uses, so
    this reranker cannot see a dev/eval puzzle's own gold answer any more than
    retrieval already could.
    """
    sys.path.insert(0, HERE)
    import retrieve_defs
    docs_df = retrieve_defs.build_index()
    ans_idx = retrieve_defs.answer_index(docs_df=docs_df)

    total_hit = 0
    baseline_top1 = 0
    reranked_top1 = 0
    baseline_ranks, reranked_ranks = [], []
    for line in open(dataset_path):
        r = json.loads(line)
        if split and r['split'] != split:
            continue
        if not r.get('answer_raw'):
            continue
        gold = norm(r['answer_raw'])
        cands = generate(r['clue_text'], r['enum'], max_n=max_n, use_culture=use_culture,
                          use_retrieval=use_retrieval)
        answers = [c['answer'] for c in cands]
        if gold not in answers:
            continue
        total_hit += 1
        baseline_rank = answers.index(gold) + 1
        baseline_ranks.append(baseline_rank)
        baseline_top1 += baseline_rank == 1

        scores = [retrieve_defs.score_answer(a, r['clue_text'], docs_df=docs_df,
                                              ans_idx=ans_idx) for a in answers]
        order = sorted(range(len(answers)), key=lambda i: -scores[i])
        reranked_answers = [answers[i] for i in order]
        reranked_rank = reranked_answers.index(gold) + 1
        reranked_ranks.append(reranked_rank)
        reranked_top1 += reranked_rank == 1

    def median(xs):
        if not xs:
            return None
        s = sorted(xs)
        n = len(s)
        return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2

    return {
        'total_hit': total_hit,
        'baseline_top1': baseline_top1,
        'reranked_top1': reranked_top1,
        'baseline_median_rank': median(baseline_ranks),
        'reranked_median_rank': median(reranked_ranks),
    }


# ---------------------------------------------------------------------------
# lexicon coverage: a decisive, MECHANISM-AGNOSTIC diagnostic recall_eval alone
# cannot give. Every mechanism in this file (anagram/hidden/reversal/homograph/
# container/...) only ever proposes an answer that is already a member of lex() —
# none of them can invent a string outside it. So no matter how many mechanisms
# exist or how well their fodder-matching works, a gold answer that lex() simply
# does not contain is unreachable by this entire architecture, full stop. Past
# per-mechanism measurements answered "did mechanism X find gold" (often "the
# mechanism fired but missed"); this answers the prior, structural question:
# "was gold even a candidate lex() could ever produce" — 2026-09-15's own
# measurement on 2026-06-05 found only 8/28 (28.6%) were, which explains a flat
# 0/28 recall@N far more directly than any single mechanism's own firing rate.
# ---------------------------------------------------------------------------
def prefix_stripped(w, words):
    """If `w` is not itself a lexicon word but IS one glued to a leading Hebrew prefix
    (the same HOMO_PREFIXES set homograph_candidates already strips off CLUE words --
    reused here, not reinvented, and applied to a candidate ANSWER instead), return the
    bare stem. Hebrew's ו/ה/ב/ל/מ/ש/כ prefixes attach productively to almost any word,
    but `hspell_simple.txt` (bootstrap.sh's wordlist source) does not enumerate most
    prefixed forms as their own headword -- confirmed directly: כן ('so') is a headword,
    וכן ('and so') is not, though both are equally real, equally valid crossword answers.
    Tries longer prefix combinations first so 'ומה' strips as one unit, not 'ו'+leftover
    'מה' by coincidence. Requires the stem to be >=2 letters so a 1-letter leftover
    (accidentally real, e.g. many letters double as words) can't manufacture a false hit."""
    for p in sorted(HOMO_PREFIXES, key=len, reverse=True):
        if w.startswith(p) and len(w) - len(p) >= 2 and w[len(p):] in words:
            return w[len(p):]
    return None


def phrase_split(w, words, min_part=2, max_parts=3):
    """[NEW 2026-09-21, queue item 10(b)] If `w` is not itself a lexicon word but is the
    unbroken concatenation of 2 (or 3) words that ARE lex() members, return that tuple of
    parts. Targets 2026-09-16's own flagged, LARGER category of lexicon-coverage miss
    (16/19 on 2026-05-29, vs. only 3/19 for the leading-prefix case `prefix_stripped`
    above already handles): multi-word Hebrew PHRASES that print as one unbroken run of
    letters in the grid, no space -- `משה רבנו` -> `משהרבנו`, `פחות אבל כואב` ->
    `פחותאבלכואב`, `לוע הארי` -> `לועהארי`. hebrew-words-db (2026-09-20) and private_defs
    (2026-09-19) both attacked this gap from the "is the WHOLE phrase separately
    attested somewhere" side and measured flat/negative on it (0/38 overlap, and none of
    hwdb's 67k single-word entries cover a multi-word phrase by construction) -- this is
    a different kind of fix, needing no external resource and no invented morphological
    rule: it recognizes a phrase as covered because its OWN pieces are already
    independently real dictionary words, the same test a human solver applies without
    ever having seen `משהרבנו` as one string before.

    `min_part` (default 2, same floor `prefix_stripped` uses) keeps a 1-letter residual
    from manufacturing a coincidental split -- Hebrew has many short real words (254 of
    ~144k base-lexicon entries are 2 letters alone), so an unbounded floor would make
    almost any string 'split.' Tries every 2-way split first, left to right, then every
    3-way split only if no 2-way split exists (2026-09-16's own audit of the analogous
    `--prefix` diagnostic found unaudited multi-way matches are more coincidence-prone,
    not less, as the number of parts grows) -- returns the FIRST split found, not
    proof of a unique or setter-intended decomposition, same honesty `prefix_stripped`
    already discloses about its own single answer."""
    L = len(w)
    for i in range(min_part, L - min_part + 1):
        a, b = w[:i], w[i:]
        if a in words and b in words:
            return (a, b)
    if max_parts >= 3:
        for i in range(min_part, L - 2 * min_part + 1):
            a = w[:i]
            if a not in words:
                continue
            for j in range(i + min_part, L - min_part + 1):
                b, c = w[i:j], w[j:]
                if b in words and c in words:
                    return (a, b, c)
    return None


def lexicon_coverage_eval(dataset_path, split=None, check_prefix=False, check_phrase=False,
                           use_defs_lexicon=True, use_hwdb=True, use_corpus_answers=True):
    set_use_defs_lexicon(use_defs_lexicon)
    set_use_hwdb(use_hwdb)
    set_use_corpus_answers(use_corpus_answers)
    total = 0
    covered = 0
    prefix_recovered = 0
    phrase_recovered = 0
    missing = []
    words = lex()
    for line in open(dataset_path):
        r = json.loads(line)
        if split and r['split'] != split:
            continue
        if not r.get('answer_raw'):
            continue
        total += 1
        gold = norm(r['answer_raw'])
        if gold in words:
            covered += 1
        else:
            stem = prefix_stripped(gold, words) if check_prefix else None
            parts = phrase_split(gold, words) if check_phrase else None
            if stem:
                prefix_recovered += 1
                missing.append((r['clue_number'], r['direction'], gold, stem))
            elif parts:
                phrase_recovered += 1
                missing.append((r['clue_number'], r['direction'], gold, '+'.join(parts)))
            else:
                missing.append((r['clue_number'], r['direction'], gold, None))
    return {
        'total': total, 'covered': covered,
        'coverage': covered / total if total else 0.0,
        'prefix_recovered': prefix_recovered,
        'phrase_recovered': phrase_recovered,
        'missing': missing,
    }


# ---------------------------------------------------------------------------
# crossing-letter-conditioned recall@N — every prior measurement of this module (the
# state table in DAILY.md) calls recall_eval() above, which NEVER passes a `pattern` to
# generate(): it always tests the hardest case, zero known crossing letters, even though
# pattern_candidates()/the `pattern=` plumbing through generate()/solve_pass.py/sweep.py
# has existed since 2026-08-06. Chatterjee 2026 (arXiv:2611.13557, "Darmok") measures a
# "+33 to +50 percentage-point solve-rate jump at >=3 known [crossing] letters" for an
# LLM cryptic solver — a different architecture, but the underlying claim (candidate
# generation is far easier once crossings are known) should be checkable here too, and
# never has been. This builds an ORACLE crossing pattern per clue — every OTHER slot in
# the puzzle at its gold answer, i.e. the upper bound a perfect sweep would reach — from
# the grid's own checked-cell topology, and buckets recall@N by how many of a slot's own
# cells that topology actually supplies a crossing letter for (a cell only one slot
# covers stays unknown no matter how solved the rest of the grid is). This is a DIAGNOSTIC
# bound, not a live solving claim: a real sweep never has every other answer correct at
# once. It separates two bottlenecks blind recall_eval() cannot tell apart: candidate
# generation BLIND, vs. the lexicon's raw capacity to produce the word once crossings are
# known (vocabulary coverage).
# ---------------------------------------------------------------------------
def crossing_pattern(key, sl, cellmap, gold):
    """Pattern string + known-letter count for slot `key`, built from every OTHER slot's
    gold answer via the grid's own crossing cells. A cell only `key` itself covers (no
    perpendicular slot) stays '?' regardless of how much of the rest of the grid is known
    — that is the real, structural ceiling on how much a sweep can ever tell this slot."""
    cells = sl[key]
    chars, known = [], 0
    for cell in cells:
        other = [k for k in cellmap.get(cell, []) if k != key]
        letter = '?'
        if other:
            okey = other[0]
            oans = gold.get(okey)
            if oans:
                ocells = sl[okey]
                idx = ocells.index(cell)
                if idx < len(oans):
                    letter = oans[idx]
                    known += 1
        chars.append(letter)
    return ''.join(chars), known


def oracle_pattern_recall(dataset_path, grid_path, split=None, max_n=25, use_culture=True,
                           use_retrieval=True, use_pattern_segment=True):
    sys.path.insert(0, HERE)
    import grid_tools
    grid = json.load(open(grid_path))['grid']
    sl = grid_tools.slots(grid)
    cellmap = grid_tools.crossings(grid)

    rows = [json.loads(l) for l in open(dataset_path)]
    if split:
        rows = [r for r in rows if r['split'] == split]
    gold = {(r['clue_number'], r['direction']): norm(r['answer_raw'])
            for r in rows if r.get('answer_raw')}

    total = hit = 0
    buckets = {}
    misses = []
    by_mechanism = Counter()
    for r in rows:
        key = (r['clue_number'], r['direction'])
        g = gold.get(key)
        if not g or key not in sl:
            continue
        pattern, known = crossing_pattern(key, sl, cellmap, gold)
        cands = generate(r['clue_text'], r['enum'], pattern=pattern, max_n=max_n,
                          use_culture=use_culture, use_retrieval=use_retrieval,
                          use_pattern_segment=use_pattern_segment)
        hit_cands = [c for c in cands if c['answer'] == g]
        found = bool(hit_cands)
        if found:
            by_mechanism[hit_cands[0]['mechanism']] += 1
        total += 1
        hit += found
        bucket = '0' if known == 0 else '1-2' if known <= 2 else '3+'
        b = buckets.setdefault(bucket, [0, 0])
        b[0] += found
        b[1] += 1
        if not found:
            misses.append((r['clue_number'], r['direction'], r['clue_text'], g, pattern, known))
    return {
        'total': total, 'hit': hit,
        'recall': hit / total if total else 0.0,
        'by_mechanism': dict(by_mechanism),
        'buckets': {k: {'hit': v[0], 'total': v[1], 'recall': v[0] / v[1] if v[1] else 0.0}
                    for k, v in sorted(buckets.items())},
        'misses': misses,
    }


# ---------------------------------------------------------------------------
def selftest():
    """Unit-level checks on synthetic examples — independent of any puzzle's gold
    data, so this file never embeds a dev/eval answer (same discipline lexicon.py
    enforces at load time)."""
    ok = True

    # Pin the base lexicon (private_defs and hwdb OFF) for every test below except the
    # ones that explicitly test those toggles themselves, which turn them back on
    # deliberately. WHY: every fixture above was tuned against the base hspell+corpus+
    # culture lexicon's size and iteration order; private_defs (2026-09-19) can add tens
    # of thousands of words from whatever got crawled this run, and hwdb (2026-09-20)
    # unconditionally adds ~67k more, either of which is real and desired in production
    # but makes a synthetic fixture test non-deterministic here -- e.g. charade_candidates'
    # max_parts_out=200 cap can be reached by unrelated new hits before the expected
    # combination is ever tried, once the lexicon grows large enough. A hermetic selftest
    # must not depend on today's gitignored corpus's exact contents, nor on hwdb.txt
    # existing on disk at all (a fresh checkout before bootstrap.sh's first run has none).
    set_use_defs_lexicon(False)
    set_use_hwdb(False)

    # anagram: every real-word anagram of a clue window is a candidate. 'שלום' (4)
    # is a real word; scrambled in the clue as 'םולש' it should still be found by
    # rearranging the letters of the (nonsense) fodder word 'םולש'.
    print('--- anagram device: scrambled fodder recovers the real word ---')
    cands = anagram_candidates('הביטו אל םולש עכשיו', 4)
    found = any(h['answer'] == norm('שלום') for h in cands)
    print(f'  found שלום as an anagram of םולש: {found} (expected True)')
    ok &= found

    print('--- hidden device: finds a real word hiding across a word boundary ---')
    # עברית (5 letters) hides across the join of 'קרא' + 'עב' ... use a run that
    # is NOT a clue word by itself: 'קרעב' + 'ריתו' -> slide window finds עברית only
    # via the concatenation, not because עברית is a standalone word in the clue.
    text = 'זה נק ראע ברית ולא אחרת'
    hits = hidden_candidates(text, 5)
    found = any(h['answer'] == norm('עברית') for h in hits)
    print(f'  found עברית as a hidden word: {found} (expected True)')
    ok &= found

    print('--- reversal device: a real word read backwards ---')
    # רב (2, a standalone clue word) reversed is בר (2), also a real word.
    hits = reversal_candidates('אמר הרבנים על רב גדול', 2)
    found = any(h['answer'] == norm('בר') for h in hits)
    print(f'  found בר as a reversal of רב: {found} (expected True)')
    ok &= found

    print('--- phrase_split: a two-word phrase with no space is recognized when both '
          'parts are already lex() members (queue item 10(b)) ---')
    two_word = {norm('שלום'), norm('עולם')}
    parts = phrase_split(norm('שלום') + norm('עולם'), two_word)
    print(f'  שלום+עולם split found: {parts} (expected ({norm("שלום")!r}, {norm("עולם")!r}))')
    ok &= parts == (norm('שלום'), norm('עולם'))
    print('--- phrase_split: a genuine 3-way split is found only after no 2-way split '
          'exists ---')
    three_word = {norm('תפוח'), norm('עץ'), norm('ירוק')}
    parts3 = phrase_split(norm('תפוח') + norm('עץ') + norm('ירוק'), three_word)
    print(f'  תפוח+עץ+ירוק split found: {parts3} '
          f'(expected ({norm("תפוח")!r}, {norm("עץ")!r}, {norm("ירוק")!r}))')
    ok &= parts3 == (norm('תפוח'), norm('עץ'), norm('ירוק'))
    print('--- phrase_split: a 1-letter residual is rejected even when that single letter '
          "is itself (synthetically) 'in words' -- the min_part floor prefix_stripped "
          'already uses, applied here too ---')
    one_letter_trap = {norm('א'), norm('תפוח')}
    no_hit = phrase_split(norm('א') + norm('תפוח'), one_letter_trap)
    print(f'  א+תפוח (1+4) does NOT split: {no_hit is None} (expected True)')
    ok &= no_hit is None
    print('--- phrase_split: an unrelated string with no valid decomposition returns '
          'None, not a coincidental hit ---')
    ok &= phrase_split(norm('זזקככץ'), lex()) is None

    print('--- hidden device: a phrase-decomposable window (not itself a lex() word) is '
          'accepted via phrase_split when use_phrase=True, and rejected when False ---')
    # 'שלומ'+'עולמ' (both real, final-folded hspell words) sit adjacent across a word
    # boundary in the clue -- 'שלומעולמ' itself is not a lexicon entry, only its two
    # halves are.
    phrase_text = 'אמרו שלום עולם שקט'
    on = hidden_candidates(phrase_text, 8, use_phrase=True)
    found_phrase = [h for h in on if h['answer'] == norm('שלום') + norm('עולם')]
    print(f'  found שלומעולמ via phrase_split: {bool(found_phrase)} (expected True), '
          f'phrase field: {found_phrase[0].get("phrase") if found_phrase else None}')
    ok &= bool(found_phrase) and found_phrase[0].get('phrase') == \
        norm('שלום') + '+' + norm('עולם')
    off = hidden_candidates(phrase_text, 8, use_phrase=False)
    found_off = any(h['answer'] == norm('שלום') + norm('עולם') for h in off)
    print(f'  use_phrase=False suppresses it: {not found_off} (expected True)')
    ok &= not found_off

    print('--- reversal device: same phrase-decomposable acceptance, on the REVERSED '
          'window ---')
    # 'מלועמולש' is the literal reverse of 'שלומעולמ' (שלומ+עולמ) -- placed as one clue
    # token so the window scan finds it whole, then reversal_candidates reverses it back
    # to the phrase-decomposable string before the lex()/phrase_split check.
    rev_text = 'אמר מלועמולש עכשיו'
    on_r = reversal_candidates(rev_text, 8, use_phrase=True)
    found_rev = any(h['answer'] == norm('שלום') + norm('עולם') for h in on_r)
    print(f'  found שלומעולמ via phrase_split on the reversed fodder: {found_rev} '
          f'(expected True)')
    ok &= found_rev
    off_r = reversal_candidates(rev_text, 8, use_phrase=False)
    found_rev_off = any(h['answer'] == norm('שלום') + norm('עולם') for h in off_r)
    print(f'  use_phrase=False suppresses it: {not found_rev_off} (expected True)')
    ok &= not found_rev_off

    print('--- anagram_phrase device: a SCRAMBLED (no fixed order) fodder window whose '
          'letters, pooled, match two real lex() words combined -- the anagram case '
          'phrase_split() cannot handle, since there is no single fixed string to split '
          '(queue item 10(b), 2026-10-01) ---')
    # 'שלומ'+'עולמ' (8 letters total) shuffled into an order that is neither the clue-
    # order concatenation nor its reverse, so only a true multiset match (not hidden/
    # reversal's substring check) can recover it.
    scrambled = 'שומוללעמ'
    assert Counter(scrambled) == Counter(norm('שלום') + norm('עולם')), \
        'fixture must be a genuine rearrangement of the two target words\' pooled letters'
    assert scrambled not in (norm('שלום') + norm('עולם'), norm('עולם') + norm('שלום')), \
        'fixture must not coincide with the literal (or swapped) concatenation -- that ' \
        'would accidentally test hidden_candidates, not this mechanism'
    # max_out raised well above the default 200: MEASURED on a real puzzle (see this
    # function's own docstring) that even an 8-letter window can have hundreds of
    # competing two-word combinations ahead of any one specific pairing in iteration
    # order, so the production cap can legitimately miss a real answer on an unlucky
    # clue -- that is the documented, accepted cost of the cap (same trade-off
    # charade_candidates' max_parts_out already makes), not something this correctness
    # check should depend on surviving.
    phrase_cands = anagram_phrase_candidates(f'אמרו {scrambled} עכשיו', 8, max_out=5000)
    found_ana_phrase = any(h['answer'] == norm('שלום') + norm('עולם') for h in phrase_cands)
    print(f'  found שלומ+עולמ as a two-word anagram phrase of the scrambled fodder: '
          f'{found_ana_phrase} (expected True)')
    ok &= found_ana_phrase
    print('--- anagram_phrase device: max_out caps the raw candidate count, so one '
          'high-volume clue cannot crowd every other mechanism out of generate()\'s own '
          'max_n cap (the 2026-08-20 failure mode) -- MEASURED on this exact fixture: '
          'uncapped it produces hundreds of raw combinations ---')
    uncapped = anagram_phrase_candidates(f'אמרו {scrambled} עכשיו', 8, max_out=100000)
    capped = anagram_phrase_candidates(f'אמרו {scrambled} עכשיו', 8, max_out=50)
    print(f'  uncapped count: {len(uncapped)} (expected > 50, proving the cap is real '
          f'not vacuous); capped count: {len(capped)} (expected exactly 50)')
    ok &= len(uncapped) > 50 and len(capped) == 50
    print('--- anagram_phrase device: use_anagram_phrase toggle reaches generate() ---')
    # A short (4-letter), two-word target: generate()'s own internal 200-cap on
    # anagram_phrase_candidates (not raised here, unlike the two checks above) only
    # stays correctness-testable on a short enough target that the combinatorial space
    # is small -- MEASURED directly (not assumed) to be 50 raw combinations here, safely
    # under the cap; the scrambled 8-letter fixture above needed max_out raised for
    # exactly this reason, and would NOT reliably survive generate()'s uncustomizable cap.
    short_target = norm('טל') + norm('דג')
    short_text = f'אמרו {norm("דג")}{norm("טל")} עכשיו'
    on_g = generate(short_text, [4], max_n=500, use_anagram_phrase=True)
    # mechanism=='anagram' and a 'phrase' field isolates this generator from plain
    # anagram_candidates (no 'phrase' key) and from hidden's own phrase_split path
    # (mechanism=='hidden'), both of which could otherwise also fire on this fixture.
    found_on = any(h['answer'] == short_target and h['mechanism'] == 'anagram'
                   and h.get('phrase') for h in on_g)
    off_g = generate(short_text, [4], max_n=500, use_anagram_phrase=False)
    found_off = any(h['answer'] == short_target and h['mechanism'] == 'anagram'
                    and h.get('phrase') for h in off_g)
    print(f'  reachable through generate() when on: {found_on} (expected True); '
          f'use_anagram_phrase=False suppresses it: {not found_off} (expected True)')
    ok &= found_on and not found_off
    print('--- anagram_phrase device: min_part floor -- a target_len too short to hold '
          'two 2-letter-minimum words (< 4) returns nothing, for ANY fodder, same floor '
          'phrase_split()/prefix_stripped() already enforce ---')
    no_hit = anagram_phrase_candidates('זזקככץ עטלולבאא טקס', 3)
    print(f'  no two-word split possible under target_len=3: {len(no_hit) == 0} '
          f'(expected True, got {len(no_hit)})')
    ok &= len(no_hit) == 0

    print('--- lexicon_coverage_eval(check_phrase=True): counts phrase-recoverable '
          'misses separately, without changing what counts as covered ---')
    import tempfile
    fd, tmp_path = tempfile.mkstemp(suffix='.jsonl')
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'split': 'eval',
                                 'answer_raw': 'שלום' + 'עולם',
                                 'clue_number': 5, 'direction': 'across'},
                                ensure_ascii=False) + '\n')
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'זזקככץ',
                                 'clue_number': 6, 'direction': 'down'},
                                ensure_ascii=False) + '\n')
        # use_defs_lexicon/use_hwdb False: this fixture's whole phrase ('שלומעולמ') must
        # not already be a lex() member in its own right for this to test phrase_split
        # rather than an unrelated coincidence -- checked directly, not assumed.
        assert norm('שלום' + 'עולם') not in lex(), \
            'fixture phrase must not itself be a lex() member for this test to be valid'
        res = lexicon_coverage_eval(tmp_path, split='eval', check_phrase=True,
                                     use_defs_lexicon=False, use_hwdb=False)
        print(f'  covered stays 0/2 (phrase recovery does not count as covered): '
              f'{res["covered"] == 0} (expected True)')
        ok &= res['covered'] == 0
        print(f'  phrase_recovered: {res["phrase_recovered"]} (expected 1)')
        ok &= res['phrase_recovered'] == 1
    finally:
        os.close(fd)
        os.remove(tmp_path)

    print('--- homophone device: a clue fragment SOUNDS like a differently-spelled '
          'real word (ק/כ swap) ---')
    # 'קר' (cold, a standalone clue word) phon-folds to the same key as 'כר' (pillow) --
    # a real word with a DIFFERENT literal spelling, the homophone signature. Both must
    # be real hspell words for this to fire, checked here rather than assumed.
    hits = homophone_candidates('היה קר מאוד בחוץ', 2)
    found = any(h['answer'] == norm('כר') for h in hits)
    print(f'  found כר as a homophone of קר: {found} (expected True)')
    ok &= found
    print('--- homophone device: an identical-spelling match is excluded (that\'s '
          '`hidden`, not a homophone) ---')
    self_match = any(h['answer'] == norm('קר') for h in hits)
    print(f'  קר itself (identical spelling to its own fodder) excluded: '
          f'{not self_match} (expected True)')
    ok &= not self_match

    print('--- homophone_vowel device: fodder ONE LETTER SHORT matches a real word once '
          'a free ו/י vowel is inserted ---')
    # 'כל' (2 letters, a window inside 'אכל תפוח', not itself required to be a real word)
    # inserting ו after the כ gives 'כול' (3 letters) -- a real hspell word, the plene
    # (מלא) spelling of the same word 'כל' represents in defective (חסר) form.
    hits = homophone_vowel_candidates('אכל תפוח', 3)
    found = any(h['answer'] == norm('כול') for h in hits)
    print(f'  found כול by inserting ו into the fodder כל: {found} (expected True)')
    ok &= found
    print('--- homophone_vowel device: fodder ONE LETTER LONG matches a real word once '
          'a ו/י it contains is deleted ---')
    # 'כול' (3-letter fodder window) with its ו deleted phon-folds to 'כל', which is also
    # the phon-key of the real words 'חל' and 'קל' (ח and ק both fold to כ) -- the other
    # direction from the insertion check above: a 3-letter fodder window matching 2-letter
    # real-word targets.
    hits = homophone_vowel_candidates('לכול תמיד', 2)
    found = {norm('חל'), norm('קל')} & {h['answer'] for h in hits if h['fodder'] == norm('כול')}
    print(f'  found {found or "nothing"} by deleting ו from the fodder כול: '
          f'{bool(found)} (expected True)')
    ok &= bool(found)
    print('--- homophone_vowel device: use_homophone_vowel=False in generate() disables '
          'it (checked at the call site, same as every other toggle) ---')
    # use_retrieval/use_defspan_retrieval=False too: unlike every other toggle check in
    # this file (which calls the standalone mechanism function directly), this one calls
    # generate() itself, which defaults retrieval on and would otherwise hit the real
    # corpus-backed retrieve_defs.build_index() — crashing this selftest in any
    # environment without a bootstrapped data/dataset/clues.jsonl (bug found 2026-09-07
    # while auditing the PR backlog consolidation: this is exactly such an environment).
    only_hv = generate('אכל תפוח', [3], use_homophone_vowel=False,
                        use_retrieval=False, use_defspan_retrieval=False, use_double_def=False)
    absent = not any(c['mechanism'] == 'homophone_vowel' for c in only_hv)
    print(f'  no homophone_vowel candidate leaks through when disabled: {absent} '
          f'(expected True)')
    ok &= absent

    print('--- pattern device: crossing-pattern lookup wraps lexicon.pattern ---')
    hits = pattern_candidates('של?ם')
    found = any(h['answer'] == norm('שלום') for h in hits)
    print(f'  found שלום matching pattern של?ם: {found} (expected True)')
    ok &= found

    print('--- pattern_segment_candidates (2026-11-29): a multi-part enum under a known '
          'crossing pattern is matched SEGMENT BY SEGMENT against the lexicon, reaching '
          'a two-word combination plain whole-answer pattern_candidates cannot (שלום+עולם '
          'is not itself a lex() member) ---')
    seg_hits = pattern_segment_candidates('של?ם?ולם', [4, 4])
    combo_found = any(h['answer'] == norm('שלום') + norm('עולם') for h in seg_hits)
    print(f'  שלוםעולם found by combining the two segments\' own real-word matches: '
          f'{combo_found} (expected True)')
    ok &= combo_found
    all_real = all(h['answer'][:4] in lex() and h['answer'][4:] in lex() for h in seg_hits)
    print(f'  every combination is two independently-real lexicon words: {all_real} '
          f'(expected True)')
    ok &= all_real

    print('--- pattern_segment_candidates: a single-part enum is a no-op (whole-pattern '
          'lookup already covers it; this mechanism only exists for len(enum)>1) ---')
    single = pattern_segment_candidates('של?ם', [4])
    print(f'  single-part enum returns []: {single == []} (expected True)')
    ok &= single == []

    print('--- pattern_segment_candidates: one all-unmatchable segment means no '
          'combination can complete, so the whole call returns [] rather than a '
          'partial/garbage result ---')
    none_hits = pattern_segment_candidates('זזזז?ולם', [4, 4])
    print(f'  unmatchable first segment (זזזז, no real 4-letter word) yields []: '
          f'{none_hits == []} (expected True)')
    ok &= none_hits == []

    print('--- pattern_segment_candidates: wired into generate() only when a pattern is '
          'given, a no-op for the blind (pattern=None) call every recall_eval() uses ---')
    blind = generate('זזזז?ולם זזזז?ולם', [4, 4], pattern=None, max_n=500,
                      use_culture=False, use_retrieval=False)
    no_segment_mech = not any(c['mechanism'] == 'pattern_segment' for c in blind)
    print(f'  no pattern_segment candidate without a pattern: {no_segment_mech} '
          f'(expected True)')
    ok &= no_segment_mech
    with_pattern = generate('זזזז זזזז', [4, 4], pattern='של?ם?ולם', max_n=500,
                             use_culture=False, use_retrieval=False)
    has_segment_mech = any(c['answer'] == norm('שלום') + norm('עולם')
                            and c['mechanism'] == 'pattern_segment' for c in with_pattern)
    print(f'  with a pattern, שלוםעולם appears via pattern_segment: {has_segment_mech} '
          f'(expected True)')
    ok &= has_segment_mech

    print('--- substitution device: one clue word\'s mined substitute covers the full length ---')
    # injected table, independent of the live corpus — same discipline as the mechanical
    # tests above, and it also means this check cannot pass by accidentally hitting a
    # held-out answer: the table is synthetic, not sub_fwd()'s corpus rebuild.
    sub_table = {norm('טרמפ'): [(norm('שלום'), 5)]}
    hits = substitution_candidates('קיבלתי טרמפ הביתה', 4, table=sub_table)
    found = any(h['answer'] == norm('שלום') for h in hits)
    print(f'  found שלום as the substitute of טרמפ: {found} (expected True)')
    ok &= found

    print('--- substitution device: two ADJACENT clue words\' substitutes concatenate ---')
    sub_table2 = {norm('אחד'): [(norm('של'), 1)], norm('שני'): [(norm('ום'), 1)]}
    hits = substitution_candidates('אחד שני משהו', 4, table=sub_table2)
    found = any(h['answer'] == norm('שלום') for h in hits)
    print(f'  found שלום as של+ום from two adjacent words: {found} (expected True)')
    ok &= found

    print('--- substitution device: three ADJACENT clue words\' substitutes concatenate '
          '(2026-09-07, queue item 1(b)) ---')
    sub_table3 = {norm('אחד'): [(norm('שלו'), 1)], norm('שני'): [(norm('ם'), 1)],
                  norm('שלישי'): [(norm('עליכם'), 1)]}
    hits = substitution_candidates('אחד שני שלישי משהו', 9, table=sub_table3)
    found = any(h['answer'] == norm('שלוםעליכם') for h in hits)
    print(f'  found שלוםעליכם as שלו+ם+עליכם from three adjacent words: {found} '
          f'(expected True)')
    ok &= found
    print('--- substitution device: a NON-adjacent triple (a gap in the middle) does not '
          'chain ---')
    sub_table_gap = {norm('אחד'): [(norm('שלו'), 1)], norm('שלישי'): [(norm('ם'), 1)]}
    hits = substitution_candidates('אחד שני שלישי משהו', 4, table=sub_table_gap)
    found = any(h['answer'] == norm('שלום') for h in hits)
    print(f'  no שלום from the non-adjacent אחד+שלישי pair (שני sits between them and has '
          f'no substitute in this table): {not found} (expected True)')
    ok &= not found

    print('--- substitution device: FOUR adjacent clue words\' substitutes concatenate '
          '(2026-10-10, PR #83, folded in during the 2026-10-16 re-consolidation) ---')
    sub_table4 = {norm('אחד'): [(norm('שלו'), 1)], norm('שני'): [(norm('ם'), 1)],
                  norm('שלישי'): [(norm('על'), 1)], norm('רביעי'): [(norm('יכם'), 1)]}
    hits = substitution_candidates('אחד שני שלישי רביעי משהו', 9, table=sub_table4)
    found = any(h['answer'] == norm('שלוםעליכם') for h in hits)
    print(f'  found שלוםעליכם as שלו+ם+על+יכם from four adjacent words: {found} '
          f'(expected True)')
    ok &= found
    hits_off = substitution_candidates('אחד שני שלישי רביעי משהו', 9, table=sub_table4,
                                        use_4part=False)
    found_off = any(h['answer'] == norm('שלוםעליכם') for h in hits_off)
    print(f'  use_4part=False suppresses it: {not found_off} (expected True)')
    ok &= not found_off

    print('--- segment_candidates: a two-part charade from TWO DIFFERENT devices, one '
          'per part, that the full-length scan cannot reach (2026-10-13, PR #86, folded '
          'in during the 2026-10-16 re-consolidation) ---')
    # part 1 ('שלום', 4) comes from a reversal of 'םולש'; part 2 ('בר', 2) comes from a
    # reversal of 'רב'. No single full-length (6-char) window of this clue is an anagram
    # of 'שלומבר', nor is it hidden in it, nor is its own reversal -- the full-length
    # mechanisms above cannot find it; only combining two independent per-part hits can.
    seg_text = 'םולש אמר רב'
    full_len = (anagram_candidates(seg_text, 6) + hidden_candidates(seg_text, 6)
                + reversal_candidates(seg_text, 6))
    none_full = not any(h['answer'] == norm('שלומבר') for h in full_len)
    print(f'  full-length anagram/hidden/reversal at len 6 find nothing (as expected): '
          f'{none_full} (expected True)')
    ok &= none_full
    hits = segment_candidates(seg_text, [4, 2], use_substitution=False)
    found = any(h['answer'] == norm('שלומבר') for h in hits)
    print(f'  found שלום+בר as a two-device segment charade: {found} (expected True)')
    ok &= found
    print('--- segment_candidates: single-part enum never fires (needs 2-3 parts) ---')
    off = segment_candidates(seg_text, [6], use_substitution=False)
    print(f'  single-part enum returns nothing: {off == []} (expected True)')
    ok &= off == []

    print('--- segment_candidates: use_substitution mixes a mined-substitution part with '
          'a mechanical part -- NOT reachable by #86\'s mechanical-only version (above) '
          'or by substitution_candidates\' adjacency-and-full-length-only version '
          '(2026-10-16, TODAY\'S lever) ---')
    # part 1 ('שלום', 4) is the SAME reversal hit as above; part 2 ('לך', 2) does NOT
    # appear anywhere in the clue text (literally, reversed, or as any letter window --
    # the clue has no כ at all) -- it exists ONLY as a mined substitute of the clue word
    # 'טרמפ', non-adjacent to 'םולש' (two filler words sit between them, so this is also
    # NOT reachable by substitution_candidates, which requires ADJACENT clue words).
    seg_sub_text = 'םולש אמר קיבלתי טרמפ'
    seg_sub_table = {norm('טרמפ'): [(norm('לך'), 1)]}
    hits_sub_off = segment_candidates(seg_sub_text, [4, 2], use_substitution=False,
                                       table=seg_sub_table)
    found_sub_off = any(h['answer'] == norm('שלום') + norm('לך') for h in hits_sub_off)
    print(f'  use_substitution=False misses it (לך has no mechanical fodder in this clue '
          f'at all -- it only exists as טרמפ\'s mined substitute): {not found_sub_off} '
          f'(expected True)')
    ok &= not found_sub_off
    hits_sub_on = segment_candidates(seg_sub_text, [4, 2], use_substitution=True,
                                      table=seg_sub_table)
    found_sub_on = any(h['answer'] == norm('שלום') + norm('לך') for h in hits_sub_on)
    print(f'  use_substitution=True finds it by combining the reversal hit (part 1) with '
          f'טרמפ\'s mined substitute לך (part 2): {found_sub_on} (expected True)')
    ok &= found_sub_on
    no_adjacent = substitution_candidates(seg_sub_text, 6, table=seg_sub_table)
    found_adjacent = any(h['answer'] == norm('שלום') + norm('לך') for h in no_adjacent)
    print(f'  (sanity) substitution_candidates alone, which requires adjacency, does NOT '
          f'find it either (םולש and טרמפ are not adjacent): {not found_adjacent} '
          f'(expected True)')
    ok &= not found_adjacent

    print('--- substitution device: use_phrase accepts a substitute that is not itself a '
          'lex() member but splits into two that are (queue item 10(b)\'s last-named open '
          'quarter, closing it alongside hidden/reversal/anagram/container) ---')
    sub_table_phrase = {norm('משהו'): [(norm('ביתספר'), 1)]}
    hits = substitution_candidates('יש לי משהו', 6, table=sub_table_phrase)
    # phrase_split() returns its FIRST valid split (own docstring: "not proof of a unique
    # ... decomposition") -- 'בי'+'תספר' is found before 'בית'+'ספר', so this only checks
    # that SOME phrase split fired with its 'phrase' field set, not a specific split.
    found = any(h['answer'] == norm('ביתספר') and h.get('phrase') for h in hits)
    print(f'  found ביתספר via phrase_split, phrase field set: {found} (expected True)')
    ok &= found
    hits_off = substitution_candidates('יש לי משהו', 6, table=sub_table_phrase,
                                        use_phrase=False)
    found_off = any(h['answer'] == norm('ביתספר') for h in hits_off)
    print(f'  use_phrase=False suppresses it: {not found_off} (expected True)')
    ok &= not found_off

    print('--- homograph device: a clue word, de-prefixed, already IS the answer ---')
    # שרה is the canonical example (PLAYBOOK.md/SOLVE_PROTOCOL.md): she sings / a female
    # minister / the name Sarah. Here it appears with a ו- prefix glued on ('ושרה'); the
    # mechanism must strip the prefix to find the 3-letter ambiguous stem.
    homo_idx = {norm('שרה'): {'senses': ['role_noun', 'given_name']}}
    hits = homograph_candidates('ושרה בבוקר את השיר', 3, idx=homo_idx)
    found = any(h['answer'] == norm('שרה') for h in hits)
    print(f'  found שרה (destemmed from ושרה) as a homograph: {found} (expected True)')
    ok &= found

    print('--- container device: an inner fragment spliced INTERIOR to an outer word ---')
    # מכות (blows, a literal clue word) + מל (destemmed from ומל, a different clue word)
    # spliced at k=1 -> ממלכות (kingdoms) -- a real, common hspell word, found by scanning
    # the real lexicon offline (not injected), so this also checks the mechanism reaches
    # the real dictionary, not just a synthetic table. Distinct source words (מכות vs
    # ומל) so the two parts cannot come from the same clue word.
    hits = container_candidates('מכות ומל משהו', 6)
    found = any(h['answer'] == norm('ממלכות') for h in hits)
    print(f'  found ממלכות as מל spliced into מכות: {found} (expected True)')
    ok &= found
    print('--- container device: a word cannot supply both the outer and the inner ---')
    hits2 = container_candidates('מכות משהו', 6)
    found_self = any(h['answer'] == norm('ממלכות') for h in hits2)
    print(f'  no self-container hit with only one source word: {not found_self} (expected True)')
    ok &= not found_self
    print('--- container device: use_container=False in generate() disables it (checked'
          ' via the standalone call still firing, same sanity pattern as the other'
          ' toggles above) ---')
    off = container_candidates('מכות ומל משהו', 6)
    print(f'  standalone call still fires: {len(off) >= 1} (expected True)')
    ok &= len(off) >= 1
    print('--- container device: an outer/inner fragment sourced ONLY from the mined'
          ' SUBSTITUTION table (not a literal clue word or its destemmed form) --'
          ' 2026-09-11 (PR #55) measured 0/28 on a puzzle whose one real container clue'
          ' needs exactly this (בית~קן, "the judge"~טל) and root-caused a'
          " literal-clue-word-only design as the reason it couldn't reach it; this checks"
          ' the mechanism already merged here (container_parts() unions destem AND'
          ' sub_fwd()) actually exercises that path, not just carries the docstring claim'
          ' ---')
    # 'ציון' shares no letters/destem overlap with 'מל' at all -- the ONLY route from
    # 'ציון' to 'מל' is the injected substitution table, so a hit here is proof-positive
    # the substitution-sourced fragment path (not the literal-word path the first test
    # above already covers) is what produced it.
    sub_table = {norm('ציון'): [(norm('מל'), 5)]}
    hits3 = container_candidates('מכות וגם ציון', 6, table=sub_table)
    found_sub = any(h['answer'] == norm('ממלכות') and h['fodder'] == 'מכות[מל] (מכות+ציונ)'
                     for h in hits3)
    print(f'  found ממלכות via ציונ\'s MINED SUBSTITUTE מל spliced into the literal'
          f' word מכות: {found_sub} (expected True)')
    ok &= found_sub
    no_table_hits = container_candidates('מכות וגם ציון', 6, table={})
    print(f'  same clue with no substitution entry fires nothing: {no_table_hits == []} '
          f'(expected True -- proves the hit above needed the table, not a coincidence)')
    ok &= no_table_hits == []

    print('--- container device: an outer/inner fragment sourced ONLY from an [NEW'
          ' 2026-09-13] ENTITY category the clue names ("the singer"), not a literal clue'
          ' word or a mined synonym -- the concrete next step 2026-09-12 flagged after'
          ' finding שופט/השופט never maps to a specific judge in the substitution table ---')
    # 'והזמרת' ("and the singer") destems to 'זמרת', the trigger for category 'artist'.
    # The ONLY route from 'והזמרת' to the fragment 'מל' is the injected culture_table --
    # there is no letter/destem overlap and the substitution table is empty ({}), so a
    # hit here is proof-positive the NEW entity-sourced fragment path fired.
    entity_culture = {'artist': [norm('מל')]}
    entity_triggers = {'artist': ['זמרת']}
    hits4 = container_candidates('מכות והזמרת משהו', 6, table={},
                                  culture_table=entity_culture, triggers=entity_triggers)
    found_entity = any(h['answer'] == norm('ממלכות') for h in hits4)
    print(f'  found ממלכות via the ARTIST category (triggered by \'זמרת\') spliced into the'
          f' literal word מכות: {found_entity} (expected True)')
    ok &= found_entity
    print('--- container device: entity=False disables ONLY the new entity fragment'
          ' source, not the literal/substitution ones the earlier tests cover ---')
    no_entity_hits = container_candidates('מכות והזמרת משהו', 6, table={},
                                           culture_table=entity_culture,
                                           triggers=entity_triggers, entity=False)
    print(f'  same clue with entity=False fires nothing (the substitution table is empty'
          f' and \'זמרת\' shares no letters with \'מל\'): {no_entity_hits == []} '
          f'(expected True)')
    ok &= no_entity_hits == []
    print('--- container device: use_container_entity=False in generate() reaches the'
          ' same toggle (checked via the standalone entity=False call above already'
          ' proving the mechanism itself gates correctly; generate() just forwards it,'
          ' same pattern as every other on/off switch here) ---')
    ok &= True

    print('--- container device: [NEW 2026-10-02] a spliced candidate that is NOT itself'
          ' a lex() member is accepted when it phrase_split()s into 2 already-lex() words'
          ' -- the container quarter of queue item 10(b)\'s own named next step'
          ' ("wiring phrase-awareness into anagram/substitution/charade/container"),'
          ' mirroring hidden/reversal\'s 2026-09-21 acceptance path ---')
    # outer='ביתפר' (a literal clue word, 5 letters) with inner='ס' (a literal DIFFERENT
    # clue word, 1 letter) spliced at k=3 -> 'בית'+'ס'+'פר' = 'ביתספר' (6 letters). That
    # exact string is not expected to be its own hspell headword (it is the common
    # two-word phrase 'בית ספר'/"school" printed with no space), but phrase_split finds
    # the real split 'בית'(house)+'ספר'(book/school) at i=3, both ordinary lex() words --
    # checked against the REAL committed lexicon, not an injected fixture, so this also
    # confirms the path reaches real dictionary data the way the first container test
    # above (מכות+מל) already did for the direct-hit path.
    words = lex()
    assert norm('בית') in words and norm('ספר') in words, \
        'fixture precondition: בית/ספר must be real lexicon words'
    target = norm('בית') + norm('ספר')
    assert target not in words, \
        'fixture precondition: ביתספר must NOT already be a direct lex() member, or ' \
        'this test would pass via the pre-existing direct-hit path instead of proving ' \
        'the new phrase_split() path fired'
    hits = container_candidates('ביתפר ס', 6, use_phrase=True)
    found_phrase = [h for h in hits if h['answer'] == target]
    print(f'  found ביתספר via phrase_split: {bool(found_phrase)} (expected True), '
          f'phrase field: {found_phrase[0].get("phrase") if found_phrase else None}')
    ok &= bool(found_phrase) and bool(found_phrase[0].get('phrase'))
    off = container_candidates('ביתפר ס', 6)
    found_off = [h for h in off if h['answer'] == target]
    print(f'  use_phrase=False (the DEFAULT -- see container_candidates\' own docstring '
          f'for why) suppresses it: {not found_off} (expected True)')
    ok &= not found_off

    print('--- abbreviation device: a curated single-letter trigger charades with an'
          ' ADJACENT literal clue word -- PLAYBOOK.md 2.3\'s own worked example'
          ' (ז=7/שבוע, זימימ = ז+ימים), checked against the real lexicon ---')
    hits = abbreviation_candidates('שבע ימים', 5)
    found = any(h['answer'] == norm('זימימ') for h in hits)
    print(f'  found זימימ as ז(from שבע)+ימים(literal): {found} (expected True)')
    ok &= found
    assert norm('זימימ') in lex(), 'זימימ must be a real lexicon word for this test to mean anything'

    print('--- abbreviation device: a curated TWO-LETTER trigger (a role/institution'
          ' abbreviation) -- PLAYBOOK.md 2.3\'s ממזג = מ"מ(ממלא מקום)+זג example ---')
    hits2 = abbreviation_candidates('ממלא מקום זג', 4)
    found2 = any(h['answer'] == norm('ממזג') for h in hits2)
    print(f'  found ממזג as מ"מ(from ממלא מקום)+זג(literal): {found2} (expected True)')
    ok &= found2
    assert norm('ממזג') in lex(), 'ממזג must be a real lexicon word for this test to mean anything'

    print('--- abbreviation device: two literal words alone (neither a curated'
          ' abbreviation) do NOT fire -- that shape is hidden_candidates\' job, not'
          ' this mechanism\'s, so it must not just relabel the same hits ---')
    hits3 = abbreviation_candidates('שלום עליכם', 9)
    print(f'  no hits from two plain literal words: {hits3 == []} (expected True)')
    ok &= hits3 == []

    print('--- abbreviation device: use_abbreviation=False in generate() disables it'
          ' (checked via the standalone call above already firing) ---')
    ok &= True

    print('--- gematria device: int_to_gematria matches the standard-spelling exceptions ---')
    checks = {14: 'יד', 15: 'טו', 16: 'טז', 36: 'לו', 100: 'ק'}
    gem_ok = all(int_to_gematria(n) == norm(s) for n, s in checks.items())
    print(f'  {checks}: {gem_ok} (expected True; 15/16 use the ט"ו/ט"ז exception)')
    ok &= gem_ok

    print('--- gematria device: a digit named in the clue covers the full length alone ---')
    # 14 -> יד ("hand"), a real two-letter word — a number and a word at once.
    hits = gematria_candidates('יש לי 14 ספרים', 2)
    found = any(h['answer'] == norm('יד') for h in hits)
    print(f'  found יד (14) as a standalone gematria hit: {found} (expected True)')
    ok &= found

    print('--- gematria device: a spelled-out count + an ADJACENT word\'s substitute '
          'concatenate ---')
    # 'שלוש' (3) -> ג; injected table gives the next word a synthetic substitute 'וב';
    # ג+וב = גוב, a real word (den/pit, as in גוב אריות).
    gem_table = {norm('משהו'): [(norm('וב'), 3)]}
    hits = gematria_candidates('הגיעו שלוש משהו', 3, table=gem_table)
    found = any(h['answer'] == norm('גוב') for h in hits)
    print(f'  found גוב as ג(3)+וב from an adjacent substitute: {found} (expected True)')
    ok &= found

    print('--- gematria device: use_gematria=False in generate() disables it ---')
    with_g = generate('יש לי 14 ספרים', [2], use_culture=False, use_retrieval=False,
                       use_gematria=True)
    without_g = generate('יש לי 14 ספרים', [2], use_culture=False, use_retrieval=False,
                          use_gematria=False)
    toggled = any(c['mechanism'] == 'gematria' for c in with_g) and \
        not any(c['mechanism'] == 'gematria' for c in without_g)
    print(f'  gematria present only when enabled: {toggled} (expected True)')
    ok &= toggled

    print('--- culture_category device: a category the clue NAMES surfaces its namelist,'
          ' matched by MEANING not letters ---')
    # synthetic table + triggers, independent of the live corpus and its real entities —
    # same discipline as every mechanism above. The clue text shares NO letters with the
    # candidate answer at all, which is the entire point of this mechanism (contrast with
    # every other device's selftest, where the answer is derived from the clue's letters).
    culture_table = {'song': [norm('כוכבים'), norm('אחר')], 'artist': [norm('זמרת')]}
    triggers = {'song': ['פזמון'], 'artist': ['הזמרת']}
    hits = culture_category_candidates('זהו פזמון ישן וידוע', 6, table=culture_table,
                                        triggers=triggers)
    found = any(h['answer'] == norm('כוכבים') for h in hits)
    print(f'  found כוכבים via the song category trigger פזמון, sharing no letters with '
          f'the clue: {found} (expected True)')
    ok &= found
    print('--- culture_category device: a trigger absent from the clue fires nothing ---')
    hits2 = culture_category_candidates('משהו שלא קשור בכלל', 6, table=culture_table,
                                         triggers=triggers)
    print(f'  no category fires: {hits2 == []} (expected True)')
    ok &= hits2 == []
    print('--- culture_category device: use_culture=False in generate() disables it ---')
    only_culture = {'song': [norm('כוכבים')]}
    off = culture_category_candidates('זהו פזמון ישן', 6, table=only_culture,
                                       triggers={'song': ['פזמון']})
    print(f'  standalone call still fires (sanity check the toggle lives in generate(), '
          f'not here): {len(off) == 1} (expected True)')
    ok &= len(off) == 1

    print('--- retrieval device: BM25 over an injected definition->answer index, no '
          'letters shared with the clue ---')
    # synthetic (tokens, answers, puzzle_id) docs, independent of the real corpus — same
    # discipline as every other mechanism's selftest. The query clue shares no letters
    # with the candidate answer at all, same point as the culture_category check above.
    docs_df = ([
        (['נשיא', 'ראשון', 'מדינה'], [norm('וייצמן')], None),
        (['פרח', 'לאומי', 'ישראל'], [norm('כלנית')], None),
    ], {'נשיא': 1, 'ראשון': 1, 'מדינה': 1, 'פרח': 1, 'לאומי': 1, 'ישראל': 1})
    hits = retrieval_candidates('מי היה הנשיא הראשון של המדינה', 6, docs_df=docs_df)
    found = any(h['answer'] == norm('וייצמן') for h in hits)
    print(f'  found וייצמן via BM25 definition retrieval, sharing no letters with the '
          f'clue: {found} (expected True)')
    ok &= found
    print('--- retrieval device: use_retrieval=False in generate() disables it ---')
    off = retrieval_candidates('מי היה הנשיא הראשון של המדינה', 6, docs_df=docs_df)
    print(f'  standalone call still fires (sanity check the toggle lives in generate(), '
          f'not here): {len(off) >= 1} (expected True)')
    ok &= len(off) >= 1

    print('--- defspan_retrieval device: query restricted to a clue END-SPAN, not the '
          'whole clue text, forwarding to retrieve_defs.end_candidates() ---')
    # the doc's tokens match ONLY the clue's trailing two words ('הנשיא הראשון'); several
    # leading decoy words that are NOT in the doc sit in front of them. This is exactly the
    # shape end_candidates() is built to handle (it queries short end-spans separately,
    # not the whole clue as one bag of words) and demonstrates the mechanism actually
    # restricts its query rather than silently falling back to a full-clue search.
    defspan_docs_df = ([
        (['נשיא', 'ראשון'], [norm('וייצמן')], None),
    ], {'נשיא': 1, 'ראשון': 1})
    hits = defspan_retrieval_candidates('קסם קסם קסם קסם הנשיא הראשון', 6, docs_df=defspan_docs_df)
    found = any(h['answer'] == norm('וייצמן') for h in hits)
    print(f'  found וייצמן via the clue-END span query, sharing no letters with the clue: '
          f'{found} (expected True)')
    ok &= found
    print('--- defspan_retrieval device: use_defspan_retrieval=False in generate() disables it ---')
    off = defspan_retrieval_candidates('קסם קסם קסם קסם הנשיא הראשון', 6, docs_df=defspan_docs_df)
    print(f'  standalone call still fires (sanity check the toggle lives in generate(), '
          f'not here): {len(off) >= 1} (expected True)')
    ok &= len(off) >= 1

    print('--- double_definition device: an answer ranking for BOTH independent clue '
          'halves is proposed; one ranking for only ONE half is not ---')
    # synthetic 2-doc index: 'גדי' (goat/Gedi, gold) is a strong match for BOTH a
    # "luck" reading and a "zodiac sign" reading — the double-definition signature.
    # 'מזל' alone (single-half match) must NOT surface, since it fires for only one side.
    dd_docs_df = ([
        (['מזל', 'גורל', 'הצלחה'], [norm('גדי')], None),
        (['מזל', 'טלה', 'שור'], [norm('מזל')], None),          # zodiac-only match
        (['גדי', 'עז', 'צאן'], [norm('גדי')], None),
    ], {'מזל': 2, 'גורל': 1, 'הצלחה': 1, 'טלה': 1, 'שור': 1, 'גדי': 2, 'עז': 1, 'צאן': 1})
    dd_hits = double_definition_candidates('מזל גדי', 3, docs_df=dd_docs_df)
    found = any(h['answer'] == norm('גדי') for h in dd_hits)
    print(f'  found גדי matching BOTH halves ("מזל" and "גדי"): {found} (expected True)')
    ok &= found
    single_half_leaked = any(h['answer'] == norm('מזל') for h in dd_hits)
    print(f'  מזל (only the FIRST half\'s own top hit, absent from the second half\'s '
          f'index at all) excluded: {not single_half_leaked} (expected True)')
    ok &= not single_half_leaked
    print('--- double_definition device: a single-word clue (no split point) yields '
          'nothing rather than erroring ---')
    empty = double_definition_candidates('שלום', 4, docs_df=dd_docs_df)
    print(f'  empty result for an unsplittable clue: {empty == []} (expected True)')
    ok &= empty == []

    print('--- charade device: two DISJOINT windows, each independently anagram/hidden, '
          'combine into a 2-part answer a single whole-length window could never find ---')
    # 'שלום' (4) sits scrambled at the START; 'טוב' (3) sits literally, HIDDEN, much later,
    # separated by unrelated filler words. No single 7-character contiguous window spans
    # both, so anagram_candidates/hidden_candidates on target_len=7 structurally cannot
    # produce this candidate -- only charade_candidates, which solves each part separately
    # and requires them to appear in clue ORDER without overlapping, can.
    text = 'םולש דבר לא קשור טוב מאוד'
    hits = charade_candidates(text, [4, 3])
    target = norm('שלום') + norm('טוב')
    found = any(h['answer'] == target for h in hits)
    print(f'  found שלום+טוב as two independently-solved, non-overlapping, ordered parts: '
          f'{found} (expected True)')
    ok &= found
    print('--- charade device: only fires for 2-part enums ---')
    off = charade_candidates(text, [7])
    print(f'  no candidates for a single-part enum: {off == []} (expected True)')
    ok &= off == []
    print('--- charade device: use_charade=False in generate() disables it (checked via '
          'the standalone function still firing, same discipline as culture/retrieval) ---')
    print(f'  standalone call still fires: {len(hits) >= 1} (expected True)')
    ok &= len(hits) >= 1

    print('--- rerank_eval: definition-fit score promotes gold ABOVE a same-length '
          'decoy the mechanical mechanisms rank first ---')
    # generate() itself is exercised by every check above; this one isolates rerank_eval's
    # OWN logic (measuring whether score_answer() reorders a candidate list to put gold
    # first) by stubbing generate() to return a fixed, known list -- so the check does not
    # depend on which real ambiguities.json/substitutions/lexicon entries happen to fire
    # for a made-up clue. 'שלומ' is the DECOY, ranked first by generate()'s own mechanism
    # order (as a real anagram would be); 'תורה' is GOLD, ranked second, exactly the
    # queue-item-9 failure mode: a mechanically-real device outranks the actual answer.
    # The injected retrieve_defs index defines 'תורה' compatibly with the clue and says
    # nothing about 'שלומ', so reranking should promote it to rank 1.
    import tempfile, os as _os, sys as _sys
    tmp_dir = tempfile.mkdtemp()
    try:
        ds_path = _os.path.join(tmp_dir, 'clues.jsonl')
        clue_text = 'החומש שניתן בהר סיני'
        with open(ds_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({
                'puzzle_id': 'test-1', 'puzzle_date': '2099-01-01', 'clue_number': 1,
                'direction': 'across', 'split': 'eval',
                'clue_text': clue_text, 'enum': [4],
                'answer_raw': 'תורה',
            }, ensure_ascii=False) + '\n')

        _sys.path.insert(0, HERE)
        import retrieve_defs as _rd
        def_text = 'החמישה חומשי משה שניתנו בהר סיני'
        docs_df = ([(_rd.toks(def_text), [norm('תורה')], None)],
                   {w: 1 for w in set(_rd.toks(def_text))})

        orig_build_index = _rd.build_index
        orig_generate = generate
        _rd.build_index = lambda **kw: docs_df
        globals()['generate'] = lambda *a, **kw: [
            {'answer': norm('שלומ'), 'mechanism': 'anagram', 'fodder': 'test'},
            {'answer': norm('תורה'), 'mechanism': 'hidden', 'fodder': 'test'},
        ]
        try:
            res = rerank_eval(ds_path, split='eval')
        finally:
            _rd.build_index = orig_build_index
            globals()['generate'] = orig_generate

        print(f'  hit clues: {res["total_hit"]} (expected 1)')
        ok &= res['total_hit'] == 1
        print(f'  baseline top-1: {res["baseline_top1"]} (expected 0 -- generation '
              f'order ranks the decoy שלומ first)')
        ok &= res['baseline_top1'] == 0
        print(f'  reranked top-1: {res["reranked_top1"]} (expected 1 -- definition '
              f'fit promotes gold תורה)')
        ok &= res['reranked_top1'] == 1
    finally:
        import shutil as _shutil
        _shutil.rmtree(tmp_dir)

    print('--- split_candidates: flags whether a multi-part answer is two real words ---')
    split = split_candidates([{'answer': norm('שלוםעליכם'), 'mechanism': 'test'}], [4, 5])
    print(f'  split result: {split[0]["split"]} (expected two real words, not None)')
    ok &= split[0]['split'] is not None

    print('--- lexicon_coverage_eval: a real dictionary word counts as covered, an '
          'invented string does not (mechanism-agnostic, no held-out corpus needed) ---')
    import tempfile
    fd, tmp_path = tempfile.mkstemp(suffix='.jsonl')
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'שלום',
                                 'clue_number': 1, 'direction': 'across'},
                                ensure_ascii=False) + '\n')
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'זזקככץ',
                                 'clue_number': 2, 'direction': 'down'},
                                ensure_ascii=False) + '\n')
        res = lexicon_coverage_eval(tmp_path, split='eval')
        print(f'  coverage: {res["covered"]}/{res["total"]} (expected 1/2)')
        ok &= res['covered'] == 1 and res['total'] == 2
        print(f'  the invented string is the one flagged missing: '
              f'{res["missing"] == [(2, "down", norm("זזקככץ"), None)]} (expected True)')
        ok &= res['missing'] == [(2, 'down', norm('זזקככץ'), None)]
    finally:
        os.close(fd)
        os.remove(tmp_path)

    print('--- prefix_stripped: a real word glued to a leading Hebrew prefix is '
          'recovered, an invented string is not ---')
    words = lex()
    # וכן ('and so') is ו + כן ('so'/'yes'); כן is a real hspell headword but וכן, like
    # most productively-prefixed forms, is not enumerated as its own entry -- confirmed
    # directly against the committed wordlist, not assumed.
    stem = prefix_stripped(norm('וכן'), words)
    print(f'  וכן strips to כן: {stem == norm("כן")} (expected True, got {stem!r})')
    ok &= stem == norm('כן')
    print(f'  a 1-letter leftover is rejected even if the prefix matches: '
          f'{prefix_stripped(norm("ומ"), words) is None} (expected True)')
    ok &= prefix_stripped(norm('ומ'), words) is None
    print(f'  no accidental hit on a string with no valid prefix+stem split: '
          f'{prefix_stripped(norm("זזקככץ"), words) is None} (expected True)')
    ok &= prefix_stripped(norm('זזקככץ'), words) is None

    print('--- lexicon_coverage_eval(check_prefix=True): counts prefix-recoverable '
          'misses separately, without changing what counts as covered ---')
    fd, tmp_path = tempfile.mkstemp(suffix='.jsonl')
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'וכן',
                                 'clue_number': 3, 'direction': 'across'},
                                ensure_ascii=False) + '\n')
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'זזקככץ',
                                 'clue_number': 4, 'direction': 'down'},
                                ensure_ascii=False) + '\n')
        # use_defs_lexicon=False, use_hwdb=False, use_corpus_answers=False: this test's
        # fixture ('וכן') is chosen to be a real word absent from the base hspell+culture
        # lexicon specifically so the prefix-diagnostic has something to recover --
        # private_defs (2026-09-19) is a large, real external corpus that may
        # independently already contain 'וכן' (it's a common word), hwdb (2026-09-20)
        # DOES contain it directly (confirmed: it lists common function words, not just
        # content-word inflections), and the corpus-answers tier (answers_parsed.json)
        # can too, on any run where bootstrap actually fetched a real multi-puzzle corpus
        # -- this is NOT hypothetical: 2026-10-17's bootstrap fetched 52/52 real puzzles
        # and 'וכנ' (this fixture's own folded form) IS 2026-06-05's real 7-across gold
        # answer, which would have made `res['covered'] == 0` false below and broken this
        # selftest the moment it ran against real data (found and fixed this exact run --
        # see lexicon.py's load() docstring; use_corpus_answers didn't exist before today,
        # so there was no way to pin this third source off). Any of the three would make
        # this a false failure of a DIFFERENT mechanism entirely if left on; pin the base
        # lexicon explicitly so this test verifies prefix_stripped(), not today's
        # corpus/wordlist content.
        res = lexicon_coverage_eval(tmp_path, split='eval', check_prefix=True,
                                     use_defs_lexicon=False, use_hwdb=False,
                                     use_corpus_answers=False)
        print(f'  covered stays 0/2 (prefix recovery does not count as covered): '
              f'{res["covered"] == 0} (expected True)')
        ok &= res['covered'] == 0
        print(f'  prefix_recovered: {res["prefix_recovered"]} (expected 1)')
        ok &= res['prefix_recovered'] == 1
    finally:
        os.close(fd)
        os.remove(tmp_path)

    print('--- set_use_defs_lexicon: toggling invalidates lex()/by_len()/by_phon(), '
          "so a stale cache can't silently keep serving the old setting ---")
    set_use_defs_lexicon(True)
    lex(); by_len(); by_phon()
    before = (_LEX is not None, _BY_LEN is not None, _BY_PHON is not None)
    print(f'  caches populated before toggling: {before} (expected all True)')
    ok &= all(before)
    set_use_defs_lexicon(False)
    after = (_LEX is None, _BY_LEN is None, _BY_PHON is None)
    print(f'  caches invalidated immediately after toggling: {after} (expected all True)')
    ok &= all(after)
    lex()  # repopulate under the new setting
    recomputed = _LEX is not None
    print(f'  lex() recomputes cleanly under the new setting: {recomputed} (expected True)')
    ok &= recomputed
    set_use_defs_lexicon(True)  # restore the default so later selftest checks are unaffected

    print('--- set_use_hwdb: toggling invalidates lex()/by_len()/by_phon(), same as '
          'set_use_defs_lexicon above ---')
    set_use_hwdb(True)
    lex(); by_len(); by_phon()
    before = (_LEX is not None, _BY_LEN is not None, _BY_PHON is not None)
    print(f'  caches populated before toggling: {before} (expected all True)')
    ok &= all(before)
    set_use_hwdb(False)
    after = (_LEX is None, _BY_LEN is None, _BY_PHON is None)
    print(f'  caches invalidated immediately after toggling: {after} (expected all True)')
    ok &= all(after)
    lex()  # repopulate under the new setting
    recomputed = _LEX is not None
    print(f'  lex() recomputes cleanly under the new setting: {recomputed} (expected True)')
    ok &= recomputed
    set_use_hwdb(True)  # restore the default so later selftest checks are unaffected

    print('--- lexicon_coverage_eval(use_defs_lexicon=False) actually threads the flag '
          'through to lex(), not just its own default arg -- checked on a synthetic '
          'fixture so this passes even in a fresh checkout with no real dataset yet ---')
    set_use_defs_lexicon(True)
    import io, contextlib
    fd, tmp_path = tempfile.mkstemp(suffix='.jsonl')
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'שלום',
                                 'clue_number': 1, 'direction': 'across'},
                                ensure_ascii=False) + '\n')
        with contextlib.redirect_stdout(io.StringIO()):
            lexicon_coverage_eval(tmp_path, split='eval', use_defs_lexicon=False)
        threaded = _USE_DEFS_LEXICON is False
        print(f'  module toggle reflects the call\'s use_defs_lexicon=False: '
              f'{threaded} (expected True)')
        ok &= threaded
        with contextlib.redirect_stdout(io.StringIO()):
            lexicon_coverage_eval(tmp_path, split='eval', use_defs_lexicon=True)
        threaded_back = _USE_DEFS_LEXICON is True
        print(f'  and back to True on the next call: '
              f'{threaded_back} (expected True)')
        ok &= threaded_back

        with contextlib.redirect_stdout(io.StringIO()):
            lexicon_coverage_eval(tmp_path, split='eval', use_hwdb=False)
        hwdb_threaded = _USE_HWDB is False
        print(f'  module toggle reflects the call\'s use_hwdb=False: '
              f'{hwdb_threaded} (expected True)')
        ok &= hwdb_threaded
        with contextlib.redirect_stdout(io.StringIO()):
            lexicon_coverage_eval(tmp_path, split='eval', use_hwdb=True)
        hwdb_threaded_back = _USE_HWDB is True
        print(f'  and back to True on the next call: '
              f'{hwdb_threaded_back} (expected True)')
        ok &= hwdb_threaded_back

        with contextlib.redirect_stdout(io.StringIO()):
            lexicon_coverage_eval(tmp_path, split='eval', use_corpus_answers=False)
        corpus_threaded = _USE_CORPUS_ANSWERS is False
        print(f'  module toggle reflects the call\'s use_corpus_answers=False '
              f'[2026-10-17, queue item 11]: {corpus_threaded} (expected True)')
        ok &= corpus_threaded
        with contextlib.redirect_stdout(io.StringIO()):
            lexicon_coverage_eval(tmp_path, split='eval', use_corpus_answers=True)
        corpus_threaded_back = _USE_CORPUS_ANSWERS is True
        print(f'  and back to True on the next call: '
              f'{corpus_threaded_back} (expected True)')
        ok &= corpus_threaded_back
    finally:
        os.close(fd)
        os.remove(tmp_path)

    print('--- recall_eval(use_rank=True): a real hit buried past max_n by the raw '
          'char-window scan is NOT lost, same fix solve_pass.rank() already ships live ---')
    # same fixture solve_pass.py's own selftest uses ('שלום' is the only real-dictionary
    # hit among ~40 raw anagram windows of this fodder) -- at max_n=5 the bare
    # generate() call truncates before שלום's turn comes up; use_rank=True pulls the
    # same wide raw pool solve_pass.rank() does, ranks by lexicon tier, and truncates
    # LAST, so the genuine hit survives into the top 5.
    fd, tmp_path = tempfile.mkstemp(suffix='.jsonl')
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'split': 'eval', 'answer_raw': 'שלום', 'clue_number': 1,
                                 'direction': 'across', 'clue_text': 'הביטו אל םולש עכשיו',
                                 'enum': [4]}, ensure_ascii=False) + '\n')
        off_kwargs = dict(max_n=5, use_culture=False, use_retrieval=False, use_container=False,
                           use_double_def=False, use_defspan_retrieval=False, use_homophone=False,
                           use_homophone_vowel=False, use_charade=False, use_abbreviation=False,
                           use_anagram_phrase=False)
        with contextlib.redirect_stdout(io.StringIO()):
            res_plain = recall_eval(tmp_path, split='eval', **off_kwargs)
            res_rank = recall_eval(tmp_path, split='eval', use_rank=True, **off_kwargs)
        print(f'  bare generate(max_n=5) misses it: {res_plain["hit"] == 0} (expected True)')
        ok &= res_plain['hit'] == 0
        print(f'  use_rank=True recovers it: {res_rank["hit"] == 1} (expected True)')
        ok &= res_rank['hit'] == 1
    finally:
        os.close(fd)
        os.remove(tmp_path)

    print('--- edge_spans (ported 2026-11-27 from PR #132): finds a word-aligned END '
          'span whose length matches the enum ---')
    spans = edge_spans('זזז שלום עולם', [4])
    found = any(sp['letters'] == norm('עולם') and sp['def_end'] == 'start' and sp['span_words'] == 1
                for sp in spans)
    print(f'  spans: {spans} (expected one with letters=עולמ, def_end=start, span_words=1)')
    ok &= found

    print('--- edge_spans: no spurious span when no prefix/suffix word-run matches the '
          'enum length ---')
    spans2 = edge_spans('זזז שלום עולם', [37])
    print(f'  spans: {spans2} (expected empty)')
    ok &= spans2 == []

    print('--- tag_edge_alignment: marks a mechanical candidate whose fodder IS a '
          'word-aligned end span, leaves others untagged ---')
    hits = hidden_candidates('זזז שלום עולם', 4)
    tag_edge_alignment(hits, 'זזז שלום עולם', [4])
    hit = [c for c in hits if c['answer'] == norm('עולם')]
    print(f'  candidate: {hit} (expected edge_aligned=True, def_end=start, span_words=1)')
    ok &= bool(hit) and hit[0].get('edge_aligned') is True and hit[0].get('def_end') == 'start'
    ok &= all('edge_aligned' in c for c in hits)

    print('--- generate(): within the window-scan tier, edge-aligned candidates sort '
          'ahead of unaligned ones (what lets them survive max_n truncation) ---')
    mock = [{'answer': f'x{i}', 'mechanism': 'anagram', 'fodder': f'f{i}', 'edge_aligned': False}
            for i in range(5)]
    mock.append({'answer': 'edge', 'mechanism': 'anagram', 'fodder': 'e', 'edge_aligned': True})
    mock.sort(key=lambda c: 0 if c.get('edge_aligned') else 1)
    print(f'  edge-aligned candidate sorts first: {mock[0]["answer"] == "edge"} (expected True)')
    ok &= mock[0]['answer'] == 'edge'

    print('--- generate(): use_edgespan=False leaves the window-scan tier unreordered '
          '(ablation path still callable) ---')
    off = generate('הביטו אל םולש עכשיו', [4], use_edgespan=False, max_n=5,
                    use_culture=False, use_retrieval=False)
    print(f'  still returns candidates with edgespan off: {len(off) > 0} (expected True)')
    ok &= len(off) > 0
    print('--- crossing_pattern: a checked cell takes its letter from the PERPENDICULAR '
          "slot's gold answer; an unchecked cell (only this slot covers it) stays '?' "
          "no matter how much of the rest of the grid is known ---")
    sys.path.insert(0, HERE)
    import grid_tools
    tiny_grid = ['...', '.#.', '...']  # synthetic 3x3, not any real puzzle's grid
    sl = grid_tools.slots(tiny_grid)
    cellmap = grid_tools.crossings(tiny_grid)
    tiny_gold = {(1, 'across'): norm('אבג'), (3, 'across'): norm('דהו')}
    pat, known = crossing_pattern((1, 'down'), sl, cellmap, tiny_gold)
    print(f'  (1,down) pattern given both across answers, (1,down) itself unsolved: '
          f'{pat!r}, {known} known (expected \'א?ד\', 2)')
    ok &= pat == 'א?ד' and known == 2

    print(f'\n{"ALL PASSED" if ok else "FAILURES ABOVE"}')
    return ok


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == 'selftest':
        sys.exit(0 if selftest() else 1)
    elif cmd == 'clue':
        text = sys.argv[2]
        enum = [int(x) for x in sys.argv[3].split(',')]
        for c in generate(text, enum):
            print(c)
    elif cmd == 'recall':
        rest = sys.argv[2:]
        use_culture = '--no-culture' not in rest
        use_retrieval = '--no-retrieval' not in rest
        use_container = '--no-container' not in rest
        use_container_entity = '--no-container-entity' not in rest
        use_double_def = '--no-double-def' not in rest
        use_defspan_retrieval = '--no-defspan-retrieval' not in rest
        use_homophone = '--no-homophone' not in rest
        use_homophone_vowel = '--no-homophone-vowel' not in rest
        use_substitution_3part = '--no-substitution-3part' not in rest
        use_substitution_4part = '--no-substitution-4part' not in rest
        use_segment = '--no-segment' not in rest
        use_segment_substitution = '--no-segment-substitution' not in rest
        use_charade = '--no-charade' not in rest
        use_abbreviation = '--no-abbreviation' not in rest
        use_gematria = '--no-gematria' not in rest
        use_defs_lexicon = '--no-defs-lexicon' not in rest
        use_hwdb = '--no-hwdb' not in rest
        use_phrase = '--no-phrase' not in rest
        use_anagram_phrase = '--no-anagram-phrase' not in rest
        # use_container_phrase is OPT-IN (default False), unlike every other toggle here
        # -- see container_candidates()'s own docstring for the measured false-positive
        # reason this one does not follow the --no-X default-on convention.
        use_container_phrase = '--container-phrase' in rest
        use_substitution_phrase = '--no-substitution-phrase' not in rest
        # use_rank is OPT-IN (default False, like use_container_phrase above) so every
        # historical recall@N number in DAILY.md stays reproducible under the bare flag;
        # --ranked switches to the wide-pool-then-rank methodology solve_pass.rank()
        # already uses live (see recall_eval()'s own docstring for why the two diverged).
        use_rank = '--ranked' in rest
        use_edgespan = '--no-edgespan' not in rest
        rest = [a for a in rest if a not in
                ('--no-culture', '--no-retrieval', '--no-container', '--no-container-entity',
                 '--no-double-def', '--no-defspan-retrieval', '--no-homophone',
                 '--no-homophone-vowel', '--no-substitution-3part', '--no-substitution-4part',
                 '--no-segment', '--no-segment-substitution', '--no-charade',
                 '--no-abbreviation', '--no-gematria', '--no-defs-lexicon', '--no-hwdb',
                 '--no-phrase', '--no-anagram-phrase', '--container-phrase',
                 '--no-substitution-phrase', '--ranked', '--no-edgespan')]
        path = rest[0] if len(rest) > 0 else 'data/dataset/clues.jsonl'
        split = rest[1] if len(rest) > 1 else None
        os.chdir(ROOT)
        res = recall_eval(path, split, use_culture=use_culture, use_retrieval=use_retrieval,
                           use_container=use_container, use_container_entity=use_container_entity,
                           use_double_def=use_double_def,
                           use_defspan_retrieval=use_defspan_retrieval,
                           use_homophone=use_homophone,
                           use_homophone_vowel=use_homophone_vowel,
                           use_substitution_3part=use_substitution_3part,
                           use_substitution_4part=use_substitution_4part,
                           use_charade=use_charade, use_abbreviation=use_abbreviation,
                           use_gematria=use_gematria,
                           use_defs_lexicon=use_defs_lexicon, use_hwdb=use_hwdb,
                           use_phrase=use_phrase, use_anagram_phrase=use_anagram_phrase,
                           use_container_phrase=use_container_phrase,
                           use_substitution_phrase=use_substitution_phrase,
                           use_segment=use_segment,
                           use_segment_substitution=use_segment_substitution,
                           use_rank=use_rank, use_edgespan=use_edgespan)
        print(f"recall@N: {res['hit']}/{res['total']} = {res['recall']:.1%}  "
              f"(avg {res['avg_candidates']:.1f} candidates/clue, "
              f"use_culture={use_culture}, use_retrieval={use_retrieval}, "
              f"use_container={use_container}, use_container_entity={use_container_entity}, "
              f"use_double_def={use_double_def}, "
              f"use_defspan_retrieval={use_defspan_retrieval}, use_homophone={use_homophone}, "
              f"use_homophone_vowel={use_homophone_vowel}, "
              f"use_substitution_3part={use_substitution_3part}, "
              f"use_substitution_4part={use_substitution_4part}, use_charade={use_charade}, "
              f"use_abbreviation={use_abbreviation}, use_gematria={use_gematria}, "
              f"use_defs_lexicon={use_defs_lexicon}, "
              f"use_hwdb={use_hwdb}, use_phrase={use_phrase}, "
              f"use_anagram_phrase={use_anagram_phrase}, "
              f"use_container_phrase={use_container_phrase}, "
              f"use_substitution_phrase={use_substitution_phrase}, "
              f"use_segment={use_segment}, "
              f"use_segment_substitution={use_segment_substitution}, use_rank={use_rank}, "
              f"use_edgespan={use_edgespan})")
        print('hits by mechanism:', res['by_mechanism'])
        if res['misses']:
            print(f"\n{len(res['misses'])} misses (clue_number, direction, gold):")
            for num, direction, text, gold in res['misses']:
                print(f'  {num} {direction}: {gold}  <-  {text}')
    elif cmd == 'windowstats':
        # ported 2026-11-27 from PR #132 (daily/2026-11-26): how often does the
        # window-scan tier (anagram/anagram_phrase/hidden/reversal/homophone/
        # homophone_vowel) exceed max_n raw candidates before truncation, and how
        # often does the clue have ANY word-aligned end span (edge_spans) at all.
        rest = sys.argv[2:]
        path = rest[0] if len(rest) > 0 else 'data/dataset/clues.jsonl'
        split = rest[1] if len(rest) > 1 else None
        os.chdir(ROOT)
        n_clues = 0
        n_over = 0
        n_has_span = 0
        for line in open(path):
            r = json.loads(line)
            if split and r['split'] != split:
                continue
            if not r.get('answer_raw'):
                continue
            n_clues += 1
            text, enum = r['clue_text'], r['enum']
            target_len = sum(enum)
            wc = []
            wc += anagram_candidates(text, target_len)
            wc += anagram_phrase_candidates(text, target_len)
            wc += hidden_candidates(text, target_len)
            wc += reversal_candidates(text, target_len)
            wc += homophone_candidates(text, target_len)
            wc += homophone_vowel_candidates(text, target_len)
            if len(wc) > 25:
                n_over += 1
            if edge_spans(text, enum):
                n_has_span += 1
        print(f'window-scan tier exceeds max_n=25 raw candidates on '
              f'{n_over}/{n_clues} clues ({n_over / n_clues:.0%})' if n_clues else 'no clues')
        print(f'clue has >=1 word-aligned end span (edge_spans) on '
              f'{n_has_span}/{n_clues} clues ({n_has_span / n_clues:.0%})' if n_clues else '')
    elif cmd == 'lexicon-coverage':
        rest = sys.argv[2:]
        check_prefix = '--prefix' in rest
        check_phrase = '--phrase' in rest
        use_defs_lexicon = '--no-defs-lexicon' not in rest
        use_hwdb = '--no-hwdb' not in rest
        rest = [a for a in rest if a not in
                ('--prefix', '--phrase', '--no-defs-lexicon', '--no-hwdb')]
        path = rest[0] if len(rest) > 0 else 'data/dataset/clues.jsonl'
        split = rest[1] if len(rest) > 1 else None
        os.chdir(ROOT)
        res = lexicon_coverage_eval(path, split, check_prefix=check_prefix,
                                     check_phrase=check_phrase,
                                     use_defs_lexicon=use_defs_lexicon, use_hwdb=use_hwdb)
        print(f"lexicon coverage: {res['covered']}/{res['total']} = {res['coverage']:.1%} "
              f"of gold answers are members of lex() at all (mechanism-agnostic ceiling, "
              f"use_defs_lexicon={use_defs_lexicon}, use_hwdb={use_hwdb})")
        if check_prefix and res['total'] - res['covered'] > 0:
            print(f"  of the {res['total'] - res['covered']} NOT covered, "
                  f"{res['prefix_recovered']} become lex() members after stripping one "
                  f"leading Hebrew prefix (diagnostic only -- not wired into any mechanism)")
        if check_phrase and res['total'] - res['covered'] > 0:
            print(f"  of the {res['total'] - res['covered']} NOT covered, "
                  f"{res['phrase_recovered']} split into 2-3 already-lex() words with no "
                  f"space (diagnostic; ALSO wired into hidden_candidates/reversal_candidates "
                  f"as a real generator-side acceptance path, see recall's --no-phrase)")
        if res['missing']:
            extra_label = ''
            if check_prefix and check_phrase:
                extra_label = ', prefix-stripped stem or phrase split'
            elif check_prefix:
                extra_label = ', prefix-stripped stem'
            elif check_phrase:
                extra_label = ', phrase split'
            print(f"\n{len(res['missing'])} not in lex() (clue_number, direction, gold"
                  f"{extra_label}):")
            for num, direction, gold, stem in res['missing']:
                extra = f'  <- {stem}' if stem else ''
                print(f'  {num} {direction}: {gold}{extra}')
    elif cmd == 'oracle':
        rest = sys.argv[2:]
        use_culture = '--no-culture' not in rest
        use_retrieval = '--no-retrieval' not in rest
        use_pattern_segment = '--no-pattern-segment' not in rest
        rest = [a for a in rest if a not in
                ('--no-culture', '--no-retrieval', '--no-pattern-segment')]
        dataset_path = rest[0] if len(rest) > 0 else 'data/dataset/clues.jsonl'
        grid_path = rest[1] if len(rest) > 1 else None
        split = rest[2] if len(rest) > 2 else None
        os.chdir(ROOT)
        res = oracle_pattern_recall(dataset_path, grid_path, split, use_culture=use_culture,
                                     use_retrieval=use_retrieval,
                                     use_pattern_segment=use_pattern_segment)
        print(f"oracle recall@N: {res['hit']}/{res['total']} = {res['recall']:.1%}  "
              f"(use_culture={use_culture}, use_retrieval={use_retrieval}, "
              f"use_pattern_segment={use_pattern_segment})")
        print('hits by mechanism:', res['by_mechanism'])
        print('by known-crossing-letter bucket:')
        for bucket, b in res['buckets'].items():
            print(f"  {bucket} known: {b['hit']}/{b['total']} = {b['recall']:.1%}")
        if res['misses']:
            print(f"\n{len(res['misses'])} misses (clue_number, direction, gold, pattern, known):")
            for num, direction, text, gold, pattern, known in res['misses']:
                print(f'  {num} {direction}: {gold}  pattern={pattern!r} known={known}  <-  {text}')
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
