# Changelog: digital-audit

Each release entry lists the engagement artifacts it affects (`affects: none`, `all`, or names such as `findings, opportunities`). The start-of-session version check reads these lines.

## 1.0.0 - 2026-12-05
- affects: none
- Renamed to pm-toolkit. The engagement record moved from `engagement/record.json` to `workspace/record.json`, and in-house work keeps a record per initiative. No change in behaviour.

## 0.15.0 - 2026-11-30
- affects: none
- After a turn that saves a deliverable, the skill reviews it for lessons with `shared/scripts/lessons.py` (log each correction, fixed failure or shortcut, or record none). Lessons stay in a client repository's `notes/lessons.md`, or go to the `pm-toolkit-ops` lessons inbox for the weekly review; no card is posted. In Claude Code, the contract Stop hook checks this per turn. In a test of 10 two-turn sessions with a planted owner correction and 10 controls with routine follow-ups, all 10 corrections were logged as lessons and 10 of the 11 lessons were judged worth keeping in a blind review. The one lesson from a control was a tooling note, judged not worth keeping.

## 0.14.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` now lists the steps this skill's instructions already require (the worksheet check, findings validation and the run log). If a run ends without one, the plugin's Stop hook names it once and lets the run finish on the second try, recording a miss. Steps for client repositories or saved documents apply only then. The skill's instructions are unchanged. In a contracts-off against contracts-on test (two real-site conversion-design tasks and the kayak audit, four runs each), the density review and prototype check ran in 8 of 8 design runs with contracts against 7 of 8 without, scorer results were within run-to-run spread, and runs took 8% less time on average. Ten quick questions caused no blocks.

## 0.13.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` lists trigger phrases the plugin's routing hook matches against your prompt, so Claude is told which skill to load. The skill's instructions are unchanged. In a hook-against-no-hook test on 63 routing cases, two runs each, the right skill loaded in 126 of 126 runs with the hook and 118 of 126 without, with no new false triggers.

## Unreleased
- affects: none
- Pruned SKILL.md from 1,800 to about 1,400 words with no change in what an audit produces. Passes 1 and 6 point to playbook §1 and §5–6 instead of restating them; outputs defer to playbook §8 and `shared/evidence-rules.md`; the test-send procedure and follow-up re-run moved to `references/follow-up.md`, loaded only with a client grant. Deleted `references/method.md` and `references/rendered-checks.md`, which nothing had linked to since 0.7.0.
- Kept the pass 7 review checklist although it repeats passes 1–6: removing it cut held-out expert coverage from 0.73 to 0.50 (8 runs each), and restoring it brought coverage back to 0.73.
- Pass 6 ends with `scripts/worksheet_check.py`, which fails a benchmark section that cites fewer than 3 comparables unless failed fetches are recorded (`Web access failed:` with the URL and error). In the ablation runs, 10 of 28 kayak audits across versions wrote the benchmark as "not done" without trying a single fetch.

## 0.11.0 - 2026-11-22
- affects: none
- Each run in a client repository ends with a line in `notes/runs.jsonl` (`shared/scripts/log_run.py record`), and the owner's rating or correction is added with `log_run.py review`. Artifact stamps now record the host (claude-code, claude-code-cloud, claude-chat, cowork, codex). Old stamps without a host still validate.

## 0.10.0 - 2026-11-21
- affects: none
- Long documents get the house review by copy-reviewer, which must pass (correctness and voice of 8, or a recorded second round); budgets have defaults by document type, and one over 1,500 words needs a stated reason (shared/writing-standard.md).
- Writing standard: Paul Graham, Ben Thompson and Howard Marks are the primary model, with what to take from each; views are stated as claims without hedged openers ("To me", "I think"), which the writing check now fails.
- With excerpts or a partial site, a missing path, product or proof is "not in the pages supplied" rather than a finding that the site lacks it. A 0.10.0 eval run stated "no gift vouchers" and "no group path" from three page excerpts.
- Points the model to `shared/writing-standard.md` for answers and replies, in the user's voice. Answers carry no section about what wasn't checked; gaps go in `not_assessed`.
- Instruction text drops not-X-but-Y contrasts and dashes (shared/writing-standard.md); meaning unchanged.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
- Description covers your own company's site as well as a client's; in-house findings go to the team's workspace per `shared/in-house.md`.

