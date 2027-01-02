#!/usr/bin/env python3
"""Definition-fit scoring via a pretrained Hebrew transformer, as a SECOND, independent
re-ranker alongside solver/deffit.py — not a replacement for it.

WHY (queue item 9, DAILY.md's standing "sharpest gap"): `deffit.py` (built 2026-09-09,
extended 2026-09-10/10-07/10-20) scores a candidate by BM25 lexical overlap between the
clue's text and a corpus-attested gloss of the candidate (private_defs + fillbank.json).
Across FOUR independent measurements on real puzzles (2026-09-09, 09-10, 10-07, 10-20,
all in DAILY.md), one structural number never moved: `nonretrieval_scored_clues` — among
clues where a MECHANICAL (anagram/hidden/reversal/homograph/substitution/container)
candidate is on the table, the share that ALSO gets a non-zero def_fit score — stayed at
0/28 every single time, even after widening the pool 8x (10-20) and adding a second gloss
source (09-10). The diagnosed reason (deffit.py's own docstring): BM25 needs the clue's
and the gloss's TOKENS to overlap. A mechanical candidate's real-word meaning often has
nothing to do with the clue's own vocabulary (that is the whole point of e.g. a homograph
device: "the singer" and שרה share zero letters and zero likely corpus tokens), so lexical
overlap can structurally never fire there, independent of corpus size.

This module asks the same question — does the candidate's MEANING fit the clue, not just
its letters — with a signal that does not require shared vocabulary: cosine similarity
between dense embeddings from AlephBERT (biu-nlp/alephbert-base, HuggingFace), a
general-purpose Hebrew BERT. Two prior research passes (2026-08-24/08-25, RESEARCH.md)
checked Hebrew WordNet for this role and judged it real but wrong-shaped (a synonymy
resource, not a role-category one) and found no Hebrew embedding space "tuned for this
genre." Neither pass checked a general-purpose Hebrew transformer for this; this run did
(confirmed reachable from this sandbox with no auth). It is NOT tuned for crosswords and
may not transfer any better than BM25 did — see evalrerank() for the measured answer, not
an assumption either way.

Deliberately kept as a SEPARATE module from deffit.py rather than grafted in, for the
same reason PR #103's consolidation kept defspan.py's two independent lineages separate
and disclosed rather than silently merged: this is a genuinely different kind of signal
(dense, uncalibrated cosine similarity vs. sparse BM25 with its own IDF dampening), on a
heavy optional dependency deffit.py does not otherwise need, so folding it into
`def_fit_score`'s cross-source max() would require inventing a cross-scale calibration
this run has no basis for and did not attempt. The two scores are reported and compared
side by side, never combined, so neither file's existing numbers can regress from this
one's existence.

RE-RANKER, NOT GENERATOR: like deffit.py, this never invents a candidate — it only
re-scores what candidates.py already produced. recall@N over the result is therefore
identical to recall@N over the input by construction (see selftest).

DICT-ONLY RESTRICTION (2026-12-10, this run's lever — closes 2026-10-29's own named
next step, never attempted since: "restrict embed_fit scoring to candidates
independently confirmed to be real, common words... where the embedding question
becomes 'does this REAL word's meaning fit' rather than 'does this letter-string
resemble the clue'"). 2026-10-29's own root-cause trace found the regression's culprits
(אפחוזות, פחואותז) are letter-permutation strings that only exist as lex() members at
all via candidates.py's broader, corpus-derived lexicon tiers — NOT the plain hspell/
hwdb dictionary. Every candidates.py mechanism already restricts its OUTPUT to lex()
members (or phrase-splits of them) by construction, so a bare "is this in lex() at
all" filter would exclude nothing; what 2026-10-29 actually found noisy is lex()'s
priority-2/3 corpus/culture tiers (crossword answers and named entities mined from this
project's own corpus and he-wikipedia — real strings, but not what "a common word"
ordinarily means), as distinct from lex()'s priority-1 tier (plain hspell + hwdb, the
same "ordinary dictionary" tier RESULTS.md's own INTEGRITY FINDING already treats as
safe and unfiltered). `rerank(..., dict_only=True)` scores ONLY priority-1 candidates
with the real embedding; every other candidate gets a fixed sentinel below any
realistic cosine score, so it can never outrank a dictionary word through surface
overlap again, but is still present in the output (recall@N unchanged, by the same
construction as the unrestricted path) and keeps its relative order among its peers.

SAFETY PROPERTY: a frozen pretrained model never saw this project's gold answers at any
point (no fine-tuning on our data, no held-out filtering needed) — unlike every
corpus-built tool elsewhere in this project, there is no leak vector here at all.

DEPENDENCY, disclosed rather than silently assumed: `pip install torch transformers`
(a CPU build is enough; the model is ~440MB, fetched once from HuggingFace and cached
under ~/.cache/huggingface). NOT part of bootstrap.sh — that script's contract is a
fully-scriptable rebuild of data/, and this is a heavy, optional model dependency, not a
data asset; it is reconstructible from the public model id named here instead. Every
function that needs the model raises a clear, actionable RuntimeError if the packages
are missing rather than failing obscurely.

WHITENING (2026-12-14): RESEARCH.md's 2026-12-11 entry named BERT-whitening as a
concrete, cheap, training-free next step for the anagram-vs-anagram residual
strip_fodder could not close. `whiten_scores=True` / CLI `--whiten` fits a linear
re-centering+decorrelating transform on fillbank.json's glosses (public, not
puzzle-specific — no held-out filter needed) and applies it to both embeddings
before cosine similarity. Composes with dict_only/strip_fodder; a dict_only
sentinel is never whitened. MEASURED FLAT (DAILY.md, 2026-12-14): never changed
the relative order of the one standing residual pair, in any configuration.

STS ENCODER (2026-12-15, this run's lever — `encoder='sts'` / CLI `--sts`): every
prior measurement here (dict_only, strip_fodder, whitening) re-scored with the SAME
underlying signal — mean-pooled `biu-nlp/alephbert-base`, an MLM-pretrained model
NEVER trained for semantic similarity. 2026-10-29's own docstring already named
"anisotropy" as the suspected cause of noisy embeddings; 2026-12-14's RESEARCH.md
entry found PromptBERT's own paper disputes that diagnosis (static token-embedding
bias and bad upper layers, not anisotropy, per Jiang et al. 2022). Rather than keep
patching the symptom on a model with no semantic-similarity training signal at all,
this run's research found a DIFFERENT model that actually has one:
`imvladikon/sentence_transformers_alephbertgimmel_small`, a sentence-transformers
model whose own training config (fetched and read, not assumed from the model id)
names `MultipleNegativesRankingLoss` over a dataset list that includes
`imvladikon/stsb_he` (Hebrew STS-B) — i.e. it was actually tuned to pull semantically
similar Hebrew sentences together, which bare AlephBERT was never asked to do.
Confirmed reachable from this sandbox with no auth (same as the base model).
Sanity-checked out of band (not asserted in selftest, a held-out-safe spot check
only, see RESEARCH.md): שמח/מאושר (synonyms) scored 0.68 cosine vs. שמח/עצוב
(antonyms) at 0.48, and מלך/שליט (synonyms) at 0.56 vs. מלך/בננה (unrelated) at
0.42 — the right direction both times, a property bare mean-pooled AlephBERT does
not reliably show (that is the whole "anisotropy" complaint). The model card gives
no STS benchmark number of its own, so this is an empirical bet, not a credentialed
one — see evalrerank() for the measured answer on this project's own data, not an
assumption from the card. `encoder='sts'` is a separate code path (own loader, own
cache), not a swap-in for the default model id: whiten_scores is incompatible with
it today (the fitted kernel/bias are AlephBERT-specific) and raises ValueError
rather than silently producing a meaningless number.

SURFACE-WORD DECOY (2026-12-20): `dict_only`/`strip_fodder`/`whiten`/`sts` all attack
confounds among candidates that are legitimately competing REAL words. 2026-12-19 found
a sharper, more basic problem: a candidate that is simply one of the clue's OWN literal
surface words (e.g. the clue "מחלה לך?" scoring its own word `מחלה`, "illness," above
gold) looks maximally similar to the clue by construction, regardless of whether it fits
the DEFINITION at all — a confound `dict_only` cannot see when the decoy happens to be a
real dictionary word too. `rerank(surface_penalty=True)` / CLI `--surface-penalty` pins
such a candidate to the same sentinel `dict_only` uses, exempting the ONE mechanism
(`homograph`) whose entire premise is that a literal clue word IS legitimately the
answer — see `is_clue_surface_word()` and `SURFACE_WORD_EXEMPT_MECHANISMS`.

SURFACE-PENALTY EXEMPTION BUG (2026-12-23, this run's lever — closes 2026-12-20's own
two named next steps by finding the exemption set never worked on its own motivating
example in the first place): `SURFACE_WORD_EXEMPT_MECHANISMS` originally also exempted
`hidden`, reasoned by analogy with `homograph` ("the HIDDEN WORD device['s]... entire
premise is that the answer legitimately IS a run of the clue's own letters"). Measured
directly on a fresh, independent transcription of 2026-05-21 (dev puzzle, 28/28 clues,
0 enum mismatches — see this run's log): clue 11A ("מחלה לך? צא מזה!", gold `החלמ`) is
the EXACT clue 2026-12-19's own docstring entry above uses as the motivating example for
this whole feature. Its decoy candidate `מחלה` is tagged `mechanism='hidden'` — so the
blanket exemption meant `rerank(surface_penalty=True)` NEVER actually penalized the very
candidate that motivated building it; measured identically ranked (5th) with
`surface_penalty` on or off. Root cause, checked directly against `candidates.py`'s own
`hidden_candidates()`: every genuine hidden-device find crosses a word boundary or is a
strict sub-string of ONE LONGER clue word (`span_words` in `candidates.py`'s
edge-span tagging, and PLAYBOOK.md/SOLVE_PROTOCOL.md's own definition of the device,
agree on this) — a hidden candidate that happens to equal an ENTIRE standalone clue word
(`fodder == answer == one whole word_of(clue_text)`, `span_words == 1` with no partial
residue) is never a legitimate application of the device by this project's own
convention, since restating a clue word verbatim needs no "hidden" mechanism to reach it
at all. `is_clue_surface_word()` only ever matches a candidate against WHOLE clue words
(never a cross-boundary or partial-word span), so a GENUINE hidden find structurally can
never trigger it — the `hidden` exemption therefore protected nothing it needed to:
every case it could have fired on was already the degenerate, decoy-shaped one.
`SURFACE_WORD_EXEMPT_MECHANISMS` now holds only `homograph`, whose legitimate use (e.g.
שרה) really is a whole-clue-word match by design. See `rerank()`/`evalrerank()` for the
measured before/after on this clue.

SURFACE-CONTAINS (2026-12-24, this run's lever — closes 2026-12-20's OTHER named next
step, left open through 2026-12-21/23: "extend is_clue_surface_word to flag a candidate
that merely CONTAINS clue vocabulary"). `is_clue_surface_word()` until today only ever
matched a candidate EQUAL to one whole clue word — by construction, it could never catch
a multi-word candidate (a `charade`/`container`/`substitution`/phrase-split answer) that
PADS a clue's own word onto something else, e.g. a candidate `XYZ+מחלה` built around the
clue's own `מחלה` the same way the exact-match decoy is, just with an extra charade
segment concatenated on. `is_clue_surface_word(clue_text, candidate, contains=True)` /
`rerank(..., surface_contains=True)` additionally flags a candidate that embeds one of
the clue's own words (length >= `MIN_SURFACE_CONTAINS_LEN`, 3 — the same minimum-stem
threshold queue item 10(a) already uses, to keep 1-2 letter conjunction/prefix tokens
from pinning almost everything by coincidence) as a literal substring, not just an exact
whole-candidate match. A no-op unless `surface_penalty=True` is also set (the same
composition style every other rerank() toggle already uses) — MEASURED below, see
DAILY.md for the real on-task numbers; this is the FIRST time this module's exact-match
precondition has been relaxed since the check was built.

AUDITED FALSE-POSITIVE, FOUND AND FIXED BEFORE THE MEASURED NUMBER WAS FINAL: contains
mode's first raw run on real data found an `anagram` candidate can coincidentally EMBED
a clue word purely because it shares the fodder's own letters (not because it pads a
literal clue word onto other material — the real decoy shape), and that `segment_charade`
can inherit the same risk through an individual anagram-tagged PART. `SURFACE_CONTAINS_
EXTRA_EXEMPT` (`{'anagram'}`) and `_segment_charade_all_anagram()` (exempts a
segment_charade candidate only when EVERY part of its fodder is anagram-tagged, never a
mix with a genuinely literal hidden/reversal/substitution part) close both, scoped as
narrowly as the audit justified — see their own docstrings and `_contains_mode_exempt()`
for the combined check `rerank()`/`evalrerank()` both call.

FIRST REAL GAIN (2027-01-02, this run's lever — measurement only, no new code path).
Every measurement of `surface_contains`/`surface_penalty` from 2026-12-20 through
2026-12-24 was either a pool-composition diagnostic (how many decoy candidates exist at
all) or ran in `dict_only=True` mode, where the one recall-hit clue available each time
already sat at rank 1 before reranking — nothing for either check to rescue. This run's
fresh, fully audited transcription of 2026-05-29 (the canonical dev puzzle; DAILY.md has
the full transcription/audit trail) gives the first case where `dict_only=False`
actually matters: on 2D (`פוחזות אלו צורכות דוקא פחות יין`, gold `יחפניות`, an `anagram`
hit), raw cosine similarity ranks a `hidden` candidate built by literally concatenating
the clue's own 3rd/4th words (`פחות`+`יין` -> `פחותיינ`) ABOVE gold — `surface_contains`
correctly demotes it (its fodder is not a single whole clue word, so EXACT-match mode
structurally cannot reach it — verified directly: exact-only mode leaves gold at the
same rank, isolating the gain to the 2026-12-24 extension specifically), moving gold
6->5 (MRR 0.167->0.200). A small, one-position, fully-explained move — not a breakthrough
— but the first time either check has been shown to change a real recall-hit clue's
rank rather than only its pool composition. See `selftest()`'s 2027-01-02 case (this
exact clue/candidate pair, frozen as a permanent regression check) and DAILY.md for the
full measurement and audit.

HALLELUBERT ENCODER (2026-12-21, this run's lever — `encoder='hallelu'` / CLI
`--hallelu`; NEGATIVE, see DAILY.md): RESEARCH.md's search this run found HalleluBERT
(Scheible-Schmitt, LREC 2026, arXiv:2510.21372) — a RoBERTa-style Hebrew encoder trained
on 49GB (HeDC4 + he-wiki), newer and on far more text than `biu-nlp/alephbert-base`
(2020, ~10GB), reported to beat both monolingual and multilingual baselines on NER/
sentiment. Confirmed reachable from this sandbox with no auth
(`HalleluBERT/HalleluBERT_base`, standard transformers RoBERTa, no `trust_remote_code`).
A newer, bigger-corpus, Hebrew-specific base model looked like a plausible second lever
alongside (or instead of) STS-tuning for the same mean-pooling-anisotropy problem
2026-12-15's docstring section names.

The OUT-OF-BAND spot check (same discipline as 2026-12-15, checked BEFORE deciding
whether to wire this in) came back WORSE than bare AlephBERT, not better: mean-pooled
HalleluBERT scored שמח/עצוב (antonyms) at 0.868 ABOVE שמח/מאושר (synonyms) at 0.850 —
the wrong direction — and מלך/שליט (synonyms, 0.855) barely above מלך/בננה (unrelated,
0.828), a much smaller gap than bare mean-pooled AlephBERT shows on the identical pairs
(0.740 vs 0.681, and 0.681 vs 0.502 — right direction, bigger gaps, measured side by
side this run, see RESEARCH.md). A newer/bigger/Hebrew-specific MLM pretraining corpus
did not fix — and on this small spot check, made WORSE — the anisotropy problem that
2026-12-15's STS-tuning fix actually addressed; MLM scale is not a substitute for an
explicit sentence-similarity training objective. Wired in anyway (rather than stopping
at the spot check) to get a real evalrerank() number on this project's own data, matching
every other encoder option here — see DAILY.md for that measurement. Mean-pooled like
the `alephbert` path (AutoModel, not sentence-transformers — HalleluBERT has no
sentence-transformers release), own loader/cache, never mixed with the other two
models' objects. `whiten_scores` is not defined for `encoder='hallelu'` either, for the
same reason as `sts`: the fitted kernel/bias are AlephBERT-specific.

CLI:
  python3 solver/embed_fit.py score "<clue text>" <candidate> [--whiten] [--sts|--hallelu]
  python3 solver/embed_fit.py rerank "<clue text>" <cand1> <cand2> ... [--whiten] [--sts|--hallelu] [--surface-penalty] [--surface-contains]
  python3 solver/embed_fit.py eval data/dataset/clues.jsonl eval [--dict-only] [--strip-fodder] [--whiten] [--sts|--hallelu] [--surface-penalty] [--surface-contains]
  python3 solver/embed_fit.py selftest
"""
import sys, os, re, json
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
MODEL_ID = 'biu-nlp/alephbert-base'
STS_MODEL_ID = 'imvladikon/sentence_transformers_alephbertgimmel_small'
HALLELU_MODEL_ID = 'HalleluBERT/HalleluBERT_base'


