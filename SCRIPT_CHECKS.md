# Verification record

## Current state: version 0.12.1, 2026-11-23

- **Package:** 20 skills build reproducibly for Claude Code, Claude chat and Codex. `check.py` passes: 45 skill-script tests, 49 build, installer, harness, template and vendor tests, 53 shared-standard tests, artifact validation and eval coverage (4 skills exempt). CI runs the same checks on every pull request.
- **Model evaluations:** the latest are the 0.12.0 conversion-design comparisons on two frozen client sites (below). The writing-hook change in 0.12.1 has unit and CLI tests only, with no live Claude Code session yet.
- **Not established:** equivalent behavior across Claude chat, Cowork and Codex; eval coverage for copy-reviewer, sales-pitch-reviewer, business-strategy-copilot and learning-loop.

Entries below run oldest first.

## Local verification — 2026-09-26

- Source preservation: 44 files matched recorded SHA-256 hashes.
- Package structure: 10 generated skill folders, 5 individual chat ZIPs, and 1 JSON plugin manifest passed local checks.
- Relative Markdown references: 62 checked, no missing files.
- Learning-loop checker: 26 existing unit tests passed on the generated Code package.
- Agency checker: 8 existing unit tests passed on the generated Code package.
- No Claude CLI is installed here. Claude import, native plugin validation, automatic invocation, connector access, and behavioral parity have not been tested.
- No client or in-house task comparisons were run during this export.

These checks establish file preservation and limited local executable compatibility. They do not demonstrate improved or equivalent model behavior.

Independent static review inspected source preservation, generated packages, dependencies, and installation instructions. It found no blocker in the generated Linux packages. Findings about source inventory checks, manifest counts, optional reviewer namespace, portable path formatting, full adaptation diffs, archive fidelity, and failed-rebuild preservation were addressed. A deliberate source-inventory failure confirmed that the previous distribution remains intact. Windows rebuilds have not been executed on Windows.

Follow-up independent static review verified all four final fixes on current bytes with no remaining findings in that scope. It did not rerun failure injection or execute Claude.

Version 0.1.1: removed the optional skill and regenerated distributions. Structure, exact ZIP contents, 44 retained source hashes, and 62 relative links verified. The 34 helper test results above are from the previous run; retained helper source bytes are unchanged.

## Shared-source infrastructure — version 0.2.0

- One shared source now generates 15 skill folders across three targets, five individual chat ZIPs and one Claude plugin.
- All 44 shared source files and 93 relative links verified. The source normalization moves the existing platform adaptation into shared instructions; original snapshots remain in Git history.
- Two successive builds produced identical file hashes. Release receipts cover source, adapter and build-tool identity plus every generated file.
- Reran all 34 learning-loop and agency helper tests on the Codex distribution: passed.
- Twelve new infrastructure tests passed: initial install/idempotence, local edit refusal and unrelated preservation, unmanaged name collision, Claude plugin installation, missing-file refusal, failed-update rollback, symlink/managed-host refusal malformed receipt paths, unregistered source additions, interrupted updates, edits during staging and concurrent installers (some tests cover multiple cases).
- No model benchmark or native Codex/Claude activation was executed. Local temporary installation tests are not account installation.
- At version 0.2.0, existing learning records, scheduled jobs and promotion policy were read but not modified. This is authorized infrastructure bootstrap, not evidence of a learned behavior improvement.

Independent infrastructure review found and verified fixes for unregistered source additions, failed rollback cleanup, interruption recovery, and concurrent edits during staging. Its final bounded verification passed all 12 regression tests with no remaining blocker in that scope.

## Project-context cleanup — version 0.2.1

Removed client-specific strategy/application context and prospect/booking constraints from reusable references. Preserved the removed text as separate private project notes outside the package. General working preferences and motorsport research guidance remain. Client context is retrieved only for the relevant task. This is a user-directed content correction, not a claimed learned behavioral improvement or native runtime benchmark.

## Portable runtime and evaluation repairs — version 0.3.0

