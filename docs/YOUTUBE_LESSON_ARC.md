# YouTube lesson arc — LLM cost engineering (DRAFT outline)

Status: DRAFT outline for the lesson arc that accompanies
costreckon. Not produced, not scheduled. Source: the design study's
content plan (five lessons, one per waste class, each in the
measure → detect → fix → verify shape). The probe fixtures are the
on-screen worked example: a synthetic app whose bill is audited
live, class by class, then re-audited after the fixes.

Positioning: applied inference economics — the operational sequel
to the AI Engineering course's model-serving material and to the
inference book's cost chapters. The book explains what a token
costs to *produce*; this arc teaches what a token costs to *waste*.

## Lesson 1 — Meter first
Why: you cannot cut what you do not meter; the survey record
(93% over budget — McKinsey) is what an uninstrumented app looks
like from the finance side.
Content: cost per request, per feature, per user; the minimal
logging schema (costreckon's input schema as the worked example);
reading one month of logs and finding the bill's shape before
touching a single optimisation.
Fix/verify beat: add the schema; the audit's instrumentation
findings go to zero.

## Lesson 2 — Cache
Why: repeated and near-duplicate traffic is the largest single
waste class in practitioner audits (30–40% of requests; up to
68.8% of API calls removable in the GPT Semantic Cache
experiments).
Content: semantic caching honestly — why naive similarity
under-merges paraphrases and over-merges through shared wrappers
(the probe's two failures, shown on screen), and the shipped
detector's answer (IDF weighting + medoid stars). Then the discount
most apps never claim: provider prompt caching for static prefixes.
Fix/verify beat: cache the fixture app's duplicate families;
re-audit shows the class priced to zero.

## Lesson 3 — Route
Why: the price spread between tiers is up to ~150×, and traffic
drifts up the ladder by default (frontier share of spend 35% →
63% in one year — Menlo).
Content: difficulty heuristics, cascades (FrugalGPT, RouteLLM),
and the honesty lesson: benchmark routing claims of 85%+ vs the
production-realistic 20–32% (LLMRouterBench). Why costreckon
labels this class speculative, and how to verify parity on your
own tasks before believing the spread.
Fix/verify beat: route the fixture's simple-profile traffic;
measure quality on a held-out set before counting the saving.

## Lesson 4 — Slim the prompt
Why: static prefixes dominate input volume (69% of input tokens
live in system prompts in Datadog's reported data) and are
re-billed in full on most calls.
Content: static-prefix structure and cache-friendly prompt layout;
exact-duplicate blocks; history-resend growth; retrieval junk —
and the compression paradox (a production RCT: moderate
compression cut cost 27.9%, aggressive compression backfired via
output expansion).
Fix/verify beat: restructure the fixture app's prefix; re-audit
prices the foregone discount recovered.

## Lesson 5 — Batch and verify
Why: every major provider prices the asynchronous lane at exactly
50%; deferrable work at the sync rate is a pure 2× overpayment —
and the fix genre never closes its own loop.
Content: spotting deferrable traffic (no session, cron shape,
offline tags); the batch lanes per provider; then the full
verification re-audit: before/after at one price table, realised
savings per class, regression flags — the evidence the "cut 70%"
posts never show.
Fix/verify beat: the fixture app's bill, before and after all
five lessons, audited live.