def norm(s):
    return re.sub(r'[^א-ת]', '', s or '').translate(FIN)


def strip_credit(text):
    """Drop a trailing (עפ"י <name>) contributor credit — it names who submitted the
    clue, never part of its wordplay or definition (SOLVE_PROTOCOL.md)."""
    return re.sub(r'\(עפ["״]?י[^)]*\)', '', text or '').strip()


_MODEL = None


def _load():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    try:
        import torch
        from transformers import AutoTokenizer, AutoModel
    except ImportError as e:
        raise RuntimeError(
            "embed_fit.py needs torch+transformers (pip install torch transformers; "
            "a CPU-only torch build is enough). See this module's docstring.") from e
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModel.from_pretrained(MODEL_ID)
    model.eval()
    _MODEL = (tok, model, torch)
    return _MODEL


@lru_cache(maxsize=4096)
def embed(text):
    """Mean-pooled last hidden state for `text`. Cached: a clue's embedding is computed
    once and reused across every candidate scored against it."""
    tok, model, torch = _load()
    with torch.no_grad():
        enc = tok(text, return_tensors='pt', truncation=True, max_length=64)
        out = model(**enc)
        vec = out.last_hidden_state.mean(dim=1).squeeze(0)
    return vec


_STS_MODEL = None


def _load_sts():
    """Lazy-loads the STS-tuned sentence-transformers model (see module docstring's
    STS ENCODER section) — a separate model and cache from _load()/embed(), never the
    same object, so the two encoders cannot be silently mixed up."""
    global _STS_MODEL
    if _STS_MODEL is not None:
        return _STS_MODEL
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        raise RuntimeError(
            "embed_fit.py's --sts/encoder='sts' path needs sentence-transformers "
            "(pip install sentence-transformers; it pulls in torch/transformers "
            "too). See this module's docstring.") from e
    _STS_MODEL = SentenceTransformer(STS_MODEL_ID)
    return _STS_MODEL


@lru_cache(maxsize=4096)
def embed_sts(text):
    """STS-tuned sentence embedding for `text` (numpy array). Cached like embed()."""
    model = _load_sts()
    return model.encode(text, convert_to_numpy=True, show_progress_bar=False)


_HALLELU_MODEL = None


def _load_hallelu():
    """Lazy-loads HalleluBERT (see module docstring's HALLELUBERT ENCODER section) —
    a plain transformers RoBERTa checkpoint, mean-pooled the same way as _load()'s
    AlephBERT, but its own separate model/tokenizer objects and cache, never mixed
    with _MODEL or _STS_MODEL."""
    global _HALLELU_MODEL
    if _HALLELU_MODEL is not None:
        return _HALLELU_MODEL
    try:
        import torch
        from transformers import AutoTokenizer, AutoModel
    except ImportError as e:
        raise RuntimeError(
            "embed_fit.py's --hallelu/encoder='hallelu' path needs torch+transformers "
            "(pip install torch transformers). See this module's docstring.") from e
    tok = AutoTokenizer.from_pretrained(HALLELU_MODEL_ID)
    model = AutoModel.from_pretrained(HALLELU_MODEL_ID)
    model.eval()
    _HALLELU_MODEL = (tok, model, torch)
    return _HALLELU_MODEL