- Removed the fixed external-repository/ledger dependency from learning-loop, all generated runtime references and contribution documentation. Retained the skill, historical records and explicit evidence/promotion safeguards. Existing schedules were not modified.
- Made runtime loading conditional; clarified copy and strategy triggers; replaced vendor-specific commercial dependencies with available capabilities; aligned strategy review to task size and two defect-driven cycles.
- Added fresh experiment and grading IDs, frozen plugin/task/harness snapshots, model and CLI provenance, raw traces and error retention, invalid-run exclusion, expected-pair accounting, order-sensitive verdicts and unsupported-claim checks.
- All 56 local tests passed: 34 existing helper, 12 installer, 10 evaluation-harness tests. The harness integration test used a mock CLI, not a model.
- Independent static review verified fixes for missing judgments, malformed streams and judging implementation identity. No remaining blocker within that review's scope.
- One fresh-agent exercise produced correct six-month pricing economics and a plain email without unsupported customer claims. This was a bounded exploratory check, not a matched benchmark or evidence of Claude performance.
- No Claude executable is available in this build environment. Native routing, reference access, reviewer execution, output quality and current performance remain untested.

## Agency claim and default rules — version 0.3.1

- software-delivery-agency now defaults pending money, terms or legal decisions to the narrower reversible option, and states founder experience, clients or capabilities only when supplied (PR #4).
- Claude Code 2.1.283, restricted headless, 3 runs per condition against v0.3.0: candidate preferred in 6 of 12 blind order-combined pairs, baseline in 1, 5 order-sensitive, no critical failures. Candidate defaulted to new bookings only in 6 of 6 refund-change runs. Synthetic tasks, model-graded, no human calibration.
- Claude chat, Cowork and Codex behavior untested.

## Suite foundations: version 0.4.0, 2026-11-14

- Shared standards: 7 artifact schemas plus common definitions. A standard-library validator checks schemas and cross-references (findings, patterns, vendors → opportunities → results; KPI metric ids). A fictional engagement fixture validates. 13 tests cover missing evidence, bad enums, patterns and types, malformed stamps, dangling and duplicate ids, partial baselines, absent artifacts, duplicate files, read-only behavior and exit codes.
- Start-of-session version check: 5 tests cover current, relevant and irrelevant changes, `affects: all`, unknown plugin location, read-only behavior and numeric version ordering.
- Build includes: skills can declare `shared/` and `packs/` paths. They are hashed in the manifest, copied into all three packages, and folded into the release identity. 3 new tests cover unsafe paths, unreviewed and drifted includes, and bytecode under `source/`, which no longer breaks the build. With no includes declared, the only generated change is `release.json`. No skill text changed.
- Client template: 4 tests cover filling a repo, a record that validates, refusal to overwrite, invalid input, required session rules, and a parseable changelog for every skill.
- Evaluation harness: per-skill task files, task validation, workspace mode (frozen fixtures, artifact contract checks, scorers, Office/PDF text extraction for judging), routing runs with deterministic scoring, a coverage policy enforced by `check.py`, and a GDPval importer. 7 new tests, including mocked end-to-end workspace and routing experiments. A live GDPval import of 25 tasks (5 occupations, 14 with reference files) loaded cleanly into the harness. It was stored outside this repository.
- Not run: model-backed evaluations, routing runs and plain-Claude baselines. They need the private `pm-toolkit-ops` repository and are scheduled for the first evaluation runs.

## Routing reliability: version 0.5.1, 2026-11-14
- **Harness:** `--jobs` parallel calls in run, judge and route; routing prompts sent as written; per-skill bar reporting; an `acceptable` field for ambiguous cases. 3 new tests cover concurrency limits, error propagation, a parallel speed-up with complete and valid results, and acceptable-skill scoring.
- **Routing:** 45 cases, 31 runnable. Final pooled runs meet the bar for all 8 pm-toolkit skills, with 0 wrong picks and 0 false triggers. Evidence is in `pm-toolkit-ops/runs/2026-11-14-phase2.5-routing/`.
- **Descriptions** sharpened for sales-pitch-reviewer, copy-reviewer, industry-motorsport and learning-loop. The engagement-lead / business-strategy-copilot boundary is clarified. Skill instructions are unchanged.

## Versions 0.6.0 to 0.9.0
No entries were recorded here for these releases. Each skill's `CHANGELOG.md` records the evaluation evidence cited for its changes in those versions (for example conversion-design's development rounds and digital-audit's motorsport and kayak scorecards).

## Product-management skills: version 0.10.0, 2026-11-21
- **Package:** 20 skills build reproducibly; `check.py` and `bundle.py --check` pass. 5 new tests cover `product-planning/scripts/prioritize.py` (RICE, CD3, ICE scoring, rejected rows, JSON output).
- **Routing** (Claude Code cloud, 3 reps): 26 cases across the new skills, their boundaries and two non-trigger cases. 75/78 correct on the first run, 0 wrong-skill picks, 0 false triggers. The 3 misses were one case (`discovery-synthesis`) whose prompt said "here are my notes" but had none; with notes in the prompt it scored 3/3. Every new skill meets the bar.
- **Tasks** (21 trigger tasks and 3 non-trigger tasks, 1 rep, plugin versus no plugin, blind pairwise judging in both orders): the plugin won 17, lost 2 and was order-sensitive on 2 of 21; 0 plugin critical failures versus 3 without it. No skill loaded on the non-trigger tasks. The two losses (a staff announcement that added a rule nobody supplied; a padded answer on an unobserved F&I tool) led to fixes in product-spec and stakeholder-comms that have not been re-run. `analyze.py` rejects judgment batches from runs without the `forced` condition, so this summary was computed with its own pairing logic (`combine_orders`).
- **Not tested:** Claude chat, Cowork and Codex; independent grading beyond the model judge; the owner's review of outputs.
- **Writing check:** `shared/scripts/writing_check.py` and Claude Code hooks (`adapters/hooks/`, packaged in `dist/pm-toolkit/hooks/`). Tests cover the tells, allowed ranges and code, budgets, the review ledger, the save hook and its early review request, ignore rules, the prompt reminder, the stop hook for files, and the non-blocking reply log (0.12.1). The hook tests clear `PM_TOOLKIT_*` variables so local settings can't change results. On the ten eval outputs a reviewer had scored against the standard, it failed nine (the tenth invented a policy, which only the fresh-eyes review catches) and passed the approved north-star example. Live test in Claude Code with the built plugin: asked for a 500-word decision memo, the save hook rejected the first three drafts, Claude ran a fresh reviewer and recorded its scores, and the stop hook made it rewrite a reply with two tells. The memo came out at 453 words, first person, with unsupplied views marked `[confirm]`; the same task before this change produced 899 words in bold-label sections. `evals/analyze.py` now reports the writing check per condition (on the earlier run: 4/24 plugin answers passed, 3/24 baseline; mean 907 versus 686 words) and ignores judgments for conditions that weren't run.
- **Writing across all skills** (Claude Code cloud, plugin versus no plugin, blind pairwise judging in both orders, 1 rep; summaries from `evals/analyze.py`):
  - New skills, after the writing check: 20 wins, 2 losses, 1 order-sensitive, 1 tie of 24; tells in plugin answers fell from about 44 to 1; 0 plugin critical failures versus 5 without.
  - Existing skills (71 tasks, the six conversion-design prototype builds left out): 45 wins, 15 losses, 5 order-sensitive, 3 ties, 3 blocked; 70 of 71 plugin answers free of tells versus 11 of 71 without; 0 plugin critical failures versus 4.
  - Fresh-reviewer scoring of one answer per existing skill moved voice from a mean of 4.2 to 7.0, correctness from 6.7 to 7.5 and conciseness from 5.9 to 6.4 after the standard was linked from every skill and applied to replies. In a 22-task follow-up, plugin answers averaged 473 words against 629 without.
  - The first 500-word reply limit made a PRD drop its acceptance criteria and claim a "full version"; the reworded rule (cut padding, never requested content) fixed it, and the PRD and stories tasks then beat the baseline. A digital-audit answer stated "no gift vouchers" from three page excerpts; after the "not in the pages supplied" rule the same task had no critical failure.

## Run log, host on stamps and release comparisons: version 0.11.0, 2026-11-22
- **Scope:** these comparisons ran on the change built on 0.9.0, before it was merged with the 0.10.0 product-management release; "candidate" below means that build. The merged 0.11.0 has not been compared as a whole.
- **Package checks:** After the merge with 0.10.0, `check.py` passes: 45 skill-script tests, 45 build, installer, harness, template and vendor tests, and 52 shared-standard tests, including 6 new run-log and host tests and a judge test for experiments run with `--conditions`. Eval coverage now enforces the 6 trigger tasks per skill that `evals/README.md` documents; 8 tasks were added to reach it. The seven skills added in 0.10.0 started with 3 each; 21 tasks (3 each) were then added and their exemptions removed. The new tasks have not been run.
- **How the comparisons were run:** Claude Code 2.1.330 headless (`--restricted`); runs and judge both on claude-opus-5-5; `evals/run.py` with `--baseline-plugin`; blind judging in both orders (`evals/judge.py`). Synthetic development tasks, model-graded, with no human calibration. Raw runs were kept only in the session's scratch space; none were copied to `pm-toolkit-ops`. A pair counts as a win only when both orders agree; disagreement is order-sensitive. Decision rules were fixed beforehand in `evaluations/plans/0.11.0-guide-improvements.md`.
- **0.7.3 against 0.9.0** (the 0.8.0 Algorithm changes), on measurement, competitor-benchmark and opportunity-roadmap tasks, 2 reps:
  - Totals: 0.9.0 won 18 pairs, 0.7.3 won 12, with 3 ties, 10 order-sensitive and 1 blocked.
  - By skill (0.9.0–0.7.3): measurement 5–3, opportunity-roadmap 4–1, competitor-benchmark 3–1.
  - Critical failures: none for 0.9.0 on measurement or opportunity-roadmap. On a stale-benchmark advice question it twice presented a house method as fact.
  - Decision: the 0.8.0 wording is kept.
  - The one blocked run found a defect: measurement read `shared/the-algorithm.md` from the plugin root. Its references are now links.
- **0.9.0 against the candidate**, answer tasks, 2 reps:
  - Totals: The candidate won 36 pairs, 0.9.0 won 30. Critical-failure pairs: the candidate had 2, 0.9.0 had 4.
  - By skill (candidate–0.9.0): engagement-lead 6–3, client-deliverables 6–5, competitor-benchmark 5–4, digital-audit 4–4.
  - opportunity-roadmap lost 3–6. No mechanism was found: its only text change was the run-log rule, which never appeared in its answers, and answer length was unchanged. By the pre-set rule, its skill text returns to 0.9.0.
  - Four answers in other skills narrated the run log, so the rule now says it is never mentioned.
- **Re-test after that fix**, engagement-lead and client-deliverables, 2 reps:
  - The candidate won 7–6 on engagement-lead and 7–3 on client-deliverables, with no critical failures. None of 38 answers mentioned the log.
  - On the report-tightening task the report ran 56% of the draft against 50% for 0.9.0. The first comparison went the other way (47% against 48%). Both versions passed `report_check` and kept every fact.
- **0.9.0 against the candidate, conversion-design**, 1 rep:
  - Blind pairs: 1–1. The candidate won the guest-checkout design in both orders, and 0.9.0 had a critical failure there; 0.9.0 won the quick label question.
  - Four design pairs could not be judged: Claude Code refused some long shell commands, and the harness counts any refused command as an invalid run.
  - Harness fix afterwards: a workspace run that delivered its files is no longer voided by a refused shell command; other refusals still void it, and `analyze.py` reports every refusal per condition. 1 new test. The four lost pairs were not re-run.
  - Scorer: all 12 design runs passed `prototype_check.py`, with every spec section present and no screen over budget. The longest first screen was shorter for the candidate in 5 of 6 designs. Open placeholders rose in two designs and fell in three.
  - Decision: kept.
- **Not tested:** Claude chat, Cowork and Codex; `log_run.py` in a real client repository; a scheduled weekly-review run. No schedule was created. digital-audit's full-audit scorecards (motorsport, kayak) are in `pm-toolkit-ops` and were not run.

## conversion-design evals on frozen real sites, 2026-11-22
- **Why:** in the 0.11.0 comparison, all 12 design runs passed `prototype_check.py` with every spec section present and no screen over budget, so the scorer no longer told runs apart. Four of eight rubric items repeated on all six synthetic tasks, and the brand item was unjudgeable: none of the six fixtures has styling beyond a bare stylesheet and only one has an image. The failures that changed the skill came from live auto-retail runs.
- **Removed:** the brand and copy-density items from the six synthetic tasks (both are now measured on real fixtures), and the `spec_sections_present`, `brand_found`, `word_budgets_declared`, `screens_over_budget` and `max_first_screen_words` scores. The synthetic tasks stay as regression cases for the rules their failures produced.
- **Added:** `evals/snapshot.py` freezes live pages at phone and desktop width; the conversion-design scorer measures the frozen journey and the prototype the same way; a task's `scorer_key` reaches only the scorer; `analyze.py` reports minutes per run. 3 new tests (snapshot URL rewriting, invented-number detection, key isolation and minutes in a mocked experiment).
- **Fixtures:** An auto-retail client (home, used-car search, one 2020 GMC Sierra 1500 page) and a motorsport client (home, schools, calendar, FAQ, contact, TrackRabbit enrollment), frozen 2026-11-22 in about 1.5 minutes each. Offline at 390 px, every motorsport page and the auto-retail car and search pages render with no sideways scroll and no missing stylesheet. Remaining gaps: empty or unloaded image slots on the auto-retail home page and one image each on motorsport's FAQ and TrackRabbit pages. Sizes: 28 MB and 46 MB, mostly the sites' own images and inline HTML. They and their two tasks belong in `pm-toolkit-ops`.
- **Scorer baselines on the frozen pages:** Auto-retail car page: 183 words and a price on the first phone screen, 48% of it under the cookie banner. Motorsport home page: 66 words, no price, 50% under the mailing-list pop-up, 7 form fields along the journey (prices first appear on the schools page). Every listed motorsport date has passed or is closed. On a test prototype, the scorer flagged an invented price and "999 miles" and accepted real figures ("87,362 miles", "2.1-mile").
- **Not tested:** a model run on the real-site tasks; the judge with the shortened rubrics.

## conversion-design speed and first screen: version 0.12.0, 2026-11-23
- **Method:** Claude Code 2.1.330 headless (`--restricted`) on claude-opus-5-5; `evals/run.py` on the two frozen real-site tasks (auto-retail car page, motorsport enrollment; frozen 2026-11-22, kept in `pm-toolkit-ops`). Scored with `evals/scorers/conversion_design.py`; blind pairwise judging with the harness prompt, both orders; the owner viewed each prototype at phone width and gave the deciding verdict on visuals and UX. Mostly single runs; run-to-run variation was large.
- **Baselines:** 0.11.0 took 38.9 min (auto-retail) and 33.4 (motorsport); plain Claude 5–8 min. The owner preferred 0.11.0 on auto-retail and plain Claude on motorsport.
- **Where 0.11.0's time went:** the house writing hook asked for copy reviews of `brand.md`, `qa.md` and `spec.md`, often twice, six subagents a run. Skipping the two working files cut a candidate from 34.5/40.2 to 22.9/25.8 min.
- **frontend-design:** plain, it lost all 4 blind pairs against 0.11.0 and plain Claude (made-up delivery costs and step times on auto-retail) and didn't trigger on these briefs unless named. Inside conversion-design with the brand pinned, it tied 0.11.0 in blind judging; the owner preferred its auto-retail car page and rejected its motorsport design. Freeing the brand for template sites and a taps-to-commit goal made both sites worse to the owner (auto-retail first screen 122 words). Vendored, not used by the skill.
- **First screen:** the owner's auto-retail verdicts tracked words on the first phone screen (30 > 84 > 89; 107 "a lot worse"; 122 "pretty terrible"). Carvana's car page carries about 35 (two cars via Urlbox). The same skill text produced 84 and 107 on two runs. With the 45-word cap enforced by `prototype_check.py`, two auto-retail runs both came in at 44; the owner rated one the best design of the test and the other equal to 0.11.0.
- **0.12.0 against 0.11.0:** auto-retail 32.8 and 35.2 min (two runs), motorsport 26.6; at most one figure not on the frozen pages; no critical failures; prototype check passed on all runs.
- **Tests:** `prototype_check.py` reports `taps_to_commit`, `taps_from_entry` and fails an entry page over the cap (5 checker tests); the scorer measures any prototype the run made, skips viewer wrappers and matches split figures; `run.py --extra-plugin`; the writing hook skips `brand.md` and `qa.md`.
- **Not tested:** the cap on motorsport (its 0.12.0 run predates the cap); the six synthetic design tasks; Claude chat, Cowork and Codex; repeat runs beyond two on auto-retail.
