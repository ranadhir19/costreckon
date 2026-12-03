# LinkedIn post — DRAFT (do not publish without Ranadhir's approval)

Drafted 2026-12-03, per the post policy: why first, what we are
looking for next and how it helps, a simple explanation, results
and their meaning, and the public reference.
Graphical (preferred over text-only): attach a bar chart of the
five waste classes priced on the probe fixture log (measurable
classes solid, routing shown hatched and labelled speculative) —
or the three-probe cache-detector chart (recall/savings error per
design). Generate the chart from tests/fixtures + the audit's JSON
output so every number on it is the tool's own.

---

Every gate in AI engineering checks correctness. Almost none
checks cost — and the published record shows what that costs:
average enterprise AI spend ran about 2.5× over plan last year
(Menlo Ventures), and 93% of organisations blew their AI budget
(McKinsey), mostly not from volume but from unexamined defaults.

So I built the audit I couldn't find. costreckon reads the
request logs an LLM app already produces — offline, no
instrumentation, no API calls — and prices five waste classes:
near-duplicate traffic a semantic cache would absorb, static
system prompts re-billed at full price instead of the provider's
cached-read discount, exactly duplicated prompt blocks, deferrable
work billed at real-time rates instead of the published 50% batch
rate, and simple tasks sitting on flagship models.

One rule runs through it: only arithmetic on observed traffic at
published prices counts as savings. Routing savings are reported
separately and labelled speculative — the audit can price the
spread to a cheaper tier, but it cannot prove the cheaper tier
answers as well, and the honest literature range for routing is
20–32%, not the 85% in the marketing posts.

Before trusting it, I froze the bar in advance: synthetic logs
with planted waste and known ground-truth savings, pass/fail
thresholds fixed before any detector ran. The first two cache
detectors failed in opposite directions — one under-merged
paraphrases (recall 0.644 against a 0.85 bar), the next
over-merged them through a shared greeting wrapper and priced
157 repeats where 120 existed. The third design — discounting
corpus-constant words, and refusing to chain clusters
transitively — passed all 12 checks: cache savings exact to the
cent, total error 0.06%, and zero findings on a clean control
log. The fixtures ship in the repo, and the regression test
re-scores the tool at the same bar on every run.

What I'm looking for next: builders willing to run it on real
logs and report where detection breaks. The planted families in
my fixtures are template-shaped; real support traffic is messier,
and I'd rather learn that from your audits than discover it in
my own claims. If the numbers hold on real traffic, the same
five-class audit becomes a pre-flight check any team can run
before a gateway migration — evidence first, platform second.

Repo (code, fixtures, probe regression, compliance record):
https://github.com/ranadhir19/costreckon