@lru_cache(maxsize=4096)
def embed_hallelu(text):
    """Mean-pooled last hidden state for `text` under HalleluBERT. Cached like embed()."""
    tok, model, torch = _load_hallelu()
    with torch.no_grad():
        enc = tok(text, return_tensors='pt', truncation=True, max_length=64)
        out = model(**enc)
        vec = out.last_hidden_state.mean(dim=1).squeeze(0)
    return vec


WHITENING_BACKGROUND_N = 512


def _whitening_background_texts(n=WHITENING_BACKGROUND_N):
    """Background text sample for BERT-whitening statistics: short, real Hebrew
    definitions from solver/lex/fillbank.json (2,450 entries, committed, public,
    curated dictionary glosses — not puzzle-specific, no held-out gold in it, so
    unlike every corpus-built tool elsewhere here, this needs no held-out filter,
    same as the model itself). Deterministic (sorted keys, fixed stride) so the
    fitted kernel/bias are reproducible run to run without pinning a random seed."""
    path = os.path.join(ROOT, 'solver', 'lex', 'fillbank.json')
    glosses = json.load(open(path))
    keys = sorted(glosses)
    if n >= len(keys):
        return [glosses[k] for k in keys]
    stride = len(keys) / n
    return [glosses[keys[int(i * stride)]] for i in range(n)]


@lru_cache(maxsize=1)
def _whitening_kernel_bias(n=WHITENING_BACKGROUND_N):
    """BERT-whitening (Su et al. 2021, "Whitening Sentence Representations for
    Better Semantics and Faster Retrieval") — RESEARCH.md's 2026-12-11 lead for
    this module's own standing anagram-vs-anagram residual (DAILY.md): two real
    dictionary words, both genuine anagrams of the identical fodder, where the
    unwhitened embedding still favors the surface-overlap winner over gold even
    after dict_only (2026-12-10) and strip_fodder (2026-12-11, directly falsified
    — moved both candidates' raw scores but not their relative order) were tried.
    A linear transform, fit once on a BACKGROUND corpus, that re-centers and
    decorrelates the embedding space before cosine similarity is taken: mean-
    pooled BERT embeddings are known to cluster in a narrow, non-isotropic cone
    regardless of relatedness (this module's own docstring already names
    "anisotropy" as the suspected cause of the original 2026-10-29 regression).

    Fit from fillbank.json's glosses, not from the small per-clue candidate pool
    being scored: a handful of candidates (often under 10) cannot support a
    full-rank 768-dim covariance estimate — the textbook small-n-large-d failure
    of a sample covariance matrix — where the whitening paper's own method
    assumes a background of a few thousand unlabeled sentences. Cached
    (lru_cache) so a run scoring many clues pays this cost once.

    Returns (kernel, mu) for whiten() below. `s = max(s, s.max()*1e-6)` floors
    near-zero singular values before inverting: with n=512 texts in a 768-dim
    space, the sample covariance is rank-deficient by construction (at most
    n-1 nonzero singular values), and 1/sqrt(~0) would blow up rather than
    silently vanish — a disclosed numerical-stability choice, not a tuned
    hyperparameter."""
    import numpy as np
    texts = _whitening_background_texts(n)
    vecs = np.stack([embed(t).numpy() for t in texts])
    mu = vecs.mean(axis=0, keepdims=True)
    cov = np.cov(vecs.T)
    u, s, _vt = np.linalg.svd(cov)
    s = np.maximum(s, s.max() * 1e-6)
    kernel = u.dot(np.diag(1.0 / np.sqrt(s)))
    return kernel, mu


def whiten(vec, kernel, mu):
    """Apply a fitted whitening transform (see _whitening_kernel_bias) to one
    embedding vector (numpy array in, numpy array out)."""
    return ((vec.reshape(1, -1) - mu).dot(kernel)).reshape(-1)


def score(clue_text, candidate, fodder=None, whiten_scores=False, encoder='alephbert'):
    """Cosine similarity between the clue's (credit-stripped) surface and one candidate
    word. Higher = more related in this model's training distribution. NOT calibrated
    against deffit.py's def_fit scale or any fixed threshold — only meaningful as a
    RANKING among candidates for the same clue, which is all rerank()/evalrerank() use
    it for. (BERT embeddings are known to sit in a narrow cosine band regardless of
    relatedness — "anisotropy" — so do not read an absolute value as "similar" vs.
    "unrelated"; only the ORDER across candidates for one clue is meaningful here.)

    fodder (2026-12-11): when given, score against residual_text(clue_text, fodder)
    instead of the full clue — see that function and the module docstring's
    ANAGRAM-VS-ANAGRAM section. None (the default) is the original, unrestricted
    behavior, unchanged.

    whiten_scores (2026-12-14): when True, both embeddings are passed through
    _whitening_kernel_bias()'s fitted transform before cosine similarity —
    see that function's docstring. False (the default) is the original,
    unwhitened behavior, unchanged. Independent of fodder/dict_only; composes
    with either, EXCEPT encoder='sts' (see below).

    encoder (2026-12-15, extended 2026-12-21): 'alephbert' (default, unchanged) uses the
    original mean-pooled biu-nlp/alephbert-base path. 'sts' uses the STS-tuned sentence-
    transformers model instead (module docstring's STS ENCODER section) — a
    different model, loaded and cached separately via embed_sts(). 'hallelu' uses
    HalleluBERT (module docstring's HALLELUBERT ENCODER section), mean-pooled the
    same way as 'alephbert' but a separate model/cache via embed_hallelu(). whiten_scores
    is not defined for encoder='sts' or encoder='hallelu' (the fitted kernel/bias are
    AlephBERT-specific) and raises ValueError rather than silently scoring something
    meaningless."""
    if encoder == 'sts':
        if whiten_scores:
            raise ValueError("whiten_scores is not defined for encoder='sts' "
                              "(the fitted kernel/bias are AlephBERT-specific)")
        import numpy as np
        text = residual_text(clue_text, fodder) if fodder else strip_credit(clue_text)
        a = embed_sts(text)
        b = embed_sts(candidate)
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        return float(np.dot(a, b)) / denom if denom else 0.0
    if encoder == 'hallelu':
        if whiten_scores:
            raise ValueError("whiten_scores is not defined for encoder='hallelu' "
                              "(the fitted kernel/bias are AlephBERT-specific)")
        import torch.nn.functional as F
        text = residual_text(clue_text, fodder) if fodder else strip_credit(clue_text)
        a = embed_hallelu(text)
        b = embed_hallelu(candidate)
        return F.cosine_similarity(a, b, dim=0).item()
    if encoder != 'alephbert':
        raise ValueError(
            f"unknown encoder {encoder!r} (expected 'alephbert', 'sts', or 'hallelu')")
    _, _, torch = _load()
    import torch.nn.functional as F
    text = residual_text(clue_text, fodder) if fodder else strip_credit(clue_text)
    a = embed(text)
    b = embed(candidate)
    if whiten_scores:
        import numpy as np
        kernel, mu = _whitening_kernel_bias()
        aw = whiten(a.numpy(), kernel, mu)
        bw = whiten(b.numpy(), kernel, mu)
        denom = float(np.linalg.norm(aw) * np.linalg.norm(bw))
        return float(np.dot(aw, bw)) / denom if denom else 0.0
    return F.cosine_similarity(a, b, dim=0).item()


def fodder_span(clue_text, fodder):
    """(start, end) character offset of `fodder` within joined_letters(clue_text), or
    None if it cannot be located there. candidates.py's character-window mechanisms
    (anagram/hidden/reversal/homophone/homophone_vowel) store `fodder` as exactly such
    a substring, so this normally succeeds for them; a multi-part fodder like charade's
    'w1+w2' or container's bracket notation contains characters joined_letters() never
    has, so `.find` correctly returns -1 for those — this is deliberately not
    mechanism-gated, just mechanism-agnostic string containment."""
    if not fodder:
        return None
    sys.path.insert(0, HERE)
    import candidates as cand_mod
    joined = cand_mod.joined_letters(clue_text)
    idx = joined.find(fodder)
    if idx < 0:
        return None
    return idx, idx + len(fodder)


def residual_text(clue_text, fodder):
    """ANAGRAM-VS-ANAGRAM (2026-12-11): embed_fit's dict_only fix (2026-12-10) stopped a
    noise STRING from outranking a real dictionary word, but left a residual failure
    mode its own PR disclosed and did not attempt: two real dictionary words that are
    BOTH anagrams of the identical fodder (candidates.py's anagram_lookup finds every
    lexicon word matching a letter-multiset, and a 7-letter bag routinely matches more
    than one real word). score()'s embedding is computed against the WHOLE clue,
    including the anagram fodder's own words — which are letter-soup by construction,
    not meaning, and dilute or distort the signal that should distinguish the two real
    candidates by what the clue actually DEFINES.

    This drops the clue's wordplay fodder from the text before embedding, on the
    (testable) theory that the clue's remaining words carry more of its definition. It
    is NOT a definition-span classifier — DAILY.md queue item 2 killed indicator-word-
    density span detection in 2026-08-19, and this does not resurrect that approach.
    Here the span is not inferred at all: a char-window mechanism's fodder is an exact,
    already-known substring (fodder_span, above), so dropping it is purely mechanical
    bookkeeping, not a guess about where the definition sits.

    A clue word is dropped only when the fodder span covers it ENTIRELY. A window that
    only grazes a word's edge (SOLVE_PROTOCOL.md's own worked example: 'משפר חיי' is
    'משפר' plus 3 of 4 letters of 'חייו') leaves that word in the residual rather than
    guessing which letters of it to keep — a stray whole word is a safer failure mode
    than a mangled fragment. Falls back to the full (credit-stripped) clue when the
    span can't be found or would consume every word of it."""
    stripped = strip_credit(clue_text)
    span = fodder_span(clue_text, fodder)
    if span is None:
        return stripped
    start, end = span
    sys.path.insert(0, HERE)
    import candidates as cand_mod
    words = cand_mod.words_of(clue_text)
    kept = []
    pos = 0
    for w in words:
        wstart, wend = pos, pos + len(w)
        pos = wend
        if start <= wstart and wend <= end:
            continue
        kept.append(w)
    residual = ' '.join(kept)
    return residual if residual else stripped