## 0.9.0 - 2026-11-21
- affects: none
- Pass 2 uses `shared/scripts/capture.py` for pages that block automated browsers (Urlbox fallback when a key is set up), instead of auditing them from page source.

## 0.8.2 - 2026-11-20
- affects: none
- **Fix:** `scripts/render_check.py` named every screenshot after the URL's last path segment, so pages ending in `/` all became `index-*.png` and overwrote each other. Names now use the host and full path and are unique per URL, including on case-insensitive disks (macOS, Windows) and when a numbered duplicate matches a real page such as `/item-2`, with unit tests. The first-screen file name now changes only the final `.png`, so a URL or output folder containing `.png` no longer reports a file that doesn't exist. Split out of the rejected 0.7.4 candidate (PR #17), whose instruction changes did not ship.

## 0.8.0 - 2026-11-20
- affects: findings
- Treats the whole experience as the product (shared/the-algorithm.md). With a test send recorded in `authorizations` (with where the grant is saved and an observation window), sends one marked test request from an agency-controlled address, still stopping before payment, and saves every follow-up with its timing. Overdue promised messages are findings; ones not yet due go under `not_assessed` with the date the observation window closes, and the skill can be re-run for the follow-up log alone once it does, updating the owner summary and telling the owner which findings changed. Without an authorization, records the follow-up the site promises and puts a test send in the access request. Deletion candidates become findings or quick fixes. Both are on the pass 7 review list.

## 0.7.3 - 2026-11-16
- affects: findings
- Competitive benchmarking is now part of the audit (owner's request on the playbook review). It covers 3–5 comparables (direct, adjacent and best in class), a stage × business table, and themes that each cite a competitor example. Fictional or test businesses are benchmarked against real ones of the same kind.

## 0.7.2 - 2026-11-16
- affects: findings
- Adds a proposition-verdicts pass (sells the experience, proof where people decide, objections, choosing, distinctiveness). Themes must recommend a path for every buyer group without one and fix every failed verdict. In 0.7.1 the mandatory checks crowded out the strategic moves on the motorsport audit: separate paths for groups went from 3/4 to 0/4, selling the experience from 4/4 to 1/4. It held its gains on the held-out kayak site.

## 0.7.1 - 2026-11-16
- affects: findings
- Every pass writes a section of audit-worksheet.md before the next starts, and the owner summary is written from it: buyer map table, per-page first-screen verdicts against five questions, a logged booking-flow test (quantities, totals, dates, errors, back and refresh, dialogs, analytics), buyer journeys, a facts-and-freshness table, market position, then themes and a review against common misses. 0.7.0 failed the held-out scorecard: it opened screenshots without judging them, dropped flow testing, and finished in 2–3 minutes.

## 0.7.0 - 2026-11-16
- affects: findings
- Rebuilt around the conversion-audit playbook (packs/playbooks), mined from the owner's real audits and the motorsport redesign. The audit runs in passes: buyer map, rendered journeys per buyer, proposition, freshness, market position with competitors and verification, synthesis into 3–5 moves with Option A/B, and a fresh review. Owner-facing writing standards come from the owner's feedback.

## 0.6.1 - 2026-11-15
- affects: none
- Narrowed to engagement work. Quick advice questions are excluded from the description: across three owner reviews, plain Claude was preferred on those.
- Slimmed to workflow, tools and output order, with a shared answer style: lead with the answer, no caveat or gaps sections, no process narration. In blind review the owner preferred plain Claude in 7 of 9 answers, citing caveats, length and actionability. The answer style sits in the skill itself, and answers match the size of the question.

## 0.6.0 - 2026-11-14
- affects: findings
- New skill. Writes evidenced, impact-ranked findings after rendered checks (scripts/render_check.py) and running the real journey.
- Always runs scripts/render_check.py first (it falls back to Node Playwright).
- Judges the proposition as a buyer: first screen at each width, selling the experience, offer differentiation, upsell value, and repeated steps.
- render_check.py adds first-screen screenshots and measures (headline visibility, words, image share); desktop default is now 1366×700.
- Applies shared/design-principles.md and names the broken principle on design findings.
- Gate fixes: no process narration without a client folder.
- Gate run 2 fixes: no appeals to experience or assumed traffic; effort labelled as judgment.
