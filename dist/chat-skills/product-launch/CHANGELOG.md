# Changelog: product-launch

Each release entry lists the engagement artifacts it affects (`affects: none`, `all`, or names such as `findings, opportunities`). The start-of-session version check reads these lines.

## 1.0.0 - 2026-12-05
- affects: none
- Renamed to pm-toolkit. The engagement record moved from `engagement/record.json` to `workspace/record.json`, and in-house work keeps a record per initiative. No change in behaviour.

## 0.15.0 - 2026-11-30
- affects: none
- After a turn that saves a deliverable, the skill reviews it for lessons with `shared/scripts/lessons.py` (log each correction, fixed failure or shortcut, or record none). Lessons stay in a client repository's `notes/lessons.md`, or go to the `pm-toolkit-ops` lessons inbox for the weekly review; no card is posted. In Claude Code, the contract Stop hook checks this per turn. In a test of 10 two-turn sessions with a planted owner correction and 10 controls with routine follow-ups, all 10 corrections were logged as lessons and 10 of the 11 lessons were judged worth keeping in a blind review. The one lesson from a control was a tooling note, judged not worth keeping.

## 0.13.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` lists trigger phrases the plugin's routing hook matches against your prompt, so Claude is told which skill to load. The skill's instructions are unchanged. In a hook-against-no-hook test on 63 routing cases, two runs each, the right skill loaded in 126 of 126 runs with the hook and 118 of 126 without, with no new false triggers.

## 0.10.0 - 2026-11-21
- affects: none
- Long documents get the house review by copy-reviewer, which must pass (correctness and voice of 8, or a recorded second round); budgets have defaults by document type, and one over 1,500 words needs a stated reason (shared/writing-standard.md).
- Writing standard: Paul Graham, Ben Thompson and Howard Marks are the primary model, with what to take from each; views are stated as claims without hedged openers ("To me", "I think"), which the writing check now fails.
- New skill. Plans the business rollout of a product, sized by tier: a readiness checklist with evidence per line, pilots with a representative mix of sites and a decision rule agreed in advance, rollout waves with gates, role-based enablement including pay and credit effects, communications, adoption tracking and a post-launch review. Hands the software release to build-release and the readout to measurement.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