# Below any cosine similarity AlephBERT actually produces in practice (selftest/prior
# measurements sit in 0.06-0.95 band); only used to push a non-dict-tier candidate to
# the bottom of a dict_only rerank without lying about having scored it.
NOT_DICT_TIER_SENTINEL = -2.0


MIN_SURFACE_CONTAINS_LEN = 3


def is_clue_surface_word(clue_text, candidate, contains=False):
    """True if `candidate` (normalized) equals one of the clue's OWN literal surface
    words — or, with `contains=True`, EMBEDS one as a substring (see the 2026-12-24
    docstring section below). SURFACE-WORD DECOY (2026-12-20, closes 2026-12-19's own
    root-caused finding,
    never acted on that day: "the embedding has no notion that a candidate equal to a
    word already in the clue is almost always a decoy in this genre, not the answer").

    2026-12-19 found a concrete case: clue "מחלה לך?" (gold `החלמ`) scored its own
    literal word `מחלה` ("illness") above gold under every sts+dict_only configuration,
    because `מחלה` is both a real dictionary word (passes dict_only) AND, by
    construction, maximally similar to the clue's own embedding (it IS part of the
    clue's text) — a confound dict_only's restriction to "real words" cannot see at
    all, since the decoy is real. This project's whole premise (SOLVE_PROTOCOL.md,
    RESULTS.md) is that a clue's surface text is reparsed into WORDPLAY, not restated:
    a candidate that is simply one of the clue's own words is essentially never the
    setter's intended answer. This run's own fresh transcription of 2026-05-29
    independently reproduces the same shape: clue 10A ("...ללא מחלה, מאחורי הדלת...",
    gold `דבריאמת`) generates charade candidates built in part from the literal clue
    word `מחלה` (`candidates.generate()` confirmed to emit `הזנמחלה`/`זנהמחלה` via its
    `hidden`-device half) — see this run's log for the audit trail; gold itself never
    reaches the candidate pool on that specific clue, so it cannot demonstrate the fix
    moving a real recall hit, only that the precondition (a literal-clue-word candidate
    sitting in the live pool) is real and not a hypothetical.

    ONE documented exception, not re-derived here but left to callers via
    SURFACE_WORD_EXEMPT_MECHANISMS: the HOMOGRAPH device (candidates.py's own
    `homograph_candidates` docstring: "the candidate is always a literal substring of
    the clue text itself" — SOLVE_PROTOCOL.md's שרה example IS a literal clue word read
    in its other sense, not a decoy). Penalizing it by this check would gut one of this
    project's most important mechanisms, not just skip a rare false positive — this was
    caught and fixed BEFORE measurement, not after, by noticing that this file's own
    long-standing selftest clue ("מי שרה בבוקר") is itself a homograph example whose
    candidate IS a literal clue word. `candidates.py` already tags every candidate with
    its mechanism, so callers exempt by that tag rather than this function re-guessing
    which candidates are homograph attempts.

    HIDDEN WAS ALSO EXEMPTED HERE UNTIL 2026-12-23, BY THE SAME REASONING ("the answer
    legitimately IS a run of the clue's own letters") — WRONG in the one shape that
    matters: a genuine hidden-device find crosses a word boundary or extracts a partial
    run from inside one longer clue word (PLAYBOOK.md / SOLVE_PROTOCOL.md's own
    definition, and `candidates.py hidden_candidates()`'s own character-window search,
    which exists specifically to reach what a whole-word-only search cannot). A hidden
    candidate that happens to equal an ENTIRE standalone clue word is never that — it is
    indistinguishable from the plain literal-surface-word decoy this whole function
    exists to catch, and this check (matching only whole `words_of(clue_text)` members,
    never a cross-boundary or partial span) was ALREADY structurally incapable of ever
    firing on a genuine hidden find. Exempting `hidden` therefore protected nothing real
    and silently reopened the loophole for the degenerate case — measured directly,
    not assumed: clue 11A of 2026-05-21 ("מחלה לך? צא מזה!", gold `החלמ`), the exact
    clue that motivated `surface_penalty`'s creation (2026-12-19/20), still ranked its
    own decoy `מחלה` (mechanism='hidden') first with `surface_penalty=True` — identical
    to `surface_penalty=False` — because of this exemption. See the module docstring's
    2026-12-23 entry for the measured before/after once `hidden` was removed.

    CONTAINS MODE (2026-12-24): the exact-equality check above structurally can never
    fire on a MULTI-WORD candidate (charade/container/substitution/phrase-split), since
    those are never equal to any single `words_of(clue_text)` member by construction —
    but they CAN still pad a clue's own word onto extra material, the same decoy shape
    in substance, just not in exact string length. `contains=True` additionally flags a
    candidate that has some clue word (length >= MIN_SURFACE_CONTAINS_LEN, the same
    minimum-stem threshold queue item 10(a)'s prefix-coincidence finding already
    established, to keep 1-2 letter conjunction/prefix tokens — ב/ל/ו/ה and the like —
    from pinning almost every candidate by sheer coincidence) as a literal substring.
    Exact equality is a special case of this (a string always contains itself), so
    `contains=True` subsumes, rather than adds to, the default behaviour."""
    sys.path.insert(0, HERE)
    import candidates as cand_mod
    words = {norm(w) for w in cand_mod.words_of(clue_text)}
    cand_n = norm(candidate)
    if contains:
        return any(len(w) >= MIN_SURFACE_CONTAINS_LEN and w in cand_n for w in words)
    return cand_n in words


# The one mechanism whose entire premise is "the candidate IS a literal clue word" —
# see is_clue_surface_word()'s docstring for why penalizing it here would be a
# regression, not a fix. `hidden` was removed from this set 2026-12-23: a genuine
# hidden-device find (crossing a word boundary, or a partial run within one longer
# word) never equals a whole clue word, so is_clue_surface_word() never fired on one
# anyway — the exemption only ever protected the degenerate, decoy-shaped case.
SURFACE_WORD_EXEMPT_MECHANISMS = {'homograph'}

# CONTAINS-MODE-ONLY exemption (2026-12-24), on top of the above. Auditing
# surface_contains=True's real firings on a freshly transcribed puzzle (2026-06-05)
# found a genuine false-positive class the exact-match exemption logic above does not
# cover: an `anagram` candidate necessarily shares its ENTIRE letter multiset with its
# own fodder, so a short or lightly-reordered fodder can produce a candidate that
# coincidentally EMBEDS one of the clue's own words as a substring purely because the
# letters overlap — not because the candidate pads a literal clue word onto something
# else (the real decoy shape this check exists to catch). Concrete audited example: 2D
# of that puzzle, fodder "באמרי קה" (7 letters), anagram candidate `באמריקה` ("in
# America") — a real anagram of the FULL fodder, not a decoy — happens to start with
# the same 5 letters as the clue's own first word `באמרי`, because the setter's own
# fodder was itself built by splitting `באמריקה` into two pieces, so of course a
# correct unscrambling resembles the split. `hidden`-mechanism candidates that embed a
# clue word (e.g. the SAME puzzle's 9A `שלמוצרט`, literally the two adjacent clue
# words `של`+`מוצרט` concatenated) are NOT exempted here: that one IS a genuine
# decoy-shaped find (restating adjacent clue text verbatim), the same reasoning
# 2026-12-23's fix already applied to a single whole word, just extended by
# surface_contains to more than one.
SURFACE_CONTAINS_EXTRA_EXEMPT = {'anagram'}


def _segment_charade_all_anagram(fodder):
    """True if EVERY part of a segment_charade candidate's fodder is itself anagram-
    tagged. `candidates.py`'s segment_charade_candidates() builds `fodder` as
    '<part_text>(<device>)' joined by '+', one tag per part (anagram/hidden/reversal/
    substitution) — see its own construction (the `rec()` closure). A segment_charade
    candidate carries the SAME anagram-vs-fodder-letter-overlap risk
    SURFACE_CONTAINS_EXTRA_EXEMPT's docstring names, but only across the parts that are
    THEMSELVES anagram-built; a mixed candidate (e.g. this run's audited 8A
    `גשמינדי` = גשמי(anagram)+נדי(hidden)) still has a genuinely literal, lifted-
    verbatim HIDDEN part contributing real decoy risk, so it is exempted only when
    there is no such part to worry about — i.e. every part is '(anagram)'. Malformed
    or unparseable fodder (no '(' tag at all) is treated as NOT all-anagram, the
    conservative direction (keeps the candidate subject to the full check rather than
    silently exempting something this function can't actually verify)."""
    if not fodder:
        return False
    parts = fodder.split('+')
    return bool(parts) and all(p.endswith('(anagram)') for p in parts)


def _contains_mode_exempt(mechanism, fodder):
    """Combines the blanket SURFACE_CONTAINS_EXTRA_EXEMPT mechanisms with
    segment_charade's own per-part anagram check (see _segment_charade_all_anagram) —
    the single call site rerank()/evalrerank() use under surface_contains=True."""
    if mechanism in SURFACE_CONTAINS_EXTRA_EXEMPT:
        return True
    if mechanism == 'segment_charade':
        return _segment_charade_all_anagram(fodder)
    return False


def _dict_priority_map():
    """candidates.lex() word->priority map (1=hspell/hwdb, 2=corpus/private_defs,
    3=culture) — imported lazily, same pattern evalrerank() already uses, so plain
    score()/rerank() calls that never pass dict_only=True incur no extra import."""
    sys.path.insert(0, HERE)
    import candidates as cand_mod
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        return cand_mod.lex()
    finally:
        os.chdir(cwd)


