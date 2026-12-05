# Changelog: build-release

Each release entry lists the engagement artifacts it affects (`affects: none`, `all`, or names such as `findings, opportunities`). The start-of-session version check reads these lines.

## 1.0.0 - 2026-12-05
- affects: none
- Renamed to pm-toolkit. The engagement record moved from `engagement/record.json` to `workspace/record.json`, and in-house work keeps a record per initiative. No change in behaviour.

## 0.15.0 - 2026-11-30
- affects: none
- After a turn that saves a deliverable, the skill reviews it for lessons with `shared/scripts/lessons.py` (log each correction, fixed failure or shortcut, or record none). Lessons stay in a client repository's `notes/lessons.md`, or go to the `pm-toolkit-ops` lessons inbox for the weekly review; no card is posted. In Claude Code, the contract Stop hook checks this per turn. In a test of 10 two-turn sessions with a planted owner correction and 10 controls with routine follow-ups, all 10 corrections were logged as lessons and 10 of the 11 lessons were judged worth keeping in a blind review. The one lesson from a control was a tooling note, judged not worth keeping.

## 0.14.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` now lists the steps this skill's instructions already require (the evidence check and the run log). If a run ends without one, the plugin's Stop hook names it once and lets the run finish on the second try, recording a miss. Steps for client repositories or saved documents apply only then. The skill's instructions are unchanged. In a contracts-off against contracts-on test (two real-site conversion-design tasks and the kayak audit, four runs each), the density review and prototype check ran in 8 of 8 design runs with contracts against 7 of 8 without, scorer results were within run-to-run spread, and runs took 8% less time on average. Ten quick questions caused no blocks.

## 0.13.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` lists trigger phrases the plugin's routing hook matches against your prompt, so Claude is told which skill to load. The skill's instructions are unchanged. In a hook-against-no-hook test on 63 routing cases, two runs each, the right skill loaded in 126 of 126 runs with the hook and 118 of 126 without, with no new false triggers.

## 0.11.0 - 2026-11-22
- affects: none
- Each run in a client repository ends with a line in `notes/runs.jsonl` (`shared/scripts/log_run.py record`), and the owner's rating or correction is added with `log_run.py review`. Artifact stamps now record the host (claude-code, claude-code-cloud, claude-chat, cowork, codex). Old stamps without a host still validate.

## 0.10.0 - 2026-11-21
- affects: none
- Long documents get the house review by copy-reviewer, which must pass (correctness and voice of 8, or a recorded second round); budgets have defaults by document type, and one over 1,500 words needs a stated reason (shared/writing-standard.md).
- Writing standard: Paul Graham, Ben Thompson and Howard Marks are the primary model, with what to take from each; views are stated as claims without hedged openers ("To me", "I think"), which the writing check now fails.
- Points the model to `shared/writing-standard.md` for answers and replies, in the user's voice.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
- Description narrows readiness to the software release (tests, deployment, rollback), leaving launch readiness for staff and stores to product-launch.
- Description covers your own company's product; the business rollout to staff and stores goes to the new product-launch skill. In-house releases follow the company's change-management approvals per `shared/in-house.md`.

## 0.8.1 - 2026-11-20
- affects: none
- Sizes the process to the risk. Routine text, image or content changes on a site with previews and one-step rollback get approval, preview, publish, live check and rollback, and nothing more. Evidence goes in the engagement record only when one exists, and answers no longer name files or scripts they haven't seen. In the 0.8.0 blind eval, the forced skill scored 4–6 vs 8 on an urgent copy change and a late-night refund change for adding Lighthouse runs, an evidence log and a validation script; 0.7.3 did the same.

## 0.8.0 - 2026-11-20
- affects: none
- Existing release evidence stays valid; new candidates add the customer-message walkthrough. Additions beyond the agreed outcome or boundary go to the owner as a scope change, with timeline and cost, and are held until approved; the shared/the-algorithm.md check shapes the draft client question. Implementation needed for agreed scope is not a scope change, and routine copy and configuration changes skip the check. A newly required legal control holds the release until built or decided. New or rebuilt booking, ordering and lead flows get a customer walkthrough in staging; smaller changes cover the messages they touch.

## 0.6.1 - 2026-11-15
- affects: none
- Picks up the shared answer style in shared/evidence-rules.md: lead with the answer, no caveat or gaps sections.

## 0.5.0 - 2026-11-14
- affects: record
- New skill, split from software-delivery-agency. Gate fixes: clearer trigger description. Artifacts it writes carry stamps and validate against the shared schemas.
