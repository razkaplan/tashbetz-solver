# Research log — daily improvement agent

One entry per run: what was found, one-line summary, and an honest judgement of whether
it transfers to a Hebrew cryptic solver with an 8k-clue corpus. Default skepticism: most
crossword-AI work targets non-cryptic (American-style) puzzles and does not transfer.

## 2026-10-16

**Re-consolidation run.** Per the daily scheduled task's own backlog-aware instructions,
read every open PR before researching or picking a lever. 30 open, unmerged PRs (#59-#88)
existed; PRs #83-#88 (2026-10-10 through 10-15, six days) all forked from the SAME stale
base (081631420..., PR #82's own base sha) that PR #82's consolidation (2026-10-09) was
supposed to have fixed — the compounding-loss pattern already flagged 2026-08-21, 08-25,
09-18, 09-24, 09-28, 09-30, 10-09 recurred immediately after the last fix, one PR cycle
later and at 6x the scale. See DAILY.md for the full reconciliation; this branch starts
from PR #85's branch (itself built on PR #82's branch, confirmed by `git merge-base
--is-ancestor`), the verified-richest frontier, not from `main` or from #83-88 directly.

Four fresh literature searches this run (candidate generation / diverse hypotheses,
definition-span detection, Hebrew morphology/DictaBERT/YAP, charade segmentation as
dynamic programming), explicitly trying DIFFERENT query angles than the 6+ prior
consecutive null passes rather than re-running the same searches:

**"cryptic crossword clue solving candidate generation 2026 arxiv diverse hypotheses" /
"definition span detection cryptic crossword clue neural classifier 2026" (general
search).** Surfaced only the same paper family already logged repeatedly since 2026-08-06
(2104.08620, 2403.12094, 2406.09043, 2407.08824, 2412.09012, 2506.04824). One new citation
surfaced and checked directly rather than assumed from the snippet: the Edinburgh
DataShare "Cryptic dataset" (datashare.ed.ac.uk/handle/10283/9132), a BERT-encoded binary
classifier dataset for "is the definition at the start or the end of the clue" on English
Times/Hindu clues (direct fetch blocked by a 403, so read from the search index's own
description, not the primary source — disclosed, not hidden). **Transfer: none, and this
is the same structural approach already killed here.** It is a training-data resource for
exactly the "classify which end holds the definition" signal 2026-08-19 measured on this
setter's own clues and found does not hold well (only 25% of clues have a mechanically-
locatable single-end span at all, 29% of those interior) — more English training data for
a signal already shown not to transfer to this setter's convention doesn't change that.

**"Hebrew morphology segmentation crossword solver 2026 DictaBERT YAP update."** No new
Hebrew-specific resource beyond RFTokenizer/HebPipe/DictaBERT-seg/YAP already logged
repeatedly since 2026-08-06; one third-party benchmark listing restates DictaBERT's own
2023 prefix-segmentation numbers (99.1% on a small 2-entry leaderboard), not new
information. **Transfer: none new.**

**"charade segmentation dynamic programming wordplay decomposition crossword 2026"** —
tried specifically because today's lever (below) IS a charade-segmentation mechanism, to
check whether the field has a validated technique beyond what was independently built
here. Surfaced no crossword-specific DP solver and nothing dated 2026; the closest hit was
a Hacker News thread's informal description of the standard word-break recurrence
(`A[i]` segmentable if some `A[j]` is segmentable and `[j,i)` is a dictionary word).
**Transfer: confirms engineering soundness, not a new technique** — this is the same
non-overlap-and-combine shape `segment_candidates` (folded in from PR #86 this run) and
today's `use_substitution` extension already implement via recursive search; the thread
doesn't offer anything `segment_candidates` doesn't already do, and it isn't cryptic- or
Hebrew-specific. Not actioned.

**Conclusion for today's lever.** Ninth-plus consecutive research pass with nothing new
and buildable on candidate generation, definition-span detection, or Hebrew morphology —
the one new citation (Edinburgh dataset) doesn't transfer once checked against this
setter's own already-measured non-conformance to the one-end-definition convention.
Per the task's own standing priority (a) (diverse candidates per clue by mechanism), and
per PLAYBOOK.md's own description of a real charade's parts coming from a MIX of
devices ("part 1 a synonym, part 2 an anagram") — not yet reachable by any single
mechanism in this file — today's lever is `segment_candidates(use_substitution=True)`:
extending PR #86's per-enum-part mechanical generator (anagram/hidden/reversal per part)
to also draw a part's hit from the mined substitution table, so a full answer can combine
one mechanical part with one substitution part from non-adjacent clue words — reachable
by neither #86's mechanical-only version nor `substitution_candidates`' adjacency-and-
full-length-only version. Measured FLAT (4.8%, 1/21, identical in all three
configurations: mechanical-only, segment mechanical-only, segment mixed) on a freshly
re-transcribed 2026-05-29 (21/28 clues, the standard across-1-13 image-cutoff gap, 0/21
enum mismatches). Root-caused, not just reported flat: all 8 of this puzzle's multi-part-
enum clues hit `segment_candidates`' own combinatorial cap without finding gold, AND
re-checked uncapped (up to 20,000 combinations) found 0/8 gold hits even then — the same
"0/10 even uncapped" finding PR #86 reported on its own independent transcription of this
same puzzle, now independently reproduced on a second transcription. This is a genuine
mechanism-level null (these specific multi-part answers' individual parts aren't
recoverable from mechanical devices or the mined-substitution table at all, not a
truncation artifact), consistent with `charade.py`'s 2026-08-08 finding that the
open-ended substitution-table version of this same idea also measured weak. See DAILY.md
for the full audit and measurement trail.

## 2026-10-12

First run on this branch since PR #82's consolidation (2026-10-09, `daily/2026-10-09-work`,
the real frontier branch — see DAILY.md for why: PRs #83 and #84, 2026-10-10/11, both
branched from stale `main` instead and are missing everything #82 folded in, including a
`defspan_retrieval_candidates` mechanism and 40+ other merged commits of solver work).

Re-read the full standing queue before researching, specifically to avoid re-covering
ground already logged here across the last several weeks of entries below.

**"cryptic crossword solving AI 2026 wordplay formalization definition detection" /
"cryptic crossword clue definition span detection neural model 2025" (general search).**
Surfaced nothing newer than what this log already has on file: the same Andrews &
Witteveen ICML 2025 paper (arXiv:2506.04824, "A Reasoning-Based Approach to Cryptic
Crossword Clue Solving") logged in detail on 2026-08-30, plus the same Cryptonite-family
citations (2104.08620, 2407.08824) and a 2024-12 "What Makes Cryptic Crosswords
Challenging for LLMs?" survey that reports LLMs still trail humans on this task. Pulled
the paper's own GitHub repo (`mdda/cryptic-crossword-reasoning-verifier`) directly rather
than trusting the abstract alone. The repo's file layout (`05_filter_candidates.py`,
`08_samples_to_wordplay.py`, `09_prove_all_samples.py`) confirms the standing reading:
the method SAMPLES many candidate answers from a fine-tuned LLM first, filters them, and
only then constructs a Python wordplay proof per surviving candidate — answer-first, not
mechanism-first. **Transfer: still none actionable today** — this project has no
fine-tuned Hebrew answer-proposal model, and building one is a multi-day effort, not a
drop-in addition to `candidates.py`.

**"Hebrew morphology NLP lexicon crossword candidate generation 2025 2026" (general
search).** Turned up nothing newer than the 2006-07 HAMSAH/Haifa-lexicon papers already
implicitly superseded by this project's own hspell-based `lexicon.py`. **Transfer: none**
— reconfirms there is no external Hebrew NLP resource to adopt.

**Checking the PR backlog before picking a lever (now standard practice per PR #82)** found
the branch-split described above, and a second, sharper problem while investigating it.
PR #84, built on the orphaned stale-`main` fork, found `defspan_retrieval_candidates`
regresses recall via truncation (candidate-list cap crowds out a working anagram hit) and
shipped it off by default; this branch already ships the same mechanism ON by default,
unaware of that finding. Re-ran PR #84's exact before/after on THIS branch's much larger
candidate pool (13+ mechanisms now, not the handful `main` has): **no regression appears
here** — `use_defspan_retrieval` on vs. off gives an identical 2/40 on a fresh 2-puzzle eval
set. But that measurement surfaced something more fundamental: every clue's raw (pre-
truncation) candidate pool averages ~250 candidates, while `generate()`'s own `max_n=25`
default keeps only the first 10% — confirmed directly, not inferred, by sweeping `max_n`
from 25 to 500 and watching recall move (5.0% -> 7.5%) purely from the cap, no mechanism
changed. `solver/solve_pass.py`'s `rank()` already found and fixed this exact bug for LIVE
solving (pull an 8x-wider raw pool, rank by lexicon tier, truncate last) — but
`candidates.py`'s own `recall_eval()`, the metric cited in nearly every entry in this log,
never got that fix, meaning the project's primary diagnostic has been measuring a worse
pipeline than what live solving already uses. That gap, not a literature finding, is
today's lever — see DAILY.md for the fix (`recall_eval(use_rank=True)` / CLI `--ranked`)
and a second bug it caught along the way: `rank()`'s own ranking logic never credited a
`split`- or `phrase`-accepted multi-word hit (built entirely from verified real words) in
its PRIMARY sort key, only as a weak tiebreaker — which, left unfixed, actively regressed
recall (2/40 -> 1/40) once the wider pool put more competing tier-1 noise ahead of it. That
bug was live in `solve_pass.rank()` itself, not just today's new diagnostic path, so
fixing it changes already-shipped live-solving behavior, not only an offline number.

## 2026-09-25

Bootstrap hit a FULL site-wide 14across wall today, not the usual per-page intermittent
failure: five separate direct requests to `answers.php` (different dates) AND a request to
the bare site root `https://www.14across.co.il/` all came back the `/.well-known/sgcaptcha/`
bot-check redirect, 5/5 and 1/1 respectively — confirmed with a standalone script before
touching the real scraper, to avoid burning ~38 minutes of guaranteed-fail retries across
all 52 URLs. This is a stronger/different failure mode than the per-page ~50%-random one
2026-08-06 fixed with retries: today nothing got through anywhere on the site. Per this
project's own practice (kill rather than wait out a confirmed hard wall), the scrape was
killed and the run proceeded entirely via the image-fallback technique for a FRESH puzzle
(2026-07-31) rather than repeating an already-3x-measured one, since 14across access would
not have changed which puzzle was worth choosing anyway (crowd EXPLANATIONS, which only
come from 14across, were unavailable for ANY puzzle today, fresh or repeat).

Research this run followed the scheduled task's stated priority order: candidate
generation (diverse candidates by mechanism / definition-span hypothesis) first.

**"cryptic crossword clue solver multi-part charade segmentation candidate generation
2026" / "arxiv 2026 cryptic crossword wordplay decomposition large language model".**
General search, general and Hebrew-specific. Surfaced only papers already in this log's
citation chain (2406.09043, 2104.08620, 2403.12094, 2412.09012, 2506.04824, 2407.08824) plus
two new-to-this-log titles, both checked directly rather than assumed from the abstract:
- "Non Verbis, Sed Rebus: Large Language Models are Weak Solvers of Italian Rebuses"
  (arXiv 2408.00584). Italian REBUSES (a distinct puzzle genre: a sequence of pictures/
  letter-fragments that phonetically spell out a hidden phrase), not cryptic crosswords —
  no wordplay-taxonomy or clue-answer structure in common beyond "LLMs are bad at
  compositional decoding puzzles" as a general finding. **Transfer: none** — same high-level
  moral as five other papers already logged (LLMs struggle with multi-step symbolic
  decomposition), no new technique or dataset.
- "CrossWordBench: Evaluating the Reasoning Capabilities of LLMs and LVLMs with
  Controllable Puzzle Generation" (arXiv 2504.00043). A benchmark-GENERATION framework
  (procedurally generates crossword puzzles, both standard and cryptic-style, to test
  LLM/LVLM reasoning at controllable difficulty) rather than a solving technique. Checked
  whether its cryptic-style generation encodes any candidate-generation or definition-span
  method this project could reuse: no — it generates clues from answers (the opposite
  direction again, same as the Arabic-crosswords paper logged 2026-08-30), and its solving
  baselines are the same off-the-shelf LLM-prompting approach already tried here informally
  in live blind trials. **Transfer: none actionable** — a benchmark-construction paper, not
  a solving method.

**Hebrew morphological root-pattern resources, general search.** Reconfirmed
arXiv:2603.15773 ("Morphemes Without Borders", already logged 2026-08-2x) as still the
closest available finding, still Arabic not Hebrew, still not buildable into a clue-solving
mechanism today (it evaluates tokenizer/LLM root-pattern generalization, not a lookup table
or parser this project could call). No new Hebrew-specific resource surfaced beyond what
2026-08-2x already found (NNLP-IL's resource index, general morphological-disambiguation
patents/tools with no root-pattern generation capability this project's mechanisms need).
**Transfer: none new.**

**"charade splitting algorithm dynamic programming crossword answer segments dictionary".**
No paper or tool found addressing MULTI-PART (3+) charade segmentation specifically — every
result was either general crossword-solving-site help pages (not research) or unrelated
dynamic-programming applications (text segmentation, genome splitting). **Transfer: none.**
This confirms (does not newly discover) that the lever queue's own next concrete step here
— widen `candidates.py`'s `substitution_candidates` from its current 1-2-word special case
to a general 1..3-word adjacent-run charade — is not something the literature has already
solved; it has to be built and measured directly against this project's own mined
substitution table, exactly as the queue already proposed.

**Why today's lever is NOT that substitution widening, despite the above.** The natural
next step per the queue text is exactly the multi-part charade widening just researched.
It was implemented (generalizing `substitution_candidates` from a hardcoded 1-2-word case
to a bounded 1..3-word adjacent-run loop, selftested clean including a new 3-part synthetic
case) but then DELIBERATELY REVERTED before this run's measurement, for a reason specific
to today and not the mechanism's own merit: `sub_fwd()` rebuilds its substitution table
in-memory from `data/answers/answers_parsed.json`'s crowd EXPLANATIONS, and 14across (the
sole source of crowd explanations, for both the main and secondary corpus — checked
`scraper/parse_answers_multi.py` directly, confirmed it also hits 14across, just different
crossword IDs, not an independent host) was completely walled today. With zero explanations
available from any puzzle, train or dev, the widened mechanism could only be validated by
its synthetic selftest (a code-correctness check), never by an honest recall@N number on
real data — and this project's own standing rule is that no lever ships without a measured
number. Rather than ship an architecturally-sound but entirely unmeasured code change under
the "implement exactly one lever" discipline, it was reverted; the code (a bounded
1..max_parts adjacent-run product over `sub_fwd()`, capped at `per_word_cap` substitutes per
word to keep the combination count small) is fully designed and described here so a future
run with working 14across access can re-implement and, this time, actually measure it in a
single sitting rather than re-deriving the design from scratch.

## 2026-09-24

Followed the scheduled task's stated priority order first (candidate generation
diversity, definition-span detection, Hebrew NLP/morphology) — nothing new surfaced
there; **"cryptic crossword clue solving candidate generation diverse hypotheses 2026
arxiv"** returned the same paper family this log has cited every run since 2026-08-06
(2506.04824 ICML 2025 remains the most relevant, still not a drop-in addition — it
needs fine-tuning a small LM on this project's own explanation corpus, a different
scale of effort than one day's lever). 8th consecutive pass with no new development in
that specific literature.

Once implementing today's lever (see DAILY.md: a `private_defs`/mordo corpus-quality
fix, `clean_definition()`) surfaced FROM auditing an unexpected `rerank_eval` result —
a spurious document beating a genuinely on-topic one — this run searched adjacent
ground: **"BM25 near-duplicate documents SEO title padding inflate relevance score
deduplication 2025 2026"**. Nothing specific to SEO-title duplication turned up (that
seems to be a genuinely under-studied angle, or not indexed under this phrasing), but
the search surfaced the general, well-established parallel directly: near-duplicate
documents in a retrieval corpus are a recognized, named problem in IR — MS MARCO V2's
document collection is reported to contain "substantial overlap of near-duplicates
that degrade downstream retrieval accuracy and reduce diversity," and SimHash-based
near-duplicate removal (identifying roughly 0.7% of documents as near-duplicates in
that corpus) is standard practice when building web-scale retrieval corpora. **Transfer:
directly relevant, though not a technique this project adopted wholesale** — this
project's `private_defs`/mordo corpus turned out to have a FAR higher near-duplicate
rate (93.3% of documents, measured directly) than the ~0.7% SimHash catches in a general
web corpus, because mordo is not a general corpus at all but a single site with one
templated SEO-title convention applied almost everywhere; a targeted structural fix
(split on the site's own literal `|` separator) was more precise and far cheaper than
general-purpose near-duplicate detection would have been for this specific, narrow
case. The broader lesson this confirms for future audits: when a retrieval-based lever
produces a result that looks wrong on manual inspection (as `rerank_eval`'s refusal to
promote an obviously-better-matching answer did here), checking the SOURCE DOCUMENT
TEXT directly — not just the score — is worth doing before concluding the mechanism
itself doesn't work; the mechanism (BM25 length normalization + term frequency) was
working exactly as designed, on artificially bad input.

## 2026-09-15

Bootstrap ran `--dev-only`: 14across recovered real data for **7/52 puzzles** (2026-05-21,
2026-05-29, 2026-06-05, 2026-06-26, 2026-07-03, 2026-07-10, 2026-07-17) — meaningfully
better than the routine 0-1/52 hard wall of the last several weeks, though still far short
of a full 52/52 run. Started, as every run since 2026-09-13 has, by reading the actual
open-PR graph rather than trusting stale `main`'s DAILY.md: `list_pull_requests` showed 16
open PRs (#38-#58); branched off PR #58's head. Followed the scheduled task's stated
priority order: candidate generation (diverse candidates by mechanism/definition-span
hypothesis) first, then Hebrew NLP/morphology, checking each against 9+ prior consecutive
passes already logged here before re-searching from scratch.

**"cryptic crossword solver candidate generation LLM 2026" / general sweep.** Same paper
set logged repeatedly (2406.09043 NAACL 2025 "Language Models are Crossword Solvers";
2403.12094 "Are LLMs Good Cryptic Crossword Solvers?"; 2506.04824's 20-candidates +
10-wordplay-explanations + Python-assertion-verification pipeline, structurally the same
shape as this project's own `candidates.py` + `prove.py`, independently arrived at). One
new sighting, **CrossWordBench (arXiv 2504.00043)**: checked directly — targets ordinary
(non-cryptic), vision-grounded crossword reasoning, not wordplay decomposition. **Transfer:
none** — wrong puzzle genre, the same conclusion this log reaches for every non-cryptic
crossword-AI paper found to date.

**Checked one specific new repo directly: github.com/nikcholer/cryptic-solver** ("a
neuro-symbolic demo combining LLM clue parsing with deterministic Python validation"),
fetched and read rather than judged by its description, since its framing sounded closest
to this project's own architecture of anything found yet. Confirmed: anagram/hidden/
reversal/container/charade candidate generation validated against a dictionary — the same
shape as `candidates.py` — but definition-vs-wordplay SPAN detection is explicitly
delegated to an LLM's holistic interpretation, not solved algorithmically (the README:
the LLM "recognises that 'complicated' signals an anagram" and separately "verifies
that... = HOTELIERS" for definition fit, no algorithmic component for either). English-
specific, no language-agnostic technique discussed. **Transfer: a useful negative, not a
new lead** — an independently-built system with a mechanically similar candidate-generation
layer to this project's own landed on the SAME unsolved gap (definition-fit left to
holistic judgment, not decomposed into a checkable sub-step), corroborating rather than
contradicting this project's own standing finding that no buildable algorithmic
definition-fit component exists in the literature yet.

**Hebrew NLP/morphology — one genuinely new tool: Shoshan** (pypi.org/project/shoshan,
named after Even-Shoshan's dictionary). A Hebrew lemmatizer with a specific, checkable
design: "retrieve, then transduce" — it retrieves a lemma from a fixed bank of real Hebrew
lemmas first, and falls back to transducing (editing the input: stripping a prefix, fixing
a suffix) only when nothing in the bank looks like a form of the input, so it is
constitutionally unable to invent a lemma that is neither a real dictionary headword nor a
bounded edit of the input. Weights on HuggingFace, pip-installable. **Transfer: plausible,
same standing conclusion as YAP/HebMorph/DictaBERT-seg/HebPipe (logged repeatedly since
2026-08-06) — not attempted today, not the measured bottleneck.** Marginally sharper than
those four for one specific future use (whether an inflected clue word reduces to a common
headword, the same gap `topicgen_eval.py` already encodes for a different generator per
the 2026-09-07 log) — but this project's own repeated finding across 9+ research passes is
that vocabulary/morphology coverage has never been shown to be the bottleneck; corpus
coverage and definition-fit judgment are. Flagging the sharper tool, not reopening the
question.

**BM25 vs. dense retrieval, Hebrew WordNet.** Re-checked; no update to either standing
finding.

**Conclusion, and what this run actually built.** No external resource turns into a
buildable definition-fit or definition-span mechanism today — now 9+ consecutive passes
with that result, independently corroborated this time by a second system's architecture
landing on the identical gap. Given that, and given every one of `candidates.py`'s 11
optional mechanisms has already been added and individually measured flat-to-negative on
n=1 (2026-05-29), today's actual contribution came from EXECUTING a measurement rather than
searching further: a second independent full transcription (2026-06-05, this mechanism
set's first-ever second-puzzle full-pipeline measurement) turned up something the
literature sweep didn't need to find, because it was sitting in this project's own data —
a NEW mechanism-agnostic diagnostic, `lexicon_coverage_eval`, showing that only 8/28
(28.6%) of this puzzle's gold answers are lexicon members at all, which bounds every
existing and any future mechanism in this file regardless of how it's built. See DAILY.md
for the measured recall, root-cause verification, confound disclosure, and audit.

## 2026-09-14

Bootstrap: 14across hit the same intermittent-then-hard-wall pattern as most recent runs
(9 fetches attempted, 1 succeeded — "03/07/2026: 28 clues" — before the failure rate made
continuing not worth the wall-clock; killed rather than waited out, matching the
established threshold). Worked entirely from the no-14across image-fallback technique for
BOTH clue text and gold answers (see DAILY.md log for the full transcription/audit trail).
`scraper/harvest_culture.py` was mistakenly re-run before checking that
`solver/lex/culture.json` is already committed (bootstrap.sh's own
`[ -s solver/lex/culture.json ] || ...` guard exists exactly to skip this) — caught and
killed before it overwrote the good committed file with a rate-limited ("429 Too Many
Requests") partial one; `git status` confirmed zero changes landed. Worth flagging for
the next run: the guard is in bootstrap.sh, not in the script itself, so calling
`harvest_culture.py` directly (as this run did, trying to satisfy step 3 after killing the
whole bootstrap.sh process for the 14across hang) bypasses it silently.

Continued the scheduled task's own stated priority (candidate generation) with a search
angle not yet tried in this log: the ENGLISH cryptic-crossword tradition's own named
device for the mechanism this session ended up building (PLAYBOOK.md 2.3's Hebrew
gematria/institution-abbreviation charade), rather than another general "candidate
generation diversity" or "definition-span" sweep (both repeatedly exhausted, see the last
six-plus entries above this one).

**"cryptic crossword letter substitution abbreviation numeral device candidate generation
NLP".** Confirms English cryptics have a distinct, standard device category for exactly
this shape: compass points (North=N), Roman numerals (ten=X), NATO alphabet
(Quebec=Q), chemical symbols (Gold=Au) — a clue word stands for a short letter fragment
via a FIXED, curated correspondence table, not a mined one
([crypticcrosswordssolver.com/cryptic-crossword-abbreviations](https://crypticcrosswordssolver.com/cryptic-crossword-abbreviations/),
[decryptic.app/cryptic-crossword-abbreviations](https://decryptic.app/cryptic-crossword-abbreviations),
[en.wikipedia.org/wiki/Crossword_abbreviations](https://en.wikipedia.org/wiki/Crossword_abbreviations)).
**Transfer: confirms the design choice, not the content** — English solving tools for
this device universally use a small static lookup (compass/numeral/NATO tables), never a
corpus-mined one, which is exactly the shape PLAYBOOK.md 2.3's own Hebrew table already
takes (gematria letters, institution abbreviations) and exactly the shape today's
`abbreviation_candidates` implements. No English-specific content transfers (Hebrew's
gematria/institution abbreviations are a different, already-documented table), but the
cross-check that this is a recognized, curated-table-shaped device class in the wider
literature — not a Hebrew-specific curiosity needing a bespoke design — is worth having
before building a whole new fragment-source mechanism around it.

**"Are LLMs Good Cryptic Crossword Solvers?" (arXiv 2403.12094) and the rest of the
citation chain (2506.04824, 2407.08824, 2104.08620, 2406.09043, 2412.09012).** Re-surfaced
by the same search family; already logged repeatedly since 2026-08-06 (this is at least
the 8th time this exact citation set has come back with nothing new to add — see the
"already tried" pattern across almost every entry above). One detail worth a single new
note since it bears directly on today's lever: the discussion of these papers' own prover
designs (`is_synonym`/`is_abbreviation`/`is_anagram` assertions, logged 2026-08-xx) names
an `is_abbreviation` VERIFICATION primitive in the literature's own formalization —
checked directly against `solver/prove.py`: this project's prover has no such primitive
(`is_word`/`is_anagram`/`is_reversal`/`is_container`/`is_hidden`/`is_homophone`/`means`/
`word_order`/`concat` only). It does not need one for today's lever, though: an
abbreviation-charade candidate is just a concatenation of known fragments, which the
already-existing generic `concat(*parts)` + `is_word()` assertions already prove without
any new verification code — confirmed by construction (every `abbreviation_candidates`
hit is checked against `lex()` before it is ever returned, the same discipline
`substitution_candidates` already uses). **Transfer: none new to build, but closes a
question**: no new prove.py primitive is needed for this device.

**Hebrew morphology/NLP.** No new resource beyond RFTokenizer/HebPipe/DictaBERT-seg/YAP/
Splintering, logged repeatedly since 2026-08-06. **Transfer: none new.**

**Conclusion for today's lever.** Research confirmed the device class (curated
abbreviation/letter-substitution charades) is real, standard, and correctly modeled as a
fixed table rather than a mined one — supporting evidence for the implementation below,
not a new technique. See DAILY.md for the lever itself
(`abbreviation_candidates`), its measurement, and the audit trail.

## 2026-09-12

**"cryptic crossword candidate generation wordplay decomposition 2026" (general search).**
Surfaced only the same paper family logged repeatedly since 2026-08-06 (2506.04824/
Andrews25a ICML 2025, 2104.08620/2103.01242 Cryptonite, 2412.09012), with one search
summary adding a detail worth checking against what this project already does rather than
just re-logging: 2506.04824's pipeline "generates twenty answer candidates with a
fine-tuned 9B model, proposes ten wordplay explanations per candidate, then translates
wordplay into Python assertions a verifier executes," reaching 32.5% top-1 on Cryptonite.
**Transfer: none new** — this is the same candidate-then-formalize-then-execute shape
`solver/prove.py`'s proof gate already adapted (SOLVE_PROTOCOL.md credits it directly);
today's search only confirms the number (32.5%) and the "diverse candidates for the proof
gate to filter" framing the scheduled task's own priority (a) already names, not a new
technique to add.

**"insertion container clue type parser cryptic crossword synonym substitution NLP".**
Mostly plain-English cryptic-crossword tutorials, but worth a beat given today's lever
touched `container_candidates` directly: several sources draw a terminology distinction
between "containment" (X surrounds Y) and "insertion" (X is put into Y) as named opposite
directions of the same device. **Transfer: terminology only, already covered** — checked
directly against `container_candidates`' own implementation: it iterates every ORDERED
pair of fragments from `container_parts()` (excluding same-source pairs), so both
directions are already tried for every candidate pair; the English tutorials' distinction
is a naming convention for which word is called "container" vs. "content," not a mechanism
this project's generator is missing.

**"Hebrew NLP morphology crossword solver September 2026".** One new sighting,
`github.com/Dvd848/Crossword-Solver` — a Hebrew pattern-matching crossword utility (known
letters + `?` for unknowns). **Transfer: none** — this is exactly what `lexicon.py
pattern` already does, and the repo is a plain letter-pattern matcher with no cryptic
wordplay layer at all. `HebPipe` (Hebrew morphological segmentation/POS/dependency
parsing, previously unlogged) was also checked: still not attempted, for the same reason
2026-09-11's DictaBERT-lemmatization lead was deferred rather than built — this project's
mechanical generators work at the raw-letter level by design (an anagram's fodder is the
clue's literal surface letters, not a lemma), so a morphological analyzer would help
`substitutions.py`'s mined table or `retrieve_defs.py`'s BM25 index at best, not candidate
generation directly, and remains a separately-scoped future lever rather than today's.

**Conclusion for today's lever.** No paper or tool this cycle turns into a new capability
this project doesn't already have some version of — the fourth consecutive research pass
(2026-08-30, 09-11, 09-12 with two solver-idle sessions between) to reach that conclusion
on candidate generation specifically. Per the scheduled task's own priority (a) — diverse
candidates by mechanism for the proof gate to filter — today's actual, buildable finding
came from the project's OWN state, not the literature: `list_pull_requests` showed two
independently-written implementations of `container_candidates` sitting in two different
unmerged PRs (#42/#54 from 2026-09-03, and #55 from 2026-09-11), because #55 branched
directly off pre-#54 main and never saw #54's own work — the same branch-hygiene failure
queue item 6 has flagged five times before, this time landing on a single function rather
than a whole file. Reconciling that (see DAILY.md) and hardening the surviving
implementation with a selftest that had never actually been exercised live is this run's
lever; it is an integrity/infrastructure fix in the same spirit as 2026-08-21's
`held_out_answers()` fix, not a literature-driven addition, and is reported as such rather
than dressed up as a research finding.

## 2026-09-11

Gap since the last logged entry (2026-08-30): three intervening sessions (2026-08-31,
2026-09-04, 2026-09-07) worked the site/נתיב game rather than the solver, so this is the
first solver-focused research pass in ~12 days, though the literature itself has not moved
much in that window.

**"cryptic crossword clue solving candidate generation LLM 2026" (general search).**
Surfaced the same paper family logged repeatedly since 2026-08-06 (2506.04824/Andrews25a
ICML 2025, 2406.09043 NAACL 2025, 2403.12094, 2412.09012) plus two genuinely new sightings:

- `github.com/nikcholer/cryptic-solver` — a neuro-symbolic English cryptic solver (FastAPI
  + Python), fetched and read directly rather than judged by name. Its architecture is
  close to a mirror of this project's own: clue-type detection routes to dedicated
  mechanism solvers (anagram/hidden/reversal/initials/container/charade), each validated
  against a plain wordlist, with an LLM step confirming the candidate against the
  definition span. **Transfer: none actionable, but a useful independent data point** —
  a completely separate project converged on the same "mechanism-first generator +
  definition-fit check" shape this project has been building since 2026-08-06, which is
  mild evidence the architecture choice itself isn't the thing holding recall down here.
  English-only, no wordplay-generation technique this project doesn't already have.
- An OpenReview PDF (`id=Bo5eKnJPML`, "Cryptic Crossword Clue Solving") turned out, once
  actually opened, to be the same 2506.04824/Andrews25a paper already logged repeatedly —
  not a new result, just a mirror. Checked directly rather than logged as new from the
  title, per this project's own standing discipline about not trusting a citation without
  reading it.

**"cryptic crossword definition span detection classifier accuracy 2025 2026".** Same
paper set again, but with one new number worth recording: a 2024-2025 study (surfaced via
search, not independently re-verified) reports LLaMA3 19.3%, ChatGPT 41.2%, Gemma2 21.8%
accuracy on definition-span EXTRACTION alone (a strictly easier sub-task than answering the
clue, since the definition is literally already present as a clue substring in English
cryptics). **Transfer: reinforces, doesn't newly motivate, the standing 2026-08-19 finding**
— if extracting an already-present definition span scores under 50% even in English, where
the definition-is-an-edge-span premise actually holds, there is no reason to expect a
naive span classifier to do better here, where `defspan.py` already measured the premise
ITSELF false for 75% of this setter's clues. Do not re-attempt definition-span
classification on the strength of this number; it is a floor, not an opportunity.

**"Hebrew morphological analyzer tokenizer segmentation 2026".** One new sighting: an
Elasticsearch Hebrew analyzer plugin doing neural lemmatization via an embedded,
INT8-quantized DictaBERT model (ONNX runtime, in-process, no network call needed once
downloaded). Checked what it actually does: it lemmatizes a token to its dictionary head
form for search recall, e.g. folding inflections/construct forms to one lemma. **Transfer:
plausible but unbuilt today, and not for candidate generation** — this project's mechanical
generators (anagram/hidden/reversal/container) deliberately work at the raw-letter level,
where lemmatization would if anything HURT them (an anagram's fodder is the clue's literal
surface letters, not its lemma). Where lemmatization could help is `substitutions.py`'s
mined-equivalence table and `retrieve_defs.py`'s BM25 index, both of which currently match
on raw normalized tokens and would recall more if an inflected clue word matched a
dictionary-form corpus entry. Not attempted today (a real dependency to add, network
download of a quantized model, ONNX runtime) — worth a future lever's own measurement
(does lemmatizing corpus/clue tokens before BM25 indexing move `retrieve_defs.py`'s
gold@25 at all?), not bundled into today's one-lever budget.

**"diverse candidate generation constraint solving crossword ranked list belief
propagation 2026".** Same Berkeley Crossword Solver / XCSP3 / probabilistic-CSP literature
already logged (2205.09665 and its lineage) — no new result. One citation
(`ceur-ws.org/Vol-4195/45.pdf`, "Special Length Tokens and CSP for Italian Crossword...")
could not be verified: no PDF text extraction tool is available in this environment
(no `pdftotext`, no `PyPDF2`) and the page image render was not accessible directly, so
per this project's own "checked directly, not assumed" discipline, it is recorded as an
UNCONFIRMED sighting rather than summarized from the title. **Transfer: none claimed** —
an unread paper is not evidence of anything.

**Conclusion for today's lever.** No paper or tool found this cycle turns into a working
addition to candidate generation or definition-span/fit scoring that this project doesn't
already have some version of. Per the scheduled task's own stated priority (a) — diverse
candidate generation, one candidate list per clue for the proof gate to filter, since a
solver proposing one candidate and rationalizing it is backwards — the concrete, buildable
gap this run found was internal, not external: `solver/candidates.py` has a generator for
every mechanism in SOLVE_PROTOCOL.md's method list (anagram, reversal, double meaning via
homograph, charade via substitution) EXCEPT container ("X בתוך Y", ~10-12% of this setter's
clues per PLAYBOOK.md 1.4) — `prove.py` has carried `is_container` as a verifiable
primitive since its first version, but nothing ever generated a container HYPOTHESIS for it
to check. Built `container_candidates` today (see DAILY.md) to close that specific,
previously-unnoticed gap in the mechanism roster, rather than reattempt definition-span
classification (queue item 2, killed 2026-08-19, and this run's own literature re-check
above found nothing to justify revisiting it) or fine-tune a small model (2506.04824's
actual technique, out of scope for a one-day lever).

## 2026-09-10

Followed the scheduled task's own stated priority order: candidate generation (diverse
candidates by mechanism / by definition-span hypothesis), Hebrew NLP/morphology, before
falling back to the queue's own next concrete step.

**"cryptic crossword clue solving candidate generation diverse hypotheses 2026 arxiv" /
"cryptic crossword candidate generation diverse hypotheses 2026 definition verification
dictionary corroboration" (general search).** Surfaced only the same paper family logged
repeatedly since 2026-08-06: [2506.04824](https://arxiv.org/abs/2506.04824) (ICML 2025
reasoning-based Cryptonite SOTA — candidate generator hypothesizes 20 answers per clue,
then 10 wordplay guesses each, code-verified), [2407.08824](https://arxiv.org/html/2407.08824v1),
[2104.08620](https://arxiv.org/pdf/2104.08620), [2103.01242](https://arxiv.org/pdf/2103.01242).
**Transfer: none new** — this is now the eleventh-plus consecutive pass over this exact
literature finding nothing beyond what's already logged.

**"Hebrew morphological analyzer crossword wordplay 2026 root pattern segmentation"** —
surfaced only general academic literature on Hebrew root-and-pattern morphology and
machine-learning root identification (Bar-Haim/Sima'an-style work, not new). **Transfer:
none new** — the standing resource set (RFTokenizer/HebPipe/DictaBERT-seg/YAP/Splintering)
already covers this ground; nothing 2025/2026-dated turned up.

**"crossword" OR "cryptic clue" definition matching multiple dictionary sources ensemble
gloss overlap 2025 2026 — checked specifically because it's the shape of today's own
lever (a second, independent gloss source alongside private_defs).** Surfaced only generic
cryptic-crossword player guides (Macquarie, Puzzler, Alberich, Wikipedia's own cryptic-
crossword article) restating the standard definition/wordplay split — no research on
multi-source definition corroboration for automated solving. **Transfer: none** — the
"second gloss source" idea this run implements is closing an internal architectural gap
`deffit.py`'s own 2026-09-09 measurement diagnosed, not something the literature suggested.

**Conclusion for today's lever.** Eleventh-plus consecutive literature pass with nothing
new and buildable on candidate generation, definition-span, or multi-source definition
scoring specifically. Before touching a lever, the PR backlog check (2026-09-06's own
stated lesson: "the PR-backlog check itself found the real, actionable thing this cycle")
found ELEVEN open PRs against main — a genuine process problem worth fixing before writing
new code, since three of them (#51, #52, #53) each extended the same file independently
without ever reconciling. Consolidated them (see DAILY.md), then implemented #53's own
disclosed next step: wire `solver/lex/fillbank.json` into `deffit.py` as a second,
independent gloss source. This is not a literature-driven lever (none of today's three
searches produced one) — it is the queue's own concrete, previously-identified next step,
consistent with several prior runs (2026-08-25, 2026-09-05, 2026-09-07) where the PR/queue
backlog itself, not a fresh search, produced the day's actionable item. See DAILY.md for
the full measurement, including a real bug (final-letter folding) found and fixed before
it could ship silently broken.

## 2026-09-09

Definition-fit scoring (queue item 9) has now had nine consecutive negative-or-null
research passes (2026-08-22 through 2026-08-30), converging on two dead ends: Hebrew
WordNet (real, fetchable, but gives synonym/synset relations, not the role-category
membership this setter's culture clues need) and FastText/embedding cosine rerank
(2412.09012's established technique, but no Hebrew embedding space is confirmed to work
on crossword-register Hebrew). Re-checked with a specifically different framing this run:
is there a signal for "does this candidate answer's meaning match the clue" that needs
neither an embedding model nor a location classifier (defspan.py's indicator-density
approach already measured negative, DAILY.md 2026-08-19)?

**Re-confirmed: no new paper in the established family.** The same citation set surfaces
again — [2506.04824](https://arxiv.org/abs/2506.04824) (reasoning-based Cryptonite SOTA),
[2412.09012](https://arxiv.org/pdf/2412.09012) (definition-span FastText rerank),
[2407.08824](https://arxiv.org/html/2407.08824v1) (code-verification, close kin of this
project's own prove.py), [2103.01242](https://arxiv.org/abs/2103.01242) (Cryptonite).
Transfer: none new — tenth-plus reconfirmation that generic literature search on this
exact question is dry.

**Berkeley Crossword Solver, read directly this time rather than re-cited.**
[arXiv:2205.09665](https://arxiv.org/pdf/2205.09665). Treats solving as weighted CSP: an
open-domain QA model proposes a per-clue answer distribution straight from the clue text
(no separate definition-span step at all — non-cryptic clues ARE single-sense definition
questions, so there's no wordplay-vs-definition split to fail at), then loopy belief
propagation reconciles against grid crossings. Transfer: confirms why this architecture
sidesteps definition-fit scoring entirely rather than solving it — stays relevant only to
queue item 4 (global constraint optimization), already filed there. No change to item 9.

**EmbeddingGemma-300M, checked directly to verify rather than assume "no Hebrew embedding
model exists" still holds.** [Model card](https://huggingface.co/google/embeddinggemma-300m),
[arXiv:2509.20354](https://arxiv.org/pdf/2509.20354). A 300M multilingual sentence
embedding model claiming "100+ spoken languages," but the model card names no Hebrew MTEB
score and no dedicated Hebrew ranking exists on the MTEB leaderboard either. Transfer: the
narrower true claim (per 2026-08-23, already on record) is "general-purpose Hebrew-capable
embedding models exist, but none is confirmed to work well on Hebrew, let alone
crossword-register Hebrew" — integrating one is still a materially larger lift than a
one-lever run, so still out of scope, but worth updating the record precisely rather than
repeating a slightly-too-strong "none exists" line.

**The one genuinely new angle: classic gloss-overlap (Lesk-style) scoring, no embeddings.**
Background: [Lesk / extended-gloss-overlap WSD](https://www.researchgate.net/publication/221629283_An_Adapted_Lesk_Algorithm_for_Word_Sense_Disambiguation_Using_WordNet),
still cited in 2025-2026 low-resource-NLP surveys as the standard no-pretrained-model
fallback for scoring whether two text spans are semantically related: lexical overlap
between their GLOSSES (definitions), not the spans themselves. This is a fundamentally
different signal from both prior dead ends — not a location classifier like defspan.py, not
a synonym-set lookup like WordNet, not a vector model like FastText/EmbeddingGemma — and
it needs nothing this project doesn't already have: `solver/retrieve_defs.py`'s own
private_defs corpus (mordo/note.co.il crawls) already holds an independent GLOSS for many
answers, crawled for the retrieval mechanism but never used the other direction. Scoring a
candidate by lexical overlap between ITS OWN corpus gloss and the clue's full text is
buildable today with zero new infrastructure or scrape. Caveat, stated honestly: this
inherits retrieval_candidates' own measured coverage ceiling (gold@25=5.4%, "bottleneck is
corpus coverage, not the ranking function", 2026-08-24) — it can only disambiguate among
mechanism-verified candidates for which the corpus happens to hold a gloss; it cannot
generate an answer the mechanical mechanisms never produced, and it will score most
candidates 0.0 (no known gloss at all) rather than "known to be a bad fit." Still, it is the
first concretely new, no-new-dependency idea this queue item has produced since the Hebrew
WordNet finding on 2026-08-23/24, and it directly targets the diagnosed gap (prove.py
verifies mechanism, nothing scores meaning) with a signal cheap enough to measure this run.

**Hebrew NLP resource list, checked against a maintained registry rather than ad hoc
search terms.** [NNLP-IL/Hebrew-Resources](https://github.com/NNLP-IL/Hebrew-Resources/blob/master/models_tools_services.rst)
lists no Hebrew thesaurus, WordNet mirror, or semantic-similarity tool beyond AlephBERT
(already logged) and a bilingual word-translation tool (wrong task). Transfer: none, but
independent confirmation from a maintained index, not just repeated search phrasing, that
the landscape genuinely has nothing new right now.

**Conclusion, and the lever this run actually built.** The gloss-overlap idea above is
buildable today, targets the exact diagnosed gap, and needs no new scrape or model — so
this run built it: `solver/deffit.py`, a definition-fit RE-RANKER (not a generator; it
never proposes an answer candidates.py didn't already produce) that scores each of
candidates.py's outputs by BM25 lexical overlap between the clue's full text and the
candidate answer's own corpus-attested gloss (reusing solver/retrieve_defs.py's index and
its exact scoring formula in the reverse direction — answer-to-gloss rather than
clue-to-answer). See DAILY.md for the measured effect. This is deliberately narrow: it can
only ever re-order candidates that recall@N already contains, so it cannot by itself move
the recall@N ceiling every prior candidate-generation lever has been measured against —
its claim is about the FIRST candidate a live solve pass would commit, not about coverage.

## 2026-09-08

Bootstrap hit the same hard 14across wall as most recent runs — confirmed directly, not
just inferred from a timeout: a bare `python3 scraper/parse_answers.py` run outside
bootstrap.sh, given a 300-second budget (well past the 180s bootstrap.sh itself allows),
still came back `None: 0 clues` on 7/7 consecutive answer-page fetches before being
stopped. Worked entirely from the public-CDN image-fallback technique for this run's dev
puzzle (2026-05-29).

Research this run followed the scheduled task's own stated priority order: candidate
generation (diverse candidates by mechanism and by definition-span hypothesis), Hebrew
NLP/morphology, then the queue's own next concrete step.

**"cryptic crossword clue solving candidate generation diverse hypotheses 2026 arxiv"**
(general search). Surfaced only the same paper family logged repeatedly since 2026-08-06
(2506.04824 ICML 2025, 2407.08824, 2403.12094, 2104.08620). **Transfer: none new** —
eighth-plus consecutive pass over this literature finding nothing beyond what is already
logged.

**"definition span detection cryptic crossword neural classifier 2026"** (item 2's own
gap, struck 2026-08-19). Surfaced one genuinely NEW citation not previously logged here:
a GitHub repo, `raphm72-spec/cryptic_crossword_helper` — a hybrid ML+rule-based English
cryptic-crossword helper. Checked directly by fetching the repo rather than trusting the
search summary's title alone (this project's own standing discipline, following the
2026-08-20/08-25 finding that search summaries of THIS project's own results cannot be
trusted either). Findings: MiniLM sentence embeddings for definition-similarity scoring,
a trained multi-label classifier for wordplay-indicator detection, WordNet + morphological
+ embedding-based synonym expansion, nine rule-based wordplay validators, and — the
relevant part — automatic definition-span detection at the clue's START or END. Maturity:
0 stars, 0 forks, 6 commits — an early-stage, unvalidated hobby project. **Transfer:
none** — three independent reasons, not just one: (1) English-only, built on WordNet and
an English sentence-embedding model, neither of which has a Hebrew equivalent this project
can call (the same gap RESEARCH.md's 2026-08-24 entry already found for Hebrew WordNet:
real and fetchable, but answering a different question — synonymy, not the role-category
lookup this setter's clues need); (2) its core definition-location technique (assume the
definition sits at clue START or END, classify which, restrict the rest to wordplay) is
EXACTLY the premise `defspan.py` already measured negative on this setter's own data
(2026-08-19: only 25% of clues even have a mechanically-locatable single-window wordplay
span at all, 29% of those are interior not edge, and an indicator-density classifier
scored 1/5 on the edge cases); (3) 0-star/6-commit maturity means there is nothing proven
here to lean on even if the language and setter-fit problems did not exist. This is
confirmation, not a new lead — the standing 2026-08-19 verdict holds.

**Hebrew morphology/NLP.** No new 2026 resource beyond RFTokenizer/HebPipe/DictaBERT-seg/
YAP/Splintering already logged repeatedly since 2026-08-06/08-27/08-29/08-30. **Transfer:
none new.**

**Conclusion for today's lever.** Seventh-plus consecutive literature pass with nothing
new and buildable on candidate generation or definition-span/fit scoring; the one new
citation (cryptic_crossword_helper) doesn't transfer once checked past its title, for
three independent reasons. Per the queue's own item 1(b), the concrete next step it
flagged (2026-08-20) was multi-part substitution charades (3+ segments) using the mined
equivalence table. Attempted first, per the queue's own priority — and found UNTESTABLE
today, not just unattempted: `solver/substitutions.py`'s `explanations()` sources
`data/answers/answers_parsed.json`, which only exists after a working 14across fetch
(walled today per above), so `sub_fwd()` built from it mines 0 pairs this run (checked
directly: `len(substitutions.mine(substitutions.explanations()))` prints 0 before any new
code was written against it). Rather than ship nothing or silently substitute a different
idea without saying so, built the closest testable relative instead: `charade_candidates`
in `solver/candidates.py` — a 2-part-enum charade solved as two independent anagram/
hidden-word windows via the mechanical lexicon (no crowd-mined table, so it does not need
14across at all), rather than via a mined substitution table. See DAILY.md for the
transcription/measurement/audit trail — MEASURED NEGATIVE (3.6% -> 3.6% unchanged on
2026-05-29), a real result worth having either way: the substitution-charade idea remains
correctly diagnosed as promising-but-blocked, not abandoned, and its closest
corpus-independent relative has now been tried and found not to move recall on this one
puzzle.
## 2026-09-07

Followed the scheduled task's own stated priority order: candidate generation first
(diverse candidates by mechanism), Hebrew NLP/morphology second.

**"cryptic crossword charade decomposition multi-part segment enumeration algorithm 2025
2026".** Surfaced only tutorial/glossary pages (CrypticHelper, dailycryptic.org,
bestforpuzzles.com) restating the standard English-cryptic charade definition ("split the
solution into several parts, each separately clued, then join them") and one paper already
logged repeatedly (2104.08620). No new algorithmic treatment of MULTI-part (3+) charade
segmentation specifically — every source treats charade as a 2-part device or discusses
enumeration-based splitting only at the level "try every way to cut the enum," which is
exactly the open-ended search `solver/charade.py` already tried and measured weak (2.8%
recall, DAILY.md 2026-08-08). **Transfer: none new** — confirms rather than extends the
standing finding that unconstrained part-search is the wrong shape; the adjacency-
constrained version (below) isn't something the literature suggests, it's this project's
own existing 2-part device generalized by one more segment.

**"Hebrew morphological analyzer root pattern segmentation open source 2025 2026 NLP".**
Same standing set logged before (YAP, HebPipe, RFTokenizer, AlephBERT-family models,
Hebrew Treebank v2). One item not previously named here: a 2025 W-NUT paper describing a
BERT-style Hebrew language model (Shmidman & Shmidman). **Transfer: none** — this project's
standing diagnosis (2026-08-23/24) is that the gap is a crossword-register role/category or
equivalence resource, not embedding or segmentation quality; a general Hebrew BERT model
doesn't supply the setter-specific "word X stands for fragment Y" equivalences this
project's own `substitutions.py` mines directly from crowd explanations instead.

**PR-backlog check, done before writing any code (per 2026-09-06's own stated lesson).**
`list_pull_requests` showed EIGHT open PRs against main (#38, #39, #41, #42, #44, #46, #47,
#50), the compounding-backlog pattern flagged four times now (2026-08-21/24/25, and
2026-09-05's own consolidation). Checked ancestry directly (`git merge-base --is-ancestor`)
rather than assumed from titles: #47 (`daily/2026-09-06-homophone-vowel`) already contains
#38/#39/#41/#42/#44/#46's work via #46's own 2026-09-05 consolidation plus one more day's
lever, so only #47 (behind main by several site-only commits) and #50 (SEO/sitemap, no
solver-code overlap, left untouched) needed attention. Merged current main into #47's
branch: one real conflict, in DAILY.md only (both sides had appended different dated Log
entries after the same point) — resolved by chronological concatenation, and by writing in
2026-09-06's own Log entry, which its commit had omitted (it updated the state-table
narrative but never appended to `## Log`, an inconsistency worth flagging rather than
silently perpetuating). Also caught and fixed a real bug while re-running every selftest
post-merge (mandatory before trusting anything downstream): `candidates.py selftest`'s new
`homophone_vowel` toggle check called `generate()` without disabling retrieval/defspan-
retrieval/double-definition, so it crashed in any environment (like this one) without a
bootstrapped `data/dataset/clues.jsonl` — every other toggle check in the file calls the
standalone mechanism function directly for exactly this reason; this one didn't. Fixed by
disabling those three toggles explicitly in the check, matching the file's own established
pattern. Not a new "lever" in the recall sense, but the honest first half of today's run:
without it, the queue's own item 6 recurs a fifth time and the next agent inherits the same
compounding mess.

**The lever this run actually built.** Item 1(b)'s own disclosed next step ("the mined
substitution table needs to cover multi-part charades (3+ segments), not just 1-2 word
coverage of the full answer length") was still open. `substitution_candidates()` gained a
third shape: three ADJACENT clue words' mined substitutes concatenate, in clue order, to
the full target length — the same adjacency-constrained search the existing 2-word case
already uses, generalized by one more segment, deliberately NOT `charade.py`'s open-ended
every-split search (see above). Toggleable (`use_substitution_3part`, default on) for a
controlled measurement. See DAILY.md for the transcription, gold-data reconstruction, and
measured result.

## 2026-09-06

Seventh-plus consecutive literature pass with nothing new and buildable on candidate
generation, definition-span/fit scoring, or Hebrew morphology. Searched three angles.

**General: "cryptic crossword solving definition span detection wordplay LLM 2026".**
Same paper family already logged (2506.04824, 2403.12094, 2412.09012). One genuinely new
citation surfaced: **`github.com/nikcholer/cryptic-solver`**, a public neuro-symbolic demo
(LLM clue parsing + deterministic Python validation) not previously logged here. Checked
directly rather than assumed-duplicate. **Transfer: none, and instructively so** — its own
architecture doc names its clue-type/definition-location detector as indicator-word
matching against a fixed trigger vocabulary, which is EXACTLY the signal this project
measured and killed on 2026-08-19 (`defspan.py`, 1/5 accuracy, worse than a coin flip,
because this setter's dominant device — mechanical anagram fodder — carries no indicator
word at all). A second project independently choosing the same signal is not evidence it
works; it is a second data point that indicator-word definition-location detection is the
obvious first thing to try and the thing that doesn't hold up once measured. Its grid-fill
strategy (solve high-confidence clue types first, propagate crossing letters, sweep) is
the same shape as `solver/sweep.py` (built 2026-08-08, already in the live loop) — no new
idea to port there either.

**Hebrew NLP/morphology: "Hebrew morphology NLP crossword solver 2026 root pattern
segmentation".** Same standing set (AlephBERT, character-wise morphological segmentation
~98% on benchmark data, UD Hebrew treebanking). **Transfer: none new** — this project's
own standing finding (2026-08-23/24) is that the gap isn't segmentation accuracy, it's the
absence of a crossword-register-tuned embedding or role-category resource in Hebrew at
any granularity; nothing found this cycle changes that.

**Definition-span-hypothesis retrieval, not searched but found IN-REPO — and the actual
story of today's lever.** Before writing any code, re-read `solver/retrieve_defs.py` to
check whether queue item 2's own suggested "different approach" (`DAILY.md` 2026-08-19:
"scoring by whether each end's residual is anagram-matchable") had gone anywhere, and
noticed `end_candidates()` sitting unused-looking in the file. This is what almost became
today's lever — until `mcp__github__list_pull_requests` turned up PR #41 (folded into
#46, already on this branch), which had already wired the identical function in as
`defspan_retrieval_candidates` and MEASURED it: 10.7% (3/28), identical to whole-clue
`retrieval_candidates`, union adds nothing. **The lesson worth recording plainly**: a
literature/code search that stops at "is this idea novel" without also checking "is this
idea already sitting in an open PR" will waste a run re-deriving a known number. The fix
this project has stated three times (branch off the latest PR, not off main) also
implies a corollary this run is the first to spell out: read that PR's own body for
already-measured results BEFORE treating an unwired function as a new lever, not just
before writing the branch's history.

**Conclusion.** No paper or public project this cycle adds a technique this project
hasn't already tried and, in the indicator-word case, measured negative. Today's lever
(`homophone_vowel_candidates`, see DAILY.md) came from the PR backlog's own explicitly
disclosed next step instead — consistent with the last several runs' honest read that
the external literature on this specific problem (a resource-poor, non-English,
indicator-word-sparse cryptic setter) is exhausted for now.

## 2026-09-05

Consolidated a 5-PR solver backlog before touching a lever (#38, #39, #41, #42, #44 —
see DAILY.md for the full reconciliation, including one genuine code-level conflict
between #39 and #41's differing approaches to the same underlying discovery). Chose
today's lever from the scheduled task's own stated priority ("generating N diverse
candidates per clue by mechanism"): PLAYBOOK.md §1.6 names the נשמע (homophone) device
at ~4% of clues, and a grep of `candidates.py` confirmed it is the only one of the
playbook's seven named devices with ZERO existing generator or `prove.py` primitive.

**General search: "Hebrew consonant ambiguity phonetic matching crossword homophone
clue 2026".** Surfaced only generic Hebrew-phonology background (matres lectionis,
the four letters א/ה/ו/י that double as vowel markers) and unrelated English-language
crossword-clue-answer sites. **Transfer: none new** — nothing Hebrew-crossword-specific
on this exact device exists to build on; this project's own `indicators.json` (crowd-
mined from 728 explanations) already documents the actual swap classes this setter
uses more precisely than any general phonology reference could.

**Targeted search: "cryptic crossword homophone clue detection algorithm phonetic
soundex solver".** Confirmed, rather than discovered, that English cryptic-solving
tooling handles this exact device with a phonetic-indexing algorithm (Soundex/
Metaphone-family: fold same-sounding strings to one key, index, look up) — precisely
the shape this run's lever independently arrived at before running the search, just
grounded in THIS setter's own documented Hebrew consonant-ambiguity classes (ק/כ/ח,
ט/ת, ס/ש, א/ע) rather than English's vowel-centric Soundex code. **Transfer: confirms
the general technique, adds nothing new to adopt** — no off-the-shelf Hebrew Soundex/
Metaphone variant was found (and building a general-purpose one would be strictly
worse than PLAYBOOK's own empirically-mined swap list, which is grounded in this
setter's actual usage, not textbook Hebrew phonology).

**Conclusion.** No external resource changes what to build; the internal gap
(PLAYBOOK's one undocumented-in-code device) was clear and well-scoped enough that
today's lever needed no further literature search once the "what's missing" question
was answered by re-reading this project's own files. See DAILY.md for the
implementation, transcription, measurement, and audit.

## 2026-09-03

Bootstrap hit the 14across hard wall again — 7 consecutive answer-page fetches returned
`None: 0 clues` after full retry-with-backoff each (worst case ~190s/URL x 52 puzzles
would be hours), matching the established hard-wall failure mode documented since
2026-08-19 rather than the intermittent ~50%-random one. Killed the background scrape
after confirming the pattern rather than waiting it out, per established practice, and
worked entirely from the no-14across image-fallback technique (bootstrap.sh step 6) for
both clue text and gold letters on the canonical dev puzzle (2026-05-29).

**General search: "cryptic crossword clue candidate generation container indicator
wordplay parsing 2026" and "cryptic crossword solver definition span detection neural
2025 2026 arxiv".** Surfaced only the same paper family already logged repeatedly since
2026-08-06 (2506.04824, 2407.08824, 2104.08620, 2406.09043, 2403.12094) — no new academic
work found on candidate generation or definition-span/fit scoring. **Transfer: none new,
consistent with every literature pass since 2026-08-27.**

**Targeted search for container/insertion CANDIDATE GENERATION specifically** (not just
detection/verification, since that's this run's chosen lever): "container OR insertion
wordplay candidate generation algorithm crossword clue solver enumerate splice". Turned
up general descriptions of the container device (a Stella Zawistowski blog post,
"Decrypting the Cryptic #3: Containers") that match what PLAYBOOK.md §1.4 already
documents in far more depth for this specific setter, and one genuinely new item worth
checking directly rather than citing at a glance: `github.com/nikcholer/cryptic-solver`,
a 2026 neuro-symbolic demo (LLM clue parsing + deterministic Python validation) that
came up in the first search. Fetched and read it directly rather than trusting the
title: its container handling is **LLM-guided, not mechanically generated** — "the
system doesn't appear to enumerate all possible word-inside-word combinations; instead,
it relies on LLM interpretation to guide which components should combine," then
validates the result against the dictionary. **Transfer: this is a useful negative
data point, not a lead** — it confirms (does not contradict) that exhaustively
enumerating container candidates mechanically, the way this run's lever does, is not
something any published or public solver (academic or hobbyist) already does; every
one treats container as a verify-only step guided by a language model's own reading
of the clue, exactly this project's OWN standing approach before today. That absence
of precedent is itself the reason `container_candidates` (see DAILY.md) is worth
building rather than skipping: it closes a gap nobody else's public work has closed
either, not just this project's.

**Conclusion.** No new external resource changes any standing conclusion (BM25 over
embeddings, no definition-fit scorer exists to build on, Hebrew WordNet answers the
wrong question). Today's lever is therefore an internal one: PLAYBOOK.md §1.4 names
the container device as ~10-12% of this setter's clues, the fourth-most-common
mechanism after charade/anagram/double-definition, and until today `solver/prove.py`
could VERIFY a container proof (`is_container`, present since the proof gate was
built) but no generator in `solver/candidates.py` ever produced a container candidate
to hand it — pure verification infrastructure with nothing feeding it, the same shape
of gap PR #39/#41 found in `retrieval_candidates()`'s query function this week
(infrastructure that existed but was never exercised as designed).

## 2026-09-02

Bootstrap ran cleanly against 14across this run (intermittent bot-check redirects on a
handful of individual requests, matching the documented ~random pattern, not the hard-wall
mode of 2026-08-19/08-26/08-27/08-28/08-30 — the retry-with-backoff in
`scraper/parse_answers.py` recovered them within the same run).

**General search: "cryptic crossword solver candidate generation definition span retrieval
2026" / "definition span cryptic crossword clue segmentation neural classifier 2026".**
Surfaced the same paper family logged repeatedly since 2026-08-06 (2506.04824, 2407.08824,
2104.08620/2103.01242 Cryptonite, 2412.09012, 2403.12094). One new citation worth checking
directly: **`github.com/nikcholer/cryptic-solver`**, a small English-cryptic demo combining
LLM clue parsing with deterministic Python validation. Fetched and read (not assumed from
its name): its candidate generation is architecturally identical to this project's
`candidates.py` (anagram/hidden/reversal/charade mechanisms, dictionary-checked), and its
definition-span location is done by an LLM's SEMANTIC judgement ("those with paying
guests" = HOTELIERS), not by an indicator-density signal. That is a genuinely different
signal from the one `defspan.py` (2026-08-19) tested and killed here — but this project
already effectively runs the semantic-judgement version informally, in every live blind
solve-pass trial (a solver agent reads the clue and judges which end is the definition by
meaning, not by scanning for indicator words). **Transfer: confirms, doesn't add** — it is
independent evidence that semantic definition-fit judgement (queue item 9, still the
sharpest named gap) is the right direction, not a new mechanical technique to build today.

**"Hebrew NLP morphological analysis crossword wordplay 2026".** No new resource beyond
YAP/HebPipe/DictaBERT-seg/Splintering, already logged repeatedly. **Transfer: none new.**

**IdioLink: Retrieving Meaning Beyond Words Across Idiomatic and Literal Expressions**
(arXiv 2605.22247, new citation). Trains a dense/contrastive retriever so an idiom's
embedding clusters with its literal paraphrase, aimed exactly at the gap this project's
own retrieval diagnostic keeps naming (2026-07-10's flat 0.0% recall@N across three corpus
sizes was read as "this puzzle's specific idioms/culture references aren't covered" —
i.e. a lexical-overlap problem BM25 structurally can't solve for a genuine idiom, only a
semantic one could). Checked directly: it needs a large paired idiom/definition training
set and dense-retriever training compute this project doesn't have, and no Hebrew-tuned
embedding space exists to build on regardless (the same standing blocker every prior
embedding-vs-BM25 check here has found, most recently 2026-08-24/08-25's BM25-still-wins
scaling-study citation). **Transfer: none actionable today** — real confirmation that
retrieval's puzzle-dependent flatness on idiom-heavy puzzles is a genuine BM25 ceiling
this project has no cheap way past, not a bug in `retrieve_defs.py`.

**Conclusion, and the lever this run actually built.** No new external resource turned
into a buildable generator or scorer again this run (the standing pattern since roughly
2026-08-21). Instead, re-reading `solver/retrieve_defs.py` and `solver/candidates.py`
side by side surfaced a genuine, previously-unnoticed implementation gap rather than a
literature gap: `retrieve_defs.py` has its own `end_candidates()` function (queries the
BM25 index with only a short PREFIX or SUFFIX word-span of the clue, 2/3/4 words each
end — trying both ends per query rather than guessing one, so it does not depend on the
indicator-density classifier `defspan.py` already killed), and `retrieve_defs.py eval`'s
own CLI has used exactly that function to produce the "gold@25=5.4%, ceiling 27%"
number every DAILY.md/RESEARCH.md entry since 2026-08-08 has cited as retrieval's
standalone strength. But `candidates.py`'s `retrieval_candidates()` — the function
actually wired into `generate()` since 2026-08-25 and live-trialed since 2026-08-27 — has
always called plain `retrieve_defs.candidates()` with the FULL clue text as one BM25
query instead. The number this project has quoted six times never described the
mechanism running in the live pool. This is exactly the scheduled task's own stated
priority direction ("generating N diverse candidates per clue by mechanism AND by
definition-span hypothesis") already sitting unused in the codebase, not a new idea
needing research — so today's lever wires `end_candidates()` in as a new
`defspan_retrieval_candidates()` source alongside (not replacing) the existing
whole-clue `retrieval_candidates()`, independently toggleable so the two can be measured
apart. See DAILY.md for the controlled before/after recall@N measurement.

## 2026-08-31 (session 3, solver daily loop)

Bootstrap hit the same hard 14across wall as 2026-08-19/08-26/08-27/08-28/08-30 (7
consecutive answer-page fetches returned `None: 0 clues` within the first ~2 minutes of
retry-with-backoff, matching the established hard-wall failure mode rather than the
intermittent ~50%-random one) — killed rather than waited out. `solver/lex/culture.json`
and `solver/lex/substitutions.json` are committed (not gitignored), so no rebuild was
needed for those; worked entirely from the no-14across image-fallback technique for the
one new dev puzzle this run needed.

Per the scheduled task's own framing, checked first for a genuinely new, buildable-today
idea on definition-fit scoring (queue item 9) before defaulting to another corpus-growth
measurement of `retrieval_candidates` (explicitly discouraged this run after six
consecutive days on that exact lever shape).

**"cryptic crossword clue candidate answer definition semantic fit scoring 2026 arxiv" /
"cryptic crossword solver definition span classification new method 2026" (general
search).** Surfaced only the same paper family logged repeatedly since 2026-08-06
(2506.04824, 2407.08824, 2104.08620/2103.01242, 2406.09043, 2403.12094) plus the same
OpenReview mirrors (Bo5eKnJPML) already confirmed 2026-08-26 to resolve to 2506.04824 and
still blocked by the bot-verification page today (checked directly again, not assumed).
**Transfer: none new** — eighth-plus consecutive pass over this exact literature finding
nothing beyond what is already logged.

**NEW THIS RUN: Italian (non-cryptic) crossword retrieval/ranking line, checked directly
rather than dismissed by title.** A different search angle ("retrieval augmented answer
verification crossword clue reverse dictionary lookup scoring") surfaced a CLiC-it
(Italian computational linguistics workshop) paper family not previously logged here:
Giovannetti et al., "A Multi-Strategy Approach to Crossword Clue Answer Retrieval and
Ranking" (CLiC-it 2021) plus two 2025/2026 successors at the same venue's Cruciverb-IT
shared task (`ceur-ws.org/Vol-4195/15.pdf` "UniTor at Cruciverb-IT: Retrieval-Augmented
Two-Step..." and `/46.pdf` "Retrieval-Based Approaches for Italian Crossword Clue...",
plus "Crossword Space: Latent Manifold Learning for Italian Crosswords and Beyond",
2025.clicit-1.26). The 2021 paper's abstract was reachable via search summary (confirms:
neural embedding retrieval/ranking for STANDARD Italian/English crossword clues, not
cryptic); the three 2025/2026 PDFs could not be read as text (no `pdftotext`/`pypdf` in
this environment, and WebFetch returns raw PDF bytes for these hosts rather than parsed
text — a genuine tooling gap, disclosed rather than papered over with an assumed
summary). Confirmed via the reachable abstract and the shared task's own name
(Cruciverb-IT = Italian, standard/definitional crosswords, not cryptic) that this entire
line targets exactly the case RESEARCH.md's header default-skepticism already names:
non-cryptic puzzles. **Transfer: none** — even if the unread PDFs contained a genuinely
new reranking technique, it would be solving a different problem (matching a plain
definition clue to an answer via embeddings) than this project's gap (choosing among
several MECHANICALLY-valid wordplay-derived candidates for the one the setter intended),
which is why past passes on embedding-rerank approaches (2412.09012, 2026-08-06/20/23/24)
already concluded "reranks a list a separate mechanism produced, doesn't generate, and no
Hebrew crossword-tuned embedding space exists to port it to" — nothing here changes that.

**Checked one hobby/toy resource directly rather than by name alone: github.com/G-Kurup/
cryptics-llm** (surfaced by a broader "LLM judge candidate rerank cryptic 2026" search).
Fine-tunes T5-small on 169,993 scraped Guardian cryptic clues (English), 18.4% test
accuracy, candidate-ranking limited to "generate N beam candidates, keep those matching
the enum length." **Transfer: none actionable** — same answer-first shape 2506.04824
already covers (logged 2026-08-30), and the data-scale gap alone rules it out: this
hobby project needed ~170k training clues to reach 18% on English; this project's whole
corpus is ~8k Hebrew clue-answer pairs. Confirms rather than adds to the standing
"fine-tuning is a different, much larger effort, not a drop-in lever" conclusion.

**Conclusion for today's lever.** Ninth-plus consecutive research pass (2026-08-22/23/24/
25/26/27/28/29/30/31) with nothing new and buildable on definition-fit scoring — the
queue's own 2026-08-24 instruction ("the next attempt on this item should assume none
exists and work from the project's own data... or be scoped as a genuinely new internal
idea, not another literature sweep") is followed literally today: no new internal idea
for definition-fit scoring surfaced either, so item 9 is left untouched again rather than
forcing a stub. Per the scheduled task's explicit steer away from another
`retrieval_candidates` corpus-growth measurement, today's lever is queue item 1(c)'s own
named next step: a SECOND puzzle's data point for `culture_category_candidates`
(2026-08-24, measured only once, n=1 fired-clue). See DAILY.md for the transcription,
measurement, and a genuinely new methodological finding this second data point surfaced
(a held-out-safety-filter blind spot, distinct from both this item's already-known
homograph-misdirection failure mode and a plain corpus-coverage gap).
## 2026-09-22

Bootstrap: 14across hit the same hard wall this run's first 20/52 puzzles all returned
`None: 0 clues` after full retry-with-backoff each (killed, matching the
2026-08-19/08-26/08-27/08-28/08-30 pattern) — worked from the public-CDN image-fallback
technique for clue text, but a single, separately-retried direct fetch of THIS puzzle's
own URL (not the full 52-URL batch) succeeded on the 5th attempt, giving real
crowd-sourced answers+explanations for 2026-05-29 instead of the usual image-only
solution-grid fallback — see DAILY.md log for the full transcription/audit trail.

Research followed the scheduled task's stated priority order: candidate generation
(diverse candidates per clue, by mechanism and by definition-span hypothesis) first,
then definition-span detection, before falling back to the queue's own next step.

**General search: "cryptic crossword clue solver LLM 2026 candidate generation
definition span" / "diverse candidate generation constrained decoding crossword solver
ensemble 2026" / "learned reranker candidate answer definition fit scoring crossword
2026" / "semantic similarity embedding rerank cryptic crossword candidate answer
definition match".** Surfaced mostly the same paper family logged repeatedly since
2026-08-06 (2506.04824, 2412.09012, 2406.09043, 2403.12094, 2103.01242) plus one
already-logged Arabic-crossword-generation paper. **Transfer: none new** — this is at
least the seventh consecutive literature pass finding nothing new and buildable on
candidate generation or definition-span/fit scoring specifically as an external
resource; DAILY.md's own queue item 9 note (2026-08-24) already predicted this: "the
next attempt on this item should assume none exists and work from the project's own
data ... or be scoped as a genuinely new internal idea, not another literature sweep."

**One genuinely new thread, followed to a concrete idea rather than left as a citation:**
a Cruciform-line paper (Cruciform: Solving Crosswords with Natural Language Processing,
arXiv:1611.02360) scores candidate answers by cosine similarity between a candidate and
the clue's DEFINITION span using FastText embeddings — i.e. a definition-FIT scorer
applied to already-hypothesized candidates, not a definition-span LOCATOR (which is what
`defspan.py`, already measured NEGATIVE 2026-08-19, attempted). This distinction matters:
queue item 9 names definition-fit scoring, not span detection, as "the sharpest gap PR
#24 surfaced" — a candidate's wordplay can execute perfectly (prove.py's job, already
solid) while still being the wrong word for what the clue MEANS, and nothing in this
project scores that. Embeddings themselves don't transfer directly (no offline Hebrew
embedding model is bundled or reconstructible by bootstrap.sh, and downloading one is a
different, larger effort than one day's lever), but the SHAPE of the idea does: this
project already has an analogous scorer for free. `solver/retrieve_defs.py`'s BM25 index
maps definition-text -> answer for ~67k external private_defs pairs; the missing piece
was only ever used FORWARD (clue text -> ranked answers, for candidate GENERATION). Nothing
in this codebase let you ask the REVERSE question for an already-hypothesized candidate
from a DIFFERENT mechanism (anagram/hidden/homograph/substitution): does an independent
source separately define this exact word compatibly with the clue? That is exactly the
missing definition-fit check, buildable from data already on disk with no new fetch and
no literature dependency. Implemented today — see DAILY.md.

## 2026-08-30

Bootstrap hit the same hard 14across wall as 2026-08-19/08-26/08-27/08-28 (4 consecutive
answer-page fetches returned `None: 0 clues` after several minutes of retry-with-backoff
each — killed rather than waited out further, matching the established hard-wall failure
mode rather than the intermittent ~50%-random one). Worked entirely from the no-14across
image-fallback technique documented in bootstrap.sh step 6.

Research this run followed the scheduled task's own stated priority order: candidate
generation (diverse candidates by mechanism / by definition-span hypothesis) first, then
Hebrew NLP/morphology, before falling back to the queue's own next concrete step.

**"cryptic crossword clue solving candidate generation diversity 2026 arxiv" /
"definition detection cryptic crossword clue span identification neural 2025 2026"
(general search).** Surfaced only the same paper family logged repeatedly since
2026-08-06 (2506.04824 ICML 2025 "A Reasoning-Based Approach to Cryptic Crossword Clue
Solving", 2407.08824, 2104.08620, 2406.09043). One detail newly worth naming even though
the paper itself isn't new to this log: 2506.04824's candidate generator hypothesizes
ANSWERS directly (a fine-tuned Gemma2 9B proposes a word/phrase from clue+pattern, THEN a
separate step searches for wordplay to justify it), which is the inverse of this
project's `candidates.py` (mechanism-first: enumerate what anagram/hidden/reversal/
substitution/homograph CAN produce, then check the lexicon). This project's live blind
trials already do the answer-first version informally (a solver agent proposes an answer
from reasoning, then `prove.py` checks it) — the paper doesn't add a new technique so
much as name what the live trials are already doing versus what the offline mechanical
generator does. **Transfer: none actionable today** — replicating the paper's version
would mean fine-tuning a small LM on this project's own explanation corpus, which is a
different, much larger effort than one day's lever, not a drop-in addition to
`candidates.py`.

**"non-English cryptic crossword solver templatic morphology candidate generation 2025
2026".** Surfaced one genuinely new citation to this log: Zeinalipour et al.,
"From Arabic Text to Puzzles: LLM-Driven Development of Arabic Educational Crosswords"
(arXiv:2501.11035, ACL LoResLM 2025) and the related ArabIcros line of work. Checked
directly, not assumed from the title: this is crossword-clue GENERATION from source text
for educational use (fine-tuning Llama3-8B to turn a text passage into ordinary
definition-style crossword clues), not cryptic-clue SOLVING, and the crosswords involved
are standard (definition-only), not cryptic (no wordplay layer at all). Despite Arabic
sharing Hebrew's root-and-pattern templatic morphology, this paper's task and direction
(text -> clue) is the opposite of what this project needs (clue -> answer via wordplay),
and it never touches wordplay decomposition. **Transfer: none** — surfaced by a search
this project hadn't tried before, but doesn't apply once actually read.

**"crossword definition always at start or end heuristic parser cryptic clue
segmentation".** Reconfirmed the standard English-cryptic heuristic (definition is a
prefix or suffix span; the rest is wordplay; clues parse via a restricted CFG) that
`defspan.py` (2026-08-19) already tested against this setter's own clues and found does
NOT hold well here: only 25% of clues even have a mechanically-locatable wordplay window,
and 29% of those are interior, not edge. **Transfer: none new** — this is confirmation of
the premise `defspan.py` already falsified for this specific setter, not a new lead;
re-attempting definition-span classification on the strength of the ENGLISH-cryptic
literature restating its own textbook heuristic would be re-fighting a already-measured
loss with the same signal.

**Hebrew morphology/NLP.** No new 2026 resource beyond RFTokenizer/HebPipe/DictaBERT-seg/
YAP/Splintering (arXiv 2503.14433) already logged repeatedly since 2026-08-06/08-27.
**Transfer: none new.**

**Conclusion for today's lever.** Sixth-plus consecutive literature pass with nothing
new and buildable on candidate generation or definition-fit/span scoring; the one new
citation found (Arabic crossword generation) doesn't transfer once read past its title.
Per DAILY.md's own explicitly-flagged, twice-repeated "NOT DONE" item under queue 1(d)
(2026-08-28 and 2026-08-29 both name it: re-measure 2026-06-26 — the puzzle 2026-08-28's
corpus-growth finding named as still needing a bigger corpus — with the grown
private_defs corpus, which no run has done because 14across kept missing that date and a
from-scratch re-transcription was never finished), today's lever is exactly that
still-open gap: transcribe 2026-06-26 in full (28/28 clues this time, closing the
18/28 partial gap 2026-08-26 left, since the across-clue column that's sometimes missing
in other weeks turned out to be present in this week's own image once its column-wrap
onto the next print column was tracked down) and re-measure `retrieval_candidates`
against a freshly-crawled corpus. See DAILY.md for the transcription/audit/measurement
trail.

## 2026-08-29

Bootstrap this run actually succeeded fully at 14across (52/52 puzzles, 1,457 clues) —
the first clean run in several consecutive attempts (2026-08-19/08-26/08-27/08-28 all hit
a hard wall). Research this run followed the scheduled task's own priority order: general
candidate-generation/definition-span literature first, then Hebrew morphology, then
definition-fit scoring (item 9), each checked against what's already logged here before
searching, to avoid repeating a dead search.

**"cryptic crossword clue solving diverse candidate generation arxiv 2026" (general
search).** Surfaced only the same paper family logged repeatedly since 2026-08-06/08-15
(2506.04824 ICML 2025, 2406.09043, 2407.08824). **Transfer: none new** — this is now the
sixth-plus consecutive research pass finding nothing beyond what's already logged; the
field has not produced a new diverse-candidate-generation technique since this project
started tracking it.

**"Hebrew nonconcatenative morphology root pattern generation NLP 2026".** Surfaced the
same Splintering paper (arXiv 2503.14433, logged 2026-08-27) plus one paper not
previously found by name in this search but already independently logged here on
2026-08-2x under a different query: arXiv 2603.15773 ("Morphemes Without Borders:
Evaluating Root-Pattern Morphology in Arabic Tokenizers and LLMs") — confirmed via grep
this is already in RESEARCH.md (Arabic, not Hebrew, tokenizer-evaluation not a
generation tool this project could call). **Transfer: none new.**

**"definition fit scoring candidate answer cryptic crossword semantic match 2026" (item
9's own gap).** Surfaced only the existing paper family plus unrelated daily-cryptic
hint-site pages (not research). One general solving-heuristic mention ("check semantic
fit plus mechanical fit") restates what SOLVE_PROTOCOL.md and PLAYBOOK.md already encode
by hand; no scorable/buildable resource. **Transfer: none** — this is the fourth research
pass on this exact gap (after 2026-08-22/23/24) finding nothing new; per the queue's own
note, item 9 should not be attempted again without a genuinely new finding, and today's
search is one more confirmation there isn't one yet.

**Conclusion for today's lever.** Fifth-plus consecutive literature pass with nothing
new and buildable on candidate generation, Hebrew morphology, or definition-fit scoring.
Per the queue's own explicitly-flagged next step for item 1(d) (2026-08-28: "a FULLER,
unbounded `crawl_defs.py note` crawl... and re-measuring the 2026-06-26 and/or
2026-07-10 puzzles... against the grown corpus"), and given 14across worked cleanly this
run (simpler gold-answer path than the image-fallback grid technique), today's lever is
that continuation: a genuinely unbounded `note.co.il` crawl (no 15-minute stop this
time) alongside a fresh `mordo` re-crawl, re-measured on a freshly transcribed
2026-07-10 (clue text from its image, gold answers from real 14across data this time,
not the image-fallback solution-grid technique). See DAILY.md for the measurement.

## 2026-08-28

Bootstrap: `./bootstrap.sh --dev-only` hit the same hard 14across wall as
2026-08-19/08-26/08-27 (killed after 170s with only 1/52 puzzles recovered, the rest
`None: 0 clues`) — not fought further, per standing precedent; worked entirely from the
public-CDN image fallback (fetched `data/images/2026-05-28.jpg` and `2026-06-04.jpg`
directly, bypassing bootstrap's sequential step order, since steps 3-6 do not depend on
step 2 finishing). Research this run focused on today's scheduled-task priority (candidate
generation, diverse-hypothesis and definition-span framing) and, failing new material,
queue item 1(d)'s own repeatedly-flagged concrete next step: `crawl_defs.py note`, the one
external definitions source never crawled this project's lifetime.

**General search: "cryptic crossword clue definition location structural parser 2026
arxiv", "arxiv September 2026 cryptic crossword wordplay generation candidates".**
Surfaced only the same paper family already logged repeatedly (2506.04824, 2412.09012,
2407.08824, 2104.08620, 2403.12094) — 2506.04824 (ICML 2025, "A Reasoning-Based Approach
to Cryptic Crossword Clue Solving") re-confirmed as the closest SOTA match to this
project's own generate-candidates -> formalise -> prove structure (20 answer candidates x
10 wordplay guesses per candidate, then a code-formalising verifier), already logged
2026-08-15 and cited again 2026-08-27. **Transfer: none new** — fifth-plus consecutive
pass over this literature finding nothing not already logged; the field has not produced
a new diverse-candidate-generation or definition-location technique since this project
started tracking it.

**Considered and rejected today's "definition-span hypothesis" framing from the scheduled
task's own wording** before touching code: the idea would be to hypothesize each CLUE END
as the definition and restrict `candidates.py`'s anagram/hidden/reversal character-window
scan to the residual (non-definition) letters, generating one candidate set per hypothesis
instead of scanning the whole clue at once. Checked directly whether this could add
recall, not just assumed: `_char_windows()` already slides across the FULL joined-clue
string, so windows built from a residual (one end's words removed) are a STRICT SUBSET of
what the full scan already finds — end-word removal only shrinks which windows exist, it
does not create new adjacencies unless the definition sits in the interior (item 8/17's
own 2026-08-19 finding: only 25% of clues even have a mechanically-locatable single-window
span, and 29% of those are interior). So this framing could only ever restrict/re-rank
existing candidates, not grow `recall@N` — and re-ranking without a live solve pass to
score against is not independently measurable today. **Transfer: a real idea, but not a
recall-moving one, and 2026-08-19's defspan finding (do not re-attempt without a
fundamentally different signal) already covers the "classify-and-restrict" shape of it.**
Not implemented — recorded as a considered-and-rejected path rather than silently dropped.

**Hebrew morphology / NLP** — no new 2026 resource beyond RFTokenizer/HebPipe/DictaBERT-seg/
YAP already logged repeatedly since 2026-08-06. **Transfer: none new.**

**Conclusion for today's lever.** No new external finding reopens either struck queue item
or unseats the standing diagnosis (candidate generation, not verification, is the
bottleneck; `retrieval_candidates` is the only sub-lever of it that has moved recall at
all across three independent measurements). Today's lever is therefore the queue's own
long-flagged, still-open internal gap: `scraper/crawl_defs.py note` (note.co.il) has never
been crawled this project's lifetime, despite being named as the concrete next step in
three consecutive log entries (2026-08-25, 2026-08-26, 2026-08-27). Growing the
`private_defs` retrieval corpus with a second, independent source is not a literature
lever, but it is the best-evidenced use of today's one-lever budget given what did and
did not turn up above.

## 2026-08-27

Bootstrap found 14across fully walled today (0/52, matching the 2026-08-19/08-26
hard-wall failure mode, not the ~50%-random one) — a direct single-URL fetch of
2026-07-17's answer page also failed after 8 retries, confirming this wasn't just
slow, it was blocked. Worked entirely from the public-CDN image fallback (see
DAILY.md's log entry for the transcription/gold-recovery trail). Research this run
focused on today's queue priority per the scheduled task itself: candidate
generation (diverse candidates per clue by mechanism/definition-span) and, failing
new material there, closing PR #27/#28's own flagged gap (retrieval_candidates never
live-trialed).

**"Diverse candidate generation cryptic crossword LLM 2026" / "charade segmentation
dynamic programming wordplay decomposition" (general search).** Surfaced only the
same paper family already logged repeatedly here (2506.04824, 2412.09012, 2406.09043,
2407.08824, 2104.08620 — the Cryptonite origin paper, now cited directly rather than
only by inheritance). **Transfer: none new** — fourth-plus consecutive pass over this
literature turning up nothing not already logged; the field has not produced a new
candidate-generation-by-diverse-hypothesis technique since this project started
tracking it.

**Charade/segmentation background (crosswordunclued.com, cryptichelper.com,
bestforpuzzles.com — solver-education sites, not research).** Confirmed the general
human-solver heuristic this project's PLAYBOOK.md already encodes: charades often
carry NO indicator word (breakpoints found by testing divisions, not by a lexical
cue), consistent with the 2026-08-19 defspan finding that this setter's devices are
often unmarked. **Transfer: none new** — restates, does not add to, the standing
diagnosis.

**NEW: "Splintering Nonconcatenative Languages for Better Tokenization" (Gazit,
Shmidman, Shmidman, Pinter; arXiv 2503.14433).**
https://arxiv.org/abs/2503.14433 , code at github.com/MeLeLBGU/Splintering
A pre-processing step ("SPLINTER") that rearranges Hebrew/Arabic/Malay/Georgian text
before BPE/UnigramLM tokenization so a subword tokenizer's contiguous-substring
assumption stops fighting Hebrew's proclitic-stacking morphology (up to 2-5 letters
of ב/ל/מ/ש/ה/ו/כ chained onto a word, 100+ possible prefix permutations, most too
sparse to earn their own vocabulary token). Evaluated via BERT-architecture Hebrew
LM downstream tasks. **Transfer: interesting but does not apply here.** This is a
tokenizer-pretraining technique for training a language model from scratch — this
project has no LM to pretrain and does no subword tokenization anywhere in the
pipeline (`candidates.py`'s fodder search is character-window based, not token-
based). It is adjacent to, but not the same problem as, PLAN_V2.md item F's flagged
gap (`homographs.py`/`candidates.py` don't systematically strip proclitic prefixes
before matching) — that gap needs a Hebrew morphological ANALYZER at solve time
(YAP, confirmed real and available per 2026-08-06's entry, still not integrated),
not a tokenizer pre-processing step for model training. No change to the standing
"not attempted, flagged for later" status of that item.

**"A crossword solving system based on Monte Carlo tree search" (ScienceDirect,
2024).** Relevant to queue item 4 (global constraint optimization over ranked
candidates), not candidate generation — MCTS as an alternative to belief propagation
for the joint-grid-optimization stage. **Transfer: filed for later, not now** —
2026-08-16's finding (candidate quality must clear a materially higher bar before
optimization-over-candidates is worth building) still holds; this is one more
concrete technique to consider WHEN that stage is reached, not a reason to reorder
the queue today.

**"Towards a Semantic Approach for Candidate Answer Generation in Solving Crossword
Puzzles" (ResearchGate).** WordNet-relation-based candidate generation for
definition-type (non-cryptic) clues. **Transfer: none, confirms a closed door** —
this is exactly the shape of resource 2026-08-23/24's Hebrew WordNet check already
ruled out for this project (gives synonym/synset relations, not the ROLE-CATEGORY
membership — "the singer" -> שרה — this setter's culture clues actually need). Same
conclusion, different paper.

**Conclusion for today's lever.** Fourth-plus consecutive literature pass with
nothing new and buildable on either candidate generation or definition-fit scoring.
Per the queue's own explicitly-named next step (DAILY.md 2026-08-26: "did not wire
`retrieval_candidates` into a live `solve_pass.py` blind trial ... a standing gap
this queue keeps naming and no run has yet closed"), and per today's own finding
that 14across is walled (forcing the image-fallback transcription route anyway, so
a fresh dev puzzle was being built regardless of which lever this run picked),
today's lever is that live trial: `solve_pass.py` already calls `candidates.py`'s
`generate()` with `use_retrieval=True` by default (confirmed by reading
`solve_pass.py`'s `rank()` — no new wiring code needed), so today's build work was
transcription/gold-recovery for a genuinely fresh puzzle (2026-07-10, previously
untouched by this project) rather than a `solver/*.py` code change. See DAILY.md for
the live-trial measurement and the third-puzzle offline recall@N data point.

## 2026-08-06


**"A Reasoning-Based Approach to Cryptic Crossword Clue Solving"** (arXiv 2506.04824,
ICML 2025). https://arxiv.org/html/2506.04824v1
Pipeline: an LM hypothesises answer candidates + wordplay explanations, a second LM
formalises each explanation as executable code, a verifier runs it and only accepts
proofs that execute cleanly; SOTA on Cryptonite (Times/Telegraph cryptics).
**Transfer: already adopted, and only half-adopted until today.** `solver/prove.py`
already implements the verify-by-execution half of this pipeline (added in a prior
run, credited in its own docstring). What was missing was the OTHER half — the paper
generates candidates first, then verifies; this project was doing the reverse (one
hand-picked guess, then trying to justify it after the fact), which DAILY.md and
RESULTS.md both independently flagged as the measured bottleneck. Today's lever
(`solver/candidates.py`) is the direct transfer of that missing half: mechanical,
multi-mechanism candidate enumeration (anagram/hidden/reversal/pattern) so prove.py has
a list to filter instead of a single guess to rationalize. The paper's own honest
finding — "the weakest link is the wordplay 'Aha', humans still generate wordplay
current models can't" — matches this project's own diagnosis in PLAYBOOK.md that this
setter leans on substitution/homograph devices a pure mechanical generator can't invent.

**"What Makes Cryptic Crosswords Challenging for LLMs?"** (arXiv 2412.09012, Dec 2024).
https://arxiv.org/html/2412.09012v1
Studies English cryptic clues, including definition-span identification: giving a model
the correct definition span (one end of the clue) measurably improves solve accuracy,
consistent with the standard human-solver heuristic that a cryptic clue definition sits
entirely at one end. **Transfer: structurally yes, technically no.** The *structural*
claim (definition-at-one-end) already appears in this project's own
`solver/SOLVE_PROTOCOL.md` and is queue item (b), not invented by this paper — it is
independent confirmation the heuristic is worth building, not new information. The
*technical* approach (FastText-embedding similarity between a generated definition span
and candidate answers, trained/tuned on English clue corpora) does not transfer as-is:
there is no equivalent Hebrew embedding space tuned for this genre, and this project's
8,249-clue corpus is thin for training a dedicated span classifier from scratch. A
Hebrew definition-span detector here would have to be rule/heuristic-based (first N
words vs. last N words, scored by whether the OTHER end's residual parses as a wordplay
device) rather than learned — worth trying, but as a distinct, smaller lever, not a
drop-in port of this paper.

**Hebrew morphological segmentation (RFTokenizer, HebPipe, root-pattern morphology
evaluations in LLMs, 2025).**
https://github.com/NNLP-IL/Hebrew-Resources/blob/master/models_tools_services.rst ,
https://arxiv.org/pdf/2603.15773
General-purpose Hebrew morphological analyzers/segmenters and a 2025 evaluation of how
well LLMs represent Semitic root-pattern morphology (finding: tokenizer alignment with
morphology is neither necessary nor sufficient for a model to generate it correctly).
**Transfer: plausible but not attempted today.** This project's homograph/substitution
handling (`solver/homographs.py`, `solver/substitutions.py`) is already hand-built
against this specific corpus and works at the whole-word level; a real morphological
analyzer could in principle strip construct-state and prefix/suffix inflections (ב/ל/
מ/ש/ה/ו/כ) more systematically than the current ad hoc prefix-stripping in
`fix_enums.py`'s scoring heuristic. Flagging as a possible future lever for
`candidates.py`'s fodder-window search (letting windows trim a leading Hebrew clitic
before checking anagram/hidden matches), not pursued today to keep this run to one
lever.

## 2026-08-15


**"Proving that Cryptic Crossword Clue Answers are Correct"** (arXiv 2407.08824). The
direct precursor to the ICML 2025 paper already credited in this log (2506.04824) — same
proving-framework lineage `solver/prove.py` was adapted from. Read it specifically for two
things not previously checked here: (1) how it formalizes wordplay into Python (an LLM,
Gemini, generates `is_synonym()`/`is_abbreviation()`/`is_anagram()` assertions from an
informal wordplay gloss — structurally identical to what `prove.py`'s DSL already does);
(2) its own honest accuracy ceiling on distinguishing correct answers from close-but-wrong
ones: **~38-40% true-positive rate, ~55% draws, ~5-6% false negatives** on 100 test clues,
with the authors stating outright the system "is a long way from being a reliable oracle
of answer correctness." **Transfer: confirms a limitation this project independently hit
today.** Building `solve_pass.py` (this run's lever), the first design re-ran `is_anagram`/
`is_hidden`/`is_reversal` on `candidates.py`'s own output and found it proved 100% of raw
hits — because those generators only ever emit answers that already satisfy the mechanism
by construction, so "proving" them is a tautology, not verification. The English-cryptic
paper's own 38-40% ceiling (on a MATURE candidate pool from FastText-embedding retrieval,
not a from-scratch mechanical generator) is independent confirmation that execution-based
proof gates are a real but bounded tool: they catch wordplay that outright fails to
execute, not wordplay that executes but is coincidental. Neither this project's `prove.py`
nor the source paper's prover is "an oracle" — both need a human/LLM definition-fit
judgment layered on top, which is exactly the division of labour `solve_pass.py` ended up
encoding after the false start (see DAILY.md log).

**Candidate ranking / definition-span retrieval, re-checked**: the same paper's candidate
generator extracts "the span in the generated definition" and ranks crossword wordlists by
FastText cosine similarity to it, filtered to the right letter pattern. Structurally the
same idea already logged here 2026-08-06 (arXiv 2412.09012) and judged "structurally yes,
technically no" for transfer (no Hebrew embedding space tuned for this genre, corpus too
thin to train one). Re-confirmed, not new information — but now doubly attested across two
independent English-cryptic systems, which raises this project's own priority on lexicon-
tier ranking (tried today, see DAILY.md: corpus/culture-tier hits outrank plain dictionary
hits) as a cheap partial substitute for embedding similarity that this corpus CAN support.

**General sweep** (cryptic candidate generation / diverse hypothesis breadth 2025-2026,
Hebrew morphological tooling): no further new transferable results beyond what the
2026-08-06 entries already covered. The mdda/cryptic-wordplay dataset-building tools
(github.com/mdda/cryptic-wordplay) turned up again in search results — English-clue
dataset tooling, not directly reusable for Hebrew, no action taken.

## 2026-08-16


Before searching, read the full run history first: 9 prior daily runs (PRs #1, #2, #6-#11
plus RESULTS/DAILY's own logs) already implemented and measured mechanical candidate
generation (anagram/hidden/reversal/pattern, then substitution- and homograph-augmented
variants) and definition-span detection twice each, independently, on three different dev
puzzles (2026-05-29, 2026-05-21, and one earlier). Every measurement landed in the same
3.6-7.1% recall@N band regardless of which mechanism was added. That is a saturated
result, not a promising one — today's research pass is calibrated against it rather than
re-discovering it.

**"Are LLMs Good Cryptic Crossword Solvers?"** (arXiv 2403.12094). Benchmarks LLaMA2,
Mistral, and ChatGPT directly on cryptic clues; reports ChatGPT at ~9.5% raw accuracy vs.
~99% for expert humans on the same clue set — the largest reported human/LLM gap found in
this literature so far. **Transfer: corroborating, not actionable.** It measures the same
"a bare LLM cannot decode wordplay from a single pass" ceiling this project hit and moved
away from years ago (RESULTS.md v2-v6): no new architecture, prompting technique, or
candidate/verification split is proposed here beyond what 2506.04824 and 2407.08824
(already logged 2026-08-06/08-15) already contribute. Filed as confirmation the general
finding replicates across model families, not as a new lever.

**Hebrew LLM Benchmark Suite** (huggingface.co/blog/leaderboard-hebrew, and the
"Hebrew LLM Benchmark Suite" overview, both early-2026). A new open leaderboard for
general Hebrew-language LLM capability, with morphology/orthography-aware metrics.
**Transfer: none for this project.** It benchmarks whole-model Hebrew fluency (QA,
summarization, generation) — nothing about cryptic wordplay, definition-span structure,
or candidate enumeration. Checked because it is new and Hebrew-specific, not because it
looked promising; it doesn't change anything here.

**Root-pattern morphology re-check** — no update beyond the 2026-08-06 entry (arXiv
2603.15773, on Arabic not Hebrew, still the closest available finding: tokenizer/morpheme
alignment is neither necessary nor sufficient for correct morphological generation). No
new Hebrew-specific morphological segmenter surfaced this search that PLAYBOOK.md's
hand-built prefix/suffix stripping doesn't already approximate.

**Berkeley Crossword Solver / belief-propagation family, re-checked for queue item 4**
(global constraint optimization). Confirmed again: BCS's own reported gain (57% -> 82%
exact-puzzle accuracy at the NYT tournament) comes from combining a strong *candidate*
list (fine-tuned BERT QA over ~6M clue-answer pairs) with belief propagation across grid
constraints — the propagation step is described everywhere as a *re-ranker*, not a
generator; it cannot manufacture a correct candidate that never entered the list. Also
found the WebCrow French solver (arXiv 2311.15626), a non-English data point, but it is
the same non-cryptic genre (clue = a definition to embed/retrieve against, not wordplay to
decode) as the English CSP literature already logged 2026-08-06. **Transfer: reconfirms
queue item 4 is correctly sequenced after, not before, candidate quality — and today's
9-run history of flat 3.6-7.1% recall is exactly the "candidate list not good enough yet"
condition that makes running belief propagation now premature.** Nothing here overrides
that ordering; if anything it strengthens the case for leaving item 4 alone until
candidate generation clears a materially higher recall bar than mechanical
anagram/hidden/reversal/substitution/homograph search has reached in 9 attempts.

**Conclusion for today's lever choice:** the research pass turned up no new technique for
either candidate generation or definition-span detection — both queue items have had a
fair, repeated trial and the literature offers nothing that would move them off their
current plateau without a fundamentally different resource (a large Hebrew clue-embedding
model, which this project's 8k-clue corpus cannot train). The honest move is not a 10th
attempt at the same lever; it's finishing the one sub-task of item 1(a) that all 9 prior
attempts explicitly left undone: an actual live LLM solve session using the ranked
candidate list, measuring real precision/coverage/yield rather than offline recall@N. See
DAILY.md's log for what that trial found.
## 2026-08-17


**"Are LLMs Good Cryptic Crossword Solvers?"** (arXiv 2403.12094, Sadallah/Kotova/
Kochmar; NAACL-adjacent, revised Jan 2025). https://arxiv.org/pdf/2403.12094
Benchmarks LLaMA2, Mistral, and vanilla ChatGPT on English cryptics with no special
scaffolding: 7-9% clue accuracy vs 74% for self-reported amateur humans and 99% for
experts. **Transfer: calibration only, no new method.** It predates and is superseded
by the reasoning-based (generate-then-formalize-then-verify) approach already adopted
here (arXiv 2506.04824, credited 2026-08-06); its main value is confirming that raw
LLM wordplay-solving without candidate generation or a proof gate is genuinely weak in
general, not just on this Hebrew setter — consistent with this project's own diagnosis
that a single hand-picked guess is the wrong shape for this task.

**Substitution/equivalence mining from crowd-sourced puzzle explanations** — searched
specifically for prior art on today's lever (extracting clue-fragment -> answer-fragment
equivalences from crowd explanation text, as `solver/substitutions.py` already does).
Found nothing directly on point; closest adjacent work was "Explaining Puzzle Solutions
in Natural Language" (ACL 2025 Findings), which targets Sudoku solution *narration*, not
extracting a reusable equivalence table from existing human explanations for a downstream
generator. **Transfer: none found — this appears to be a locally-developed technique**,
which is consistent with the genre being a small, Hebrew-specific niche with no existing
academic benchmark (unlike English Cryptonite/Times cryptics).

**Hebrew morphological segmentation, re-checked.** Same landscape as 2026-08-06
(RFTokenizer, HebPipe), plus **YAP** (morpho-syntactic parser: analysis, disambiguation,
dependency parsing) and CommonMorph (LREC 2026, a participatory *documentation* platform,
not a segmenter). **Transfer: still plausible, still not attempted.** Same reasoning as
before — could in principle strip clitics (ב/ל/מ/ש/ה/ו/כ) more systematically than the
current ad hoc prefix lists in `homographs.py`/`charade.py`, but no new evidence this run
that it would move the measured bottleneck (candidate quality, not tokenization).

**Meta-finding, not a transfer question: search-engine summarization silently drops
retraction context.** A general web search for this exact research area surfaced this
project's own public site (tashbetz-solver.vercel.app) and the search tool's own summary
described "a v6 solver run returned 27 of 28 clues correct on 2026-06-05 ... suggesting
significant recent improvements" — presenting the **retracted 96%/leak result**
(RESULTS.md's own integrity finding, 2026-07-21) as if it were validated progress. The
live page itself is fully honest: it has a dedicated "Retraction" section explaining the
lexicon leak in detail, immediately below the same numbers. The summarizer simply
stripped that context when condensing the page. Not a site bug, not actioned — but a
concrete reminder for this project's own research step: read primary sources in full,
don't trust a search summary's framing, especially for anything self-referential.

## 2026-08-19


**"Proving that Cryptic Crossword Clue Answers are Correct"** (arXiv 2407.08824).
https://arxiv.org/html/2407.08824v1
Pipeline: a fine-tuned LLM annotates an informal definition span + wordplay for a
clue+candidate pair; a second LLM formalises the wordplay into executable assertions
(`is_synonym`, `is_abbreviation`, `is_anagram`, ...); a Python prover executes them,
giving the LLM up to 5 iterative rewrite attempts on failure. Headline finding: proving
the GROUND-TRUTH answer beats a close FastText-similarity distractor only 38-42% of the
time (53-59% draws) — i.e. even with the correct answer in hand, the proof step alone
often cannot outscore a wrong-but-plausible neighbor; scale of candidate pool matters more
than proof strength alone. **Transfer: high, and largely already independently converged
on.** This is essentially this project's own architecture (prove.py = the verifier,
candidates.py = the FastText-similarity-generator's role, both built over the last two
weeks before this paper was found) rediscovered from the English-cryptic side, which is
reassuring rather than novel — it says the design direction here is not a dead end. The
one piece genuinely not yet present here: their **iterative rewrite loop** (a proof that
fails gets fed its own failure back for up to 5 repair attempts) vs. prove.py's current
one-shot check-or-reject. Flagging as a possible future lever, not attempted today (would
touch the solve LOOP, not a standalone tool, and today's lever budget went to definition-
span detection instead). Their draw-heavy result is also a caution for lever 4 in the
research-informed queue (HYPOTHESIS BREADTH / more candidates): a bigger candidate pool
only helps if the prover can actually discriminate, which their own numbers say is not
free.

**"Cryptic Grammar" (Viresh Ratnakar, 2023, informal writeup, revisited today for currency).**
https://viresh-ratnakar.github.io/writings/2023/cryptic-grammar-04-2023.html
Formalises English cryptic-clue *surface grammar* (placeholder-substitution: replace
fodder with `[fodder]`, definition with `[solution]`, check the remainder reads as a
valid instruction/assertion in English). **Transfer: none.** It explicitly does not
address definition placement (assumes the solver already knows), and the technique is
English-morphology-specific (tense/participle agreement) with no Hebrew analogue in this
project's tooling. Checked because it looked promising from the title; recording the
negative so a future run does not re-check it.

**Today's own empirical check — see DAILY.md log for the executed measurement.**
`solver/PLAYBOOK.md` section 2.4 asserts, from qualitative reading, that this specific
setter (יורם הרועה) does NOT follow the standard cryptic convention that the definition
sits entirely at one end of the clue ("No fixed rule... can be interleaved"). Before
building `solver/defspan.py`'s classifier half, I tested that claim mechanically against
this run's transcribed puzzle by locating each gold answer's own anagram/hidden/reversal
window in its clue text and bucketing the window's position (start/end/interior). See
DAILY.md for the executed numbers and the resulting go/no-go decision — this is the kind
of check the definition-span literature (2412.09012, still the standing reference) never
does for a non-English, non-standard-convention setter, and it directly gates whether
lever queue item 2 is worth pursuing further here.

**"Language Models are Crossword Solvers"** (arXiv 2406.09043) and the general
crossword-AI literature (Berkeley Crossword Solver, Dr. Fill, Proverb) — checked again,
no new transferable finding beyond what PLAYBOOK.md and PLAN_V2.md already extracted
(global constraint optimisation over ranked candidates, item A in PLAN_V2.md, still not
implemented — candidate generation is upstream of that and had to come first).
**Transfer: none new.** These systems solve non-cryptic (American-style) grid puzzles
where "candidate" means "any dictionary word of the right length crossing existing
letters" — there is no wordplay-decoding step, which is the entire difficulty of this
project's puzzles. Confirms DAILY.md's standing skepticism.

## 2026-08-20


Re-checked for anything new since 2026-08-06 on: cryptic definition-span detection,
candidate generation, and Hebrew NLP/morphology.

**"Proving that Cryptic Crossword Clue Answers are Correct"** (arXiv 2407.08824, Andrews
& Witteveen, ICML 2024 workshop). https://arxiv.org/abs/2407.08824
The direct predecessor of the already-adopted 2506.04824 pipeline, by the same authors:
LLM proposes an answer + informal wordplay, a second LLM formalises it as a Python proof,
a prover checks it executes. **Transfer: none new** — this project's `solver/prove.py`
already implements this half (credited in RESEARCH.md 2026-08-06), and the newer paper
supersedes this one. Surfaced only because it clarifies the lineage: the "prove, don't
merely persuade" idea predates the "generate many candidates first" idea in this same
research line, which matches this project's own history (proof gate shipped 2026-07-28,
candidate generation only started 2026-08-06) — independent confirmation the ordering
DAILY.md picked (verification before generation) tracks how the field itself arrived at
the combined pipeline, not a coincidence of this project's own priorities.

**Definition-span detection, general search.** No new paper beyond 2412.09012 (already
logged 2026-08-06). One search result restates the standard human-solver heuristic more
concretely: an LLM-generated candidate definition is used to re-rank answer candidates by
semantic closeness to the marked span (via FastText/embedding similarity), i.e.
definition-span detection is used to SCORE candidates a separate mechanism already
produced, not to generate answers on its own. **Transfer: clarifies scope, doesn't change
the plan.** This confirms queue item 2 (definition-span detection) is correctly understood
here as a companion to candidate generation, not a replacement for it: the span tells you
WHICH candidate to prefer, not what the candidates are. Still no Hebrew-tuned embedding
space to port the scoring half with; the rule-based version (classify which end, check
whether the OTHER end's residual parses as wordplay) remains the only feasible variant
here, unbuilt, still queued.

**Hebrew morphology / NLP** — no new resource found beyond the 2025 items already logged
(RFTokenizer, HebPipe, the root-pattern morphology evaluation). No update.

**Conclusion for today's lever.** Nothing found this cycle changes the queue's priority
order. DAILY.md's own queue (2026-08-06 entry) already named the correct next step in
plain language before I went looking: "add substitution- and homograph-aware generation
... the setter leans on these, not literal anagram/hidden/reversal, per the 3.6% result
and PLAYBOOK.md." That diagnosis is internal (this project's own measured recall
breakdown + PLAYBOOK.md's empirically-mined mechanism distribution — charade/substitution
devices are ~35-40%+27% of clues vs. anagram's 16%), not something the external
literature has an opinion on either way, since none of the papers above study a
morphologically rich, unvocalized, small-corpus language. Implemented today: candidate
generation extended with `substitution_candidates` and `homograph_candidates`
mechanisms in `solver/candidates.py` (queue item 1(b)), plus a held-out-safety fix to
`solver/substitutions.py` that the new mechanism's use of that table required (see
DAILY.md log for the measured result and the audit).

## 2026-08-21


Re-checked for anything new since 2026-08-20 on: cryptic candidate generation,
definition-span detection, and Hebrew NLP/morphology, plus a general sweep for any new
cryptic-solving system.

**General search: "cryptic crossword solver LLM candidate generation 2026".** Surfaced
only papers already logged here (2406.09043 NAACL 2025, 2412.09012, 2506.04824) plus one
new item worth checking: Sadallah et al. (2025) reports ChatGPT few-shot accuracy of
9.5% on English cryptics vs. 99% human-expert — a bigger accuracy gap than this project's
own numbers, on an easier language (English cryptics have a stable one-end definition
convention this setter explicitly does not follow, per the already-measured 08-19
finding). **Transfer: confirms rather than changes anything** — if frontier LLMs
struggle this much on the *easier*, well-studied version of this task even with full
in-context few-shot prompting (no external candidate generator, no proof gate), it's
consistent with this project's standing diagnosis that the wordplay-cracking step itself,
not tooling, is the hard part, and that a bare LLM without this project's harness would
do worse here, not better. Also surfaced this project's own public page again in a
general search (as on 2026-08-20) — spot-checked that it still correctly represents the
96% figure as retracted, not fixed by omission.

**Definition-span detection, general search.** No new academic result; general
crossword-advice pages restate the same one-end convention already known to not hold for
this setter (killed 2026-08-19, queue item 2 struck). **Transfer: none** — nothing here
contradicts or should reopen that finding.

**Hebrew morphology / NLP.** Same landscape as 2026-08-06/08-20 (RFTokenizer, HebPipe,
YAP), plus one tool not previously named directly: **DictaBERT-seg**, a Hebrew
transformer fine-tuned specifically for the prefix-segmentation task (splitting off
ב/ל/מ/ש/ה/ו/כ clitics), more targeted than YAP's full morpho-syntactic parse for this
project's narrow need. **Transfer: still plausible, still not attempted, still not the
bottleneck.** Same reasoning as the last two research entries — this project's own
measured numbers (candidate recall 3.6-7.1% across three independent puzzles/
implementations, defspan classifier 1/5) point at wordplay-mechanism coverage and
definition-fit judgment as the gap, not tokenization quality; the ad hoc prefix lists
already in `homographs.py`/`charade.py` are not where the last three levers' failures
traced to. Not queued above candidate-generation-shape work without a concrete case where
a prefix-list miss caused a specific measured failure.

**Conclusion for today's lever.** No new external finding changes the queue's priority
order or reopens either struck item. Given the queue's top code lever (candidate
generation, item 1) has now been tried in three independently-written shapes across three
different dev puzzles with the same null result (3.6% / 7.1% / 4.0% recall, all flat
before/after adding substitution+homograph mechanisms), and item 2 is struck, today's
lever is the lowest-risk, best-evidenced item actually still open: queue item 7, fixing
`lexicon.held_out_answers()`'s coverage gap. It is not a research-literature lever — it's
an internal integrity fix flagged twice already (2026-08-16, 2026-08-17 log entries) as a
real, unaddressed leak vector, and this project's own history (the 96% leak) is the
reason leak-vector fixes get priority over one more speculative recall experiment on a
lever already measured negative three times running.

## 2026-08-22


Swept for anything new since 2026-08-20 on: cryptic candidate generation, definition-span
detection, Hebrew NLP/morphology, and (new angle this run) any existing Hebrew-specific
cryptic-solving tooling that might already exist and be worth learning from.

**General cryptic-solving literature** — re-searched broadly (arXiv, "August 2026 cryptic
crossword reasoning"). No new paper beyond the set already logged (2406.09043, 2412.09012,
2403.12094, 2407.08824, 2506.04824). **Transfer: none new.** The field's SOTA is still the
same generate-candidates -> formalise -> prove pipeline this project already mirrors
structurally (candidates.py + prove.py), and its own published ceiling on a MATURE English
candidate pool (~38-40% true positive per 2026-08-15's RESEARCH note on 2407.08824) is a
useful sanity check on how much headroom "better proving" alone has left here — not much;
this project's bottleneck, as DAILY.md's own measurements keep confirming, is candidates,
not verification.

**Hebrew morphology/NLP** — no new 2026 resource beyond RFTokenizer/HebPipe/the root-pattern
evaluation already logged. **Transfer: none new.**

**NEW THIS RUN: existing Hebrew crossword tooling, checked directly rather than assumed.**
Search for "תשבץ היגיון AI" surfaced a Hebrew cryptic-crossword *platform*
(https://dvd848.github.io/cryptic-crossword/, code at github.com/Dvd848/cryptic-crossword)
that looked, from the title alone, like it could be a solver for exactly this puzzle genre.
Fetched and read directly (not just the search snippet, per the 2026-08-08 lesson about
trusting search summaries over primary sources): it is an **interactive puzzle archive and
manual-entry UI** (started as an internal Intel project), with explicitly no automated
solving mechanism — users type answers into cells themselves. **Transfer: none** — it solves
a different problem (rendering/UX for weekly puzzles since 2013), not answer derivation.

Also checked a second, adjacent repo the same author links, github.com/Dvd848/Crossword-Solver,
which sounded more promising by name. Fetched directly: it is a **plain pattern-matching word
finder** over a DAWG-encoded Hebrew dictionary (letters + `?` wildcards -> matching dictionary
words), with **no wordplay, anagram, or definition handling at all** — functionally a
faster/more compact version of what `solver/lexicon.py pattern` already does here.
**Transfer: none for solving**, but its dictionary source list is worth noting for a possible
future lexicon-expansion lever (not today's): it aggregates Wiktionary, Wikipedia, Hebrew
WordNet, and Hspell under CC-BY-SA/MIT/AGPL — Hebrew WordNet in particular is a source this
project's `solver/lexicon.py` does not currently draw from and hspell already does; low
priority since PLAYBOOK.md's diagnosis is that this setter's difficulty is wordplay-device
coverage, not raw vocabulary size (RESULTS.md: this project's own corpus already covers most
attempted answers' definitions; the gap is deriving them from wordplay, not defining them).

**Conclusion for today.** No literature or tooling finding changes the queue's priority
order or unsticks either struck lever (definition-span detection, indicator-density
version; substitution/homograph candidate generation in the shape already tried twice).
Today's implementation lever (see DAILY.md log) is therefore the queue's own explicitly-
flagged remaining gap under item 1(a) — a full-puzzle LIVE blind trial of `solve_pass.py`
(the previous live trial, 2026-08-16, was n=2 and explicitly flagged as too small to be a
reliable estimate) — not a new mechanism, since neither today's research nor the last three
runs' mechanism attempts found anything to extend.

## 2026-08-26

Read the full unmerged-PR state first (per the standing "don't re-derive a result already
sitting in an unmerged PR" lesson): PR #27 (2026-08-25) consolidates the whole backlog
(#23/#25/#26) and adds `retrieval_candidates` (BM25 over `retrieve_defs.py`'s definition
index) to `candidates.py`, MEASURING a real positive move (3.6% -> 7.1% recall) on the
2026-05-29 dev puzzle — the first candidate-gen sub-lever to move the number at all since
2026-08-06. Its own log explicitly flags the open gap: "worth a second puzzle's data
point before calling this settled." Searched today with that gap specifically in mind —
is there new evidence for or against ranked-retrieval-augmented candidate generation
generalizing, and is there anything new on definition-fit scoring (queue item 9, still the
project's sharpest open question per the 2026-08-22/23 live-trial root-cause)?

**General search: "cryptic crossword solver LLM candidate generation definition-fit
scoring 2026".** Surfaced the same paper family already logged here, but through two new
paths worth checking directly rather than assumed duplicate: an OpenReview forum page
(`openreview.net/forum?id=Bo5eKnJPML`, titled "A Reasoning-Based Approach to Cryptic
Crossword Clue Solving") and a second OpenReview entry (`id=2nC7zy7adD`, "Generating Code
to Verify Cryptic Crossword Reasoning", ICLR 2025 Workshop on Deep Learning for Code).
Both direct PDF/forum fetches were blocked by OpenReview's bot-verification page (could
not read content directly, unlike arXiv mirrors); cross-checked via search instead —
both resolve to the same Andrews & Witteveen authorship and arXiv ID (2506.04824) already
logged 2026-08-06, the ICLR workshop entry being an earlier version of the same paper.
**Transfer: none new** — not two additional data points, one paper found twice.

**NEW CITATION, not previously logged by name: "Decrypting Cryptic Crosswords:
Semantically Complex Wordplay Puzzles as a Target for NLP"** (Rozner, Potts, Mahowald,
2021; arXiv 2104.08620). This is the origin paper for the Cryptonite dataset that every
other paper in this log's citation chain (2506.04824, 2407.08824, 2406.09043, 2403.12094)
benchmarks against — a T5 baseline fine-tuned on Cryptonite's 470k clues reaches only
7.6% accuracy, and their own curriculum pretraining (unscrambling-word pretasks) improves
on that but still falls well short of human performance. **Transfer: confirms rather than
adds** — it is the historical baseline the entire "generate then verify" pipeline this
project already mirrors was built specifically to beat; no new technique here that isn't
already superseded by the more recent papers in this log, but worth citing by name now
that it surfaced directly rather than only by inherited reference.

**Checked one adjacent research area for queue item 4 (global constraint optimization,
still correctly sequenced after candidate quality per 2026-08-16's finding): "LLM-Solve
2026"** (sites.google.com/view/llm-solve-2026), an FLoC'26 workshop (Lisbon, July 2026) on
LLM + constraint-solving (CP/SAT/SMT/MIP) integration generally. **Transfer: none
concrete** — it is a general venue for the LLM+solver research area converging, not a
crossword-specific result or a technique with a reported number; confirms the area is
active but gives nothing to port today. Queue item 4's sequencing (after candidate
quality clears a materially higher bar) is unaffected.

**Definition-fit scoring (queue item 9), re-checked once more.** No new resource beyond
2026-08-23/24's findings (embedding-rerank techniques need a Hebrew crossword-tuned
embedding space that doesn't exist; Hebrew WordNet is real but answers synonymy, not the
role-category lookup this setter's culture clues need). **Transfer: none new** — third
consecutive research pass with nothing buildable-today on this item; the standing
2026-08-24 conclusion (next attempt should be a new internal idea, not another literature
sweep) still holds.

**Meta-finding, re-checked for the third time (2026-08-20, 2026-08-25, today): does search
summarization still drop this project's own retraction context?** This run's general
search surfaced the project's own public page again, and this time the auto-summary
correctly cited "43 percent per run and 64 percent merged, against a 25 percent baseline"
— the real, audited v8 numbers, NOT the retracted 96%. **Worth recording as a data point,
not a reversal of the standing caution**: the summarizer's behavior is inconsistent
run-to-run (query-phrasing-dependent, presumably), which if anything argues MORE strongly
for always reading RESULTS.md directly rather than trusting any single summary's framing,
good or bad, since the same page produced a materially different (and this time correct)
summary than 2026-08-20/2026-08-25's runs got.

**Conclusion for today's lever.** No literature or resource finding today unsticks queue
item 9 (definition-fit) or adds a new candidate-generation mechanism. The best-evidenced
next step is therefore PR #27's own explicitly flagged gap: re-measure
`retrieval_candidates` on a SECOND, independent dev puzzle before treating the 3.6% -> 7.1%
result as more than an n=1 anecdote — exactly the kind of skepticism this project's own
"treat any jump over ~15 points as suspect" discipline calls for applied to a smaller,
real jump. See DAILY.md for the measurement.

## 2026-08-23


Two open PRs exist on top of this main (#23, 2026-08-21: `held_out_answers()` coverage
gap fix, queue item 7; #24, 2026-08-22: first full-puzzle live blind trial of
`solve_pass.py`, 0/2 precision) — neither merged, so main still lacks both. Read both in
full via `pull_request_read` before choosing today's lever, per the standing "don't
re-derive a result already sitting in an unmerged PR" lesson from the 2026-08-16 PR-pileup
finding. PR #24's root-cause trace is the most important thing either surfaces:
**cumulative live precision across the only two live trials this project has run
(2026-08-16, 2026-08-22) is 1/4 = 25%**, and both misses share one shape — `prove.py`
correctly verified a real mechanism (a hidden word, a reversal) on a plausible-but-wrong
Hebrew answer; the gap is definition-FIT judgment, not mechanism verification.

**Searched specifically for that gap: definition-candidate semantic-fit scoring for
cryptic solving, general and Hebrew-specific.** Confirms the existing 2412.09012/
2506.04824 finding already logged here (2026-08-06/08-15): the established technique is
FastText/embedding cosine similarity between a located definition span and each candidate,
used to RANK a candidate pool a separate generator already produced. **Transfer: still no
new mechanism** — no 2026 paper found that changes this, and this project still has no
Hebrew embedding space tuned for the genre (checked again: general-purpose Hebrew
embeddings exist — fastText/GloVe/Word2Vec/AlephBERT vectors are documented resources —
but none is crossword-register-tuned, and integrating any of them is a materially larger
lift than a text-only fix, out of scope to even prototype today alongside a second lever).

**Checked one specific new lead: Hebrew WordNet**, since English rule-based cryptic
solvers use WordNet path-similarity for exactly this definition-vs-candidate scoring role
(surfaced in today's search on general cryptic-solver definition-ranking approaches).
Hebrew WordNet (MultiWordNet-aligned, built at IRST/Ben-Gurion) exists in principle but
search results describe its canonical host as unavailable; the Open Multilingual WordNet
mirror project lists a Hebrew component but the reference itself could not be confirmed
reachable in the time budget for a research check (not attempted as a bootstrap step —
would need its own reconstructibility story before ever being wired in, matching this
project's standing rule that nothing gets committed unless bootstrap.sh can rebuild it).
**Transfer: plausible, unbuilt, flagged for a dedicated future lever** — path-similarity
over a Hebrew WordNet (if a working mirror exists) is the closest thing to a validated
technique for definition-fit scoring that the literature actually offers, more promising
than trying to hand-roll a heuristic the way `defspan.py`'s indicator-density classifier
did (which already measured 1/5, worse than chance, on the structurally adjacent
definition-*location* problem). Not started today: confirming a real, licensable,
scriptable download is its own investigation, and this run's one-lever budget went
elsewhere (see DAILY.md).

**Conclusion for today's lever.** No new external finding is buildable today: the one
concrete idea it points to (WordNet-based definition-fit scoring) needs a resource
whose availability this session couldn't confirm, so implementing a stub around it would
be exactly the kind of filler this project's own log explicitly says not to ship. Chose
the best-evidenced internal item instead: queue item 7b, flagged-not-fixed twice already
(2026-08-16 log entry named the gap; PR #23, 2026-08-21, fixed the `lexicon.py` half and
explicitly flagged the identical gap in `substitutions.py`/`retrieve_defs.py` as 7b,
unfixed). Checked directly before trusting that "identical" label: `substitutions.py`'s
`held_out()` has the EXACT same shape as `lexicon.py`'s old bug (its `explanations()`
sources `data/answers/answers_parsed.json` — every one of the 52 puzzles unconditionally —
while the old `held_out()` only blocked rows with a transcribed `clues.jsonl` entry), so
that half is a real, currently-exploitable leak on this main. `retrieve_defs.py`'s
`held_out()` has the same narrow row-only shape, but its only caller (`build_index()`)
sources dev/eval-adjacent docs exclusively from `clues.jsonl` rows marked `split=='train'`
— which an untranscribed slot can never have, by construction — so that half is a
name-only match to lexicon.py's bug, not an actively exploitable one under today's call
graph. Fixed both anyway (defense-in-depth, and to keep both functions on the same
by_date-expanded contract as `lexicon.held_out_answers()` rather than a narrower one that
happens to be safe only by luck of the current call sites) — see DAILY.md for the measured
before/after and the audit.

## 2026-08-24


Continuing the sharpest open question flagged 2026-08-22 (and, per PR #25's own unmerged
description read directly during this run's PR-backlog check, apparently also picked up
2026-08-23 by a still-open PR): **definition-fit / candidate-semantic-scoring** — the two
live trials so far (1/4 cumulative precision) both failed because a mechanically-valid
wordplay device landed on a real word that was not the setter's intended answer, and
neither trial's miss was even reachable by this project's candidate generator in the first
place (see DAILY.md's 2026-08-22 root-cause: gold תאו/שכמ are not literal anagram/hidden/
reversal fodder of their clues at all). That reframes the question from "how do we SCORE
candidates by definition fit" to "how do we GENERATE a candidate from the definition side
at all" — re-checked the literature with that reframing in mind.

**Definition-span embedding re-rank (2412.09012, already logged 2026-08-06/2026-08-20)** —
re-read specifically for whether it generates or only reranks. Confirmed once more: it
reranks a candidate list a separate mechanism already produced (FastText cosine similarity
between the marked definition span and each candidate). **Still not a generator**, and
still no Hebrew-tuned embedding space exists to port even the rerank half. No change to
the standing judgement.

**Hebrew WordNet — checked directly rather than left as an unconfirmed lead (queue item 9,
per PR #25's description).** `github.com/NLPH/HebrewWordnetShuly` is real: a mirror of
Shuly Wintner/University of Haifa's Hebrew WordNet (MultiWordNet methodology, aligned to
Princeton WordNet, "Complete" status, non-commercial license). This resolves queue item 9's
own condition ("confirm the resource is real and fetchable before building anything on
it") — it is real. **Not fetched or integrated today**: even confirmed-real, WordNet gives
synset/synonym relations, not the ROLE-CATEGORY lookup (this clue names a *singer*, a
*kibbutz*, a *minister*) that a Hebrew cryptic setter's culture-reference clues actually
need — mapping "the singer" to the word שרה is a homograph/role fact this project's own
HOMOGRAPHS.md already encodes, not a synonym-set fact WordNet encodes. Flagging as
possibly useful for a DIFFERENT lever (synonym-based `means()` expansion in prove.py,
Track record: RESULTS.md's PLAYBOOK diagnosis is that vocabulary breadth was never this
setter's bottleneck) rather than today's.

**BM25 vs. dense retrieval, general IR literature (new sighting, not previously logged)**
— a 2026 scaling study found BM25 leads a strong commercial embedding model
(text-embedding-3-large) on most metrics past roughly 10M corpus tokens. **Transfer:
narrow but real** — it's independent confirmation that `retrieve_defs.py`'s existing
choice of BM25 over an embedding index was the right call for this project's small corpus,
not a shortcut that should be revisited once more compute is available. Does not unstick
the definition-fit problem (retrieve_defs.py already measured gold@25=5.4% on its own
index, ceiling 27% — the bottleneck there is corpus coverage, not the ranking function).

**Conclusion, and the lever this run actually built.** No paper or resource found this
cycle turns into a working DEFINITION-DRIVEN GENERATOR usable today: the two real external
options (a Hebrew embedding space, Hebrew WordNet) either don't exist in a form this
project can reach, or answer the wrong question (synonymy, not role-category membership).
Rather than ship nothing on this front for a third run running, built the one
definition-driven source this project's OWN committed data already supports without any
new scrape or external dependency: `solver/candidates.py`'s new `culture_category_candidates`
— a hand-curated Hebrew role/genre/geography trigger vocabulary (honestly NOT corpus-mined,
disclosed in the code and here rather than dressed up as empirical) that maps a clue's
named category ("the singer", "a kibbutz") to solver/lex/culture.json's own named-entity
lists, filtered to the enum length. This is deliberately narrow and almost certainly not a
full solution to the definition-fit problem (see DAILY.md for the measured recall number
and an honest read of how far it goes) — it is the smallest real step available today given
what did and didn't turn up in this run's literature/resource check, not a claim that the
underlying research gap is closed.

## 2026-08-25

Also began by consolidating a 3-PR backlog (#23, #25, #26, all open against the same main,
none merged) before touching a lever — see DAILY.md's log for that housekeeping. Research
this run focused on the queue's two live threads: (1) whether ranked retrieval belongs in
`candidates.py`'s pool at all (queue item 1, still not attempted as of yesterday despite
`retrieve_defs.py` existing since 2026-08-08), and (2) one more check for anything new on
definition-fit scoring (queue item 9) before assuming yesterday's negative finding still
holds.

**General search: "cryptic crossword solver LLM candidate generation retrieval 2026".**
Surfaced only the same paper set already logged here (2506.04824, 2406.09043, 2403.12094)
plus a genuinely noteworthy repeat of the 2026-08-20 finding: this project's OWN public
page (tashbetz-solver.vercel.app) appears again in general search results, and the search
tool's auto-summary again stated "[a] v6 solver version returned 27 of 28 clues correct on
2026-06-05" as if it were a standing result — that is the RETRACTED 96% leak number
(RESULTS.md's INTEGRITY FINDING), presented with zero retraction context by the summarizer,
for the SECOND time this project has caught it happening (first: 2026-08-20). **Transfer:
this is not a one-off search-engine quirk, it is a recurring failure mode of trusting
search summaries over primary sources on a project with its own public writeup** — worth
stating plainly for whoever reads this project's own summarized coverage anywhere (a
teammate, a future agent, a casual search) rather than the live page's dedicated Retraction
section: do not trust a summary of this project's own results, read RESULTS.md directly.

**BM25 vs. embedding retrieval, re-checked.** Same conclusion as 2026-08-24's entry,
independently reconfirmed by a fresh search: BM25 remains the stronger default at this
corpus's scale, hybrid approaches add complexity without a demonstrated gain here.
**Transfer: no change** — `retrieve_defs.py`'s existing BM25 choice stays right; this
reconfirms rather than motivates any new work.

**Definition-fit scoring (queue item 9), re-checked once more.** No new resource found
this cycle beyond yesterday's Hebrew WordNet finding (real but answers the wrong question
— synonymy, not role-category membership). **Transfer: none new** — the standing
2026-08-24 conclusion holds: no external generator or scorer exists to build on here today.

**Conclusion, and the lever this run actually built.** Neither research thread produced a
new EXTERNAL resource to build on, so today's lever (see DAILY.md) is the queue's own
long-open internal gap instead: `solver/retrieve_defs.py` (BM25 ranked retrieval, built
2026-08-08, measured standalone at gold@25=5.4%) has never once been wired into
`candidates.py`'s `generate()` pool alongside the mechanical mechanisms, despite being
exactly the "RANKED RETRIEVAL" item the 2026-08-08 research-informed queue named as
priority 2. Wiring in an already-built, already-audited tool as one more candidate SOURCE
is not itself a research question — it is closing a gap between what the project's own
research queue prioritized in 2026-08-08 and what got implemented, which is worth doing
regardless of whether today's literature sweep turned up anything new.

## 2026-09-04

Four solver-lever PRs opened and unmerged since this file's last entry (#38 2026-08-31
culture_category 2nd puzzle, #39 2026-09-01 retrieval end-anchored-query fix, #41
2026-09-02 defspan_retrieval_candidates, #42 2026-09-03 container_candidates) — read
directly (diffs against their own merge-bases, since none share a branch point) before
choosing today's lever, specifically so today's search and build would not repeat
ground those four already covered. None of the four touches double-definition
(מילה משותפת, PLAYBOOK.md §1.2) — the second most common mechanism in this setter's
clues (103/728 = 14%, behind only charade/assembly) and, per a grep of `candidates.py`'s
function list, the one PLAYBOOK-documented device with literally zero dedicated
generator in this file, mechanical or definition-driven. That gap, not a fresh
literature hit, is what set today's search direction.

**"cryptic crossword double definition clue automatic detection candidate generation
NLP" (general search).** Surfaced the known arXiv 2104.08620 (Wallace/Kordjamshidi
definition-span line, already logged repeatedly since 2026-08-06) and a WordNet-relation
candidate-generation ScienceDirect paper for non-cryptic definition clues, already
logged 2026-08-24 as "confirms a closed door" (synonym relations, not the role-category
membership this project's culture clues need). One genuinely new sighting: **GitHub
`raphm72-spec/cryptic_crossword_helper`**, a 2026 hybrid rule+ML English cryptic helper.
Checked directly (fetched and read, not cited from the search snippet alone) rather than
assumed: it DOES mechanically generate double-definition candidates, not just classify —
it scores WordNet/MiniLM-embedding similarity between each clue half and a dictionary
headword. **Transfer: none of the actual generation machinery** — it depends on English
WordNet and an English sentence-embedding model, neither of which has a Hebrew
equivalent this project can reach (the same closed door Hebrew WordNet's role-category
mismatch already established 2026-08-23/24). The one thing that DOES transfer is the
*structural idea*, independent of any specific resource: split the clue at a boundary
into two independent halves and require a candidate to satisfy BOTH sides' scoring
separately, rather than scoring the whole clue as one bag of words. This project already
owns a held-out-safe scoring function that plays the same role WordNet/embeddings play
for the English tool — `retrieve_defs.py`'s BM25 index over private_defs + train-split
explanations — so the transferable idea can be implemented with an existing, already-
audited tool instead of a new external dependency.

**"crossword clue split point definition span retrieval 2026 cryptic solver" (general
search).** Mostly commercial crossword-clue-answer sites (crosswordsolver.com/.org,
crossword-tracker) — noise, not research. One useful confirmation buried in an aggregator
snippet, consistent with (not new relative to) this project's own PLAYBOOK.md: "the key
starting point... is that the word is defined TWICE... the first question... is where one
definition stops and the other starts" — restates the double-definition/definition-span
framing PLAYBOOK.md §1.2 already documents from this setter's own crowd explanations, no
new technique.

**Conclusion, and the lever this run actually built.** No external resource generates
double-definition candidates for a language without WordNet/embeddings — confirmed
directly by reading the one new candidate repo rather than assumed from its title, same
discipline as every WordNet check since 2026-08-23. The one structural idea that
transfers (score each clue half independently against a definition index, require both
to agree) is buildable today with `retrieve_defs.py`, already built and already
held-out-audited: `solver/candidates.py` gained `double_definition_candidates()` — for
every word-boundary split of the clue, query the BM25 index separately on each half and
keep only an answer that ranks in BOTH halves' independent top-K. This is deliberately a
DIFFERENT shape from every other retrieval-based mechanism already in this file
(`retrieval_candidates` scores the whole clue as one query; `defspan_retrieval_candidates`,
open in PR #41, scores a single end-window) — a two-unrelated-definitions clue dilutes
both of those, which is exactly the class this new mechanism targets. See DAILY.md for
the measured recall number, mechanism breakdown, and audit.

## 2026-09-13

Started by reading the actual state of the project, not just main: `list_pull_requests`
showed **14 open, unmerged PRs** (#38 through #56, spanning 2026-08-31 to 2026-09-12) —
main itself (`git log`) has not had a solver-lever merge since 2026-08-30's PR. The most
recent, PR #56 (2026-09-12), already reconciles the whole chain (folds in #38/#39/#41/#42/
#44/#46/#47/#52/#53/#54/#55) and is `mergeable_state: clean` against current main. Branched
this run off #56's head rather than off main, per the queue's own repeated finding (item 6,
recurred four times now) that branching off stale main instead of the latest unmerged work
is exactly what causes the backlog to compound — reading only main's DAILY.md would have
meant redoing 09-01 through 09-12's work blind, not just missing it.

**Research question this run picked**: PR #56's own log entry names a concrete, specific
gap as `container_candidates`' next step — a puzzle's real container clue (16A,
"חי בבית השופט" -> קטלנ = קן inside טל) needs an ENTITY fact (טל as a specific named
judge) that neither the literal-clue-word source nor the mined-synonym source can reach,
since בית~קן is a real recorded synonym but שופט/השופט never maps to טל in that table.
Searched for whether any external resource does ROLE-NOUN -> NAMED-ENTITY resolution for
Hebrew (the same category-lookup problem `culture_category_candidates`, 2026-08-24, already
solved with a hand-curated internal table, not an external one).

**"Hebrew named entity linking dictionary lookup role noun to person name crossword
wordplay" / "cryptic crossword solver candidate generation entity role lookup LLM 2026"
(general search).** Surfaced only the same paper set logged repeatedly since 2026-08-06
(2506.04824/2406.09043/2403.12094/Bo5eKnJPML, all already confirmed and re-confirmed as
non-transferable — see 2026-08-24/25/26 entries) plus generic Hebrew NER literature
(entity RECOGNITION and LINKING to a knowledge base, not role-to-entity RESOLUTION — "the
judge" naming a specific unstated judge is a different, harder problem no general NER
system is built for) and crossword-clue-answer aggregator noise. **Transfer: none, and
this is now the fourth or fifth research pass (2026-08-22/23/24/25, now 09-13) landing on
the identical conclusion**: no external resource resolves a Hebrew role/category noun to a
specific named entity. The next attempt on any definition-driven generator lever should
stop re-searching this specific question and treat it as closed until this project's own
data changes (e.g. culture.json growing a role-tagged entity list).

**Conclusion, and the lever this run actually built.** Consistent with the closed-door
finding above, and following PR #56's own concrete next step rather than a fresh redesign:
extended `container_parts()` (solver/candidates.py) with a THIRD fragment source, reusing
`culture_category_candidates`' existing CATEGORY_TRIGGERS vocabulary and culture.json
namelists — when a clue word (or its destemmed stem) names a role/category ("the singer",
"a kibbutz"), every entity in that category becomes a candidate inner/outer fragment for
the container splice, not just a whole-answer candidate the way `culture_category_
candidates` already uses it. This is a genuinely new CAPABILITY (proven by a new selftest
showing the entity-sourced path fires and an `entity=False` toggle proving it is the ONLY
route to that fragment), disclosed honestly as not yet a data fix for the exact clue that
motivated it: culture.json currently has no "judge" category at all, so even with the
generator capability in place, that specific clue's specific fragment is still absent from
the corpus. See DAILY.md for the measured recall number and audit.

## 2026-09-16

Today's actual lever did NOT come from a literature search -- it came from directly testing
this project's own bootstrapped wordlist against a plain common word (see DAILY.md for the
finding: כן is a headword in hspell_simple.txt, וכן is not, even though both are equally
real and either could legitimately be a crossword answer). The searches below were run
anyway, per this file's own standing discipline, and are honestly reported as mostly
re-confirming prior conclusions rather than surfacing anything new.

**"Hebrew morphological analyzer full-form lexicon generation prefix clitics 2026".**
Surfaced one resource worth naming that had not come up in the 8+ prior sweeps (YAP /
HebMorph / DictaBERT-seg / HebPipe / Shoshan, all logged 2026-08-22 through 2026-09-15):
the lexicon behind Dicta's Nakdan diacritizer (Shmidman et al., ACL 2020 demo,
aclanthology.org/2020.acl-demos.23.pdf) is built from 50K lexemes (10K roots, 30.5K nouns,
9.5K adjectives) expanded via comprehensive inflection tables -- including every valid
possessive/accusative SUFFIX combination -- into 5.5 million full inflected forms. This is
exactly the shape of resource that would fix today's finding at the root (a proper
full-form generator rather than a hand-maintained prefix-strip list), and unlike the
definition-span dead ends, it targets a problem this project has now directly measured
matters. Transfer: plausible in principle, not usable today -- the paper describes the
lexicon's construction and scale but the search surfaced no public flat wordlist or API
download for it (it lives inside Dicta's diacritizer service, not as a standalone
resource), matching the same "real, relevant, not directly fetchable" verdict this project
has now reached for several other Hebrew NLP tools. Worth a direct check of Dicta's own
site/API terms in a future run if actually growing lexicon coverage (not just diagnosing
it) becomes the day's chosen work -- today's diagnostic only needed a measurement of the
gap, not a fix, so this was not pursued further.

Also worth noting explicitly, since it bears on today's finding: the resource's own
description weights suffix (possessive/accusative) inflection generation far more heavily
than prefix generation, which suggests the productive-PREFIX gap this project measured
(ו/ה/ב/ל/מ/ש/כ gluing onto a headword) may be the smaller of two coverage gaps in
hspell_simple.txt relative to a full morphological lexicon -- SUFFIXED forms (plurals,
construct states, possessive suffixes) were not tested today and are a concrete next
diagnostic, not assumed already covered just because they were out of today's scope.

**"cryptic crossword solver candidate generation 2026 wordplay neuro-symbolic" /
Cryptonite SOTA re-check.** Reconfirms the same ICML 2025 reasoning-based pipeline
(2506.04824, 32.5% top-1 on Cryptonite, three-stage generate-then-formalize-and-verify)
this project's own prove.py is already explicitly modeled on, and the same
github.com/nikcholer/cryptic-solver independent implementation logged 2026-09-15. No new
finding -- both continue to corroborate rather than extend this project's own standing
architecture and standing definition-span gap. Transfer: none new.

**Conclusion.** Another consecutive research pass finding nothing new and directly
actionable for candidate generation or definition-span detection specifically -- but this
run's search was pointed at a different, newly-motivated question (full-form Hebrew
lexicon generation) and found one concretely relevant, if not-yet-fetchable, resource
(Nakdan's lexicon) rather than another confirmation of the closed-door culture/role-lookup
question. The actionable finding of the day is internal, not literature-sourced: see
DAILY.md for prefix_stripped()/lexicon_coverage_eval(check_prefix=True).

## 2026-09-17

Gap since the last solver-pipeline entry (2026-08-30) confirmed via `git log --since
2026-08-30 -- solver/candidates.py solver/prove.py solver/retrieve_defs.py
solver/defspan.py solver/substitutions.py solver/lexicon.py solver/solve_pass.py
solver/sweep.py evals/run_eval.py`: zero commits (the intervening DAILY.md entries are
all `nativ`/topic-crossword site-game work, a different part of this repo).

Four searches: (1) "cryptic crossword clue solving candidate generation LLM definition
span 2026"; (2) "retrieval augmented crossword solver BM25 definition retrieval arxiv
2026"; (3) "Hebrew morphology NLP crossword wordplay generation 2026"; (4) "cryptic
crossword definition location start end clue heuristic 2026". Nothing new and buildable:
the same paper set resurfaces (2506.04824, 2406.09043/NAACL 2025, 2407.08824, and
2607.26497 "BM25 Wins at Scale" now with a stable arXiv id, still just reconfirming
`retrieve_defs.py`'s existing BM25 choice). One genuinely new citation, KibutzR (ACL
2026, a Hebrew coreference-resolution benchmark) — checked directly against this
project's open problems and does not transfer: coreference resolution answers "which
mentions refer to the same entity," not definition-span location or wordplay-derived
candidate generation.

Search (4) reconfirms the standard literature framing ("the definition sits at one END
of the clue") this project has cited since its first `defspan.py` attempt — motivation
for wiring `retrieve_defs.end_candidates()` into the live candidate pool. **Correction,
added during the 2026-09-18 PR-backlog consolidation that reads this entry**: that
function was already wired in, under the name `defspan_retrieval_candidates`, by PR #41
(2026-09-02) — this run rebuilt it under a new name (`retrieval_end_candidates`) because
it branched off stale `main` rather than the latest unmerged PR head, and so never saw
#41's code. The MEASUREMENT this run produced (12.5% -> 12.5% on 56 clues across 2
freshly-transcribed puzzles, exact same 7 clues hit either way) is real and is now the
mechanism's third independent confirmation (see DAILY.md); the CODE was not shipped as a
second copy of the same call.

## 2026-09-18

No new literature search run today: the scheduled task's own framing designated PR-
backlog consolidation (queue item 6) as today's one lever, and DAILY.md's own standing
practice treats a consolidation-only day the same way PR #56 did — a legitimate day's
work that does not also require a new mechanism or a fresh literature sweep on top of it.
Per the task's own instruction, did one quick check anyway for anything published very
recently: "cryptic crossword candidate generation LLM 2026" and "Hebrew NLP crossword
wordplay 2026" surfaced nothing beyond 2026-09-17's own four-search pass yesterday (same
paper set: 2506.04824, 2406.09043, 2407.08824, 2607.26497; same one new-since-08-30
citation, KibutzR, already checked and found not to transfer). Confirmed, not assumed:
no material change since #61/2026-09-17's search.

## 2026-09-19

Started from 2026-09-16's own standing structural finding (`lexicon_coverage_eval`:
only 28.6%/32.1% of two dev puzzles' gold answers are members of `lex()` at all,
independent of any candidate-generation mechanism's fodder-matching quality — every
mechanism in `candidates.py` can only ever propose an answer already in `lex()`) and
2026-09-16's own research note that the one concretely relevant resource it found
(Dicta's Nakdan diacritizer lexicon, 5.5M full inflected forms) is real but not
fetchable as a standalone download. Two searches this run:

**"crossword solver out-of-vocabulary lexicon coverage answer list generation 2026".**
Surfaced this project's own PRs #59/#60 (expected — they're now indexed), and, more
usefully, **spreadthewordlist.com** — a real, actively-maintained community project
(120,178 of 314,276 candidate answers cleared as of 2026-07-01) that exists specifically
to give crossword CONSTRUCTORS a vetted answer-word list mined from real published
puzzles. **Transfer: validates the STRATEGY, not a usable resource** — it's
English-language, standard (non-cryptic) American puzzles, no Hebrew content at all — but
it confirms "mine a corpus of real, previously-used crossword answers as a lexicon/
coverage source" is an established, non-idiosyncratic technique in the wider crossword
world, not something invented for this project. This project already has the Hebrew
equivalent of exactly that idea sitting unused: `data/answers/private_defs/` (note.co.il +
pitaronfree/מורדו, crawled since 2026-08-08, ~37k definition->answer pairs this run) has
been used ONLY as `retrieve_defs.py`'s BM25 retrieval documents, never as a straight
lexicon-membership source for the mechanical generators — see DAILY.md for today's lever.

**"Hebrew full form wordlist download open source inflected forms hspell alternative
2026".** Reconfirmed hspell/hebrew_wordlists (already the bootstrap source) and surfaced
one genuinely new citation: **`github.com/roni5604/hebrew-words-db`** — CC0 (public
domain), nouns+plurals, verbs across all binyanim/tenses, adjectives, slang, explicitly
built for NLP/LLM/word-game use, "not derived from any AGPL/CC-BY-NC dataset" (a direct,
disclosed answer to the exact licensing question hspell's AGPL raises for anything built
on top of it). **Checked directly, not assumed**: confirmed real via GitHub's search API
(created 2026-09-10 — nine days old — Python, CC0, topics `hebrew-nlp`/`wordlist`/
`word-games`). **Not integrated today**: this session's GitHub access is scoped to
`razkaplan/tashbetz-solver` only, so the repo's actual file contents/size/quality could
not be fetched and verified this run — flagging it exactly the way this project flagged
Hebrew WordNet (2026-08-24) before fetching it: real and plausibly relevant, unconfirmed
in substance, worth a dedicated check in a future run rather than a claim it works. If it
holds real suffix-inflected forms (plurals, construct states — the gap 2026-09-16's
research explicitly flagged as untested and likely LARGER than the prefix gap that run
measured), it would attack the same lexicon-coverage ceiling as today's lever from the
morphological-generation side rather than the attested-answer side.

**Conclusion, and the lever this run actually built.** No external resource found today is
both real AND fetchable AND Hebrew (hebrew-words-db is real but unverified in substance;
Nakdan's lexicon, found 2026-09-16, remains real but unfetchable). Rather than wait on
either, built the smallest concrete step available with data this project already holds:
wiring `data/answers/private_defs/` into `lexicon.py`'s `load()` as a new, held-out-filtered
membership source — see DAILY.md for the measurement (a clean, mechanically-audited
negative result on the two puzzles tested: +49,158 words added, 0 of them among either
puzzle's 38 combined missing gold answers).

## 2026-09-20

Started from 2026-09-19's own honest close: it tested the ATTESTED-ANSWER side of the
lexicon-coverage gap (private_defs, negative on 2 puzzles) and left the other side —
2026-09-16's own flagged, unconfirmed lead that a full-form Hebrew MORPHOLOGICAL lexicon
(inflected forms, not just headwords) might close more of the gap than prefix-stripping
did — explicitly unfetched. That run named two candidates and could not verify either:
Dicta's Nakdan lexicon (5.5M forms, not downloadable as a standalone resource) and a
nine-day-old repo, `github.com/roni5604/hebrew-words-db`, unconfirmed because this
session's GitHub tool access is scoped to `razkaplan/tashbetz-solver` only. Two searches
this run, plus a direct fetch (this session's GitHub scoping restriction applies to the
`mcp__github__*` tools, not to a plain HTTPS fetch of a public repo, so `hebrew-words-db`
was actually checkable today via `WebFetch`/`curl` against raw.githubusercontent.com,
unlike via the GitHub API tools).

**"cryptic crossword candidate generation LLM lexicon coverage 2026".** Reconfirms the
same paper set logged repeatedly since 2026-08-06 (2506.04824, 2406.09043/NAACL 2025,
2403.12094, nikcholer/cryptic-solver) — no new citation. One detail worth surfacing
though not new in kind: the SOTA pipeline's own candidate-generation stage explicitly
"filters out candidates not present in the crossword lexicon (UK Advanced Cryptics
Dictionary)" after generating raw candidates with a fine-tuned LM. **Transfer: a direct,
independent confirmation that lexicon-membership filtering is a standard, load-bearing
stage of the established architecture this project's own `prove.py`/`candidates.py` is
already modeled on** — not evidence for any new mechanism, but real corroboration that
2026-09-15/16's "lexicon coverage is a structural ceiling" diagnosis is the right thing
to be attacking, not a project-specific artifact.

**"Hebrew full form wordlist inflected forms open source 2026 hebrew-words-db".**
Surfaced `hebrew-words-db` again (now indexed, expected) and, in its own listed
description this time, an additional concrete reason to prefer it over Dicta/hspell
specifically for a project that redistributes nothing but wants to build freely on top
of a wordlist: hspell is AGPL and Dicta's resources are typically CC-BY-NC, both of which
are "legally awkward... for many commercial and closed-source projects," while
hebrew-words-db is explicitly CC0 and states it was "not derived from any AGPL/CC-BY-NC
dataset." This project's own hspell dependency is unaffected by this (bootstrap.sh
already only *fetches* hspell at solve-time, never redistributes it), but it is a
disclosed, real point in the new source's favor if this project ever needed to reconsider
that dependency, not just a coverage argument.

**Fetched and verified `hebrew-words-db` directly, not assumed from search snippets**
(`curl` against `raw.githubusercontent.com/roni5604/hebrew-words-db/main/data/{stats.json,
words.txt}`, the same technique bootstrap.sh already uses for hspell): real, live, CC0,
**67,008 words**, `data/stats.json`'s own by-length/by-letter breakdown confirms it is not
a truncated or placeholder file. Directly diffed against the committed hspell fetch
(both freshly downloaded this run, same normalization `lexicon.py` already applies —
final-letter folding, non-Hebrew stripped): **38,906 of hwdb's 67,008 words (58%) are NOT
in hspell** — a substantial, real, independently-verified addition, not an assumption
from the repo's own README claims. Spot-checked the two words 2026-09-16's own research
entry named as suffix/function-word gaps in hspell (`וכן`, `הלו` — the latter from that
run's `prefix_stripped()` diagnostic, the residual-stem-length-2 case it correctly
declined to ship as a fix): **both ARE present in hwdb directly**, no prefix-stripping
needed — a first, honest, small piece of corroborating evidence (not proof) that hwdb's
inflected/function-word coverage is real and overlaps with a gap this project already
independently found by a completely different method (prefix-diagnostic vs. a fresh
external wordlist), before ever running today's controlled recall measurement. Two of
2026-09-16's other named gaps (`גדישמני` from 2026-09-15's own puzzle, `המוציא`,
multi-word phrases like `משה רבנו`/`פחות אבל כואב`/`לוע הארי`) are NOT in hwdb — disclosed
honestly rather than cherry-picking the 2 hits: hwdb is a single-WORD inflection list, so
it was never going to close the multi-word-phrase category of miss (2026-09-16's own
"LARGER category, 16/19" finding), only the single-word morphological one.

**Conclusion, and the lever this run actually built.** Unlike 2026-08-24 through
2026-09-19's repeated "real but unfetchable" verdict on every Hebrew-morphology lead this
project has checked (Hebrew WordNet, Dicta's Nakdan, DictaBERT-seg, HebMorph, YAP), this
is the first one that is BOTH real AND fetchable AND Hebrew AND license-clean — a
genuinely different outcome from six-plus prior research passes on adjacent questions,
not a repeat of the same "checked, can't use it" pattern. Wired `hebrew-words-db` into
`lexicon.py`'s `load()` as a second general-dictionary tier (`include_hwdb`, alongside
hspell, same priority, NOT held-out filtered — see DAILY.md for the full rationale and
the controlled before/after measurement).

## 2026-09-21

Picked up 2026-09-20's own closing note: queue item 10(b), phrase-aware lexicon
membership, flagged as "the more promising of the two remaining sub-steps" on that
run's own evidence. Searched specifically for this lever's own topic (multi-word/
compound handling, candidate generation, definition-span detection) in 2025-2026 work,
rather than repeating the ninth-plus general sweep this log already carries.

**"cryptic crossword candidate generation lexicon membership 2026" / general sweep.**
Reconfirms the same paper set logged since 2026-08-06 (2506.04824, 2406.09043/NAACL
2025, 2403.12094, Cryptonite 2103.01242). Nothing new. One detail worth re-surfacing
because it bears directly on TODAY's lever: 2506.04824's own pipeline filters raw
candidates through lexicon membership as a load-bearing stage (already noted
2026-09-20) — that stage, in the English/UK-Advanced-Cryptics-Dictionary setting, is a
single flat wordlist lookup, because English multi-word answers are usually printed
WITH spaces preserved in the enum and the dictionary itself lists common phrases. This
project's setter never prints internal spaces (the enumeration is letter-count only,
`(6,3)` not "spelled with a space"), so the analogous lexicon-membership check here has
to recognize an unbroken run of letters as phrase-shaped on its own — the English
literature's own architecture doesn't hand this project a ready answer, it just
confirms lexicon membership is the right layer to attack, which 2026-09-15/16 already
established independently.

**"Hebrew multiword expression compound lexicon 2025 2026."** Surfaced (not new in
kind, but checked directly rather than left as a title): "A lexical resource of Hebrew
verb-noun multi-word expressions" (Bar-Ilan, cris.biu.ac.il) and a 2026 ACL Hebrew
coreference-resolution benchmark noting Hebrew forms can admit "both segmented and
unsegmented analyses" for ~17% of a wide-coverage lexicon's entries. **Transfer:
partial, and disclosed as such** — both confirm Hebrew's general propensity for
space-free multi-word forms (the phenomenon this lever targets is real and
recognized in the literature, not a project-specific quirk), but neither ships a
usable RESOURCE: the Bar-Ilan MWE list is verb-noun collocations (a different
grammatical shape than this setter's proper-name/idiom phrases like `משה רבנו`), and
the coreference benchmark's segmentation-ambiguity statistic is about morpheme
boundaries within a single word, not about recognizing a concatenation of two
INDEPENDENT words. Neither changes today's decision to build the mechanism from this
project's own lexicon rather than import an external phrase list.

**Checked one specific tool directly: `github.com/Dvd848/Crossword-Solver`** ("a
Hebrew pattern-matching crossword utility," found while searching for prior Hebrew
crossword-solving work specifically). Fetched and read its README and its core
`CrosswordSolver.js`, not judged by the description. It solves the SAME `?`-pattern
lookup problem `solver/lexicon.py pattern` already solves — a single-word lookup over
a DAWG built from Wiktionary + Wikipedia + Hebrew WordNet + hspell — with no
multi-word or phrase capability of any kind, and no wordlist this project doesn't
already have access to (hspell is already a dependency; the others are already-tried,
already-logged leads — Hebrew WordNet was checked and ruled out for this project's
purposes back on 2026-08-24). **Transfer: a useful negative, not a new lead** — an
independently-built Hebrew crossword tool, built by someone else for a related but
different purpose (finding words FOR a human, not generating candidates FOR an
automated prover), converged on the same word-level architecture this project's own
`lexicon.py` already has, and did not need or build a phrase-level capability. This
corroborates, rather than undercuts, the standing finding across every research pass
since 2026-08-23 on adjacent gaps: no external phrase-list or phrase-aware-lexicon
resource has surfaced for Hebrew crosswords specifically, so the mechanism has to be
built structurally from the project's own data, which is what today's lever
(`phrase_split()`, recombining `lex()`'s own existing members) does. See DAILY.md for
the full measurement: it recovers 10 of 16 (62.5%) of one puzzle's remaining
lexicon-coverage misses this way — the largest single-diagnostic recovery this
project's lexicon-coverage line of work has measured to date.

## 2026-09-27

General search: "cryptic crossword solving LLM 2026 wordplay definition span" and
"candidate generation constrained crossword puzzle solving 2026 belief propagation".
Surfaced only the same paper family already logged repeatedly here across a dozen prior
runs (2506.04824 ICML 2025, 2407.08824, 2412.09012, 2403.12094, 2104.08620 — the
Cryptonite origin paper) plus the Berkeley Crossword Solver line (candidate generation +
loopy belief propagation, 57%->82% exact-puzzle accuracy on NYT crosswords) already
credited in PLAN_V2.md's item A. **Transfer: none new** — nth consecutive pass (the log
no longer bothers counting) confirming rather than adding to the standing picture: the
field's SOTA generate-then-verify pipeline is the one this project already mirrors
(candidates.py -> prove.py), and the structural-optimization idea (PLAN_V2.md item A) is
still correctly sequenced after candidate-pool quality, which retrieval_candidates is the
project's own active lever for.

**One genuinely new citation, checked directly rather than assumed to transfer.**
"Beyond Word Boundaries: A Hebrew Coreference Benchmark and an Evaluation Protocol for
Morphologically Complex Text" (arXiv 2604.17108, Greenfeld & Tsarfaty, ACL 2026) —
KibutzR, the first comprehensive coreference-resolution dataset for Modern Hebrew,
addressing mention/word-boundary mismatch in a morphologically rich language.
**Transfer: none.** Coreference resolution answers "which mentions refer to the same
entity across a text" — a document-level task with no analogue in a single short cryptic
clue, which has no anaphora to resolve. It does NOT answer this project's actual open
gaps (definition-fit scoring, queue item 9; candidate generation, queue item 1) any more
than the previously-checked-and-rejected Hebrew WordNet did. Worth logging by name so a
future run doesn't re-discover and re-evaluate the same non-transferring paper.

**BM25 vs. embedding retrieval, re-checked once more.** No new finding beyond the
2026-08-24/25/26 conclusions already on record. **Transfer: no change.**

**Conclusion for today's lever.** No literature or resource finding this run unsticks
queue item 9 (definition-fit) or adds a new candidate-generation mechanism — this is now
well past the point of diminishing returns for a general literature sweep on this
project's two open research questions; further passes should be triggered by a new paper
actually appearing (e.g. a dated arXiv alert), not a repeat of the same query. Today's
lever is therefore queue item 1(d)'s own repeatedly-flagged, still-not-closed gap: since
2026-08-29, every entry that touched `retrieval_candidates` has explicitly named
re-measuring 2026-07-10 (flat at 0.0% three times running, at three different corpus
sizes: 2026-08-27's original crawl, 2026-08-29's near-doubled one) as the next concrete
step, and named it as NOT DONE five runs in a row (2026-08-29, 2026-08-30, and every
solver-track run since) because each day's one-lever budget went to a different puzzle
instead. See DAILY.md for the measurement, this run's corpus size, and a transcription
finding worth noting on its own: 2026-07-10 turns out to be FULLY transcribable (28/28
clues, not the 19/28 all three prior attempts stopped at) once the across-clue text's
column-wrap continuation is followed to the end — the same bug class 2026-08-30 found and
fixed for 2026-06-26, now confirmed to recur on a second puzzle.

## 2026-09-28

Two general searches: "cryptic crossword clue solving candidate generation definition
span 2026 arxiv" and "Hebrew morphological analysis root pattern lookup tool 2026" — the
same two axes this log's stated priority order names (candidate generation, Hebrew
NLP/morphology). Both surfaced nothing new. The first returned exactly the same paper
family logged on every prior pass since 2026-08-06 (2506.04824, 2407.08824, 2104.08620,
2412.09012, 2103.01242) with no new title. The second surfaced only Biblical/Torah-focused
root-pattern analysis tools (a "torah_root_analyzer.py v4", Zenodo preprints on
foundation-letter skeletons in Biblical Hebrew) — a different register of Hebrew entirely
from this project's modern crossword vocabulary, not obviously fetchable or reconstructible
by `bootstrap.sh`, and answering a semantic-classification question ("which root does this
polysemic word belong to") rather than this project's actual gaps (candidate generation,
definition-fit scoring). **Transfer: none.**

**Conclusion for today.** No literature finding changes anything this run. Today's actual
work was not a new mechanism: it was queue item 6, "merge or close the PR backlog," which
has recurred five times now (2026-08-21, 08-25, 09-18, 09-24, and today) and had reached
its worst point yet — 23 solver-lever PRs (#38 through #70) open simultaneously against a
`main` that has not had a single one merged since roughly 2026-08-31, each branched from
that same stale `main` rather than from any other unmerged branch, several independently
reimplementing work another unmerged PR had already done (documented directly in PR #68's
own 2026-09-24 commit message: PR #67's `container_candidates` duplicates PR
#42/#55/#56/#57's already-shipped, more complete version). See DAILY.md for the
consolidation this run performed and the concrete process observation it produced.

## 2026-09-30

Same two general searches as 2026-09-28 and most prior passes: "cryptic crossword clue
solving definition span detection candidate generation 2026 arxiv" and "Hebrew NLP
morphological lexicon crossword wordplay generation 2026". Both returned the same paper
family logged on every prior pass since 2026-08-06 (2506.04824, 2407.08824, 2104.08620,
2412.09012, 2403.12094, 2205.09665, 2406.09043) and the same Hebrew morphology resources
(MILA/KC Analyzer lexicons, ~25k lemmas, already known and already smaller than this
project's own 129k-word hspell-derived lexicon). **Transfer: none, no new titles.** This
project's own two open research questions (candidate generation quality, definition-fit
scoring) remain unaddressed by the literature; per 2026-09-28's conclusion, further
general sweeps are past the point of diminishing returns absent a new dated paper.

**Conclusion for today.** Today's lever, like 2026-08-21/08-25/09-18/09-24/09-28 before
it, was not a new mechanism: queue item 6, PR backlog consolidation, recurring for the
SIXTH time in five weeks. This time the backlog had already been "solved" only two days
earlier (PR #71, 2026-09-28) and had immediately re-diverged: PR #72 (2026-09-29)
branched from `main` before #71 merged and reimplemented `container_candidates` a fifth
time (after #42/#55/#56/#57/#67), unaware any version already existed. See DAILY.md for
the consolidation performed and a concrete process fix added this run (a new step 0 in
"Each run, in order": check for and branch from the latest open solver PR instead of
`main`) — the first attempt at a structural fix rather than another one-off manual merge,
since five prior manual consolidations have not stopped the pattern from recurring bigger
each time.

## 2026-10-01

Two general searches, the same two axes this log always runs: "cryptic crossword clue
solving candidate generation definition span detection 2026 arxiv" and "Hebrew word
segmentation multiword expression lexicon lookup tool 2026".

**Candidate generation / definition span.** Same paper family as every prior pass since
2026-08-06: A Reasoning-Based Approach to Cryptic Crossword Clue Solving (2506.04824),
Proving that Cryptic Crossword Clue Answers are Correct (2407.08824), Language Models are
Crossword Solvers (2406.09043), Cryptonite (2103.01242). One detail worth restating
precisely rather than just re-citing the title: 2506.04824's own pipeline generates ~20
candidates per clue with a fine-tuned Gemma2-9B+LoRA, filters by crossword-wordlist
membership, then formalizes wordplay as Python and verifies by execution — i.e. the
EXACT generate-then-verify shape this project already runs (`candidates.py` ->
`prove.py`), now confirmed on (at minimum) the 8th independent reading of this paper.
**Transfer: none new** — reconfirms the architecture, adds no new technique this project
doesn't already have.

**Hebrew morphology / NLP.** No new 2026 resource beyond RFTokenizer/HebPipe/
DictaBERT-seg/YAP/Splintering, logged repeatedly since 2026-08-06 (most recently
2026-09-19/20/21's own passes). Checked directly, not assumed, why none of these apply to
TODAY's specific lever (see DAILY.md: `anagram_phrase_candidates`, the two-word-phrase
generalization of anagram): a general-purpose Hebrew morphological segmenter answers "how
does this UNKNOWN running text split into words," which is the wrong question here. This
project's phrase-recognition approach (`phrase_split()`, 2026-09-21, and today's anagram
extension) never needs to guess a word boundary in unfamiliar text — it only has to check
whether a CANDIDATE split's two pieces are each already independently attested in `lex()`,
a lookup this project's own ~196k-word lexicon already answers with no segmenter at all.
A morphological segmenter would be the right tool for the opposite problem (determining
how a long UNFAMILIAR string divides), which is not this project's gap. **Transfer: none,
and now explicitly root-caused why, not just re-logged as "no new title."**

**Conclusion for today.** No literature or resource finding changes anything this run.
Today's lever is `candidates.py`'s own queue item 10(b), its explicitly named next step
left open on 2026-09-21: "wiring phrase-awareness into anagram/substitution/charade/
container, each needing its own structurally different change" -- hidden/reversal got it
2026-09-21; this run does anagram. See DAILY.md for the mechanism, the measurement, and
the audit.

## 2026-10-02

Two general searches, same axes as the last several passes, with one search angled at
today's specific lever (container) rather than purely generic.

**"cryptic crossword container insertion clue candidate generation algorithm 2026".**
Surfaced, notably, this very project's own PR #72 (`razkaplan/tashbetz-solver`) --
confirmation the search engine indexes this repo's public GitHub activity, not a new
external finding. Otherwise the same paper family logged since 2026-08-06 (2506.04824,
2406.09043, 2104.08620) plus general crossword-solving help-site pages explaining what
a container/insertion clue IS (ClueClinic, dailycryptic.org's indicator-word rankings)
-- useful as PLAYBOOK.md-equivalent reference material, not as a candidate-generation
algorithm or dataset. **Transfer: none new.**

**"Hebrew multiword expression compound word detection lexicon segmentation 2026 tool".**
Surfaced RFTokenizer (already logged repeatedly since 2026-08-06), a wide-coverage-
lexicon finding that "17% of forms admit both segmented and unsegmented analyses"
(a genuine, on-topic data point about Hebrew segmentation ambiguity, but describing the
SAME kind of ambiguity 2026-10-01's own entry already root-caused as the wrong question
for this project: `phrase_split()`/today's container extension never guesses a boundary
in unfamiliar text, it only checks whether an already-fixed split point's two pieces are
independently `lex()` members), and CKY-lattice joint segmentation/parsing (also already
logged, 2026-09-19/20/21's passes). No new title, no new buildable resource.
**Transfer: none new** -- and today's own measurement (see DAILY.md) gives a concrete,
data-grounded reason this gap stays unsolved by a segmenter even for container
specifically: the false-positive problem `container_candidates`' new phrase path hit
on real data was not a boundary-detection failure (phrase_split correctly found real,
independently-attested words at valid split points every time) -- it was a PRECISION
problem, too many technically-valid-but-coincidental splits surviving to compete for a
capped candidate slot. A better segmenter would not have helped; a better candidate-
ranking or filtering signal would have, which is a different, not-yet-attempted next
step (noted in the code's own docstring, not researched further today under one-lever
discipline).

**Conclusion for today.** No literature or resource finding changes anything this run.
Today's lever closes the `container` quarter of the same queue item 10(b) 2026-10-01 did
the `anagram` quarter of -- see DAILY.md for the mechanism, the measurement (a real
regression when the new toggle is turned on, which is why it ships off by default), and
the audit.

## 2026-10-05

Three general searches this run, following the scheduled task's own priority order
(candidate generation / definition-span detection first, then Hebrew NLP):
"cryptic crossword clue solving candidate generation definition detection 2026 arxiv",
"cryptic crossword definition span location wordplay parsing transformer 2025 2026", and
"Hebrew morphology segmentation templatic root pattern NLP 2026 new model". A fourth,
targeted search ("Sadallah cryptic crossword 2025 Saha cryptic crossword LLM arxiv")
checked one specific new-looking name surfaced by the first two searches' auto-summaries.

**Candidate generation / definition detection**: surfaced only the same paper family
logged on nearly every prior pass since 2026-08-06 (2407.08824 "Proving that Cryptic
Crossword Clue Answers are Correct"; 2412.09012 "What Makes Cryptic Crosswords
Challenging for LLMs?"; 2104.08620 "Decrypting Cryptic Crosswords"; 2403.12094 "Are LLMs
Good Cryptic Crossword Solvers?"; 2406.09043 "Language Models are Crossword Solvers").
The "Sadallah... 2025" name the auto-summary flagged as if it might be new turned out,
checked directly, to be the SAME author/paper pair already in this log (Abdelrahman
Sadallah, Daria Kotova, Ekaterina Kochmar, MBZUAI — 2403.12094 is their 2024 paper,
2412.09012 their COLING 2025 follow-up; both already cited here since 2026-08-06/2026-08-22
respectively). **Transfer: none** — this is at least the ninth consecutive pass that finds
nothing new and buildable on this front; the search engine re-surfacing an already-logged
paper under a slightly different framing is a recurring noise pattern of these searches,
not a new signal.

**Hebrew morphology**: DictaBERT, HebMorph, RFTokenizer/HebPipe, the Semitic-root-encoding
NMT thesis — all already logged. **Transfer: none new.**

**Conclusion for today's lever.** Ninth-plus consecutive literature pass with nothing new.
Today's lever is accordingly the project's own internal queue again: item 10(b)'s
last-named open quarter ("wiring phrase-awareness into anagram/substitution/charade/
container" — anagram done 2026-10-01, hidden/reversal 2026-09-21, container 2026-10-02,
substitution left explicitly open both times as "harder to measure cleanly, it depends on
sub_fwd() (14across-mined, hard-walled on most runs)"). See DAILY.md for the mechanism,
the measurement, and an unusually good break on that exact named obstacle: 14across
responded fully for the specific puzzle date this run needed, after a full hard wall on
the general 52-puzzle bootstrap scrape.

## 2026-10-07

Two general searches following the scheduled task's own priority order (candidate
generation first, then definition-span/fit, then Hebrew NLP), plus two targeted
follow-ups once the first pass surfaced something worth chasing:
"cryptic crossword clue solving candidate generation LLM 2026" and "definition fit
reranking retrieval idiom frequency bias BM25 2025 2026", then "PyData Amsterdam 2026
cryptic crossword LLM optimizing talk slides" and "Hebrew morphological segmenter
full-form lexicon 2026 new release".

**Candidate generation, general search.** Same paper family as every pass since
2026-08-06 (2506.04824, 2406.09043, 2407.08824, 2403.12094/2412.09012 Sadallah/
Kotova/Kochmar). One genuinely new item: a PyData Amsterdam 2026 conference talk,
"Beyond Benchmarks: Optimizing LLMs and Puzzle Agents for Cryptic Crosswords" (Pauline
van Nies, Sopra Steria, Sept 2026) — a multi-agent LangGraph architecture that
"completes entire Dutch cryptic crosswords depending on the LLM powering it," built
with DSPy for automated prompt engineering and model comparison across GPT/Claude/
Gemini/Mistral/DeepSeek. No slides or paper found (checked directly — only the
conference abstract page exists, no public write-up). **Transfer: limited, and worth
naming the limit precisely rather than filing it as "nothing new" or "a new lead"
without qualification.** Three honest reasons it doesn't change this project's own
approach: (1) Dutch cryptics use Latin script and (per the abstract) are tackled
end-to-end by prompting a capable LLM inside an agent loop — this project's own
history (RESULTS.md) already tried the closest local analogue (unstructured live
LLM solve passes) and measured it capping out around 25-40% with high run-to-run
variance, which is exactly the "last year's SOTA solves 25% zero-shot" baseline the
talk's own abstract cites as its starting point, not evidence that prompting alone
gets further on a harder setter; (2) no technical artifact (paper, code, slide deck)
is publicly available to check HOW it closes that gap beyond the abstract's own
claim, so there is nothing concrete to adapt; (3) this project's architecture bet —
mechanical generator + executable proof gate, chosen specifically because an LLM
self-reporting confidence was measured to inflate precision (RESULTS.md's INTEGRITY
FINDING) — is a different design philosophy than a prompt-engineered agent loop, not
an inferior one lacking this technique. Worth re-checking in a future run if slides
or a paper are published, but not actionable today.

**Definition-fit / retrieval reranking, targeted search.** Looking for prior art on
exactly the problem DAILY.md's queue item 9 flagged 2026-09-22 (a generic, high-
document-frequency idiom out-ranking a rare, genuinely-matching one under a cross-
document MAX). No paper specifically names this failure mode for a definition-fit
reranker. What the search DOES confirm, generically: BM25's own literature is explicit
that document-frequency-based inverse weighting (the IDF term) is the standard
mitigation for "a term/document that is ubiquitous conveys less information" — i.e.
the dampener this run builds is not a novel technique, it is the SAME idea BM25 already
applies to query TOKENS, re-applied to ANSWER document-frequency instead (no token in
this corpus plays that ubiquity role — the inflation here is structural to taking a
MAX over a variable-size document set per answer, not to any one token's frequency).
**Transfer: confirms the planned fix is methodologically sound and not a reinvention
of something already superseded, without handing over a specific citation to credit
for it** — it is a direct application of a decades-old IR principle (document-count-
based downweighting) to a new aggregation point this project's own `def_fit_score`
introduced, not a result from the cryptic-crossword literature at all.

**Hebrew morphology, confirmatory re-check.** DictaBERT, HebMorph/RFTokenizer/HebPipe
— no 2026 full-form lexicon or segmenter release found beyond what is already logged
across roughly ten prior passes. **Transfer: none new**, consistent with every check
since 2026-08-06; `hebrew-words-db` (wired in 2026-09-20) remains the most recent
genuine addition on this front.

**Conclusion for today's lever.** Tenth-plus consecutive pass with nothing
cryptic-specific and directly buildable, and the one new item found (the PyData talk)
is an abstract with no artifact to adapt, honestly disclosed as such rather than
inflated into "new research supports X." Today's lever is accordingly the project's
own internal queue: item 9's own named next step from 2026-09-22 ("an IDF-style
dampener for generic-idiom over-matching" in `solver/deffit.py`'s reranker) — see
DAILY.md for the mechanism, the selftest demonstrating it on a controlled synthetic
case, and the measurement on real puzzle data.

## 2026-10-08 (PR #81)

Bootstrap ran clean: 14across returned 52/52 puzzles (1,457 clues) on the first pass.

Research followed the scheduled task's stated priority order (candidate generation /
definition-span diversity, then Hebrew NLP) before falling back to the queue's own
explicitly-flagged next step.

**"cryptic crossword clue solving candidate generation neural 2026 arxiv" / "definition
span detection cryptic crossword clue segmentation wordplay 2026" / "Hebrew morphological
analyzer root pattern segmentation 2026 NLP" (general search, three queries).** Surfaced
nothing not already in this log. The cryptic-specific results are the same paper family
logged repeatedly since 2026-08-06 (2506.04824, 2406.09043, 2104.08620, Berkeley Crossword
Solver); the one 2026-dated hit (an EVALITA 2026 Cruciverb-IT shared task paper, BERT-based
masked-LM answer prediction) is Italian, non-cryptic, and its "candidate pooling" step is
the Berkeley-style technique already logged, not a new idea. The definition-span query
returned no research-grade material at all. The Hebrew-morphology query reconfirmed
AlephBERT/DictaBERT/HebPipe/AlephBERTGimmel, all already logged; no 2026 publication found
in any of the three searches. **Transfer: none new** — seventh-plus consecutive
literature pass with nothing new and buildable on candidate generation or definition-
span/fit scoring.

**Conclusion for today's lever.** With literature exhausted again, today's lever is the
queue's own standing, explicitly-named next step for item 2/9: a mechanical-matchability
classifier signal for `defspan.py` ("scoring by whether each end's residual is
anagram-matchable") — see DAILY.md's log for the full account, including a disclosed
structural weakness and today's real-data measurement (0/28 located, the lowest this
diagnostic has ever recorded).

## 2026-10-09 (this run — backlog consolidation)

RESEARCH done before touching the lever, per the scheduled task's own step order, even
though today's chosen lever (see DAILY.md) turned out to be the backlog consolidation
the project's own precedent (queue item 6, five prior failed fixes) calls for when the
open-PR count has grown unmanaged again.

**"cryptic crossword clue solving LLM candidate generation 2026 arxiv" (general search).**
Surfaced the same standing paper family this log has cited every pass since 2026-08-06
(2506.04824 "A Reasoning-Based Approach to Cryptic Crossword Clue Solving," 2406.09043
"Language Models are Crossword Solvers," 2407.08824, plus the Efrat et al. Cryptonite
baseline — T5-Large fine-tuned scores only 7.6%, GPT-class zero-shot ~9.5%, vs 99% human
expert). No 2026-dated cryptic-specific paper found. **Transfer: none new** — eleventh-
plus consecutive pass confirming the same conclusion.

**"Hebrew morphological analyzer open source 2026 crossword solver word segmentation"
(targeted search, following up on this project's own hand-rolled `prefix_stripped()`/
`phrase_split()` segmenters).** One borderline-new item: an open-source Elasticsearch
9.x analyzer plugin that performs Hebrew lemmatization via an embedded, INT8-quantized
DictaBERT model run in-process through ONNX Runtime, handling the prefix/clitic
segmentation ("ה-bayit", "la-bayit" etc. normalizing to one lemma) that makes Hebrew hard
to tokenize. **Transfer: checked honestly, not inflated.** DictaBERT itself has already
been checked and logged as "nothing new" across roughly ten prior passes (most recently
2026-10-07/08) — this is a new PACKAGING (an Elasticsearch plugin) of the same underlying
model, not a new capability. It targets search-index lemmatization, not candidate
generation or word-existence membership, and would need real integration work (extracting
the model from its Elasticsearch-plugin wrapper, or running DictaBERT directly via
HuggingFace) to even reach parity with what `hebrew-words-db` (wired in 2026-09-20)
already provides as a second dictionary tier. Not actionable today; worth a direct look
at DictaBERT-via-HuggingFace specifically (rather than this Elasticsearch wrapper) if a
future run wants a genuinely NEW Hebrew lexical resource rather than another confirmation
that the existing ones are already the state of the art reachable without fine-tuning.

**Conclusion for today's lever.** With literature exhausted again (eleventh-plus
consecutive null pass), and with `list_pull_requests` showing 38 open, unmerged solver
PRs — far more than the 21 this run's own task framing expected, and the fourth distinct
branching-hygiene failure in the five days since PR #78's 2026-10-05 entry first
root-caused the pattern — today's lever is the project's own internal queue, item 6:
consolidate the backlog again, and this time diagnose why the standing process fix keeps
failing rather than just re-merging and hoping. Full writeup in DAILY.md's log.

## 2026-10-17

Bootstrap ran clean, and unusually well: 14across returned 52/52 puzzles (1,457 clues)
on the first pass with no retries needed — the first time in several weeks this project's
log records a fully clean fetch with no bot-wall or image-fallback workaround. Branched
from `consolidate-2026-10-16` (PR #89's own tip), not stale `main`, per the backlog
lesson this file has now flagged eight separate times.

Three targeted searches, following the scheduled task's stated priority order (candidate
generation / definition-span diversity, then Hebrew NLP), after thirteen-plus consecutive
null passes on the same ground:

**"cryptic crossword clue solving LLM candidate generation wordplay formalisation 2026"
(general search).** Returned the same standing paper family logged on nearly every prior
pass since 2026-08-06: Andrews & Witteveen's reasoning-based approach (arXiv 2506.04824 /
ICML 2025, arxiv.org/abs/2506.04824) — hypothesise-then-verify over codified wordplay
proofs, which is structurally the closest published system to this project's own
mechanical-generation-plus-`prove.py`-executable-gate design — and 2407.08824. An Oxford
student-project page (cs.ox.ac.uk/teaching/studentprojects/1072.html) gives a useful
reality check: fine-tuned LLMs reach only ~10% on a UK-newspaper dataset, and even the
formaliser-verifier approach stays under 50%. **Transfer: none new.** The core idea
(generate candidates, verify by execution) is exactly what `candidates.py`/`prove.py`
already do; nothing in this family suggests a *diverse-hypothesis-generation* technique
this project hasn't already tried across its dozen-plus mechanism-specific generators
(anagram/hidden/reversal/container/double-definition/homophone/charade/segment/
abbreviation/substitution/culture/retrieval).

**"charade segmentation dynamic programming multi-device cryptic clue decomposition"
(general search).** No cryptic-specific hit on DP-based charade segmentation. One
tangential lead: a USPTO patent on segmenting unbroken text into chunks without
separators via a lowest-cost dynamic-programming split
(image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7536296) — a general string-
segmentation technique, not crossword-specific, that *could* in principle replace
`segment_candidates`'/`charade_candidates`' brute-force combinatorial search with a
scored DP over per-part device hits. **Transfer: honestly weak.** The project's own
2026-10-16 measurement already showed the bottleneck on real data is not search cost
(every multi-part clue hit its combinatorial cap AND stayed at 0/8 gold even uncapped) —
a DP reformulation would make the search faster/cleaner, not find hits the brute-force
version is structurally incapable of finding. Not worth building for a performance
problem this project doesn't currently have.

**"Hebrew open source full-form lexicon inflection wordlist 2026 NLP dictionary"
(targeted search, following up on the project's own hspell/hwdb/Nakdan/HebrewWordnetShuly
history).** One genuinely new name: the **Haifa Lexicon of Contemporary Hebrew** (Itai,
Wintner & Yona, LREC 2006, aclanthology.org/L06-1031) — a ~20,000-entry Modern Hebrew
lexicon built to support morphological analyzers/generators, distinct from hspell and
from `hebrew-words-db`. **Transfer: checked honestly, not inflated — not actionable.**
Two reasons: (1) availability/license unconfirmed by this search (a 2006 academic
resource, no confirmed public download found); (2) even if fetchable, it is a ~20k-entry
*lemma* lexicon, smaller than the 67,008-entry *inflected-form* `hebrew-words-db` this
project already wired in 2026-09-20 — it would need to ALSO be a full-form generator
(not just lemmas) to beat what's already shipped, which this search could not confirm.
Not worth chasing further without first confirming it offers inflected forms hwdb lacks.

**Conclusion for today's lever.** With literature again confirming no new, directly
buildable technique (candidate-generation diversity and definition-span detection are
both queue items this project has independently exhausted through more than a dozen
real-data measurements each — see DAILY.md's lever queue items 1 and 2), today's lever
is the project's own internal queue: item 11, a concrete, previously-disclosed-but-
unfixed correctness/test-isolation bug in `lexicon.py load()`'s hardcoded corpus-answers
path, found auditing a real selftest failure on 2026-10-05 and hit again (same failure,
still unfixed) on 2026-10-09. Closing it is in scope of "candidate generation" in the
sense that `lex()` membership gates every mechanical generator in `candidates.py` — but
it is an infrastructure fix, not a new mechanism, and is reported as such rather than
dressed up as a recall gain. See DAILY.md for the reproduction, fix, and regression check.

## 2026-10-18

Bootstrap succeeded fully this run (52/52 puzzles, 1,457 clues from 14across on the first
try — no retry-wall). Transcribed 2026-05-29 (the canonical dev puzzle) independently
from `data/images/2026-05-28.jpg`; all 28 enum sums match the real
`data/answers/by_date/2026-05-29.json` answer lengths (0 mismatches), and the
mechanical-only baseline reproduces the historical 3.6% (1/28) exactly on this branch's
much larger pipeline — a strong cross-check. Crawled a fresh `private_defs/mordo.jsonl`
corpus (14,249 raw / 13,456 parsed pairs after `reparse_mordo()`).

**"cryptic crossword solver definition span detection candidate generation 2026" /
"Berkeley Crossword Solver definition retrieval clue boundary wordplay split ACL"
(standard search).** Nothing dated 2026; same paper family this log already knows well
(2104.08620, 2407.08824, 2412.09012, Andrews & Witteveen ICML 2025). Re-confirmed BCS
(ACL 2022) targets NYT-style American puzzles via a DPR bi-encoder and gets no credit for
solving the definition/wordplay split specifically. One number worth logging for
calibration: Saha et al. 2024's GPT-4-turbo CoT+self-consistency baseline on generalist
cryptic clues is 20.85% — our own live blind trials sit at 25% cumulative precision on a
much harder setter with a tiny corpus and far less compute. **Transfer: none actionable
today**, consistent with every prior pass on this query.

**"Hebrew morphological analyzer open source 2025 2026 lemmatization NLP tool" (standard
search).** One new find: an open-source Hebrew lemmatization plugin for Elasticsearch
(fork of Korra.ai's MIT-licensed analyzer, MAFAT-funded), running DictaBERT
(`dicta-il/dictabert-lex`, CC-BY-4.0) via ONNX for context-aware lemma selection — a real
model instead of this project's hand-written `HOMO_PREFIXES`/`HOMO_SUFFIXES` strip lists.
**Transfer: plausible but not actionable today** — an ONNX runtime + 100MB+ model is a
much bigger lift than one day's lever, and every measurement this project has run points
to candidate-generation COVERAGE on semantic/charade/culture devices as the bottleneck,
not prefix/suffix mis-stripping on anagram fodder. Worth a real trial if cheaper levers
run out.

**This run's actual lever came from an audit, not the literature — and the audit first
caught a near-miss of its own.** Read `retrieve_defs.py` to understand what
`candidates.py`'s `retrieval_candidates()` wires in, and found `end_candidates(clue,
length)` — queries the SAME BM25 index at the clue's two END windows (2/3/4-word prefix
and suffix) instead of the whole clue text, operationalizing "a cryptic clue's definition
sits at one end." It looked unused from outside `retrieve_defs.py` and this run nearly
shipped a brand-new `retrieval_end_candidates()` wiring it in as today's lever — until
`list_pull_requests` (always run before trusting that a gap is actually open — DAILY.md's
own backlog-aware instructions) turned up **PR #61 (2026-09-17)**, an independent,
unmerged implementation of the identical idea under the identical name, measured NEGATIVE
on two real puzzles (56 clues: 12.5% with or without, byte-identical hit sets). Deeper
still: that finding was **already folded into this very branch** under a different name —
`defspan_retrieval_candidates` (PR #84, wired in and shipped OFF by default) — confirmed
in `candidates.py`'s own docstring and DAILY.md's state table (3 independent puzzles, 84
clues, net negative). Two prior independent reimplementations of the same idea, one of
them already merged into this branch's own history. Discarded the new code rather than
shipping a third redundant copy — the file's docstring area now cross-references this so
a FOURTH run doesn't rediscover it a third time (see DAILY.md "Things already tried").

**The real, if smaller, finding from chasing that dead end**: running `recall_eval(...,
use_rank=True)` on this run's own fresh transcription regressed recall (7.1% -> 3.6%,
2/28 -> 1/28) — the exact failure shape 2026-10-12's `rank_candidates()` fix was built to
close, recurring for a case that fix doesn't cover (a SINGLE-part precision-mechanism
hit, not a multi-part one). Root-caused and fixed — see DAILY.md's log for the full
measurement, audit, and fix (`solve_pass.py`'s `PRECISION_MECHANISMS` tier floor). Not a
new candidate-generation mechanism, but a genuine correctness bug in the ranking layer
every one of this project's dozen-plus mechanisms depends on to survive truncation,
caught by actually running the diagnostic end to end rather than trusting that a
previously-measured fix still holds.

## 2026-10-20

Checked the open PR backlog first (`list_pull_requests`, state=open): 20 PRs (#63-#92,
excluding the ones folded into consolidations already on this branch's own history).
The richest unmerged frontier is `daily/2026-10-18-work` (PR #91: consolidate-2026-10-16
+ PR #90's `lexicon.py` path param + PR #91's own `rank_candidates()` precision-mechanism
fix) — branched from today, not stale `main`. PR #92 (2026-10-19, container_candidates,
"8th duplicate measurement, flat") branched from stale `main` instead and reimplemented a
mechanism this branch already has; its own PROCESS ALERT names 7+ prior independent
implementations. Built on `daily/2026-10-18-work`, not `main` or #92, to avoid a 9th.

**"definition fit reranking candidate answer cryptic crossword clue 2026" (standard
search).** Same paper family this log already knows well: 2104.08620 (definition at one
end, reverse-dictionary + overlap reranking — the shape `deffit.py` already generalizes
with a real corpus instead of WordNet), Andrews & Witteveen 2024/2025 (wordplay
verification over definition-fit, which this project's `prove.py` proof gate already
implements), a 2014 ACL workshop paper on paraphrase-based reranking for American
crosswords. Nothing dated 2026, nothing new. **Transfer: none actionable today**,
consistent with every prior pass on reranking/definition-fit.

**"retrieve then rerank truncation bug wide candidate pool before reranking information
retrieval 2026" (standard search) — checking whether today's actual lever (see below) is
a known, named failure mode outside this project, not just a local quirk.** It is: 2024
SIGIR work on "Ranked List Truncation" studies exactly this interaction (how much of the
first-stage retrieval to keep before a reranker sees it), and current RAG/search
practitioner guidance independently names "reranking too few candidates" as a common,
specifically-called-out mistake — the reranker can only reorder what the first stage
already supplied, so a shallow cutoff before the rerank step silently caps the reranker's
own effectiveness regardless of how good its scoring is. **Transfer: the GENERAL
principle transfers and independently validates today's fix's direction (no cryptic-
specific paper addresses it, so there is no off-the-shelf technique to port, only
confirmation that the shape of the bug is a known one)** — this project already
discovered and fixed the identical interaction for `solve_pass.rank_candidates()`
(2026-10-12/10-18) without citing the IR literature; today extends the same fix to
`deffit.py`'s definition-fit reranker, which never received it.

**This run's lever came from re-reading this project's own disclosed gap, not the
literature.** 2026-10-07's log entry built `deffit.py`'s answer-level IDF dampener,
measured it FLAT on 2026-05-29 (MRR unchanged, 0.333→0.333), then dug past the flat
number and found why: with `max_n` manually widened to 400 as a one-off diagnostic
probe (never shipped), the dampener DOES change real scores (898 retrieval-mechanism +
21 non-retrieval-mechanism candidates moved) — but `eval_rerank()` itself has always
called `candidates.generate(max_n=25)` BEFORE reranking runs, so none of those changed
scores could ever reach the measured recall-affecting set; they all sat outside the
default top-25 window. That entry named this "the SAME truncation failure mode 2026-10-02
found for `container_candidates`' phrase path" but shipped no fix for `deffit.py`'s own
copy of it, even though a near-identical fix (generate a wide raw pool, rank/score it,
truncate LAST) already existed two files over in `solve_pass.rank_candidates()` /
`candidates.recall_eval(use_rank=True)` (2026-10-12, extended 2026-10-18). Checked
directly that nothing in the 2026-10-18 frontier branch had already ported it to
`deffit.py` (grepped `eval_rerank`'s signature and body — still the bare `max_n=25` call)
before building it. See DAILY.md for the fix, the real-data measurement, and the audit.

## 2026-10-25

First run since 2026-09-07 (the project's commit history in between is entirely site/
product work — SEO, the nativ game, redirects — not this solver track; DAILY.md's own
solver log picks back up here after a real gap, not a skipped day). Bootstrapped clean:
14across worked fully this run (52/52 puzzles, 1,457 clues — no image-fallback needed for
gold answers), `solver/lex/substitutions.json`'s regressed bootstrap rebuild (528 vs the
committed 2,220 head words) was reverted per bootstrap.sh's own warning, and the
private_defs corpus was NOT re-crawled (not needed for today's lever — see below).

**Search 1: "cryptic crossword solver LLM candidate generation wordplay 2026".** No 2026
publications surfaced. Confirmed the same paper set this project's RESEARCH.md already has
on file (Andrews & Witteveen's hypothesise-then-verify-by-execution pipeline, ICML 2025;
the prover-feedback-loop companion paper; Saha et al.'s grid-search solver at ~93% on
NYT-style English grids). **Transfer: confirms, does not add.** The hypothesise-then-verify
architecture is exactly what this project's own `candidates.py` (hypothesise) +
`prove.py` (verify-by-execution) pair already independently arrived at — nothing new to
adopt. Saha et al.'s full-grid search is English, non-cryptic-structured NYT grids; this
project's own standing diagnosis (RESULTS.md, PLAN_V2.md item A) already names global
constraint optimization as the eventual next structural lever, once candidate lists are
good enough — this search adds no new evidence on timing that.

**Search 2: "definition span detection cryptic clue parsing neural 2026".** No 2026 work,
and no work at all specific to definition-span location as a stated subtask beyond the
background (Rozner/Potts/Mahowald's definition+wordplay clue structure, Efrat et al.'s
Cryptonite benchmark) already on file. **Transfer: none new** — this project's own 2026-08-19
negative result (indicator-word-density classifier, 1/5 on locatable edge cases) remains
the most specific evidence that exists anywhere on this subtask for Hebrew cryptics.

**Search 3: Hebrew morphology (DictaBERT family).** New sighting, not previously logged:
DictaBERT (arXiv 2308.16687, dicta-il) ships a fine-tuned prefix-segmentation + morphological-
tagging model via HuggingFace Transformers, trained on Modern Hebrew, reportedly SOTA on
Hebrew morphological benchmarks. This is a genuinely different, real resource from the
Hebrew WordNet lead three prior runs (2026-08-22/23/24) checked and rejected (WordNet
answers synonymy, not the role-category lookup this setter's clues need). DictaBERT's
prefix/suffix segmentation targets a DIFFERENT, real gap this project has flagged twice:
PLAN_V2.md item F ("the index under-covers; it needs morphological expansion — prefixes
ב/ל/מ/ש/ה/ו/כ, construct forms, inflections") and 2026-09-07's own topicgen fix (fodder
must be in the `common` word set, not the full inflected lexicon tail). **Transfer: real,
but not buildable today.** It requires pulling in `transformers` + a BERT checkpoint over
HTTPS from huggingface.co — a new framework dependency this project's own style rule
(CLAUDE.md, SOLVE_PROTOCOL.md: "plain Python, no frameworks") deliberately avoids, and an
egress target never previously exercised from this sandbox (unconfirmed reachable through
the agent proxy). Flagging as a concrete, scoped-for-its-own-run candidate (verify
huggingface.co reachability first; if reachable, a thin `solver/hebmorph.py` wrapper that
calls the model once per lexicon headword and caches prefix/root splits to a committed
JSON, so the solver itself still needs no framework at runtime) rather than attempting it
under today's one-lever budget on top of a full transcription cycle.

**Conclusion, and the lever this run actually built.** No search turned up anything
buildable today that improves on this project's existing architecture (search 1), or a new
resource for definition-fit/span scoring (search 2) beyond DictaBERT (search 3, real but a
next run's own scoped lever, not fold-in-today). So today's lever reaches back into the
project's own standing, structurally-correct queue item instead: 2026-08-19's definition-
span classifier (indicator-word density) scored 1/5, and its own "do not repeat" note named
one specific untried alternative signal — "scoring by whether each end's residual is
anagram-matchable" — rather than leaving the premise untested a second way. Built it:
`solver/defspan.py`'s new `split_structural`/`classifier_agrees_structural`, reusing
`candidates.py`'s own anagram/hidden/reversal generators restricted to each end's word-span,
scored by whether that span structurally PRODUCES a real word of the clue's own enum length
— no indicator vocabulary, no gold answer needed (the enum is known at solve time). See
DAILY.md for the measured result and an honest read of its very small sample size.

## 2026-10-26

Two targeted searches this run, since yesterday (2026-10-25) already did a broad three-
search pass (candidate-gen/wordplay-formalisation literature, definition-span-detection
literature, Hebrew morphology tooling) and found nothing 2026-dated beyond DictaBERT.

**Search 1: "cryptic crossword definition span location clue segmentation 2026."**
Returned only evergreen background (Wikipedia's cryptic-crossword article, generic
solving guides) — nothing dated, nothing new beyond what PLAYBOOK.md and this project's
own `defspan.py` docstring already encode (definition at one end, wordplay the
complement). **Transfer: none** — reconfirms there is no literature-level fix to import
for the definition-location problem; the gap is this specific setter's clue structure,
not a known-solved problem the field has a name for.

**Search 2: "Hebrew morphology segmentation lightweight library no transformers
dependency."** Directly follows up yesterday's DictaBERT finding, which was flagged real
but out of scope because it needs a `transformers`/HuggingFace dependency this project's
style rule avoids. Surfaced **RFTokenizer** (Zeldes et al., SIGMORPHON 2018,
aclanthology.org/W18-5811), a character-wise Hebrew/Arabic/Coptic morphological
segmenter built on an **xgboost classifier, not a transformer** — on PyPI, Apache-2.0,
small model files, no HuggingFace runtime. Reported >=97-98% accuracy on the SPMRL
benchmark and an out-of-domain Wikipedia set. **Transfer: real and actionable, but not
today's lever.** This project's own candidate generators (`candidates.py`'s
anagram/hidden/reversal fodder search) currently operate on raw characters with no
morphological awareness at all — a real segmenter could in principle let a future
generator strip prefixes (ו/ב/ל/מ/ש/ה/כ) and construct-state suffixes before searching
for fodder, which is exactly the class of miss PLAYBOOK.md's own "morphological
agreement" rule (2026-08-14) was written to catch by hand. Not installed or tried this
run (needs a fresh dependency install plus an unconfirmed egress check, and today's
one-lever budget went to a second defspan measurement instead) — flagged as a concretely
scoped future lever: install RFTokenizer, confirm it imports and runs offline-capable in
this sandbox, then measure whether morphologically-stripped fodder windows change
`candidates.py recall@N` on a dev puzzle, controlled before/after, same discipline as
every other lever here.

**Conclusion, and the lever this run actually built.** Neither search produced a
buildable-today improvement, so today's lever is PR #101's own explicitly-named "not
done" gap from yesterday: `defspan.py`'s structural classifier had only ever been
measured on one puzzle (2026-05-29, reused by essentially every defspan/candidates
measurement logged in this project to date). Measured it on a second, genuinely
different date — 2026-06-05, this project's own flagged "hardest puzzle" — instead of
writing new generator code. See DAILY.md for the full result: both the located rate and
the indicator classifier's agreement moved DOWN relative to 2026-05-29's numbers, which
reinforces rather than overturns 2026-08-19's original negative verdict on this lever as
a whole, while the structural classifier's abstention behaved exactly as designed (zero
forced wrong guesses) at the cost of contributing zero information on this specific
puzzle. No new generator or classifier code was added this run — this was a measurement-
only lever, built on top of PR #101's own unmerged branch specifically to avoid adding
an 8th-or-so duplicate implementation to the open-PR backlog (see DAILY.md's new process
alert).

## 2026-10-27

**No fresh candidate-generation or definition-span lever attempted today — today's run
is a code consolidation + verification pass (see DAILY.md), not a solving idea.** Two
short targeted searches run anyway, per the standing "research every run" rule:

**Search 1: "cryptic crossword solver AI candidate generation definition span 2026".**
No 2026-dated material surfaced beyond what RESEARCH.md already has on file (the ICML
2025 hypothesise-then-verify pipeline, Rozner et al. 2021's definition/wordplay split,
Deits 2015). **Transfer: confirms, does not add** — this project's own candidates.py +
prove.py pair already is that architecture, and definition-span splitting is exactly
defspan.py's already-killed approach.

**Search 2: "Hebrew morphological segmentation tokenizer 2026 new model".** One genuine
new sighting: Samo & Merlo, "Modelling the Morphology of Verbal Paradigms: A Case Study
in the Tokenization of Turkish and Hebrew" (SIGTURK 2026, arXiv 2602.05648) — a fresh
2026 study finding that Hebrew's non-concatenative (root-and-pattern) verb morphology
needs morpheme-aware segmentation; a multilingual character-level tokenizer misses it,
a monolingual morpheme-aware one handles it. **Transfer: confirms the standing
RFTokenizer/DictaBERT hypothesis (PR #101/#102's own flagged lead) but is a paper, not a
released tool** — no new segmenter to install from this. Also checked: HalleluBERT
(LREC 2026), a new Hebrew encoder — explicitly plain BPE, "without requiring ...
external tools," i.e. no morphological analysis step, so it does not answer the same
need DictaBERT-seg/RFTokenizer were flagged for. **Honest read**: the RFTokenizer lead
PR #102 flagged (xgboost-based, not transformers, answering this project's own
dependency objection) remains the single most concretely scoped unactioned lever in the
literature review history, now with one more paper agreeing the underlying linguistic
problem is real — still not attempted (would need a fresh install + an egress check,
out of scope for a consolidation-and-verification run).

## 2026-10-29

**Housekeeping note before anything else**: `list_pull_requests` at the start of this
run found 30 open, unmerged solver-backlog PRs (down from PR #103's 56 two days ago,
confirming someone has been triaging — but checking the CLOSED list, every sampled
closed PR shows `merged: false`). See DAILY.md's process alert for the full count and
a direct notification sent to the project owner this run, rather than a ninth
repetition of the same ask buried in a log file nobody not already reading this file
would see.

**Search 1: cryptic crossword solving / candidate generation / definition extraction,
2026.** `WebSearch` for "cryptic crossword solving LLM 2026 candidate generation
definition extraction" and "definition span detection cryptic clue neural model 2025
2026" surfaced nothing dated later than the papers already on file here
(2412.09012, 2506.04824, 2407.08824, Cryptonite/2103.01242, Rozner et al./2104.08620).
**Transfer: none new** — reconfirms, does not add.

**Search 2: Hebrew semantic-similarity / embedding resources, targeted differently
from every prior pass on this item.** Every prior check of queue item 9
(2026-08-24/08-25, and the DictaBERT-for-MORPHOLOGY checks logged repeatedly since)
asked whether a Hebrew resource exists for SYNONYMY (WordNet) or SEGMENTATION
(DictaBERT-seg/RFTokenizer) — never whether a general-purpose Hebrew SENTENCE/WORD
EMBEDDING model exists and is actually fetchable from this sandbox. Checked directly:
**AlephBERT** (`biu-nlp/alephbert-base`, Seker et al., ACL 2022) is on HuggingFace,
no auth required, confirmed reachable through this sandbox's egress proxy this run
(HTTP 307 redirect on a plain `curl`, then a real `transformers`
`AutoModel.from_pretrained` load in under 15s once cached). **Transfer: real and
fetchable, tried, and the result is logged in DAILY.md as today's lever** — a
dense-embedding reranker (`solver/embed_fit.py`) alongside `deffit.py`'s existing
BM25-based one, measured NEGATIVE on real data (MRR 0.500 → 0.067 on the one
reachable clue), root-caused to the embedding tracking surface/subword overlap with
the clue rather than the candidate's real-world meaning. Recorded here as a negative
but genuine result, not a non-finding: the resource exists and is usable, the
specific application (whole-clue-surface cosine similarity over an unfiltered,
anagram-heavy candidate pool) does not transfer well, at least on this data point.

**Also checked, narrowly: whether the "no transformers dependency" line repeated in
the 2026-10-25/10-26 entries is an actual project rule or an inference.** Searched
CLAUDE.md, SOLVE_PROTOCOL.md, PLAYBOOK.md, RESULTS.md directly (grep, not memory) for
any stated dependency-avoidance rule. **Found none.** The claim traces to a single
agent's own phrasing, repeated as settled fact by a later research pass without being
re-verified — see DAILY.md's log for the correction and why keeping the dependency
optional is still the right call, just not for the reason previously stated.

**Not checked this run, flagged rather than silently skipped**: HalleluBERT (LREC
2026, logged 2026-10-27 as a new plain-BPE Hebrew encoder) — did not compare its
embeddings against AlephBERT's for this same reranking task; a natural second data
point for embed_fit.py if this lever is revisited, not attempted today to keep the
run's research budget from ballooning past its one-lever implementation.

**Conclusion, and the lever this run actually built.** Search 2 is the one that
mattered: it found a resource three prior research passes on queue item 9 did not
specifically look for (a general Hebrew sentence-embedding model, as opposed to a
synonymy or segmentation resource), confirmed it is real and reachable rather than
assuming so, and built+measured a second, independent definition-fit re-ranker on it.
The measured result is negative, cleanly root-caused, and disclosed as such rather
than reframed — see DAILY.md.

## 2026-11-01

Two targeted searches this run, both coming back with nothing new and transferable —
honestly worth naming as a pattern now, not just a one-off null.

**Search 1: "cryptic crossword solver candidate generation definition span 2026 arxiv".**
No 2026 paper surfaced. Results were the same cluster this project has cited repeatedly
since 2026-08 (Cryptonite/Deits split-first PCFG parsing, arXiv 2103.01242; Andrews &
Witteveen's prover-based candidate verification, arXiv 2407.08824; Sadallah et al.'s
task-decomposition finding, arXiv 2412.09012). Nothing changes any standing judgement
here: the split-first/PCFG approach still assumes an English-cryptic grammar this
project's own definition-span diagnostic (25% locatable, 2026-08-19/10-25/10-26) has
already measured doesn't hold cleanly for this setter; the decomposition finding remains
the one genuinely-untried, plausibly-transferable idea from this cluster (apply it to the
LIVE solve pass's own prompting, not to a new offline generator) — flagged as such since
at least 2026-08-30's entry and still not attempted.

**Search 2: "Hebrew morphology NLP tokenizer 2026 crossword wordplay LLM".** No crossword-
or wordplay-specific material at all. General Hebrew-NLP results (AlephBERT, the Bar-Ilan
morphology-aware tokenization study, Tsarfaty lab tokenizer-property research) are all
already known to this project and already acted on where actionable (AlephBERT is now
`embed_fit.py`, 2026-10-29).

**Honest pattern, not just today's result**: this is roughly the tenth consecutive
research pass (at minimum 2026-10-05/07/11/14/16/18/20/21/22/25/26/27/29/30/31 all
recorded "nothing new" or a minor citation that didn't change anything) to find nothing
externally that changes a standing judgement on candidate generation or definition-span
location specifically. That is not evidence the literature is exhausted in general — it's
evidence that THIS narrow question (give me a new mechanism or a new signal for THESE two
problems) has been asked of the literature enough times that repeating it unmodified is
no longer a good use of a day's research budget. The one standing, repeatedly-flagged,
never-executed idea in this file is Sadallah et al.'s decomposition-into-subtasks finding
applied to this project's own live `solve_pass.py` prompting (not a new offline tool) —
if a future run wants a research-informed lever rather than another backlog-consolidation
day, that is the concrete next thing to actually try, not search for again.

## 2026-11-10

Two searches aimed squarely at `constraint_solve.py` (PR #112, 2026-11-06), which measured
arc consistency's STRICT (hard-elimination) version negative: it narrowed candidate pools
(15.2 -> 5.75 avg) but also deleted the one slot that held the gold answer before
propagation ran, because that slot's own crossing neighbours never separately generated a
candidate with the right letter either. PR #112's own "not done" section named a SOFT
(score/count-based, never hard-eliminating) variant as the natural next step.

**Search 1: "cryptic crossword solver global constraint propagation candidate pruning 2026
arxiv".** No 2026 paper. Confirms this project's existing citations (SweepClip/arXiv
2406.09043, already in the lever queue since 2026-08-08) are still the current frontier;
nothing new on the strict-vs-soft question specifically.

**Search 2: "arc consistency soft constraint reranking crossword solver weak candidate
lists research".** Surfaced a genuinely sharper, previously-uncited lead: Ginsberg's
Dr.Fill paper (arXiv 1401.4597) frames crossword solving as a WEIGHTED CSP from the start,
not a binary-feasible/infeasible one — candidates carry a fitness SCORE and the solver
searches for a high-SCORING joint assignment, never hard-deleting a candidate just because
one neighbour's pool currently lacks support for it. That is a more specific answer to
PR #112's own open question than "try something soft" — it names the actual mechanism
(a weighted objective over the whole grid, not a pass that prunes to a fixed-point) that
would stop a correct-but-currently-unsupported candidate from being deleted outright, which
is exactly how `constraint_solve.py`'s strict version lost 2-down's gold answer both times
it has now been measured (2026-11-06 and again today, independently re-transcribed — see
DAILY.md). Soft arc consistency (Cooper & Schiex, arXiv cs/0111038) and its weighted-CSP
specialization (Larrosa & Schiex, AC*) are the underlying formal tools Dr.Fill's own
postprocessing step builds on.

**Judgement: transfers, and is now the concrete next step for queue item 4, not a vague
one.** Not implemented today (this run's one-lever budget went to the PR-backlog code
reconciliation below, not a new lever) — but a future run revisiting constraint_solve.py
should build the weighted/soft version Dr.Fill names, rather than inventing one from
scratch or re-trying strict elimination a third time.
day, that is the concrete next thing to actually try, not search for again.

## 2026-11-11

Two searches, aimed at turning 2026-11-10's "concrete next step" (build Dr.Fill's
weighted CSP instead of another strict arc-consistency pass) into an actually
buildable one-day unit, plus one broad sweep for anything new in the general literature.

**Search 1: "Dr.Fill weighted CSP crossword solver Ginsberg algorithm scoring
candidates".** Went past the citation (already on file since 2026-11-10) to the
paper's own mechanism. Confirmed directly (WebSearch summary of arXiv 1401.4597 /
JAIR 42:851-886): Dr.Fill assigns each candidate fill f for clue c a score p(f|c)
(a probability the fill is correct given the clue) and searches for the legal
assignment (crossing letters agree) that MAXIMIZES the total score — never a
hard feasibility filter. Its search method is a modified limited discrepancy
search (LDS); branch-and-bound was tried and dropped as impractical. **Transfer:
confirms the "never hard-delete, always score" framing is the real mechanism, not
just a slogan** — and clarifies that a full port would mean implementing LDS over
the whole grid, which is bigger than a one-lever day. The buildable-today piece is
the SCORING half (replace strict elimination's keep/discard with a score that
only ever grows or holds, never zeroes a candidate out) without claiming to also
port Dr.Fill's own search strategy — see today's lever in DAILY.md for the honest
scope line this draws.

**Search 2: "cryptic crossword solving candidate generation 2026 arxiv new
method".** Nothing dated later than this project's existing citations (Cryptonite/
2103.01242, Andrews & Witteveen's reasoning-plus-code-verification pipeline/
2506.04824, "Language Models are Crossword Solvers"/2406.09043, Sadallah et al.'s
task-decomposition finding/2412.09012). Consistent with the now roughly dozen
consecutive research passes (2026-10-05 through 2026-11-01, per DAILY.md's own
running tally) finding nothing new for candidate generation or definition-span
location specifically. **Transfer: none new** — reconfirms, does not add. The one
standing, repeatedly-flagged, never-executed idea from this literature remains
Sadallah et al.'s decomposition-into-subtasks finding applied to this project's own
LIVE `solve_pass.py` prompting (not a new offline tool) — still not attempted,
flagged again rather than re-researched, since re-asking the same question an
eleventh time would not be a good use of today's research budget either.

**Judgement, and what today's lever actually is.** The weighted-CSP framing
transfers and is worth building NOW, scoped honestly: a scoring layer that
never removes a candidate from its slot (the thing that broke 2-down's gold
answer under strict elimination, 2026-11-06 and reproduced 2026-11-10), re-ranking
instead of pruning, using crossing agreement as the support signal — not a claim
to have implemented Dr.Fill's own LDS search end to end. See DAILY.md for the
build and the measured, audited result.

## 2026-11-12

**Search: "crossword weighted CSP candidate filtering real word confidence
2026 cryptic solver arxiv".** Aimed at PR #118's own named next step (filter
the scored pool to lexicon-real candidates before propagating) rather than a
fresh topic. Surfaced the same weighted-CSP family already on file (Dr.Fill
1401.4597; WebCrow's probabilistic-CSP technical report; WebCrow 2.0, arXiv
2311.15626 — belief propagation over confidence + clue-type + answer length)
plus one genuinely new data point: **Cruciform (arXiv 1611.02360)**, already
cited here on 2026-10-29 for its definition-fit cosine-similarity idea, ALSO
has a distinct, not-yet-logged piece — its CSP variable-selection heuristic
picks the slot with the **largest confidence gap between its best and
second-best candidate** to commit next, on the reasoning that a wide gap is
the most reliable signal regardless of absolute score. **Transfer: no 2026
paper on this exact filter exists (confirms there is nothing to simply port),
but Cruciform's gap heuristic is a different, usable idea for a FUTURE lever**
— it targets which slot to trust FIRST (an ordering/commitment question),
which is complementary to, not a substitute for, today's candidate-QUALITY
filter (which slots' support should even count). Not implemented today (one
lever per run); flagged here so a future constraint_solve.py pass building a
real commitment order doesn't have to re-search for it.

**What today's lever actually is.** PR #118 measured that only 357/988
(36.1%) of this puzzle's whole candidate pool are real lexicon words, and
root-caused soft_propagate()'s flat-to-negative ranking result (gold
`יחפניות` fell from rank 2 to rank 14 after scoring) to "most 'agreement' is
noise agreeing with noise," naming "filter the scored pool to lexicon-real
candidates before propagating" as the concrete untried next step. Built
exactly that, scoped as PR #118 itself scoped it (a restriction on which
candidates may LEND support, never on which candidates EXIST — the
never-delete guarantee stays intact) rather than inventing a different
mechanism. See DAILY.md for the build, the measured result (a genuine,
audited negative on the one puzzle this diagnostic has data for), and why.

## 2026-11-14

Before any search, checked `list_pull_requests` (per this file's own step-0
instruction) and found this run's own planned lever — a three-adjacent-word
extension to `substitution_candidates` — already built, in the actual trunk
(#108→#117→#118→#119), since PR #83 (2026-10-10). Research this run went
looking for anything that would make a DIFFERENT lever defensible instead.

**"cryptic crossword candidate generation 2026" / "definition span detection
crossword clue 2026" / "cryptic crossword solver arxiv October November
2026" (general sweep, repeating 2026-08-30's and 2026-11-10's queries with
the current month).** Nothing newer than the same paper family logged
repeatedly since 2026-08-06 (Andrews & Witteveen 2506.04824, Saha et al.
2406.09043, 2407.08824, Efrat et al. 2104.08620/2103.01242). One new
citation this run's search surfaced that none of the prior ~15 research
entries had: **"The WebCrow French Crossword Solver" (arXiv:2311.15626).**
Checked directly, not assumed from the title: WebCrow targets standard
French definitional clues (no wordplay/cipher layer at all), the same
non-cryptic clue type every other crossword-AI system this log has already
dismissed turns out to be. **Transfer: none** — confirms rather than
revises the standing verdict.

**"Berkeley Crossword Solver follow-up belief propagation weighted CSP
2025 2026".** Nothing post-2022 found on the original BCS system itself.
Already fully mined by PR #117/#118 (Dr.Fill's actual weighted-CSP mechanism,
arXiv:1401.4597, read directly and implemented as `soft_propagate()` —
measured negative, see DAILY.md). No further lead this run.

**"תשבץ היגיון פתרון אוטומטי בינה מלאכותית" (direct Hebrew-language search
for an existing Hebrew cryptic-crossword solver).** Repeats 2026-11-09's
query with the same honest-null result: nothing found, aside from background
on the puzzle genre itself (Hamichlol's own description of תשבץ היגיון,
which this project's own README/PLAYBOOK.md already describe more
precisely from direct puzzle analysis).

**Honest read.** Five searches, zero actionable transfers, one new citation
that checked out as another non-cryptic system. This is the same
field-is-saturated conclusion this log has reached on nearly every run since
2026-08-22 — worth stating plainly rather than padding with a sixth search:
the candidate-generation and definition-span problems this project still has
are not going to be solved by finding one more paper. The backlog itself
(see DAILY.md's 2026-11-14 entry) is a bigger lever on throughput right now
than another literature pass.

## 2026-11-15

Checked `list_pull_requests` first (76+ open PRs, #38-#121). Branched from
`daily/2026-11-14-work` (PR #121), the actual trunk tip per #121's own
"checked the PR backlog first" finding, not stale `main` (last solver commit
2026-09-07).

Four targeted searches, each checked against what is already logged here
before accepting a result as new, not just re-run on general terms:

**"crossword constraint satisfaction variable ordering heuristic confidence
gap Cruciform Dr.Fill 2025 2026".** No 2025-2026 material — only the
original Dr.Fill (arXiv 1401.4597, 2014) and Cruciform (arXiv 1611.02360,
2016) papers, both already logged repeatedly since PR #112/#117. One detail
worth confirming directly rather than re-citing from memory, since DAILY.md's
2026-11-12 entry named it as "found reading Cruciform directly, not just its
title" but did not quote the mechanism: Cruciform's own account of Dr.Fill's
variable-selection rule is "pick the variable where the difference between
the best candidate and the second-best candidate is maximized" — exactly a
confidence-gap heuristic, confirmed by this run's own direct read, not
assumed from the paper's abstract. Cruciform also describes Dr.Fill's VALUE
ordering (minimise the cost increase to crossing clues, not just pick the
single best-scoring fill) and Ginsberg's own warning that classic CSP
variable-selection heuristics do not transfer to crosswords — neither of
those two pieces is what today's lever builds (today is variable-selection
only), both are logged here as the next two concrete extensions if this
line is revisited. **Transfer: the one piece not yet built (confidence-gap
ordering) is what today's lever implements; the other two pieces (value
ordering, limited-discrepancy search) remain real, unbuilt next steps.**

**"cryptic crossword clue solving diverse candidate generation 2026
arxiv".** Same paper family logged on every prior run since 2026-08-06
(2506.04824, 2406.09043, 2407.08824) — no 2026 paper on candidate diversity
found. **Transfer: none new**, consistent with roughly fifteen consecutive
research passes on this exact query shape.

**"definition span detection cryptic crossword clue neural 2026".** Same
2021 Decrypting-Cryptic-Crosswords baseline (arXiv 2104.08620) and the
already-logged 2024 reasoning-steps workshop paper — no 2026 definition-span
work found. **Transfer: none new** — `defspan.py`'s own two independent
classifier lines (indicator-density, 2026-08-19; structural, PR #101/#102)
remain this project's only implementations, both already measured.

**"Hebrew morphology NLP root pattern tokenizer 2026".** SPLINTER (ACL
Findings 2025, arXiv 2503.14433) reconfirmed, already logged since
2026-08-27/08-29. One citation checked directly for the first time this run
rather than taken on the strength of its abstract: a 2026 tokenizer study
comparing Turkish and Hebrew verbal-paradigm tokenization reports
AlephBERT tokenizes Hebrew verb forms more atomically than a multilingual
Electra baseline (which lands near chance, F1≈0.333, on capturing binyanim)
— informative about WHY a multilingual tokenizer underperforms on Hebrew,
but it is a tokenizer-quality finding, not a root/pattern GENERATION or
candidate-lookup tool this project could call. **Transfer: none actionable**
— confirms, rather than extends, the standing read that no off-the-shelf
Hebrew morphology resource fills `candidates.py`'s generation gap.

**Conclusion for today's lever.** Nothing new to build FROM the literature,
for at least the fifteenth consecutive run — but today's targeted Dr.Fill/
Cruciform search, read directly rather than re-cited, surfaced a genuinely
concrete, unbuilt INTERNAL next step that DAILY.md's own 2026-11-12 entry
had already flagged and left open: the confidence-gap variable-SELECTION
heuristic, simulated as an actual sequential commit process rather than
measured only as a flat batch re-ranking (which is all `soft_propagate()`
has ever been measured as, across PR #118 and #119). See DAILY.md for what
was built and measured.

## 2026-11-16

Branched from `daily/2026-11-15-work` (PR #122), the trunk tip. Two targeted
searches, each checked against what is already logged here before accepting
a result as new:

**"BM25 tied scores tie-breaking rerank strategy information retrieval".**
Surfaced a genuinely new citation for this project: Lin & Yang, "Repeatability
Corner Cases in Document Ranking: The Impact of Score Ties" (SIGIR 2019,
arXiv:1807.05798) — read directly, not just the abstract. Its finding:
Lucene's default tie-break for equal-BM25-score documents is internal
document ID (effectively insertion/index order), which is non-deterministic
across index rebuilds and gives arbitrary-looking rankings among tied
documents; the paper's own fix is to break ties on a STABLE EXTERNAL key
(an external id, recency, or a secondary score) rather than an index-internal
one. **Transfer: directly on point for the exact gap PR #122's own body
flagged and left unfixed** — `solve_pass.rank_candidates()`'s sort key here
has precisely the same shape the paper diagnoses (candidates promoted to a
shared tier-1 floor by `PRECISION_MECHANISMS`, then Python's *stable* sort
falls back to original list order, which is itself just whichever mechanism
ran first in `generate()` — an internal, accidental key, not a quality
signal). The paper's own prescribed fix (sort on a secondary, meaningful
score) is exactly what today's lever does: carry retrieval's BM25 score
through as a tertiary tie-break key, instead of leaving ties to resolve by
accidental generation order. First time this project has looked outside the
cryptic-crossword-AI literature specifically for a ranking/IR mechanics
citation rather than a crossword-solving one — worth doing again when a
future lever touches ranking/sorting logic rather than candidate generation.

**"cryptic crossword solving AI 2026 candidate generation wordplay
formalization".** Same paper family logged on every prior run since
2026-08-06 (2506.04824 Andrews & Witteveen ICML 2025, 2407.08824,
2104.08620/2103.01242 Cryptonite, 2406.09043, 2403.12094, 241209012) — no
2026 paper found. **Transfer: none new**, the sixteenth-plus consecutive
research pass with nothing new on this exact query shape; see the entries
logged since 2026-08-06 for why this family's own candidate-generation
approach (fine-tuned LLM proposing ~20 candidates, filtered by pattern) does
not drop in here without a compute budget and training data this project
does not have.

**Conclusion for today's lever.** The IR-tie-break paper is the first
clearly NEW, actionable citation in many consecutive runs (contrast the
"nothing new" crossword-AI searches) — not because crossword-solving
research moved, but because this run searched a DIFFERENT, adjacent field
(ranking/retrieval mechanics) for a lever that is itself about ranking
mechanics rather than candidate generation. It independently confirms
(from outside this codebase) that the `rank_candidates()` gap PR #122 found
really is a known failure mode with a known fix, not a one-off quirk of this
file's own sort key. See DAILY.md for what was built and measured.

---

## 2026-11-27 (consolidation run) — modest pass, secondary to today's main task

Kept to ~20 minutes per the task brief (today's primary deliverable was the PR-backlog
consolidation + combined recall@N measurement, not research).

**"2026 cryptic crossword solver AI candidate generation definition span detection".**
No 2026-dated paper found. Returns the same family logged on every run since
2026-08-06: [Proving that Cryptic Crossword Clue Answers are Correct](https://arxiv.org/html/2407.08824v1)
(2024, wordplay-as-executable-proof, the direct ancestor of this project's own
`prove.py` design), [A Reasoning-Based Approach to Cryptic Crossword Clue Solving](https://arxiv.org/html/2506.04824v1)
(2025, Andrews & Witteveen — candidate generator (fine-tuned Gemma2-9B) -> definition/
wordplay annotation -> Python formalisation -> verify; this IS the architecture
`candidates.py`+`prove.py` already mirrors, minus the fine-tuned generator this project
cannot afford to train), and [What Makes Cryptic Crosswords Challenging for LLMs?](https://arxiv.org/html/2412.09012v2)
(2024/2025, baselines: rule-based 8.6%, fine-tuned T5-Large 7.6% on Cryptonite — i.e.
even purpose-built systems on ENGLISH cryptics, the easier-studied genre, sit in the
same single-digit recall band this project's own `candidates.py recall` measures on
Hebrew). **Transfer: none new** — eighteenth-plus consecutive pass finding nothing dated
2026 on this exact query, and the one architectural idea worth noting (definition-span
annotation via a model fine-tuned to output BOTH a candidate and its def/wordplay split)
was already tried here in spirit, independently, as `defspan.py`'s indicator-density
classifier (struck 2026-08-19, 1/5 agreement) and its structural successor (PR #101/
#102, also weak) — the English literature's version needs a fine-tuned LLM this project
doesn't have the data or compute to build, so it does not transfer as a buildable-today
lever, consistent with every prior pass's same conclusion.

**"2026 Hebrew NLP morphology crossword wordplay lexicon".** No crossword-specific
Hebrew NLP work found (expected — this is a very narrow intersection). Two genuinely
new-to-this-project 2026 citations surfaced, neither crossword-related: a February 2026
arXiv paper on Turkish/Hebrew verbal-paradigm morphology and tokenization
(arxiv.org/abs/2602.05648), and a 2026 Hebrew coreference benchmark for morphologically
complex text (Greenfeld & Tsarfaty). **Transfer judgment, honest**: neither addresses
this project's actual bottleneck. The tokenization paper is about subword segmentation
for language MODELS (how a transformer's tokenizer splits Hebrew text), not about
enumerating a word's own inflected/prefixed SURFACE FORMS the way `lexicon.py`'s
hwdb/private_defs tiers and `homograph_candidates`' `HOMO_PREFIXES` destemmer already
do by hand — a different problem wearing similar vocabulary. The coreference benchmark
is for a different task entirely (resolving which mentions refer to the same entity
across a text), with no applicability to single-clue wordplay. **Net: no new lever
candidate this run** — consistent with every Hebrew-NLP search this project has run
since 2026-08-06; see DAILY.md's "Things already tried" and the standing read that most
crossword-AI work targets non-cryptic (NYT-style) puzzles and does not transfer to this
setter's device-heavy, culture-reference-heavy style, and most Hebrew-NLP work targets
general text processing, not the specific surface-form-enumeration problem this
project's own lexicon-coverage diagnostics (2026-09-15/16/19/20/21) already found to be
a bigger ceiling than any single wordplay mechanism.

**Conclusion for today.** No new buildable-today lever found in either search; today's
actual lever was the PR-backlog consolidation (see DAILY.md), not research-driven. The
three convergent findings from PR #128 (device census), PR #131 (combined-pool
measurement), and today's own full-union measurement remain the strongest evidence this
project currently has for where the next lever should come from (definition-fit, queue
item 9) — and that evidence is internal (this project's own data), not literature-driven,
matching the pattern the last several research passes have already found: this setter's
specific gap does not currently have a published, transferable fix.
## 2026-11-28

First solver-focused run since 2026-08-31 (the repo's intervening history is the public
site/SEO work tracked in DAILY.md's later entries, a separate concern — this run returns
to the solver lever queue). Bootstrap ran clean (52/52 puzzles via 14across, no bot-check
wall today); fully transcribed and grid-validated 2026-05-29 (28/28 enum sums match,
0 mismatches) as this run's dev puzzle, confirming the mechanical-only baseline
(3.6%, 1/28) exactly reproduces every prior independent transcription of this same
puzzle (2026-08-06/08-20/08-24/08-28/08-30) — a strong cross-check that today's redo is
correct before any lever work started.

**Search: "cryptic crossword solver definition span detection 2026" / "LLM cryptic
crossword wordplay formalization verification 2026".** Surfaced one genuinely new,
directly on-topic result: **Chatterjee, "Darmok: Championship Cryptic Crossword Solving
via Constraint Tightening and Resilient Orchestration"** (arXiv:2611.13557, Nov 2026) —
the first system to beat the human field at the Times Crossword Championship (30/30 on
the live Final, 3m13s ahead of the human champion; 99.84% clue accuracy / 95.3% perfect
grids across a 43-day frozen daily-production epoch). Full PDF fetched and read (not just
the abstract). Three findings transfer-checked against this project:

1. **Crossing letters produce a steep, measured accuracy jump: "+33 to +50 percentage-
   point solve-rate jump at >=3 known [crossing] letters"** (Section 1.4, their item (a)).
   This is the single most actionable finding for this project's stated priority
   (candidate generation) — and exposes a real gap: `solver/candidates.py`'s own
   `recall_eval()` (the diagnostic every prior candidate-generation lever has been judged
   by, including every number in DAILY.md's state table) **has never once passed a
   `pattern` argument to `generate()`** — it always measures recall at ZERO known crossing
   letters, the single hardest case, even though `pattern_candidates()` and the `pattern=`
   plumbing through `generate()`/`solve_pass.py`/`sweep.py` have existed since 2026-08-06.
   Six candidate-generation sub-levers (mechanical, substitution, homograph,
   culture_category, retrieval) have all been judged ONLY in this blind regime. **Transfer:
   direct and immediate** — this is today's lever (see DAILY.md): measure recall@N
   conditioned on the number of crossing letters a perfect sweep would supply, which no
   prior run has done, using the newly re-transcribed 2026-05-29 puzzle's real grid.

2. **A published symbolic/code-based wordplay verifier — the same lineage this project's
   own `prove.py` PROOF GATE is explicitly modeled on ("formalise wordplay as code, verify
   by execution", citing the Andrews & Witteveen line of work) — is reported to solve
   HALF as many clues as a zero-cost frequency baseline: "14.0% vs 28.0%" on a 200-clue
   validation script, i.e. "without its candidate-frequency fallback, a published
   symbolic-LLM wordplay verifier solves half as many clues as a zero-cost
   candidate-frequency baseline" (Section 1.4, item 2). This is an uncomfortable,
   worth-flagging tension: it suggests that for ENGLISH cryptics solved by LLM proposal +
   symbolic verification, naive self-consistency (take the most frequent answer across
   samples) beats formal verification alone. **Transfer: real but not actionable today,
   and not a clean match for this project.** This project's own "Things already tried"
   list already found majority-vote consensus is NOT a clean win here ("reverses sign with
   run quality — helps weak runs, hurts strong ones") — a different, not-yet-reconciled
   result on a related question, in a different architecture (this project's proof gate
   checks a MECHANICALLY GENERATED candidate list, not an LLM's own free-form proposal, so
   the failure mode Darmok diagnoses — a verifier with nothing good to check because the
   proposer only offered one weak candidate — is closer to what today's lever addresses
   than to a reason to drop the proof gate). Flagging for a future lever: whether
   `solve_pass.py`'s ranking should also weight candidate-frequency/agreement across
   independent generation passes, not just proof-gate pass/fail — out of scope for today's
   one-lever budget.

3. **Prompt scaffolding (chain-of-thought field ordering, self-revision, decomposition
   fields) measured ZERO detectable accuracy benefit over native extended thinking on
   frontier models**, and standalone frontier LLMs now solve whole British cryptic grids
   at 97-100% in one shot. **Transfer: none** — this project does not solve via one-shot
   frontier-LLM prompting at all (it is a lexicon/mechanism/proof-gate pipeline), and the
   English-cryptic saturation these numbers reflect is itself evidence AGAINST
   transferring blind "scale up the LLM prompt" advice to a much lower-resource Hebrew
   setter with no comparable training-data saturation.

**Search: "Hebrew morphology NLP word segmentation 2026 crossword".** Found nothing
connecting Hebrew morphology to crosswords (unsurprising — this is a niche this project
appears to be alone in). Background-only hits: DictaBERT (arXiv:2308.16687, prefix
segmentation + morphological tagging) and a 2024 joint segmentation+parsing paper
(arXiv:2402.02564) noting segmentation errors propagate when done separately from
parsing. **Transfer: none actionable today** — this project's lexicon is already a flat
wordlist with hspell-derived final-letter folding, not a morphological parser, and
nothing found here argues for changing that; worth a second look only if a future lever
specifically targets prefix-stripping (ו/ב/ל/מ/ש/ה/כ) for homograph/pattern matching,
which `solver/homographs.py` already handles by hand per SOLVE_PROTOCOL.md.

**Conclusion and today's lever.** Finding (1) above is the one with a clean, immediate,
measurable action available today: it exposes that this project's own primary diagnostic
has only ever tested the hardest case (zero crossing letters) and never the case a real
sweep-based solve actually reaches. Today's lever (see DAILY.md) extends
`candidates.py`'s recall diagnostic to build an ORACLE crossing pattern per clue (from
the OTHER clues' gold answers via the grid's own checked-cell topology) and measures
recall@N bucketed by how many crossing letters the puzzle's own grid structure supplies,
replicating Darmok's bucketing methodology in this project's very different
(non-LLM, mechanical-lexicon) architecture.

## 2026-11-29

Short, targeted search before implementing 2026-11-28's own named next step (split a
multi-part crossing pattern at the enum boundary and match each segment against the
lexicon separately): **"crossword constraint satisfaction candidate pruning cryptic
clue segment lexicon lookup 2026"** (WebSearch, standard mode). No 2026-specific work on
this exact combination turned up. Background-only hits, all either already known to this
project or non-transferable:
- Proverb (2002) and Dr. Fill's candidate-database-then-CSP architecture — already the
  acknowledged inspiration for PLAN_V2.md item A (global constraint optimization), not
  new information.
- A 2021 cryptic-clue paper (arXiv:2104.08620) tries a reverse-dictionary WordNet lookup
  on the clue's first/last words, filtered by length — the closest match to today's
  "segment lookup" idea, but it is a whole-CLUE-text lookup (a definition-span guess),
  not a crossing-PATTERN lookup; this project's own `pattern_segment_candidates()` (see
  DAILY.md) needs real crossing letters to work at all, which this baseline does not use
  or need. Different mechanism, not a transferable technique.
- A 2025 Wordle CSP paper (arXiv:2510.02855) reports constraint propagation shrinking the
  candidate space 94.7% after initial guesses — directionally consistent with today's own
  finding (a crossing-constrained lexicon lookup vastly outperforms a blind one, 3.6% ->
  32-36% recall@N on the oracle ceiling) but for Wordle's fixed 5-letter single-word
  puzzle, not a multi-part cryptic answer; no technique transfers beyond the general
  intuition both projects already independently confirm on their own data.

**Transfer: none actionable beyond what 2026-11-28 already found.** No external source
describes segmenting a crossing PATTERN (as opposed to a clue's text or a definition) at
enum boundaries for cryptic candidate generation — today's `pattern_segment_candidates()`
appears to be this project's own idea, derived from its own oracle measurement rather
than literature, consistent with the standing finding across many prior research passes
that this setter's specific gaps are not covered by published, transferable work.
## 2026-11-30

Targeted search before wiring 2026-11-29's own disclosed next step (the oracle-measured
`pattern_segment_candidates()` gain was never wired into a LIVE re-crack pass, only an
offline full-crossing diagnostic): **"crossword cryptic solver candidate ranking
combinatorial pruning lexicon frequency score 2026"** (WebSearch, standard mode). Mostly
background already known to this project (arXiv:2406.09043 "Language Models are
Crossword Solvers", arXiv:2506.04824/2412.09012 LLM cryptic-clue work, Cryptonite
baselines) — none 2026-dated, none addressing this specific problem. One hit worth
recording:
- A WordNet-based rule system (background hit, pre-2024, surfaced via the Cryptonite/
  arXiv:2104.08620 lineage already noted 2026-11-29) ranks a large raw candidate set by
  (1) character-level multiset overlap with the REST of the clue, (2) bigram overlap via
  modified Levenshtein distance, (3) insertion order — i.e. it does not try to shrink a
  combinatorial candidate pool by constraint alone, it generates broadly then SCORES
  before truncating. Potentially transferable, not attempted today (see below for why).

**Why this search, and what it answers.** Wiring `pattern_segment_candidates()` into
`solver/sweep.py` (today's implementation, below) immediately exposed a problem the
offline oracle diagnostic never could, because that diagnostic only checks set
MEMBERSHIP (is gold anywhere in the pool?) and never asks whether the pool is SHORT
enough to be useful. `sweep.py`'s own "lead" field predates this lever by three months
(2026-08-08) and was deliberately designed to show only 1-5 lexicon fits, on the
reasoning that a short list is what makes a lead worth a human's attention. Measured on
2026-05-29 (see DAILY.md): wherever `pattern_segment_candidates()` fires at all on a
real (oracle-crossing) slot, its raw output is 43-200 candidates, not 1-5 — ten to forty
times over the existing threshold's ceiling, EVERY time it fires, not occasionally. The
WordNet ranking approach above is the one piece of literature that addresses exactly
this shape of problem (score first, truncate second, rather than hope the raw pool is
already short) — but its signal (surface-text character/bigram overlap with the clue)
is designed for a non-cryptic reverse-dictionary lookup, not a crossing-pattern lookup
with no clue-text role at all in `pattern_segment_candidates()`'s own search; porting it
here would need inventing a NEW scoring signal (e.g. per-segment lexicon-tier/corpus-
frequency, or `retrieve_defs.score_answer()` against the clue text, re-applied post hoc
to a pool that was never retrieval-shaped to begin with), not a drop-in transfer.
**Judged out of scope for today's single lever**: ranking the pool is a different,
non-trivial sub-problem from wiring the generator into the live tool at all, and
conflating the two would mean neither gets a clean, attributable measurement. Recorded
here as the concrete next step (see DAILY.md's queue) rather than attempted today.

## 2026-12-01

Picking up yesterday's own disclosed next step directly ("rank before capping" — the
exact phrase the 2026-11-30 entry above landed on). Two searches (WebSearch, standard
mode): **"crossword solver candidate ranking pruning ambiguous answer pool 2026"** and
**"cryptic crossword solver wordplay candidate scoring frequency prior language model
2025 2026"**.

- **Cruciform (arXiv:1611.02360)** — background already known to this project by name
  (Berkeley-lineage work), but re-read today specifically for its VARIABLE SELECTION
  heuristic, not its QA model: it picks which clue to fill next by the MARGIN between
  its best-scored candidate and the runner-up, not by raw candidate count or presence
  alone. This is a genuinely different idea from what today's lever implements (which
  ranks WITHIN one slot's pool, never compares across slots) and not attempted today —
  but it is a real, concrete candidate for `solver/sweep.py`'s own worklist ORDERING
  (today's `sweep_once()` still sorts purely by `-crossings`; a slot whose top lead
  beats its runner-up by a wide score margin is plausibly a better re-crack target than
  one with more crossings but five tied-priority leads). Recorded as a next step, not
  built — it changes which slot the agent looks at first, not the correctness of any
  one lead, so it would need its own attributable measurement.
- **Dr.Fill / WebCrow (same search, background)** — WebCrow's own documented regret is
  pruning too aggressively by category and shrinking the candidate list it needed;
  directionally this project's existing caution (never promote a lead to committed,
  `prove.py` gate on every commit regardless of rank) already avoids that specific
  failure mode structurally, not just by convention.
- **"Proving that Cryptic Crossword Clue Answers are Correct" (Andrews & Witteveen,
  ICML 2025, arXiv:2407.08824)** — resurfaced by the second search; not new to this
  project's reasoning (SOLVE_PROTOCOL.md's PROOF GATE already cites "formalise wordplay
  as code, verify by execution" as its own adapted lineage) but worth re-confirming
  directly: that paper's verifier ranks candidates by whether a generated proof program
  EXECUTES successfully, not by any frequency/corpus prior — i.e. published cryptic-
  solver work in this exact space treats ranking and proof-verification as the SAME
  step (a candidate that doesn't verify isn't ranked at all), whereas this project keeps
  them deliberately separate (`sweep.py`'s lead field is pre-proof-gate triage, never
  itself a commit). No change indicated; recorded because it is a direct hit on the
  proof-gate design this project already uses, worth knowing it is still the current
  published approach on this exact task a year on.
- No 2026-dated hit on frequency-prior candidate scoring specifically; the field still
  appears to center on LLM zero-shot solving (Saha et al., NAACL 2025, arXiv:2412.09012)
  rather than classical ranked-candidate-pool techniques, consistent with every prior
  research pass's own finding that most published crossword-AI work does not target
  this project's wordplay-formalisation-first design.

**Transfer: the per-segment lexicon-tier scoring signal already judged the right shape
yesterday is what got built today (see DAILY.md) — plain priority-tier ranking, no new
external technique needed for that part.** Cruciform's margin-based slot ORDERING is the
one new, concrete, not-yet-attempted idea this pass surfaced; it is a worklist-ordering
change, not a candidate-ranking one, so it is queued separately rather than folded into
today's lever.

## 2026-12-02

Today's lever (margin-based worklist ordering in `solver/sweep.py`, see DAILY.md) is a
direct implementation of yesterday's own disclosed find (Cruciform's score-gap slot
selection), so today's search targeted the one open question that left: is margin-based
selection still the best-supported idea, or has anything since superseded it? Two
searches (WebSearch, standard mode): **"crossword solver variable ordering heuristic
constraint satisfaction 2026"** and **"cryptic crossword solver AI wordplay candidate
generation December 2026"**.

- No 2026-dated material either search. The crossword/CSP search resurfaced the same
  Dr.Fill lineage (arXiv:1401.4597) this project already cites, plus the CLASSICAL CSP
  framing neither this project's RESEARCH.md nor the 2026-12-01 entry had explicitly
  named: **minimum remaining values (MRV)** — pick the variable with the fewest legal
  values left — is the textbook baseline variable-ordering heuristic (Berkeley CS188),
  and **dom/wdeg**, a dynamic variant that upweights constraints which caused a recent
  domain wipeout, is the standard way real CSP solvers extend it. This situates today's
  lever honestly: `lead_margin()`'s SCORE GAP is a SOFT, scored cousin of MRV (a slot
  with one decisive candidate behaves like a near-singleton domain) rather than a novel
  technique — recorded so a future pass doesn't re-discover MRV as if it were new, and
  because dom/wdeg (reweighting by what recently failed) is a genuinely different idea
  from anything this project has tried: a candidate NEXT lever, not attempted today
  (this project's worklist has no notion of a slot that "recently failed" to re-crack —
  `sweep.py` has no memory across runs).
- The cryptic-crossword-specific search resurfaced only papers this project's RESEARCH.md
  already has dated entries for (Andrews & Witteveen 2025/2024, arXiv:2506.04824 and
  2407.08824; Saha et al. NAACL 2025, arXiv:2412.09012; Kejriwal/Shen T5-Large baseline,
  arXiv:2406.09043) — no new citation.

**Transfer: confirms today's lever (see DAILY.md) rather than redirecting it** — margin-
based ordering is a legitimate, now-explicitly-CSP-grounded idea, not a dead end to
avoid. The one new, concrete, not-yet-attempted idea this pass surfaced is dom/wdeg-style
REWEIGHTING by recent re-crack failure, which needs `sweep.py` to track outcomes across
calls (state it does not currently keep) — queued as a future lever, not built today.

## 2026-12-04

Today's actual work turned into a measurement-integrity fix (see DAILY.md), so the
research pass targeted the two open questions that raised: is there newer work on
cryptic-solver evaluation contamination, and does anything supersede the dom/wdeg lead
2026-12-02 flagged? Two searches (WebSearch, standard mode): **"cryptic crossword solver
held-out leakage candidate generation 2026"** and **"constraint satisfaction variable
ordering heuristic crossword solver 2026"**.

- No 2026-dated material in either search. The leakage search's closest hit is the
  known Cryptonite-benchmark contamination concern (Efrat et al.'s dataset, flagged by
  later work building on it) — a dataset-overlap-with-training-data concern, not the
  SPECIFIC failure mode this run found (a solver's own TOOLING re-deriving a leaked
  answer at solve time, which is this project's own 2026-07-21/2026-08-23 "the tool
  handed it the answer" lesson, not a literature-documented pattern as far as this
  search found). Two other hits are already-cited work this project's RESEARCH.md has
  dated entries for (Saha et al., Andrews & Witteveen). One new-to-this-project
  citation: Deits (2022)'s rule-based clue solver, cited only as a comparison baseline
  (8.6% on Cryptonite, vs T5-Large fine-tuned's 7.6%) — not independently chased further,
  since both numbers describe a from-scratch English system on a different benchmark and
  neither bears on a held-out-protection question.
- The CSP search reproduced 2026-12-02's own findings exactly (Dr.Fill arXiv:1401.4597,
  MRV, dom/wdeg) plus one item neither prior pass had surfaced by name: a 2025 preprint
  (consystlab.unl.edu, Schoenbeck) describing dom/wdeg as "known to be most effective in
  practice" but "reported to degenerate on some CSP instances" — a caveat worth noting
  given 2026-12-02 already queued dom/wdeg as this project's own next worklist-ordering
  lever; a degeneration failure mode is exactly the kind of thing to check for once that
  lever is actually built, not before.

**Transfer: neither search changes today's finding or its priority.** The held-out leak
this run found and fixed (`solver/sweep.py`'s `oracle_worklist_eval()`, see DAILY.md) is
homegrown — a gap in how `lexicon.held_out_answers()` recognizes a puzzle date as
dev/eval, not a documented pattern from the literature — so the fix is necessarily
project-specific tooling discipline, not an imported technique. The practical
consequence for the lever queue: once this run's own `oracle_worklist_eval()` is used
WITH its held-out protection, correct-lead rate collapsed from the previously-reported
4-5/28 to 0/28 on two independent puzzles (same log entry) — which reopens, rather than
closes, the question dom/wdeg was meant to refine. Reweighting which ALREADY-DECISIVE
slot to look at first is moot if zero slots are decisively correct in the first place;
the honest next lever is candidate generation / lexicon coverage for the FINAL unsolved
slot under full-crossing information, not further worklist-ordering refinement, until a
puzzle is found where oracle-crossing top-hit is non-zero under proper held-out
protection.

## 2026-12-05 — closing 2026-12-04's own leak finding at its root, not just its one caller

Today's assigned task (continuing `daily/2026-12-04-work`, PR #140) was to generalize
yesterday's held-out leak finding: `sweep.py`'s `oracle_worklist_eval()` patched the
symptom LOCALLY (strips the puzzle under test's own gold answers out of the `lex()` view
for the call), but 2026-12-04's own prose already named the actual root cause as "a blind
spot in every caller" of `lexicon.held_out_answers()` / `retrieve_defs.held_out()` /
`substitutions.held_out()` — all three decide "is this date dev/eval?" only by scanning
`data/dataset/clues.jsonl`, which has zero rows for any puzzle before it is transcribed.
Measured directly before touching code (real bootstrapped data, zero transcription done
this run — see DAILY.md): `lexicon.held_out_answers()` blocked **0 of 279** real gold
answers across the 10 puzzles that should be held out, because `data/dataset/clues.jsonl`
did not exist. Same 0/279 for `retrieve_defs.held_out()` and `substitutions.held_out()`.
`substitutions.mine()` on the real, unconditional 2,575-explanation corpus mined **671**
substitution pairs with dev/eval explanations fully exposed, vs **547** once correctly
excluded — 124 pairs (18%) were mined partly or wholly from clues a real held-out eval
must never have seen.

Three searches (WebSearch, standard mode), continuing this project's running literature
thread rather than starting a new one:

- **"cryptic crossword solver AI candidate generation 2026"** — no 2026-dated material;
  reproduces citations this file already has dated entries for (Andrews & Witteveen
  2506.04824, Saha et al. 2406.09043, Efrat et al.'s Cryptonite, Sadallah et al.
  2412.09012). Nothing new, confirmed by checking each title against this file's own
  history rather than assumed from the search snippet.
- **"definition span detection cryptic clue NLP arxiv"** — same outcome: Rozner, Potts &
  Mahowald (2104.08620, "Decrypting Cryptic Crosswords") is this project's own
  already-cited source for the definition/wordplay split task; no new paper treats
  definition-span identification as a standalone task with a transferable method beyond
  what `defspan.py`'s already-tried (and already-killed, see DAILY.md "already tried")
  indicator-density approach covers.
- **"Hebrew NLP morphology dataset leakage held-out train test split best practices
  2026"** — the one search worth citing for ITS OWN SAKE rather than as a null result.
  A 2026 Hebrew coreference paper, **Beyond Word Boundaries: A Hebrew Coreference
  Benchmark and an Evaluation Protocol for Morphologically Complex Text** (arXiv
  2604.17108), reports that the standard Hebrew UD split put sentences from the SAME
  DOCUMENT into different partitions, which contaminated evaluation; their fix was to
  move every document that spans partitions into train rather than split within it.
  Structurally this is the SAME bug class as today's fix, one level up: both are a
  held-out boundary drawn at the wrong granularity (a sentence/row, when the thing that
  actually must not leak is the document/puzzle it belongs to). It does not hand this
  project a new technique — `lexicon.py`'s by-date expansion already drew the boundary
  at the puzzle level back in 2026-08-21 (queue item 7) — but it is independent outside
  confirmation that "split at the row level, not the parent-document level" is a known,
  recurring failure mode in Hebrew NLP data engineering specifically, not a hazard
  unique to this project's own pipeline. Also surfaced: NEMO's Hebrew NER corpus and the
  Amram et al. Hebrew sentiment corpus both separately report removing cross-split
  duplicate rows (arXiv 2104.04052, 2510.21372) — the same family of fix, confirming the
  pattern recurs across at least three independent Hebrew corpora, not one.

**Transfer: no technique from today's searches was buildable here** — today's fix was
root-cause engineering on this project's own three-times-duplicated held-out function,
not an imported method. The Hebrew-coreference citation is useful as corroboration (this
project's granularity bug is a documented, recurring class, not a one-off), and as a
caution for any FUTURE held-out boundary this project draws: check it is anchored to the
puzzle DATE (the actual unit that must not leak), never to a row in a derived file whose
existence depends on a side process (transcription) that the boundary itself must not
depend on.

## 2026-12-06: temporal-split drift (benchmark reuse as the corpus grows) — confirms the pattern, no importable fix
Three WebSearch passes.

1. **"temporal leakage benchmark drift evaluation split growing over time machine
   learning"** — a genuinely useful hit even though none of it is about crosswords.
   "Which Leakage Types Matter?" (arXiv 2604.04199, a 2,047-benchmark-dataset survey)
   and TabReD (2406.19380) both document the exact shape of today's lever: a
   time-ordered split computed once and then reused does not stay correct as the
   underlying timeline grows past it — TabReD explicitly recommends reporting
   performance across several expanding cutoffs so drift is visible rather than frozen
   at whatever the split looked like when it was drawn, which is precisely the
   "freeze and union, never recompute away protection" design shipped today, arrived at
   independently by reasoning about this project's own `by_date_dir` ranking rather than
   from this paper. Transfer: corroboration of the failure class, not a new technique —
   these papers are about recommender/tabular temporal splits, not puzzle-answer leakage,
   and their proposed fix (rolling-origin evaluation, reporting a drift curve) solves a
   different problem (measuring HOW MUCH a model degrades over time) than this project's
   (making sure a benchmark date's gold answer can never silently re-enter the trainable
   corpus). Cited for the corroboration, not imported.
2. **"cryptic crossword clue solving candidate generation definition span 2026"** —
   reproduced only already-cited work (Andrews & Witteveen 2506.04824's LLM-candidates-
   plus-Python-formalisation pipeline, 2412.09012's definition-span framing). No new
   technique surfaced. Not transferable beyond what DAILY.md's queue item 9 already
   extracted from these same two papers.
3. **"Hebrew morphology lexicon coverage crossword solver NLP 2026"** — reproduced the
   2006-07 HAMSAH/Haifa-lexicon papers already cited in this file (see the earlier
   "Hebrew NLP lexicon-coverage search" entry) plus a 2024 ACL Findings lexicon-FREE
   parsing paper (predicting whole tokens instead of relying on an external lexicon) —
   interesting for queue item 10's standing lexicon-coverage gap in the abstract, but it
   trades a coverage problem for a different one (no segmentation/analysis at all without
   a trained model this project has no path to train or fetch), so not a concrete next
   step either. No 2026-dated Hebrew-crossword-specific work exists in searchable form.

**Transfer: today's lever (pinning the held-out date split) was root-cause engineering
on this project's own `heldout.py`, not an imported method** — the literature search's
value here is entirely corroborative: two independent fields (recommender/tabular ML,
and — per 2026-12-05's own entry — Hebrew NLP corpus construction) both document the
same underlying lesson, that a held-out boundary computed once from "the newest N right
now" rots silently as the timeline it's drawn from keeps growing, and the fix is to pin
what was once decided rather than keep re-deriving it live. No paper above hands this
project a ready-made mechanism for the actual candidate-generation or definition-fit
bottlenecks (queue items 1 and 9) that remain this project's real open problems.

## 2026-12-08

Three WebSearch passes: (1) "cryptic crossword solver candidate ranking definition fit
LLM 2026", (2) "Hebrew morphology NLP crossword wordplay segmentation research 2025
2026", (3) a follow-up extended search on the one genuinely new hit from (1).

1. **Darmok: Championship Cryptic Crossword Solving via Constraint Tightening and
   Resilient Orchestration** ([arXiv:2611.13557](https://arxiv.org/abs/2611.13557),
   Chatterjee, submitted November 2026) — genuinely new, not previously cited in this
   file (checked directly: zero hits for "Darmok" or "2611.13557" before today).
   Claims error-free solving of all seven puzzles at the 55th Times Crossword
   Championship, faster than every human competitor, plus 99.17% accuracy across 3,876
   daily campaign clues. Method (from search snippets, full paper not fetched): cross-
   checks clues across three independent models in rounds, uses verified CROSSING
   LETTERS to unlock harder clues once confirmed, and a whole-puzzle model plus
   dictionary lookups fills remaining gaps without overwriting confirmed words. One
   concrete, actionable-sounding number: without its candidate-frequency fallback, a
   published symbolic wordplay verifier solves HALF as many clues as a zero-cost
   candidate-frequency baseline on its own 200-clue validation set (14.0% vs 28.0%) —
   i.e. for RANKING among already-generated candidates, how often independent rounds
   agree on an answer can outperform a sophisticated symbolic proof check.
   **Transfer: mostly no, for two reasons.** First, the headline mechanism (multi-round
   cross-checking, crossing-letter propagation to unlock harder clues, a final
   dictionary-lookup pass) is not new to this project under a different name: `sweep.py`
   (re-crack worklist ordering, 2026-08-09 onward through 2026-12-02's margin-based
   ordering), the N-run consensus experiments (PLAN_V2 v4/v5, "majority-vote consensus:
   reverses sign with run quality"), and the proof gate itself are this project's own
   versions of the same ideas, already measured here with mixed (not uniformly positive)
   results on this specific setter — Darmok's English-cryptic, standard-device,
   large-corpus setting is a much easier environment (the paper's own baseline numbers
   are from Times/daily puzzles, not a setter reputedly among the hardest in its
   language). Second, it is English-only with no claimed Hebrew or RTL handling, and its
   verifier/corpus infrastructure (a "published symbolic-LLM wordplay verifier" the
   paper compares against) has no Hebrew equivalent to port. The one piece worth keeping
   in mind for a FUTURE lever, not acted on today: the candidate-frequency-beats-
   verifier finding is a data point against this project's current precision-first,
   proof-gate-only commit policy for the specific sub-case of RANKING a pool of already-
   generated candidates — but this project's own "majority-vote consensus" lesson
   (PLAN_V2: "reverses sign with run quality — helps weak runs, hurts strong ones") is a
   direct Hebrew-setting counter-data-point already on file, so this is corroboration of
   an open question, not a resolved import.
2. Hebrew NLP search surfaced only previously-known general-purpose work, none new and
   none crossword/wordplay-specific: AlephBERT (2104.04052), DictaBERT (2308.16687,
   prefix segmentation/morphological tagging), a 2024 Hebrew homograph-disambiguation
   study using contextual embeddings (2405.07099 — notes embeddings do well on
   segmentation/morphosyntax but worse on pure word-sense ambiguity, which is exactly
   the shape of this setter's homograph device, but offers no off-the-shelf tool, only a
   challenge-set methodology), a 2024 ACL Findings whole-token parser avoiding
   pipelined segmentation errors, and the standing "What's Wrong with Hebrew NLP?"
   position paper (1908.05453). No work combining Hebrew morphology with crossword or
   cryptic-wordplay segmentation exists in searchable form as of today — consistent
   with every prior research pass in this file. **Transfer: none actionable today.**

**Net: one genuinely new citation (Darmok), judged mostly non-transferable for the
reasons above — its closest actionable idea (frequency-over-verifier ranking) is not a
clean import but a data point on one side of a question this project's own consensus
experiments already left open from the other side. No lever was built from today's
research; today's lever (below) is a data/measurement action, not derived from the
literature.**

## 2026-12-09

Three fresh searches (general cryptic-LLM/candidate-generation, Hebrew morphology/
wordplay-segmentation, and a dated sweep for November-2026 crossword-CSP work),
deliberately checking for anything newer than PR #144's 2026-12-08 pass rather than
re-running its exact queries.

**"cryptic crossword solving LLM 2026 definition span wordplay arxiv"** surfaced only
the same standing citation family this file has logged on every pass since 2026-08-06:
2403.12094 ("Are LLMs Good Cryptic Crossword Solvers?"), 2412.09012 ("What Makes Cryptic
Crosswords Challenging for LLMs?"), 2506.04824 (Andrews & Witteveen, ICML 2025,
candidate-then-verify), 2407.08824 (the proof-of-correctness paper this project's own
`prove.py` already implements the Hebrew analogue of). Checked directly (grep on
RESEARCH.md) rather than assumed: all four are already cited, several explicitly marked
"re-logging" in prior entries — this is now the project's single most repeatedly
rediscovered finding, which is itself informative: the field's visible cryptic-solving
literature has not moved since this project started mining it.

**"Hebrew morphology crossword solver NLP 2026 wordplay segmentation"** surfaced only
the same standing Hebrew-NLP set (DictaBERT 2308.16687, the 2024 ACL Findings whole-
token parser, the 2024 homograph-disambiguation challenge set 2405.07099, "What's Wrong
with Hebrew NLP?" 1908.05453) — no work combining Hebrew morphology with crossword or
cryptic wordplay exists in searchable form, exactly as every prior pass here has found.
**Transfer: none, as established repeatedly.**

**"arxiv November 2026 crossword solving candidate generation constraint satisfaction"**
(extended search, explicitly dated) surfaced only pre-2024 foundational work already on
file (Berkeley Crossword Solver, Dr.Fill, Cruciform, "Down and Across") — no paper from
the stated window turned up at all, i.e. the search engine itself found nothing newer to
return, not merely nothing relevant. This is weak evidence (search-engine recency bias
against very fresh preprints is a known confound) but consistent with PR #144's own
finding that even a deliberately dated query for recent work (which caught "Darmok" the
day before) is now coming up empty session over session.

**Net: no new citation today, and no lever follows from research** — the honest read
after 10+ consecutive passes (2026-08-06 through today) finding the same ~8-paper family
is that this project has now exhausted the public literature's relevance to this specific
setting (a single very-hard Hebrew cryptic setter, ~1,450 own clues) more thoroughly than
the setting itself has been exhausted; further research passes should budget less effort
unless a genuinely new query angle presents itself, and say so rather than re-running the
same searches to fill the "research" step pro forma.

## 2026-12-10

Three targeted searches, deliberately angled at `embed_fit.py`'s own standing gap
(queue item 9's own 2026-10-29 finding: raw AlephBERT mean-pooled cosine similarity
regressed MRR by tracking surface/subword overlap rather than meaning) rather than a
blind re-run of the standing general query.

**"cryptic crossword solving LLM candidate generation definition fit reranking 2026"**
surfaced the same standing family (2406.09043, 2506.04824, 2407.08824) plus **Darmok**
(2611.13557, already logged 2026-12-08) — no new citation on the solving side.

**"Hebrew sentence embedding model crossword wordplay semantic similarity 2026"** —
this is the one genuinely new angle: a prior pass never checked whether a Hebrew model
actually FINE-TUNED for sentence-level similarity (as opposed to `embed_fit.py`'s raw
mean-pooled `biu-nlp/alephbert-base`, whose own docstring already names anisotropy —
"a narrow cosine band regardless of relatedness" — as the likely cause of 2026-10-29's
regression) would behave differently. Found and CHECKED DIRECTLY, not left as a hunch:
`imvladikon/sentence-transformers-alephbert` (223k HF downloads, tagged
`sentence-similarity`/`sentence-transformers`, trained per its model card on Hebrew
sentence-pair similarity). Installed `sentence-transformers` and ran it on the EXACT
two test cases this project already has numbers for: `embed_fit.py`'s own selftest pair
(clue "מי שרה בבוקר" vs. candidates שרה/שולחן) and 2026-10-29's own regression example
(clue "פוחזות אלו צורכות דוקא פחות יין" vs. gold יחפניות / the outranking real word
חיפאיות). **Result: numerically IDENTICAL cosine scores to raw mean-pooled AlephBERT in
both cases** (שרה/שולחן: 0.611/0.355, matching `embed_fit.py selftest`'s own printed
values exactly; יחפניות/חיפאיות: 0.318/0.420, matching today's own `embed_fit.py score`
output to 6 decimal places). This HF repo's `sentence-similarity` tag does not reflect
a checkpoint that actually behaves differently from the base model on this project's
own test cases — whether because it wraps the same weights with plain mean pooling
under a different library name, or because its fine-tuning doesn't move these specific
pairs, this run did not dig further to determine. **Transfer: checked and ruled out,
not assumed** — this is NOT today's lever (switching embedding checkpoints is a second,
unattributable change; today's lever, see the state table/log, is restricting
`embed_fit.py`'s existing AlephBERT scoring to lex()-priority-1 candidates instead).
Worth naming for whoever revisits embed_fit.py next: the sentence-transformers-tagged
variant was a promising-sounding lead that turned out empirically identical here, so
the next actual fix (if this is revisited) is not "swap in a sentence-similarity model"
without first confirming a DIFFERENT model than this one behaves differently on these
same two test pairs, not assuming a HF task tag implies a different number.

**"Hebrew morphology nonconcatenative root pattern NLP 2026 new model dataset"** —
surfaced SPLINTER (ACL 2025 Findings, tokenizer preprocessing for nonconcatenative
languages) and a new February-2026 preprint (arXiv:2602.05648, Samo & Merlo, SIGTURK
2026) comparing verbal-paradigm tokenization in Turkish/Hebrew. Both are about
SUBWORD TOKENIZATION for training language models, not about this project's own
character/lexicon-level candidate generation or morpheme lookup — judged non-
transferable for the same reason every prior Hebrew-NLP pass here has found nothing
actionable: this project's bottleneck is candidate generation and definition fit over
a fixed, already-tokenized lexicon, not subword segmentation for a model this project
does not train. **Transfer: none.**

**Net: no new BUILDABLE citation for a candidate-generation or definition-fit lever,
but one genuinely new, directly-tested finding (the sentence-transformers-AlephBERT
dead end) that narrows the honest search space for whoever revisits `embed_fit.py` —
worth more than the usual "nothing new" because it closes off a specific, plausible-
looking lead rather than just failing to find one.**

## 2026-12-11

Two targeted searches, angled at today's lever (`embed_fit.py`'s anagram-vs-anagram
residual, see DAILY.md) rather than a blind re-run of the standing general query.

**"word frequency reranking disambiguate multiple valid anagram solutions crossword
solver"** — mostly app-store listings for consumer anagram-solver apps, not useful.
Two real leads: a Rust anagram crate (`cdx`) that offers a frequency-weighted scoring
mode, but tuned to favor the RAREST chosen word (the opposite of what this project
would want — a cryptic setter overwhelmingly intends the common reading); and
Crossword Compiler's word-list "quality score," a hand-curated 0-100 rating, not a
corpus frequency. The one real academic citation is **Dr.Fill (arXiv:1401.4597)**,
already named in RESULTS.md's path A (global constraint optimization over ranked
candidates) — its value-selection heuristics are the right place to look for
candidate-disambiguation methodology, not a new citation. **Transfer: nothing new and
buildable** — this project has no corpus-attested FREQUENCY signal to rerank by at
all (hspell is a plain wordlist, no frequency field), so even a frequency-based
tie-break would need a separate frequency corpus this project doesn't have; not
attempted today.

**"BERT sentence embedding anisotropy fix 2025 2026 contextual word similarity short
phrases"** — no 2025/2026-dated paper surfaced (the search tool's own honest caveat:
results topped out at 2023). But it surfaced an established toolbox this project had
not yet logged, despite `embed_fit.py`'s own docstring naming anisotropy as a likely
cause of its regression: **BERT-flow** and **BERT-whitening** (post-hoc transforms
mapping embeddings to a more isotropic space, unsupervised, no fine-tuning needed);
**PromptBERT** (ACL 2022) and **Ditto** (2023), both specifically motivated by mean-
pooling degrading on SHORT inputs — Ditto's own stated premise is that averaging
token embeddings "may not be effective for short sentences as it may exclude
informative content," which is close to a restatement of what today's own
`embed_fit.py` negative result just found empirically (stripping the clue's wordplay
fodder changed what got pooled but not the outcome, suggesting the pooling mechanism
itself, not the input text, is where the signal is lost); **SimCSE** (contrastive
fine-tuning, reduces anisotropy as a side effect). None of these are Hebrew-specific
or crossword-specific — this is the SAME caveat every embedding-related entry here has
had to carry — but PromptBERT and BERT-whitening in particular are cheap, training-
free, and directly testable against this project's own two standing test pairs (the
שרה/שולחן selftest pair and the יחפניות/חיפאיות residual) the same way 2026-12-10's
sentence-transformers-alephbert check was: no fine-tuning, no held-out data, pure
inference-time transform. **Transfer: a genuinely new, concrete, cheap-to-test lead**
for whoever revisits `embed_fit.py` next, now that today's own run falsified "strip
the fodder" as the fix — not attempted today (a second embed_fit.py change in one run
would violate the one-lever rule, especially right after this run's own hypothesis
was cleanly killed).

**Net: no new citation that changes candidate generation or definition-fit today, but
one concrete, specific, previously-unlogged next step for `embed_fit.py` (try
BERT-whitening or PromptBERT-style prompting before the mean-pool, not another text-
selection fix) that is a direct consequence of today's own negative result, not a
generic literature sweep.**

## 2026-12-13

Two searches, both confirming saturation rather than finding anything new — today's
lever was a PR-backlog consolidation (see DAILY.md), not a new mechanism, so this pass
checked whether anything had moved in the two standing areas rather than chasing a
specific gap.

**"cryptic crossword solver candidate generation definition extraction LLM 2026"** —
surfaced exactly the same six-paper family logged repeatedly since 2026-08-06
(2506.04824/Andrews25a ICML 2025, 2412.09012, 2407.08824, 2403.12094, 2104.08620,
2406.09043). No 2026-dated paper came up at all; the search tool's own honest caveat
was that results topped out at 2025. **Transfer: none new** — this is the Nth
consecutive research pass to re-find the same set, which by now says more about the
field's publication cadence (a slow-moving niche) than about this project's search
technique.

**"Hebrew morphological analyzer open source 2026 lemmatization crossword lexicon"**
— surfaced the INT8-quantized ONNX DictaBERT-lex Elasticsearch plugin, which reads as
new on first glance but is the SAME lead 2026-09-11 already found and explicitly
deferred ("DictaBERT-lemmatization lead was deferred rather than built"), re-surfacing
under a slightly different query. Also named HAMSAH (University of Haifa finite-state
Hebrew morphology), already logged as far back as the 2006-07 HAMSAH/Haifa-lexicon
papers. **Transfer: none new.**

**Net: this project's two standing research areas (cryptic-solving literature,
Hebrew NLP tooling) are both fully saturated at this search depth — every query
angle tried across roughly 20 prior passes now returns a subset of the same ~10
citations. Honest recommendation for a future run: stop re-running the same two
general queries and either (a) go deeper on one already-identified lead with an
actual implementation attempt (BERT-whitening/PromptBERT per 2026-12-11, or
DictaBERT-lex per 2026-09-11 — both deferred, neither tried) rather than searching
again, or (b) search a narrower, this-project-specific angle not yet tried (e.g.
"duplicate work in asynchronous multi-agent software development," motivated by
today's own backlog-consolidation finding that the same candidate-generation
mechanism — container device, defspan-retrieval, 3/4-word substitution chains — has
been independently reinvented upwards of ten times across unmerged branches because
each day's agent cannot see the others' unmerged work).**

## 2026-12-14

Took 2026-12-13's own honest recommendation literally: did not re-run the two
saturated general queries. Implemented the concretely-named deferred lead instead
(BERT-whitening, 2026-12-11's own next step for `embed_fit.py`'s anagram-vs-anagram
residual — see DAILY.md for the full measurement), then searched twice to fill in
exactly what that implementation needed: whether small-sample whitening is sound,
and whether anisotropy is even the right diagnosis.

**"small sample whitening sentence embeddings few hundred examples BERT-whitening
low resource"** — the original BERT-whitening paper (Su et al. 2021, arXiv:2103.15316)
and a 2022 follow-up, **Kernel-Whitening: Overcome Dataset Bias with Isotropic
Sentence Embedding** (arXiv:2210.07547), both confirmed real and on-topic, but
neither result reports performance as a function of background-corpus size — the
search tool's own honest caveat was that this specific dependence is not covered,
only inferable. **Transfer: informs a design choice, not a citation to build from**
— today's implementation used `fillbank.json` (2,450 entries, committed, public,
puzzle-independent) as the background, sampling 512, specifically BECAUSE the
original method assumes thousands of unlabeled sentences and a per-clue candidate
pool (often <10 items) cannot support a 768-dim covariance estimate at all; this
avoids the small-n failure mode by construction rather than testing it.
Kernel-Whitening's own motivation (overcoming DATASET bias, not just anisotropy) is
a plausible next lead if whitening's own measured result (below) needed a different
background corpus, but that is not what today's result actually shows.

**"PromptBERT prompt-based sentence embedding short word similarity disambiguate
same anagram letters"** — surfaced nothing anagram-specific (disclosed by the
search tool itself), but did surface something that changes how to read today's own
result: **PromptBERT's own paper (Jiang et al., EMNLP 2022, arXiv:2201.04337)
argues anisotropy is NOT the primary cause of weak BERT sentence-embedding
performance** — its stated diagnosis is static token-embedding bias and ineffective
BERT layers instead, which whitening (an anisotropy-targeted fix) does not touch at
all. **Transfer: directly relevant, not just adjacent** — `embed_fit.py`'s own
docstring has attributed its regression to "anisotropy" since 2026-10-29 without
ever testing that diagnosis against an alternative; today's own measured result
(whitening fit on a real background corpus, both with and without dict_only/
strip_fodder, left the standing יחפניות/חיפאיות residual completely unchanged — see
DAILY.md) is independent evidence for PromptBERT's position over the anisotropy
story this module has carried for over a month: if the cause here is static
token-embedding bias rather than the shape of the embedding cloud, a geometric
transform like whitening would be expected to do exactly what it did today —
nothing. **This is today's one concrete next step for whoever revisits
`embed_fit.py`: try PromptBERT's own prompt-template method (e.g. wrapping the
input as `"X" means [MASK]` and reading the [MASK] position) rather than another
post-hoc geometric transform on the mean-pooled output** — untested here (a second
embed_fit.py change in one run would violate the one-lever rule, and PromptBERT's
template needs an MLM head, which `_load()`'s current `AutoModel` (not
`AutoModelForMaskedLM`) does not expose — a real implementation change, not a flag).

**Net: two searches, both directly load-bearing for today's own implementation and
its interpretation (not a repeat of the saturated general sweep) — one shaped the
background-corpus design choice before the fact, the other reframes the result
after it. Concrete next step for `embed_fit.py`, if revisited: PromptBERT-style
prompting with an MLM head, not another whitening/geometric variant — today's
result is evidence against (not merely "untested for") the anisotropy diagnosis
this module has carried since 2026-10-29.**

## 2026-12-15

Picked up directly from 2026-12-14's own named next step ("try PromptBERT's own
prompt-template method... rather than another post-hoc geometric transform on the
mean-pooled output") and checked it before building anything.

**PromptBERT follow-up search ("PromptBERT prompt-based sentence embeddings
template method 2024 2025").** The paper itself (Jiang et al., EMNLP 2022,
arXiv:2201.04337) is unchanged from what's already logged here (2026-12-14): its
own position is that static token-embedding bias and bad upper layers, not
anisotropy, are the main cause of weak BERT sentence-embedding quality, and its
fix is a manually- or continuously-searched fill-in-the-blank template read from
an MLM head. **No 2024/2025 follow-up paper surfaced** — the one post-2022
development found is the method's own GitHub repo noting an August 2023 extension
to LLMs ("scaling_sentemb"), unrelated to this project's small-model, CPU-only
setting. Transfer: the lead is confirmed real but exactly as costly as 2026-12-14
already said (needs `AutoModelForMaskedLM`, not the `AutoModel` `embed_fit.py`
currently loads, plus a template that would need validating from scratch for
Hebrew with no existing benchmark to lean on) — not cheaper than it looked
yesterday, so not today's pick either.

**General cryptic-solving sweep ("cryptic crossword solver LLM candidate
generation 2025 2026 definition span"), re-run per the routine's own requirement.**
Surfaced only the same ~5-paper family logged repeatedly since 2026-08-06
(2506.04824, 2407.08824, 2412.09012, 2406.09043, 2403.12094) — confirms
saturation once again, nothing new to act on.

**The search that actually produced today's lever: "Hebrew sentence embedding
model huggingface AlephBERT sentence-transformers STS 2025."** Motivated by a
question none of `embed_fit.py`'s five prior measurements (2026-10-29 through
2026-12-14) had asked: every one of them changed WHICH text gets embedded or HOW
the resulting vector gets post-processed, but all of them embedded with the same
model — `biu-nlp/alephbert-base`, a masked-language-model checkpoint, used here
only via mean-pooling, that was never trained on any semantic-similarity
objective at all. "Anisotropy" (this module's own standing diagnosis since
2026-10-29) and PromptBERT's counter-diagnosis (static token bias / bad upper
layers, 2026-12-14) are both theories about WHY a model with no similarity
training produces noisy similarity judgments; neither asks whether a model that
DOES have that training is available.

Found `imvladikon/sentence_transformers_alephbertgimmel_small` on HuggingFace.
Checked directly rather than trusted from the name (the standing discipline this
project applies to every external resource, e.g. the 2026-08-24 Hebrew WordNet
check): `huggingface_hub.model_info()` confirms a complete sentence-transformers
layout (`1_Pooling/config.json`, `sentence_bert_config.json`, `modules.json`,
not just a bare checkpoint pretending to be one), and its README (fetched and
read, not assumed) names its training setup directly: `MultipleNegativesRankingLoss`
over a `MultiDatasetDataLoader` whose dataset list includes `imvladikon/stsb_he`
(a Hebrew translation of STS-B). The card is otherwise an unfilled
sentence-transformers template (no STS benchmark number of its own, a generic
"see seb.sbert.net" pointer with no actual score listed) — disclosed plainly:
this is confirmed REAL and confirmed TRAINED FOR THE RIGHT TASK, not confirmed
GOOD. The empirical test is in DAILY.md, not here.

Loaded it (`sentence-transformers` package, CPU, no auth needed — same
reachability as the base model) and ran a held-out-safe sanity check before
touching any puzzle data: general Hebrew synonym/antonym pairs (שמח/מאושר vs
שמח/עצוב, מלך/שליט vs מלך/בננה) score in the right relative direction, a property
this project's own prior measurements never found reliably in the bare
mean-pooled default (see the 2026-10-29 finding that AlephBERT's cosine
similarity there tracked surface/subword overlap, not meaning).

**Transfer, and why this is today's lever rather than more research**: this is
the first Hebrew resource found across SIX research passes on this module's
underlying problem (2026-08-24/25 WordNet checks, 2026-10-29's own search,
2026-12-11's whitening lead, 2026-12-14's PromptBERT lead, today) that is both
reachable from this sandbox AND actually trained for the task `embed_fit.py` is
trying to use a model for. Hebrew WordNet (2026-08-24) was real but
wrong-shaped (synonymy, not role-category membership — a different problem,
`culture_category_candidates`' problem, not this one). PromptBERT is
right-shaped but needs a code change (MLM head) this run chose not to also take
on. This model needs no architecture change at all — it is a drop-in second
encoder — which is why it, not PromptBERT, is what got implemented and measured
today. See DAILY.md for the result and honest caveats (n=1 recall-hit clue;
the model card's own lack of a benchmark number means this is empirically
tested, not credentialed, before it is trusted further).

**Concrete next step, if this is revisited**: a second puzzle with a real
recall-hit clue (today's fresh 2026-05-15 transcription had none at all — a
0/21 mechanism-pool null, disclosed in DAILY.md, not this encoder's fault since
a reranker cannot rerank an empty-of-gold pool) — needed before trusting
`encoder='sts'` beyond the one residual pair it was built to fix. PromptBERT
remains a real, larger, untaken next step if the STS-tuned model's own gains
don't hold up on a second data point.

## 2026-12-16: short-text pooling sweep (closing the second-data-point gap directly, not via research)

Today's lever was reached mostly through transcription + measurement, not research — see
DAILY.md for the full account (two fresh dev puzzles transcribed, one broke a 0%-recall
streak with 2 genuine mechanical-anagram hits, used to re-measure `embed_fit.py`'s
`encoder='sts'` against a second independent data point: `sts` alone is the worst of four
configurations tried, `sts + dict_only=True` is the best — a scoped, not blanket,
confirmation of 2026-12-15's lead).

One targeted search this run, picking up 2026-12-11's own named untried lead ("short-text
pooling, not text selection" — i.e. a fix to HOW a sentence's token embeddings get
combined into one vector, as distinct from every fix tried 2026-10-29 through 2026-12-15,
all of which changed WHICH text or WHICH model, never the pooling function itself):
**"sentence embedding short text pooling SIF weighted average 2024 2025 improve short
query similarity."**

Surfaced almost entirely foundational SIF-era work (Arora et al.'s smoothed-inverse-
frequency weighted average + top-principal-component removal, and several 2016-2020
short-text/tweet-embedding papers building on it) — all well-trodden ground, nothing
this project hasn't effectively already tried in spirit (mean-pooling IS a special case
of weighted averaging with uniform weights; `embed_fit.py`'s existing `strip_fodder`,
2026-12-11, already falsified one hypothesis about which TOKENS should count less).

One partially-relevant 2024 hit: **arXiv:2408.08073, "Extracting Sentence Embeddings from
Pretrained Transformer Models."** A survey/overview paper, not a new method — it catalogs
existing pooling and extraction strategies (CLS, mean, max, weighted-layer combinations)
rather than proposing one that would transfer here. Read its abstract and table of
contents (not the full paper, given the modest signal); no SIF-beating or
short-text-specific 2024/2025 technique named that this project doesn't already
effectively cover via mean-pooling + the dict_only gate.

**Transfer: weak.** No actionable, novel short-text pooling fix surfaced — the search
mostly confirms SIF-style reweighting is old and well-known rather than pointing at
something new to try. The honest reframe: 2026-12-11's own "falsified, not just untested"
framing for strip_fodder suggests the anagram-vs-anagram residual may not be a pooling
problem at all, but a model-capacity one (can ANY embedding, however pooled, distinguish
two real dictionary words built from the identical letter multiset, when the clue's own
text gives no semantic lean toward either?) — worth asking directly before another pooling
variant, not assuming the answer is "pool differently." Not attempted today (would need a
clue where the two tied candidates are NOT anagrams of each other, to separate "the
candidates are indistinguishable by meaning" from "the pooling washes out a real
difference") — a concrete next step if this module is revisited again.

## 2026-12-17: general candidate-generation/definition-fit sweep, one genuinely new citation

Two searches this run. First, the standing general sweep ("cryptic crossword candidate
generation definition fit anagram disambiguation 2025 2026 arxiv"): surfaced only the
same long-established family already logged dozens of times since 2026-08-06
(2103.01242 Cryptonite, 2104.08620 Rozner et al., 2412.09012 "What Makes Cryptic
Crosswords Challenging for LLMs?") — confirms saturation again, nothing new or buildable
here.

One genuinely new citation, found via the same search and checked directly rather than
taken on the title alone: **"The Illusion of Insight in Reasoning Models"** (d'Aliberti
& Horta Ribeiro, arXiv:2601.00514, submitted Jan 2026, since published at ACL 2026
Findings). Fetched the abstract and skimmed the structure directly — this is NOT a
cryptic-crossword-solving paper; cryptic crosswords are one of three evaluation domains
(alongside math and Rush Hour puzzles) used to study a different question: across 11M+
reasoning traces from GRPO-tuned Qwen2.5/Llama models, the paper finds that mid-reasoning
"wait, let me re-evaluate" style shifts are **symptoms of unstable inference, not a real
self-correction mechanism** — a model that says it is reconsidering is not reliably more
likely to land on the right answer than one that doesn't.

**Honest judgment on transfer**: this does not hand this project a new technique to
implement — it is not a candidate generator, a definition-fit scorer, or a Hebrew-NLP
resource. What it DOES do is independently corroborate, from a completely different
research direction (RL-tuned reasoning-trace analysis, not cryptic-crossword literature
at all), the exact design choice this project made in 2026-07-28 and hardened in
SOLVE_PROTOCOL.md's PROOF GATE (v16): self-reported confidence language — whether
phrased as a 0.0-1.0 confidence score or as an in-context "wait, actually..." — is not
trustworthy evidence of correctness on its own, and this project already does not rely
on it alone (every commit requires an executable `prove.py` assertion, not a persuasive
rationale). No action taken on this finding beyond recording it: it is confirmation of a
standing decision, not a new lever.

Also checked, prompted by the same search's other hit: the paper's cryptic-crossword
system prompt (visible in its appendix) walks a model through listing candidate devices
(anagram, hidden, charade, ...), rejecting those lacking a matching indicator, checking
letter accounting and enumeration, then choosing among survivors — structurally close to
what `candidates.py` + `prove.py` already do mechanically rather than via a single
prompt, so this is reassurance the project's existing shape is reasonable, not a new
design to adopt.

## 2026-12-18

Three searches this run: a general candidate-generation/definition-fit sweep (to check
whether the long-standing saturation has broken), a Hebrew-morphology check, and —
because the general sweep surfaced it — a deeper look at a specific late-2026 paper
whose critique lands directly on this project's own `prove.py` design.

**"Darmok: Championship Cryptic Crossword Solving via Constraint Tightening and
Resilient Orchestration"** (Chatterjee, arXiv:2611.13557, Nov 2026) — found via a
general search and independently corroborated by a UT Austin press item
(cs.utexas.edu/news/2026/cryptic-conquest-ut-ai-beats-crossword-grandmasters) describing
the same system winning the 2026 Times Crossword Championship. Two different retrieval
paths gave two different pictures, disclosed honestly rather than merged into one
confident claim: the paper's own **abstract** (fetched directly via WebFetch) describes
only the headline result (all 7 championship puzzles solved error-free, final round
6m52s) and a three-model cross-checking architecture — it does NOT mention candidate
generation, ensemble diversity, or proof-verification coverage in the abstract text
itself. A **general-purpose web search's synthesized summary** of the same paper (not
the primary text — the PDF came back as an unparsiable binary stream, flagged rather
than silently worked around) separately reported a specific critique: that the paper
audits the open-source implementation of Andrews & Witteveen's
`proof()`-as-executable-Python verifier (arXiv:2407.08824 / 2506.04824, already logged
here repeatedly since 2026-08) and finds selecting-by-verified-proof alone solves only
28/200 clues (14.0%), while an unverified proposal-FREQUENCY baseline solves 56/200
(28.0%) — and that the verifier's fixed DSL of operators rejects a true answer outright
whenever a valid clue's wordplay uses a device the DSL does not enumerate.

**Flagged, not fully verified**: I could not confirm the 28/200 vs 56/200 figures or the
"fixed DSL rejects true answers outside its enumeration" claim against Darmok's own
primary text (only the abstract was readable; the PDF was binary garbage to WebFetch).
This project's own 2026-08-25 entry already warns against trusting a search summary of
a paper over the primary source, so this finding is reported as **secondary-sourced and
unverified**, not as an established fact — a future run with better PDF access should
confirm it directly before leaning on the exact numbers.

**Why it matters anyway, even unverified**: the *qualitative* claim — a fixed-operator
symbolic verifier structurally cannot certify a correct answer whose wordplay needs an
operator outside its enumeration, so verified-only selection can lose to a cruder
frequency signal — is not a new idea to this project; it is a direct structural analogue
of `solver/prove.py`'s own PROOF GATE, which likewise has a fixed, enumerated set of
assertions (`is_anagram`, `is_reversal`, `is_container`, `is_hidden`, `means`,
`word_order`, `has_length`, `is_word`, `concat`). **Transfer: real, but not actioned
today** — this is a genuine, previously-undocumented risk to flag for the candidate-
generation queue (today's stated priority): as `candidates.py` grows new mechanisms
(container, charade, abbreviation, gematria, homophone, segment — all added since this
research log's last entry, per DAILY.md's lever queue), each one needs a matching
`prove.py` assertion verb or its correct candidates can never be *committed* even when
generated, silently capping recall at whatever the DSL already covers. Not implemented
today (would mean auditing `prove.py`'s assertion coverage against every mechanism
`candidates.py` now has, a bigger-than-one-lever task) — named here as a concrete next
research-informed lever rather than acted on, consistent with "one lever per run."

**Hebrew morphology, re-checked**: turned up `dicta-il/dictabert-lex` (via an Elastic
Hebrew-lemmatization blog post), a HuggingFace lemmatizer model from Dicta, not
previously logged here. **Transfer: plausible but unconfirmed** — it is a lemmatizer
(inflected form -> dictionary headword), which could in principle extend
`lexicon.py`/`hwdb`'s coverage the way 2026-09-20's `hebrew-words-db` find did, but
nothing today confirms it is reachable from this sandbox or better than the already-
wired `hwdb` wordlist; not fetched or tested this run, flagged for a future pass if
lexicon coverage becomes the active lever again.

**This run's actual lever** (see DAILY.md): rather than another literature pass on the
same saturated candidate-generation search, used the research above only as context and
spent the run on two fresh, independent, grid-validated transcriptions (2026-05-29 and a
new puzzle, 2026-06-05) to generalization-test `embed_fit.py`'s standing `sts +
dict_only` fix beyond the one anagram-vs-anagram pair it has been validated on three
times. Honest negative-ish finding: both of today's two retrieval-mechanism recall hits
are named entities outside `dict_only`'s priority-1-dictionary scope, so the gate leaves
them completely untouched (unchanged rank, by construction) rather than helping OR
hurting them — a real scoping gap in the existing fix's coverage, not a new regression.

## 2026-12-19

**Closed 2026-12-18's own disclosed gap: fetched Darmok's (arXiv:2611.13557) primary
text directly, rather than relying on a secondary search summary.** The abstract page
alone (WebFetch) gave only the headline result (all 7 championship puzzles solved
error-free) and no candidate-generation/verifier detail; the PDF came back as an
unparsable binary stream again, same as 2026-12-18. This time the **HTML rendering**
(`arxiv.org/html/2611.13557v1`) was fetchable and readable in full. Confirmed, now from
the primary text itself, Section 1.4 contribution 2(d): "a published symbolic-LLM
wordplay verifier solves half as many clues as a zero-cost proposal-frequency baseline"
on its 200-clue validation script, **14.0% (28/200) vs 28.0% (56/200)** — the exact
figures 2026-12-18 could only attribute to a secondary summary are real and exact, not
approximated or misquoted. The verifier is named directly: Andrews & Witteveen's
open-source `cryptic-crossword-reasoning-verifier` ([2] in Darmok's references,
matching arXiv:2407.08824, already logged here since 2026-08), audited against the
Cryptonite 200-clue validation split. The published hybrid pipeline (verifier +
fallback) scored the SAME 56/200 as frequency alone — the verifier contributed nothing
net once its fallback is counted, consistent with it being a pure restriction on an
otherwise-adequate signal, not an enhancement.

**Root cause, now specific rather than qualitative**: Darmok's Section 4.4 attributes
the failures to the verifier's FIXED DSL, not the underlying LLM — concretely, a valid
answer was rejected because the verifier's "10-action Action enum lacks a last-letter
operation," and separately "the AST evaluator executes assert lines in isolation while
dropping local variable bindings" (a multi-step derivation can't carry state between
its own assertions). The verifier also requires the candidate's definition span to be
pre-marked in curly braces, coupling it to upstream span identification — a second,
previously-unflagged coupling this project's `defspan.py` effort independently found
unreliable (1/5, killed 2026-08-19, see DAILY.md). Darmok's own conclusion: they
abandoned post-hoc symbolic proof synthesis in favor of multi-seat proposal
corroboration (ensemble agreement) instead.

**Transfer: real and now better-evidenced, still not actioned today.** The analogue to
`solver/prove.py`'s own fixed assertion set (`is_anagram`, `is_reversal`,
`is_container`, `is_hidden`, `means`, `word_order`, `has_length`, `is_word`, `concat`,
plus `is_homophone` since 2026-09) stands exactly as 2026-12-18 flagged, but with two
concrete, checkable analogues now named instead of a general worry: (a) does `prove.py`
have an equivalent of a "last letter" / "first letter" extraction operator — a classic
charade device `candidates.py`'s charade/abbreviation generators may already produce
candidates for that the proof gate cannot verify? (b) does `prove.py`'s own assertion
runner share state across lines of one `check` call, or would a multi-step derivation
referencing an earlier assertion's bound variable silently fail the way Darmok's
AST evaluator does? Neither checked today — auditing `prove.py`'s coverage against
`candidates.py`'s now dozen-plus mechanisms is still a bigger-than-one-lever task, and
today's lever (below) was chosen instead. Worth being the explicit next research-queue
item rather than another general literature sweep.

**Hebrew sentence-embedding landscape, re-surveyed** (motivated by today's `embed_fit.py`
generalization test, below): no dedicated 2025-2026 Hebrew STS benchmark/leaderboard
turned up, but several candidates logged for the first time that did not exist or were
not found in earlier passes (2026-12-11 through 12-18): `MPA/sambert` (a Hebrew
sentence-transformer, two-stage trained, ~2M paragraphs unsupervised first stage);
`NeoDictaBERT` (arXiv:2510.20386, Oct 2025, general-purpose encoder with an STS column
in its own benchmark table — a possible stronger base to fine-tune, not a drop-in
sentence encoder); `HalleluBERT` (2026 LREC); `Qwen3-Embedding-heb-32768` (a
vocabulary-trimmed Qwen3 embedding model for Hebrew, 2025). **Transfer: plausible,
unconfirmed, not fetched or tested today** — none of these has a reported Hebrew STS
score in what was surfaced, and today's actual finding (below) is that the CURRENT `sts`
encoder's failure mode on this puzzle isn't "wrong magnitude of similarity," it's
"rewards literal lexical overlap with the clue's own surface text over the true
semantic fit" — a failure a better-pretrained general encoder would not obviously fix
without also being told that a clue's own words are exactly the candidates it should be
suspicious of. Worth trying `sambert` specifically (trained for sentence-level, not
NeoDictaBERT/HalleluBERT's token-level, similarity) as a fifth encoder option if this
lever is revisited, not actioned today.

**This run's actual lever** (see DAILY.md): closed 2026-12-18's own named gap directly —
transcribed a genuinely fresh dev puzzle (2026-05-21, after 2026-05-15 produced zero
recall hits at all and so could not supply one) and found, for the first time, a
clean DICTIONARY-WORD-vs-DICTIONARY-WORD near-tie (`גבונית`/`גבינות`, both hspell
headwords) distinct from the one standing pair `embed_fit.py`'s `sts + dict_only` fix
has been validated on three times. Result: on fresh dictionary-word ties, the standing
fix does NOT generalize — it demotes gold in both of today's recall hits, including one
where gold was already ranked #1 before any reranking. See DAILY.md for the full
measurement, root cause (the encoder rewards a candidate that is a literal substring of
the clue surface), and audit.

## 2026-12-20

**Followed up 2026-12-19's own root cause directly, rather than another general
literature sweep first** — that entry already names the mechanism precisely ("the
encoder rewards literal lexical overlap with the clue's own surface text over the true
semantic fit") but stops at naming it; this run's first question was whether that
specific, now-well-understood failure mode is a known, documented phenomenon in the
wider IR/reranking literature, since if so it would both validate the diagnosis and
possibly suggest how others have fixed it.

**"reranker embedding model exact lexical overlap bias query self-similarity decoy
passage retrieval 2026" (general search).** Surfaced Hagström et al., "Language Model
Re-rankers are Fooled by Lexical Similarities" (FEVER 2025, arXiv:2502.17036) — checked
directly, not assumed from the title. It studies exactly this shape of failure in a
different domain (fact-verification passage reranking): LM-based rerankers are
"steered" by **distractors**, defined as non-gold passages with high surface overlap
with the query, to the point that several LM rerankers underperform plain BM25 on their
DRUID benchmark specifically on low-separation (distractor-heavy) samples. The paper's
own fix is a *diagnostic* (a gold-vs-distractor separation metric), not a generator-side
exclusion rule — it measures the problem rather than patching it the way this run's
lever does. **Transfer: real and directly confirming, not just analogous** — this
project's `מחלה`/`דבריאמת` case (10A, 2026-05-29: the clue literally contains the word
`מחלה`, and a charade candidate built in part from it is a genuine distractor by this
exact definition) is a specific instance of a now-published, general phenomenon, not a
quirk of this one Hebrew model or this one clue. It does not change today's fix's
*design* (nothing in the paper suggests a better remedy than exclusion for a signal this
cheap to detect structurally), but it means today's lever is closing a known class of
failure, not inventing a hypothesis from one data point.

**A second, weaker hit from the same search**: an EMNLP 2025 workshop follow-up
(aclanthology.org/2025.fever-1.2) finds lexical overlap correlates only weakly with
reranking quality in LLM-prompted reranking — i.e. the bias is real but not the WHOLE
story even in that paper's own setting. **Transfer: a caution, not a reversal** — worth
remembering that excluding literal-clue-word candidates is a necessary, not sufficient,
fix for definition-fit; it will not by itself make the embedding signal reliable on
clues with no surface-overlap confound at all (those still depend on whatever
2026-12-15's `sts` encoder or a future better one actually captures).

**"cryptic crossword clue solving definition span candidate generation 2026 Hebrew
morphology NLP" (the standing broader sweep, tried with a fresh query angle).** Surfaced
only the same paper family logged repeatedly since 2026-08-06 (2104.08620, 2403.12094,
2412.09012, 2506.04824) and nothing on Hebrew morphology specifically — the seventh-plus
consecutive pass with nothing new on that front. **Transfer: none new**, consistent with
every prior entry since 2026-08-27.

**This run's lever** (see DAILY.md): `embed_fit.py` gains `surface_penalty` — a
candidate equal to one of the clue's own literal surface words is pinned to the same
"not a real candidate" sentinel `dict_only` uses, UNLESS its mechanism is `hidden` or
`homograph` (both devices whose entire premise is that identity). The homograph
exemption was caught and added BEFORE measurement, not after: this file's own
`sim(clue, שרה)` selftest clue, standing since 2026-10-29, is itself a homograph example
whose candidate IS a literal clue word — a penalty without that exemption would have
silently regressed the project's single most important mechanism's own worked example.
See DAILY.md for the measurement, audit, and honest (flat-on-this-puzzle) result.

## 2026-12-21

**"cryptic crossword definition fit reranking embedding model 2026 candidate scoring"
(general search, this run's first question).** Nothing new on reranking/candidate
scoring in 2026 specifically. Surfaced only the Hill et al. 2016 reverse-dictionary
paper (non-cryptic, embedding-ranks-candidates, correct answer in top-10 62% of the
time on long clues — already adjacent to, not new information for, this project's own
`embed_fit.py`/`deffit.py` approach) and the same 2412.09012/2104.08620 family logged
repeatedly since 2026-08-06. **Transfer: none new.**

**"Hebrew sentence embedding model dictionary word similarity bias lexical overlap
decoy 2026" — surfaced a genuinely new, checkable lead: HalleluBERT** (Scheible-Schmitt,
"HalleluBERT: Let Every Token That Has Meaning Bear Its Weight," LREC 2026,
arXiv:2510.21372). Checked directly, not assumed from the abstract: a RoBERTa-style
Hebrew encoder, MIT-licensed, trained on ~49GB (HeDC4 + he-wikipedia) — roughly 5x
`biu-nlp/alephbert-base`'s training data (AlephBERT, 2020, ~10GB) — reported to beat
both monolingual and multilingual baselines on NER/sentiment. Confirmed reachable from
this sandbox with no auth (`HalleluBERT/HalleluBERT_base`, standard `transformers`
RoBERTa, no `trust_remote_code`). **Transfer looked real**: a newer, bigger-corpus,
Hebrew-specific base model is exactly the kind of lead this module's own 2026-12-15 STS
section was built from (a different, better-suited pretrained model), and unlike that
section's `sentence_transformers_alephbertgimmel_small`, HalleluBERT is a bare MLM
checkpoint with no sentence-similarity fine-tuning at all — a cleaner test of "does a
newer/bigger Hebrew corpus alone fix the anisotropy problem" in isolation from
STS-tuning.

**Checked OUT OF BAND before wiring anything in (same discipline as 2026-12-15's own
spot check)**: mean-pooled HalleluBERT scored שמח/עצוב (antonyms, 0.868) ABOVE
שמח/מאושר (synonyms, 0.850) — the WRONG direction — and מלך/שליט (synonyms, 0.855) only
barely above מלך/בננה (unrelated, 0.828), a far smaller gap than bare mean-pooled
AlephBERT shows on the IDENTICAL pairs, measured side by side this run for a fair
comparison: 0.740 vs 0.681 (right direction, 0.06 gap) and 0.681 vs 0.502 (right
direction, 0.18 gap). **The newer/bigger/Hebrew-specific MLM model is WORSE than the
older, smaller one on this spot check, not better** — a genuinely surprising result
worth disclosing plainly rather than quietly dropping. Wired in anyway (`encoder=
'hallelu'`, mean-pooled like the `alephbert` path, own loader/cache, selftested — 4 new
checks, all pass) to get a real `evalrerank()` number on this project's own data rather
than stopping at the spot check, matching how every other encoder option here has been
measured. **MEASURED on a freshly transcribed 2026-05-29** (28/28 clues, `grid_tools.py
validate` 0 mismatches, `build_dataset.py` 0 len mismatches/0 missing against real
bootstrapped 14across gold, `candidates.py recall --no-culture --no-retrieval` exactly
reproduces the canonical 3.6%/1-of-28 baseline): `--dict-only --hallelu`: MRR
**1.000->0.500** (rank 1->2) — a REGRESSION, not a no-op; bare `--hallelu` (no
dict_only): MRR **1.000->0.040** (rank 1->25), worse than bare `alephbert`'s own
standing regression on this exact clue (1.000->0.067, rank 1->15). `--surface-penalty`
changes nothing (this clue's candidates never trip that check, as with `sts`). See
DAILY.md for the full measurement, audit (held-out blocking re-confirmed, no forbidden
reads, all 6 affected selftests clean) and honest read: **HalleluBERT does not fix, and
on both the spot check and the real measurement makes WORSE, the mean-pooling
anisotropy problem `sts`'s explicit sentence-similarity fine-tuning fixed in 2026-12-15.
MLM pretraining scale/recency is not a substitute for a sentence-similarity training
objective** for this specific use (embedding a short clue/candidate pair for cosine
similarity) — a concrete, falsifiable, now-falsified hypothesis about what would improve
this module, not just an untested lead left on the queue. Do not re-attempt a bare,
mean-pooled "swap in a newer Hebrew MLM model" lever without an explicit
sentence-similarity fine-tuning step; `sts` remains this module's best-measured encoder.

## 2026-12-23: embedding reranker literal-overlap bias — confirms, no new fix

Search: "embedding reranker literal span overlap decoy hidden word cryptic clue exact
match bias 2026". Motivated by this run's own finding (DAILY.md): `embed_fit.py`'s
`surface_penalty` flag, built 2026-12-20 specifically to stop a candidate that is
simply one of the clue's own literal words from outranking gold by construction, had
silently never fired on its own 2026-12-19 motivating example (clue 11A, 2026-05-21,
decoy `מחלה`) because the mechanism that produced that decoy (`hidden`) was blanket-
exempted from the check alongside `homograph`.

Surfaced the same paper already logged repeatedly since 2026-12-19 — Hagström et al.,
"Language Model Re-rankers are Fooled by Lexical Similarities" (FEVER 2025,
arXiv:2502.17036) — plus two citations not previously logged here:
- Mao, Plank & Litschko (2025): lexical overlap and reranker score are positively but
  only weakly correlated across zero-shot and instruction-tuned rerankers — consistent
  with, not a reversal of, the general diagnosis, and a caution that overlap is one of
  several biases, not the whole story.
- ColDeR benchmark (arXiv:2503.05037): a controlled-document-pair benchmark that
  specifically isolates literal/lexical-matching bias (among others) in retrievers,
  reporting a signed preference score per bias scenario.

Judgement: all three confirm the general phenomenon (embedding/LM rerankers over-weight
surface overlap) again, from a different angle each time, but none of them targets the
specific cryptic/hidden-word shape this project hit, and none offers a fix beyond what
this project already does — explicit, rule-based exclusion of the offending candidates
(`is_clue_surface_word` + `SURFACE_WORD_EXEMPT_MECHANISMS`), which the literature itself
treats as the standard mitigation rather than something a better encoder would obviate.
No new technique to try here; the actionable finding this run was in this project's own
code (the exemption bug), not in the literature.

## 2026-12-24: cryptic-clue reranking + Hebrew surface-overlap bias — no new technique, one weak corroboration

Two searches, following today's chosen lever (extending `is_clue_surface_word` from
exact whole-word match to a CONTAINS check, per 2026-12-20's own second named next
step).

"cryptic crossword definition fit scoring candidate reranking embedding 2026": surfaced
nothing newer than the Andrews & Witteveen (2025) generate-candidates-then-formally-
verify family already logged repeatedly since 2026-08-06/09, Hill et al.'s definition-
model work (2015/2018, pre-dates this project and is already in RESULTS.md's lineage),
and general cryptic-clue-structure background (arXiv:2104.08620, "Decrypting Cryptic
Crosswords"). No embedding-reranking paper targets definition-fit for cryptics
specifically; this reconfirms, not just repeats, 2026-11-27's own standing read that the
field has nothing purpose-built here.

"Hebrew BERT embedding lexical overlap bias surface form similarity 2026": no paper
studies Hebrew BERT's surface-overlap bias directly, but one new, honestly-weak
corroboration not previously logged — Yona et al. (arXiv:2606.13218), "When Similar
Means Different: Evaluating LLMs on Arabic-Hebrew Cognates" — reports LLMs lean on
SURFACE similarity and struggle to separate false friends (cognates that look alike but
mean differently) from true cognates across the two languages. Judged: a different
model class (generative LLMs, not a frozen BERT embedding), a different task (cross-
language false-friend detection, not same-language clue/candidate fit), and a different
kind of surface similarity (shared orthography across two languages' COGNATE pairs, not
one clue's own literal word reappearing as a candidate) — transfers only at the most
general level ("surface form competes with meaning in Hebrew-adjacent NLP, across
several unrelated setups now"), the same holding this project's own `is_clue_surface_word`
already independently discovered and fixed with a rule-based check, not a lead toward a
better encoder or a new technique. Also noted but NOT pursued: MiqraBERT
(arXiv:2606.19638, Biblical Hebrew sentence-BERT fine-tuning) — a further STS-tuned
Hebrew sentence encoder, in the same family as `sts`'s already-measured
`alephbertgimmel`, but trained on Biblical/liturgical text, a register this project's
clues are not (PLAYBOOK.md's own corpus is modern conversational/cultural Hebrew) — a
plausible but unconfirmed encoder swap if `sts`'s domain mismatch is ever specifically
diagnosed as the residual's cause; not attempted today, out of this run's one-lever
scope.

Net: no new technique found, for the fourth consecutive research pass on this item
(2026-12-20/21/23/24) — the literature keeps re-confirming the general phenomenon this
project already found and fixed by hand, never offering a purpose-built alternative.
Proceeding with today's own internal, code-level lever (CONTAINS-mode surface check)
rather than another literature sweep.

## 2027-01-02

Two searches, ahead of today's lever (the first direct measurement of whether
`surface_contains` — shipped 2026-12-24 — ever moves a real recall-hit clue's rank,
the standing gap named in every embed_fit.py entry since 2026-12-20).

"embedding reranker lexical overlap distractor surface form similarity 2027 fix
mitigation": no 2027 paper exists yet (current knowledge only reaches early 2027), but
two genuinely new citations surfaced beyond the Hagström et al. (2025, arXiv:2502.17036)
paper already logged four times. (1) arXiv:2609.01556, "Retrieved but not ranked:
surface-form bias in structural retrieval, from mathematics to agent trajectories"
(2026) — reports that surface-form overlap distorts embedding similarity and can
miscalibrate similarity-based evaluation generally (not retrieval-specific), which is a
direct, if general, confirmation that today's finding (a candidate built by literally
concatenating clue words scores artificially high) is an instance of a named, studied
phenomenon, not a one-off quirk of this corpus. (2) arXiv:2602.19969, "ReAttn: Improving
Attention-based Re-ranking via Attention Re-weighting" — proposes down-weighting a
candidate's score by how DISTINCTIVE its overlapping tokens are across the whole
candidate SET (rather than a fixed exemption list), which is a genuinely different
mitigation shape than this project's rule-based `is_clue_surface_word`/
`SURFACE_CONTAINS_EXTRA_EXEMPT` approach — worth naming as a candidate redesign if the
current rule-based approach is ever judged too narrow (see NOT DONE below), not
attempted today (it needs a per-clue candidate-set-relative score, a different
computation shape than a flat per-candidate penalty, and this run's measurement
disclosed below did not motivate that redesign — the existing rule-based check already
produced a clean, real, measured gain on its first genuine test).

"cryptic crossword definition fit candidate reranking embedding 2027": nothing newer
than the same Andrews & Witteveen / Hill-et-al. family. One new, directly on-topic find
not previously logged: a public project, vwintumich.github.io/ccc-project ("clue
misdirection" retrieval analysis), ranks ~45K candidate answer words by cosine
similarity to each clue's DEFINITION-SPAN embedding and records where the true answer
lands — the same "rank@N via embedding cosine similarity" shape as this project's
`embed_fit.py`, independently arrived at. Checked directly (the page itself, not just
the search summary): it assumes a definition span is already segmented out of the clue
(this project's own `defspan.py` struck that premise 2026-08-19 for THIS setter,
indicator-density classification scoring worse than chance), and gives no numbers on
whether embedding cosine similarity alone beats a BM25/lexical baseline for the
misdirection problem specifically — an interesting parallel effort, not a transferable
technique or a number to compare against.

Net: the general phenomenon today's measurement instantiates is now corroborated by a
second, 2026-dated, non-retrieval-specific source (2609.01556), and one concrete
alternative mitigation shape (2602.19969's relative-distinctiveness reweighting) is
named for the future without being built today, since today's own measurement (see
DAILY.md) shows the existing rule-based check already works on its first real test.