def rerank(clue_text, cands, dict_only=False, strip_fodder=False, whiten_scores=False,
           encoder='alephbert', surface_penalty=False, surface_contains=False):
    """Stable-sorts candidate dicts (candidates.py's own shape, each with an 'answer'
    key) by embed_fit score, descending; ties preserve candidates.py's own
    mechanism-priority order. Returns NEW dicts (each carries an 'embed_fit' key);
    never mutates the input or drops/adds a candidate.

    dict_only (2026-12-10): when True, only a candidate at lex() priority 1 (plain
    hspell/hwdb dictionary) gets a real embedding score; every other candidate is
    pinned to NOT_DICT_TIER_SENTINEL, so it can be outranked by any dictionary word but
    never outranks one through surface/subword overlap. See module docstring.

    strip_fodder (2026-12-11): when True, a scored candidate's own `fodder` (when
    present and locatable) is dropped from the clue text before embedding — see
    residual_text()'s docstring. Independent of dict_only; the two compose.

    whiten_scores (2026-12-14): when True, scores go through score()'s
    BERT-whitening transform. A candidate pinned to NOT_DICT_TIER_SENTINEL by
    dict_only is NOT whitened (it is a sentinel, not a real embedding score, so
    there is nothing to whiten) — composes with dict_only/strip_fodder the same
    way strip_fodder already does. Not valid with encoder='sts' (score() raises).

    encoder (2026-12-15, extended 2026-12-21): passed straight to score() —
    'alephbert' (default), 'sts' (module docstring's STS ENCODER section), or
    'hallelu' (HALLELUBERT ENCODER section). Composes with dict_only/strip_fodder
    the same way.

    surface_penalty (2026-12-20, corrected 2026-12-23): when True, a candidate that IS
    one of the clue's own literal surface words (is_clue_surface_word(), above) is ALSO
    pinned to NOT_DICT_TIER_SENTINEL, unless its own mechanism is in
    SURFACE_WORD_EXEMPT_MECHANISMS ('homograph' only, as of 2026-12-23 — see that
    constant's docstring: `hidden` was removed, since it was found to blanket-exempt the
    exact decoy case this flag exists to catch). Checked BEFORE dict_only so a
    surface-word decoy that also happens to be a dictionary word (the 2026-12-19 `מחלה`
    case — a real word, so dict_only alone does not exclude it, AND, until 2026-12-23, a
    `hidden`-tagged candidate the old exemption let straight through) is now actually
    caught, measured directly on that exact clue (module docstring, 2026-12-23 entry).
    Same sentinel as dict_only, by design: both represent "not a real candidate for this
    embedding question," and sharing the floor keeps their relative order a plain
    mechanism-priority tiebreak rather than inventing a second, uncalibrated scale.

    surface_contains (2026-12-24): a no-op unless surface_penalty=True is ALSO set.
    When both are True, is_clue_surface_word() is called with contains=True, so a
    multi-word candidate that EMBEDS a clue word (not just equals one) is also pinned
    — see is_clue_surface_word()'s own docstring and the module docstring's 2026-12-24
    section for why the exact-match check alone structurally cannot reach this case.
    Also exempts via _contains_mode_exempt() when surface_contains=True — see that
    function and SURFACE_CONTAINS_EXTRA_EXEMPT's docstring for the audited `anagram`
    false-positive it closes (a coincidental letter-overlap with the fodder, not a
    genuine padding decoy) and segment_charade's own per-part refinement."""
    lexmap = _dict_priority_map() if dict_only else None
    scored = []
    for i, c in enumerate(cands):
        if surface_penalty and not (surface_contains and _contains_mode_exempt(c.get('mechanism'), c.get('fodder'))) \
                and c.get('mechanism') not in SURFACE_WORD_EXEMPT_MECHANISMS \
                and is_clue_surface_word(clue_text, c['answer'], contains=surface_contains):
            s = NOT_DICT_TIER_SENTINEL
        elif dict_only and lexmap.get(c['answer']) != 1:
            s = NOT_DICT_TIER_SENTINEL
        else:
            fodder = c.get('fodder') if strip_fodder else None
            s = score(clue_text, c['answer'], fodder=fodder, whiten_scores=whiten_scores,
                       encoder=encoder)
        scored.append((s, i, c))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for s, _i, c in scored:
        c2 = dict(c)
        c2['embed_fit'] = s
        out.append(c2)
    return out


NON_RETRIEVAL_MECHANISMS = {
    'anagram', 'hidden', 'reversal', 'homograph', 'homophone', 'homophone_vowel',
    'substitution', 'container', 'charade', 'culture_category', 'pattern',
}


# ---------------------------------------------------------------------------
# diagnostic, metric names deliberately matching deffit.py's eval_rerank() so the two
# re-rankers' numbers on the same puzzle are directly comparable, not just similarly
# shaped. Conditional on recall@N (gold already in candidates.generate()'s pool) —
# gold is used only to SCORE the outcome after generation, never to generate.
# ---------------------------------------------------------------------------
def evalrerank(dataset_path, split=None, max_n=25, dict_only=False, strip_fodder=False,
                whiten_scores=False, encoder='alephbert', surface_penalty=False,
                surface_contains=False):
    sys.path.insert(0, HERE)
    import candidates as cand_mod

    total = recall_hit = 0
    base_top1 = base_rr = rerank_top1 = rerank_rr = 0
    moved_up = moved_down = unchanged = 0
    nr_recall_hit = nr_base_top1 = nr_rerank_top1 = 0
    surface_decoy_clues = surface_decoy_pins = 0
    examples = []
    for line in open(dataset_path):
        r = json.loads(line)
        if split and r.get('split') != split:
            continue
        if not r.get('answer_raw'):
            continue
        total += 1
        cands = cand_mod.generate(r['clue_text'], r['enum'], max_n=max_n)
        if surface_penalty:
            # diagnostic, independent of dict_only/strip_fodder/encoder, and deliberately
            # computed over EVERY clue (not just recall-hit ones, unlike the MRR numbers
            # below): how often does a clue's candidate pool contain a surface-word-decoy
            # candidate at all (excluding the two exempt mechanisms)? Answers "does the
            # mechanism fire on real data" the same way every other lever here reports
            # it, separate from whether gold itself was ever in the pool to be rescued.
            # surface_contains (2026-12-24): same pins/clues counters, but is_clue_surface_word
            # is called in CONTAINS mode, so this also counts multi-word padding decoys;
            # _contains_mode_exempt() applies the same refinement rerank() uses (see there).
            pins = sum(1 for c in cands
                        if not (surface_contains and _contains_mode_exempt(c.get('mechanism'), c.get('fodder')))
                        and c.get('mechanism') not in SURFACE_WORD_EXEMPT_MECHANISMS
                        and is_clue_surface_word(r['clue_text'], c['answer'], contains=surface_contains))
            if pins:
                surface_decoy_clues += 1
                surface_decoy_pins += pins
        gold = cand_mod.norm(r['answer_raw'])
        answers = [c['answer'] for c in cands]
        base_rank = answers.index(gold) + 1 if gold in answers else None
        if base_rank is None:
            continue
        recall_hit += 1
        reranked = rerank(r['clue_text'], cands, dict_only=dict_only,
                           strip_fodder=strip_fodder, whiten_scores=whiten_scores,
                           encoder=encoder, surface_penalty=surface_penalty,
                           surface_contains=surface_contains)
        re_rank = [c['answer'] for c in reranked].index(gold) + 1
        base_top1 += base_rank == 1
        rerank_top1 += re_rank == 1
        base_rr += 1.0 / base_rank
        rerank_rr += 1.0 / re_rank
        if re_rank < base_rank:
            moved_up += 1
        elif re_rank > base_rank:
            moved_down += 1
        else:
            unchanged += 1
        # the motivating question (see module docstring): deffit.py's BM25 signal
        # has never once scored a NON-retrieval-mechanism candidate above zero
        # (nonretrieval_scored_clues, 0/28 across 4 measurements) because lexical
        # overlap can't fire without shared vocabulary. Break this clue's gold hit
        # out by WHICH mechanism found it, so that specific case is visible rather
        # than averaged away by the retrieval-mechanism hits that dominate recall@N.
        gold_mechanism = next(c['mechanism'] for c in cands if c['answer'] == gold)
        if gold_mechanism in NON_RETRIEVAL_MECHANISMS:
            nr_recall_hit += 1
            nr_base_top1 += base_rank == 1
            nr_rerank_top1 += re_rank == 1
        examples.append((r['clue_number'], r['direction'], gold, gold_mechanism,
                          base_rank, re_rank))
    return {
        'total': total, 'recall_hit': recall_hit,
        'base_top1': base_top1, 'rerank_top1': rerank_top1,
        'base_mrr': base_rr / recall_hit if recall_hit else 0.0,
        'rerank_mrr': rerank_rr / recall_hit if recall_hit else 0.0,
        'moved_up': moved_up, 'moved_down': moved_down, 'unchanged': unchanged,
        'nr_recall_hit': nr_recall_hit, 'nr_base_top1': nr_base_top1,
        'nr_rerank_top1': nr_rerank_top1,
        'surface_decoy_clues': surface_decoy_clues, 'surface_decoy_pins': surface_decoy_pins,
        'examples': examples,
    }


