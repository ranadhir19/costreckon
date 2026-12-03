# Compliance record — costreckon

Recorded 2026-12-03, at build time, against the standing
pre-publication checklist (IP/legal compliance gate, 2026-11-10).
costreckon is gated by its own harness in `validate.py`.

1. **Name** — `costreckon`, coined compound; collision-checked
   2026-12-03 (GitHub `in:name` 0, PyPI 404, npm 404 — npm
   re-verified by direct registry read at build); evidence in
   NAME_CHECK.md.
2. **Originality** — original build, commissioned 2026-12-03. The
   five waste classes are the conventional taxonomy of LLM cost
   engineering, independently evidenced from primary sources
   (provider pricing documentation; FrugalGPT; RouteLLM; the GPT
   Semantic Cache experiments) in the design study. The detectors,
   the measurable/speculative estimation discipline, and the
   verification mode are this build's own design, specified from a
   gap analysis of existing tooling (gateways meter going forward;
   nothing audited historical logs per class). No third-party code,
   name, copy, or structure is used. The source that prompted the
   study — a social-media reel posing the "cut the LLM bill"
   interview question — contributed the problem framing only; its
   text, phrasing, and branding appear nowhere in this repo.
3. **Copy** — README, this record, and all docs authored for this
   build. Statistics quoted in the README are attributed to their
   primary publishers (Menlo Ventures, McKinsey, Capgemini, arXiv
   papers, provider pricing pages), never to the prompting source.
4. **LICENSE** — MIT, complete standard text, © 2026 Ranadhir
   Ghosh, at repo root.
5. **Dependencies** — **none**: Python 3 standard library only, by
   design (the auditor must run offline, on a user's own logs, with
   no install step and no network access). Stated explicitly per
   the checklist. No dependency licences are therefore engaged.
6. **Vendored code & assets** — the only carried-over artefacts are
   the validation probe's own fixtures (tests/fixtures/: two
   synthetic request logs and their ground-truth manifest), authored
   for this project in the probe phase, generated from templates
   written for the probe, containing no third-party data. Their
   provenance and SHA-256 hashes are recorded in
   tests/fixtures/README.md; the copies are byte-identical to the
   probe originals (manifest hash e2dce0a8…, matching all three
   probe records). No third-party code, images, fonts, or data
   anywhere in the tree. Prices in the built-in table are facts
   (provider list prices, dated 2026-12-03), not creative content.
7. **Secrets scan + personal data** — validate.py runs the test
   suite (which loads every fixture), and the publication gate runs
   a secrets scan and a personal-data sweep over this exact tree:
   both pass. The fixtures are synthetic (invented prompts, invented
   account/order numbers used as payload tokens, no real names,
   addresses, or credentials). The employer-reference scan of this
   exact tree reports 0 candidate hits (validate.py stage 5).
8. **Read-back verification** — after publication, the pushed tree
   is read back and hash-compared file by file; the result is
   recorded in the build report that accompanies publication.
9. **Ledger entry** — this record, plus the design of record: the
   study at `~/workspace/your_files/LLM_COST_OPTIMIZATION_STUDY_2026-12-03.md`
   and the probe records (probe 1, V2, V3) retained with the probe
   artefacts.

Honesty note: costreckon's routing class is labelled speculative in
the tool's own output, by design — the audit prices a price spread;
it does not adjudicate answer quality, and no report it produces
sums speculative figures into its headline.