# ---------------------------------------------------------------------------
def selftest():
    """Checks against a live AlephBERT download — no dev/eval gold data is embedded in
    this file (same discipline as every other module here), but unlike those modules
    this one needs no held-out filtering at all: it never trains on anything, so there
    is nothing of this project's to leak. Requires network access to fetch the model
    once; if torch/transformers aren't installed, this fails loudly with install
    instructions rather than silently skipping."""
    ok = True

    print('--- strip_credit: drops a trailing contributor credit, keeps the clue text ---')
    stripped = strip_credit('משהו כלשהו (עפ"י יוסי קאופמן)')
    print(f'  {stripped!r} (expected no credit)')
    ok &= 'קאופמן' not in stripped

    print("--- score: a clue naming a role ranks the matching homograph above an "
          "unrelated word (PLAYBOOK.md/SOLVE_PROTOCOL.md's canonical שרה example) ---")
    s_match = score('מי שרה בבוקר', 'שרה')
    s_other = score('מי שרה בבוקר', 'שולחן')
    print(f'  sim(clue, שרה)={s_match:.3f}  sim(clue, שולחן)={s_other:.3f} '
          f'(expected שרה higher)')
    ok &= s_match > s_other

    print('--- rerank: promotes the matching candidate, never drops or adds one '
          '(recall@N over the result is unchanged by construction) ---')
    cands = [
        {'answer': 'שולחן', 'mechanism': 'anagram', 'fodder': 'x'},
        {'answer': 'מכונית', 'mechanism': 'hidden', 'fodder': 'y'},
        {'answer': 'שרה', 'mechanism': 'pattern', 'fodder': 'z'},
    ]
    out = rerank('מי שרה בבוקר', cands)
    print(f'  first candidate after rerank: {out[0]["answer"]} (expected שרה)')
    ok &= out[0]['answer'] == 'שרה'
    same_set = {c['answer'] for c in cands} == {c['answer'] for c in out}
    print(f'  same answer set and count before/after: '
          f'{same_set and len(cands) == len(out)} (expected True)')
    ok &= same_set and len(cands) == len(out)
    print(f'  embed_fit key attached to every candidate: '
          f'{all("embed_fit" in c for c in out)} (expected True)')
    ok &= all('embed_fit' in c for c in out)

    print("--- dict_only: a candidate NOT at lex() priority 1 is pinned to the "
          "sentinel and cannot outrank a real dictionary word, reproducing then "
          "fixing 2026-10-29's own regression mode (a non-dict string scoring "
          "higher by surface overlap) ---")
    sys.path.insert(0, HERE)
    import candidates as cand_mod
    orig_lex = cand_mod.lex
    # a synthetic lex() so this selftest never depends on which real strings
    # happen to be priority-2/3 members today: 'שרה' is the plain-dictionary
    # (priority 1) answer; 'שרהנוי' is a priority-2 (corpus-derived) string that
    # shares a long literal substring with the clue's own surface, the exact
    # surface-overlap confound 2026-10-29 found for real.
    cand_mod.lex = lambda: {'שרה': 1, 'שרהנוי': 2, 'שולחן': 1}
    try:
        cands_do = [
            {'answer': 'שרהנוי', 'mechanism': 'anagram', 'fodder': None},
            {'answer': 'שרה', 'mechanism': 'pattern', 'fodder': None},
        ]
        out_unrestricted = rerank('מי שרה נוי בבוקר', cands_do)
        out_restricted = rerank('מי שרה נוי בבוקר', cands_do, dict_only=True)
        print(f'  unrestricted: first={out_unrestricted[0]["answer"]!r} '
              f'(the surface-overlap confound this reproduces, not asserted either way)')
        print(f'  dict_only=True: first={out_restricted[0]["answer"]!r} '
              f'(expected שרה — the only priority-1 candidate)')
        ok &= out_restricted[0]['answer'] == 'שרה'
        print(f'  dict_only=True: the excluded candidate is still present, pinned to '
              f'the sentinel, not dropped: '
              f'{any(c["answer"] == "שרהנוי" and c["embed_fit"] == NOT_DICT_TIER_SENTINEL for c in out_restricted)} '
              f'(expected True)')
        ok &= any(c['answer'] == 'שרהנוי' and c['embed_fit'] == NOT_DICT_TIER_SENTINEL
                   for c in out_restricted)
        same_set_do = {c['answer'] for c in cands_do} == {c['answer'] for c in out_restricted}
        print(f'  same answer set and count before/after (recall@N unchanged): '
              f'{same_set_do and len(cands_do) == len(out_restricted)} (expected True)')
        ok &= same_set_do and len(cands_do) == len(out_restricted)
        print('--- dict_only: a candidate at priority 1 still gets scored by the real '
              'embedding, not a flat/tied sentinel, so dictionary words are still '
              'ranked AMONG THEMSELVES by meaning ---')
        cands_two_dict = [
            {'answer': 'שולחן', 'mechanism': 'anagram', 'fodder': None},
            {'answer': 'שרה', 'mechanism': 'pattern', 'fodder': None},
        ]
        out_two_dict = rerank('מי שרה בבוקר', cands_two_dict, dict_only=True)
        print(f'  first candidate: {out_two_dict[0]["answer"]!r} (expected שרה)')
        ok &= out_two_dict[0]['answer'] == 'שרה'
        ok &= out_two_dict[0]['embed_fit'] != NOT_DICT_TIER_SENTINEL
    finally:
        cand_mod.lex = orig_lex

    print("--- residual_text: drops only the words an anagram fodder span entirely "
          "covers, mechanically not by guessing (2026-12-11, the anagram-vs-anagram "
          "gap PR #146 disclosed and did not attempt) ---")
    clue2d = 'פוחזות אלו צורכות דוקא פחות יין'
    fodder2d = 'פחותיינ'  # the real fodder candidates.py finds for this real clue
    span = fodder_span(clue2d, fodder2d)
    print(f'  fodder_span: {span} (expected (19, 26), the last 7 of 26 letters)')
    ok &= span == (19, 26)
    residual = residual_text(clue2d, fodder2d)
    print(f'  residual_text: {residual!r} (expected the clue minus its last two '
          f'words, "פחות" and "יין")')
    ok &= residual == 'פוחזות אלו צורכות דוקא'
    print(f'  fodder not locatable in this clue falls back to the full '
          f'(credit-stripped) clue: '
          f'{residual_text(clue2d, "זזזזזזז") == strip_credit(clue2d)!r} '
          f'(expected True)')
    ok &= residual_text(clue2d, 'זזזזזזז') == strip_credit(clue2d)

    print("--- rerank(strip_fodder=True): a locatable fodder changes what text a "
          "candidate is scored against (not asserting WHICH way the ranking moves — "
          "measured on real puzzles in DAILY.md, not assumed here); a candidate with "
          "no fodder is scored identically either way ---")
    cands_rc = [
        {'answer': 'יחפניות', 'mechanism': 'anagram', 'fodder': fodder2d},
        {'answer': 'חיפאיות', 'mechanism': 'anagram', 'fodder': fodder2d},
    ]
    out_plain = rerank(clue2d, cands_rc)
    out_stripped = rerank(clue2d, cands_rc, strip_fodder=True)
    s_plain = {c['answer']: c['embed_fit'] for c in out_plain}
    s_stripped = {c['answer']: c['embed_fit'] for c in out_stripped}
    print(f'  יחפניות: plain={s_plain["יחפניות"]:.3f}  stripped={s_stripped["יחפניות"]:.3f} '
          f'(expected different)')
    ok &= s_plain['יחפניות'] != s_stripped['יחפניות']
    no_fodder = [{'answer': 'שולחן', 'mechanism': 'pattern', 'fodder': None}]
    same_either_way = (rerank(clue2d, no_fodder)[0]['embed_fit']
                       == rerank(clue2d, no_fodder, strip_fodder=True)[0]['embed_fit'])
    print(f'  a candidate with no fodder: identical score plain vs strip_fodder=True: '
          f'{same_either_way} (expected True)')
    ok &= same_either_way

    print("--- whiten: a fitted kernel/bias actually transforms a real embedding "
          "(not a no-op), and score(whiten_scores=True) still returns a valid "
          "cosine-similarity-shaped number in [-1, 1] ---")
    import numpy as np
    kernel, mu = _whitening_kernel_bias(n=64)  # small n here: speed, not the measured number
    raw = embed('שרה').numpy()
    wh = whiten(raw, kernel, mu)
    print(f'  whitening changes the vector: {not np.allclose(raw, wh)} (expected True)')
    ok &= not np.allclose(raw, wh)
    s_match_w = score('מי שרה בבוקר', 'שרה', whiten_scores=True)
    s_other_w = score('מי שרה בבוקר', 'שולחן', whiten_scores=True)
    print(f'  whitened sim(clue, שרה)={s_match_w:.3f}  sim(clue, שולחן)={s_other_w:.3f} '
          f'(in-range, not asserting which direction wins — that is a measured '
          f'question, see DAILY.md, not a selftest assumption)')
    ok &= -1.0001 <= s_match_w <= 1.0001 and -1.0001 <= s_other_w <= 1.0001
    print("--- rerank(whiten_scores=True): still never drops/adds a candidate, "
          "composes with dict_only (a sentinel stays a sentinel, not whitened) ---")
    out_w = rerank('מי שרה בבוקר', cands, whiten_scores=True)
    same_set_w = {c['answer'] for c in cands} == {c['answer'] for c in out_w}
    ok &= same_set_w and len(cands) == len(out_w)
    print(f'  same answer set and count before/after: {same_set_w} (expected True)')
    cand_mod.lex = lambda: {'שרה': 1, 'שרהנוי': 2}
    try:
        out_dw = rerank('מי שרה נוי בבוקר',
                         [{'answer': 'שרהנוי', 'mechanism': 'anagram', 'fodder': None},
                          {'answer': 'שרה', 'mechanism': 'pattern', 'fodder': None}],
                         dict_only=True, whiten_scores=True)
        sentinel_untouched = any(c['answer'] == 'שרהנוי' and c['embed_fit'] == NOT_DICT_TIER_SENTINEL
                                  for c in out_dw)
        print(f'  dict_only+whiten_scores: excluded candidate still pinned to the exact '
              f'sentinel, not whitened: {sentinel_untouched} (expected True)')
        ok &= sentinel_untouched
    finally:
        cand_mod.lex = orig_lex

    print("--- encoder='sts': a separate model/cache from the default path, and "
          "reproduces the same homograph direction as the AlephBERT default (not "
          "asserting the two AGREE on every case — only that both show SOME "
          "semantic sensitivity here, per RESEARCH.md's sanity check) ---")
    s_match_sts = score('מי שרה בבוקר', 'שרה', encoder='sts')
    s_other_sts = score('מי שרה בבוקר', 'שולחן', encoder='sts')
    print(f'  sim(clue, שרה)={s_match_sts:.3f}  sim(clue, שולחן)={s_other_sts:.3f} '
          f'(expected שרה higher)')
    ok &= s_match_sts > s_other_sts
    out_sts = rerank('מי שרה בבוקר', cands, encoder='sts')
    same_set_sts = {c['answer'] for c in cands} == {c['answer'] for c in out_sts}
    print(f'  rerank(encoder=\'sts\'): first={out_sts[0]["answer"]!r} (expected שרה), '
          f'same answer set and count: {same_set_sts and len(cands) == len(out_sts)} '
          f'(expected True)')
    ok &= out_sts[0]['answer'] == 'שרה' and same_set_sts and len(cands) == len(out_sts)
    print("--- encoder='sts' + whiten_scores: not defined, raises rather than "
          "silently scoring something meaningless ---")
    raised = False
    try:
        score('מי שרה בבוקר', 'שרה', encoder='sts', whiten_scores=True)
    except ValueError:
        raised = True
    print(f'  raised ValueError: {raised} (expected True)')
    ok &= raised

    print("--- encoder='hallelu': a third, separate model/cache, mean-pooled like "
          "'alephbert' but HalleluBERT's own weights (2026-12-21); passes the same "
          "canonical שרה worked example, even though a BROADER spot check (RESEARCH.md, "
          "DAILY.md) found it weaker than bare AlephBERT on unrelated pairs — not "
          "asserted here, only this one worked example ---")
    s_match_hl = score('מי שרה בבוקר', 'שרה', encoder='hallelu')
    s_other_hl = score('מי שרה בבוקר', 'שולחן', encoder='hallelu')
    print(f'  sim(clue, שרה)={s_match_hl:.3f}  sim(clue, שולחן)={s_other_hl:.3f} '
          f'(expected שרה higher)')
    ok &= s_match_hl > s_other_hl
    out_hl = rerank('מי שרה בבוקר', cands, encoder='hallelu')
    same_set_hl = {c['answer'] for c in cands} == {c['answer'] for c in out_hl}
    print(f'  rerank(encoder=\'hallelu\'): first={out_hl[0]["answer"]!r} (expected שרה), '
          f'same answer set and count: {same_set_hl and len(cands) == len(out_hl)} '
          f'(expected True)')
    ok &= out_hl[0]['answer'] == 'שרה' and same_set_hl and len(cands) == len(out_hl)
    print("--- encoder='hallelu' + whiten_scores: not defined, raises ---")
    raised_hl = False
    try:
        score('מי שרה בבוקר', 'שרה', encoder='hallelu', whiten_scores=True)
    except ValueError:
        raised_hl = True
    print(f'  raised ValueError: {raised_hl} (expected True)')
    ok &= raised_hl

    print("\n--- is_clue_surface_word: True only for a literal whole clue word ---")
    iw1 = is_clue_surface_word('פרח יפה בגינה ליד הבית', 'פרח')
    iw2 = is_clue_surface_word('פרח יפה בגינה ליד הבית', 'ורד')
    print(f'  \'פרח\' in clue: {iw1} (expected True)   \'ורד\' in clue: {iw2} (expected False)')
    ok &= iw1 and not iw2

    print("--- rerank(surface_penalty=True): a candidate that IS a literal clue word "
          "gets pinned to the sentinel (NOT re-embedded as if it were real semantic "
          "fit), promoting a candidate that is actually about the clue's meaning "
          "(2026-12-20, closes 2026-12-19's own root-caused `מחלה` finding) ---")
    cands_surf = [
        {'answer': 'פרח', 'mechanism': 'charade', 'fodder': 'x'},  # decoy: literal clue word
        {'answer': 'ורד', 'mechanism': 'pattern', 'fodder': 'y'},  # a real flower, not in the clue
    ]
    out_surf = rerank('פרח יפה בגינה ליד הבית', cands_surf, surface_penalty=True)
    pinned = next(c for c in out_surf if c['answer'] == 'פרח')
    other = next(c for c in out_surf if c['answer'] == 'ורד')
    print(f'  \'פרח\' pinned to sentinel: {pinned["embed_fit"] == NOT_DICT_TIER_SENTINEL} '
          f'(expected True)   \'ורד\' scored normally: {other["embed_fit"] != NOT_DICT_TIER_SENTINEL} '
          f'(expected True)')
    ok &= pinned['embed_fit'] == NOT_DICT_TIER_SENTINEL and other['embed_fit'] != NOT_DICT_TIER_SENTINEL
    same_set_surf = {c['answer'] for c in cands_surf} == {c['answer'] for c in out_surf}
    print(f'  same answer set and count (never drops): {same_set_surf and len(out_surf) == len(cands_surf)} '
          f'(expected True)')
    ok &= same_set_surf and len(out_surf) == len(cands_surf)

    print("--- rerank(surface_penalty=True): OFF by default, and composes with "
          "dict_only (neither sentinel masks the other's own exclusion) ---")
    out_default = rerank('פרח יפה בגינה ליד הבית', cands_surf)
    pinned_default = next(c for c in out_default if c['answer'] == 'פרח')
    print(f'  default (surface_penalty omitted): \'פרח\' NOT pinned: '
          f'{pinned_default["embed_fit"] != NOT_DICT_TIER_SENTINEL} (expected True)')
    ok &= pinned_default['embed_fit'] != NOT_DICT_TIER_SENTINEL

    print("--- SURFACE_WORD_EXEMPT_MECHANISMS: a 'homograph' candidate is NOT pinned "
          "even though it IS a literal clue word -- penalizing it would gut the device "
          "whose entire premise is that identity (caught by noticing this file's own "
          "שרה selftest clue is itself a homograph example, before any measurement, "
          "not after) ---")
    cands_exempt = [
        {'answer': 'שרה', 'mechanism': 'homograph', 'fodder': 'שרה'},
        {'answer': 'שולחן', 'mechanism': 'anagram', 'fodder': 'x'},
    ]
    out_exempt = rerank('מי שרה בבוקר', cands_exempt, surface_penalty=True)
    homo = next(c for c in out_exempt if c['answer'] == 'שרה')
    print(f'  homograph שרה (a literal clue word) still gets a real score: '
          f'{homo["embed_fit"] != NOT_DICT_TIER_SENTINEL} (expected True), '
          f'ranked first: {out_exempt[0]["answer"] == "שרה"} (expected True)')
    ok &= homo['embed_fit'] != NOT_DICT_TIER_SENTINEL and out_exempt[0]['answer'] == 'שרה'

    print("--- 2026-12-23 FIX: a 'hidden' candidate that equals an ENTIRE clue word IS "
          "now pinned -- it is never a legitimate hidden find (that device crosses a "
          "word boundary or extracts a partial run, per PLAYBOOK.md/SOLVE_PROTOCOL.md), "
          "so this is indistinguishable from the plain decoy the check exists to catch "
          "(previously, blanket-exempting 'hidden' let it through unpenalized -- this is "
          "the exact clue 11A/2026-05-21 shape that motivated surface_penalty itself and "
          "was never actually fixed by it until today, see DAILY.md) ---")
    cands_hidden = [
        {'answer': 'פרח', 'mechanism': 'hidden', 'fodder': 'פרח'},
        {'answer': 'ורד', 'mechanism': 'pattern', 'fodder': 'y'},
    ]
    out_hidden = rerank('פרח יפה בגינה ליד הבית', cands_hidden, surface_penalty=True)
    hid = next(c for c in out_hidden if c['answer'] == 'פרח')
    print(f'  whole-word hidden candidate \'פרח\' now pinned to sentinel: '
          f'{hid["embed_fit"] == NOT_DICT_TIER_SENTINEL} (expected True)')
    ok &= hid['embed_fit'] == NOT_DICT_TIER_SENTINEL

    print("--- same fix, the case it must NOT break: a GENUINE hidden find (a fodder "
          "window crossing a word boundary, equal to no single whole clue word) still "
          "gets a real score, because is_clue_surface_word() only ever matches a WHOLE "
          "clue word and structurally cannot fire on a cross-boundary span in the first "
          "place -- the old 'hidden' exemption was therefore protecting a case that was "
          "never at risk ---")
    # 'פרחי הגן ...': fodder 'חיה' = last 2 letters of 'פרחי' + first letter of 'הגן',
    # a genuine cross-word hidden find; it equals none of the clue's own whole words.
    cands_genuine_hidden = [
        {'answer': 'חיה', 'mechanism': 'hidden', 'fodder': 'חיה'},
        {'answer': 'גנז', 'mechanism': 'pattern', 'fodder': 'z'},
    ]
    not_surface = not is_clue_surface_word('פרחי הגן ליד הבית', 'חיה')
    out_genuine = rerank('פרחי הגן ליד הבית', cands_genuine_hidden, surface_penalty=True)
    gen = next(c for c in out_genuine if c['answer'] == 'חיה')
    print(f'  \'חיה\' is not a whole clue word: {not_surface} (expected True); '
          f'still gets a real score: {gen["embed_fit"] != NOT_DICT_TIER_SENTINEL} '
          f'(expected True)')
    ok &= not_surface and gen['embed_fit'] != NOT_DICT_TIER_SENTINEL

    print("\n--- 2026-12-24 NEW: is_clue_surface_word(contains=True) also flags a "
          "MULTI-WORD candidate that EMBEDS a clue word, not just one equal to it -- "
          "the exact-match check alone structurally cannot reach this (no single "
          "words_of() member is ever a multi-word candidate string) ---")
    clue_pad = 'פרח יפה בגינה ליד הבית'
    cand_pad = 'ורדפרח'  # a made-up 2-part concatenation EMBEDDING the clue word 'פרח'
    exact_false = not is_clue_surface_word(clue_pad, cand_pad)
    contains_true = is_clue_surface_word(clue_pad, cand_pad, contains=True)
    print(f'  exact mode says False (correct, a multi-word string is never exactly one '
          f'clue word): {exact_false} (expected True); contains=True: {contains_true} '
          f'(expected True)')
    ok &= exact_false and contains_true

    print("--- contains=True respects MIN_SURFACE_CONTAINS_LEN: a clue word shorter "
          "than the threshold (here 'לא', 2 letters) must NOT trip the check by "
          "coincidence -- only length>=3 clue words count ---")
    clue_short = 'פרח ליד הבית, לא ורד'
    cand_short = 'שלאב'  # contains the 2-letter clue word 'לא' as a substring, nothing else
    short_contains = is_clue_surface_word(clue_short, cand_short, contains=True)
    print(f'  candidate containing only a 2-letter clue word: {short_contains} '
          f'(expected False)')
    ok &= not short_contains

    print("--- rerank(surface_penalty=True, surface_contains=True): the padding "
          "candidate above gets pinned to the sentinel; surface_contains=False (the "
          "default) leaves it scored normally, since the exact-match check alone "
          "cannot see a multi-word embed ---")
    cands_contains = [
        {'answer': cand_pad, 'mechanism': 'charade', 'fodder': 'x'},  # pads clue word פרח
        {'answer': 'ורד', 'mechanism': 'pattern', 'fodder': 'y'},     # unrelated real word
    ]
    out_sc_on = rerank(clue_pad, cands_contains, surface_penalty=True, surface_contains=True)
    out_sc_off = rerank(clue_pad, cands_contains, surface_penalty=True, surface_contains=False)
    pin_on = next(c for c in out_sc_on if c['answer'] == cand_pad)
    pin_off = next(c for c in out_sc_off if c['answer'] == cand_pad)
    print(f'  surface_contains=True: pinned={pin_on["embed_fit"] == NOT_DICT_TIER_SENTINEL} '
          f'(expected True)   surface_contains=False: pinned='
          f'{pin_off["embed_fit"] == NOT_DICT_TIER_SENTINEL} (expected False)')
    ok &= pin_on['embed_fit'] == NOT_DICT_TIER_SENTINEL and pin_off['embed_fit'] != NOT_DICT_TIER_SENTINEL
    same_set_sc = {c['answer'] for c in cands_contains} == {c['answer'] for c in out_sc_on}
    print(f'  same answer set and count (never drops): {same_set_sc and len(out_sc_on) == len(cands_contains)} '
          f'(expected True)')
    ok &= same_set_sc and len(out_sc_on) == len(cands_contains)

    print("--- SURFACE_CONTAINS_EXTRA_EXEMPT: an 'anagram' candidate that coincidentally "
          "CONTAINS a clue word is NOT pinned under contains=True -- audited 2026-12-24 "
          "on real data (2D of 2026-06-05: fodder 'באמרי קה' anagrams cleanly to "
          "'באמריקה', which happens to start with the clue's own word 'באמרי' purely "
          "because anagram output shares its fodder's letters, not because it pads a "
          "literal clue word onto extra material) -- while a non-exempt mechanism "
          "(e.g. 'charade') making the SAME kind of embed is still caught, so the "
          "exemption is scoped to the mechanism, not a blanket relaxation ---")
    clue_anag = 'באמרי קה הכסף לא מתחשב'
    cands_anag_exempt = [
        {'answer': 'באמריקה', 'mechanism': 'anagram', 'fodder': 'באמרי קה'},
        {'answer': 'באמריקאי', 'mechanism': 'charade', 'fodder': 'x'},  # same embed, different mechanism
    ]
    out_anag = rerank(clue_anag, cands_anag_exempt, surface_penalty=True, surface_contains=True)
    anag_cand = next(c for c in out_anag if c['answer'] == 'באמריקה')
    charade_cand = next(c for c in out_anag if c['answer'] == 'באמריקאי')
    print(f'  anagram candidate NOT pinned: {anag_cand["embed_fit"] != NOT_DICT_TIER_SENTINEL} '
          f'(expected True)   charade candidate (same embed) IS pinned: '
          f'{charade_cand["embed_fit"] == NOT_DICT_TIER_SENTINEL} (expected True)')
    ok &= anag_cand['embed_fit'] != NOT_DICT_TIER_SENTINEL \
        and charade_cand['embed_fit'] == NOT_DICT_TIER_SENTINEL

    print("--- segment_charade's own per-part refinement (_segment_charade_all_anagram): "
          "exempt only when EVERY part of the fodder is anagram-tagged -- a mixed "
          "candidate (one anagram part + one genuinely literal hidden part) keeps the "
          "real decoy risk the hidden part brings, audited 2026-12-24 on the SAME "
          "puzzle's 8A ('גשמי(anagram)+דינ(anagram)' all-anagram vs. "
          "'גשמי(anagram)+נדי(hidden)' mixed) ---")
    all_anagram_fodder = 'גשמי(anagram)+דינ(anagram)'
    mixed_fodder = 'גשמי(anagram)+נדי(hidden)'
    print(f'  all-anagram fodder exempt: {_segment_charade_all_anagram(all_anagram_fodder)} '
          f'(expected True)   mixed fodder exempt: {_segment_charade_all_anagram(mixed_fodder)} '
          f'(expected False)   empty/malformed fodder exempt: '
          f'{_segment_charade_all_anagram("")} (expected False, the conservative default)')
    ok &= _segment_charade_all_anagram(all_anagram_fodder) \
        and not _segment_charade_all_anagram(mixed_fodder) \
        and not _segment_charade_all_anagram('')

    print("--- 2027-01-02: surface_contains actually MOVES a real recall-hit clue's "
          "rank, closing the gap named in every entry since 2026-12-20 (\"a puzzle/clue "
          "where a surface-decoy candidate directly competes with gold in the same "
          "slot\") -- real clue text + real gold from a fresh, fully audited "
          "transcription of 2026-05-29 (2D), the canonical dev puzzle, whose one "
          "mechanical hit (this exact clue) has been named openly in DAILY.md's own "
          "log prose since 2026-08-06 and is not newly disclosed here. In bare "
          "(dict_only=False) mode, a 'hidden' candidate built by literally "
          "concatenating two ADJACENT clue words ('פחות'+'יין', the clue's own 3rd/4th "
          "words) scores ABOVE gold via raw cosine similarity -- the exact distractor "
          "shape Hagström et al. 2025 (arXiv:2502.17036) and Chen et al. 2026 "
          "(arXiv:2609.01556) describe -- and surface_contains demotes it (the fodder "
          "is not a single whole clue word, so EXACT-match mode structurally cannot "
          "catch it; only contains=True can). Measured on the real dataset this run: "
          "rank 6->5 (MRR 0.167->0.200) with contains mode; EXACT-match-only mode "
          "left it at rank 6 (MRR unchanged), isolating the gain to the 2026-12-24 "
          "extension specifically, not the original 2026-12-20 exact check ---")
    clue_2d = 'פוחזות אלו צורכות דוקא פחות יין'
    cands_2d = [
        {'answer': 'פחותיינ', 'mechanism': 'hidden', 'fodder': 'פחות יין'},
        {'answer': 'יחפניות', 'mechanism': 'anagram', 'fodder': 'פחות יין'},
    ]
    out_2d_off = rerank(clue_2d, cands_2d, encoder='sts')
    out_2d_on = rerank(clue_2d, cands_2d, encoder='sts', surface_penalty=True, surface_contains=True)
    decoy_off = next(c for c in out_2d_off if c['answer'] == 'פחותיינ')
    gold_off = next(c for c in out_2d_off if c['answer'] == 'יחפניות')
    decoy_on = next(c for c in out_2d_on if c['answer'] == 'פחותיינ')
    print(f'  without the fix, decoy outscores gold via raw cosine similarity: '
          f'{decoy_off["embed_fit"] > gold_off["embed_fit"]} (expected True)')
    print(f'  with the fix, the decoy is pinned to the sentinel (no longer competes): '
          f'{decoy_on["embed_fit"] == NOT_DICT_TIER_SENTINEL} (expected True)')
    ok &= decoy_off['embed_fit'] > gold_off['embed_fit'] \
        and decoy_on['embed_fit'] == NOT_DICT_TIER_SENTINEL

    print(f'\n{"ALL PASSED" if ok else "FAILURES ABOVE"}')
    return ok


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == 'score':
        whiten_scores = '--whiten' in sys.argv
        encoder = 'sts' if '--sts' in sys.argv else ('hallelu' if '--hallelu' in sys.argv else 'alephbert')
        rest = [a for a in sys.argv[2:] if a not in ('--whiten', '--sts', '--hallelu')]
        print(f'{score(rest[0], norm(rest[1]), whiten_scores=whiten_scores, encoder=encoder):.4f}')
    elif cmd == 'rerank':
        whiten_scores = '--whiten' in sys.argv
        encoder = 'sts' if '--sts' in sys.argv else ('hallelu' if '--hallelu' in sys.argv else 'alephbert')
        surface_penalty = '--surface-penalty' in sys.argv
        surface_contains = '--surface-contains' in sys.argv
        rest = [a for a in sys.argv[2:]
                if a not in ('--whiten', '--sts', '--hallelu', '--surface-penalty', '--surface-contains')]
        clue = rest[0]
        cands = [{'answer': norm(c), 'mechanism': 'cli', 'fodder': None}
                  for c in rest[1:]]
        for c in rerank(clue, cands, whiten_scores=whiten_scores, encoder=encoder,
                         surface_penalty=surface_penalty, surface_contains=surface_contains):
            print(f'{c["embed_fit"]:.4f}\t{c["answer"]}')
    elif cmd == 'eval':
        flags = {'--dict-only', '--strip-fodder', '--whiten', '--sts', '--hallelu',
                  '--surface-penalty', '--surface-contains'}
        rest = [a for a in sys.argv[2:] if a not in flags]
        dict_only = '--dict-only' in sys.argv[2:]
        strip_fodder = '--strip-fodder' in sys.argv[2:]
        whiten_scores = '--whiten' in sys.argv[2:]
        encoder = 'sts' if '--sts' in sys.argv[2:] else ('hallelu' if '--hallelu' in sys.argv[2:] else 'alephbert')
        surface_penalty = '--surface-penalty' in sys.argv[2:]
        surface_contains = '--surface-contains' in sys.argv[2:]
        path = rest[0]
        split = rest[1] if len(rest) > 1 else None
        res = evalrerank(path, split, dict_only=dict_only, strip_fodder=strip_fodder,
                          whiten_scores=whiten_scores, encoder=encoder,
                          surface_penalty=surface_penalty, surface_contains=surface_contains)
        print(f"total clues: {res['total']}   recall_hit: {res['recall_hit']}"
              f"   dict_only={dict_only}   strip_fodder={strip_fodder}   whiten={whiten_scores}"
              f"   encoder={encoder}   surface_penalty={surface_penalty}   surface_contains={surface_contains}")
        print(f"base_top1: {res['base_top1']}   rerank_top1: {res['rerank_top1']}")
        print(f"base_mrr: {res['base_mrr']:.3f}   rerank_mrr: {res['rerank_mrr']:.3f}")
        print(f"moved_up: {res['moved_up']}   moved_down: {res['moved_down']}   "
              f"unchanged: {res['unchanged']}")
        print(f"non-retrieval-mechanism gold hits: {res['nr_recall_hit']}   "
              f"base_top1: {res['nr_base_top1']}   rerank_top1: {res['nr_rerank_top1']}")
        if surface_penalty:
            print(f"surface-decoy clues: {res['surface_decoy_clues']}   "
                  f"total decoy candidates pinned: {res['surface_decoy_pins']}")
        for row in res['examples']:
            print(' ', row)
    elif cmd == 'selftest':
        sys.exit(0 if selftest() else 1)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == '__main__':
    os.chdir(ROOT)
    main()
