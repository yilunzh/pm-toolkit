# Changelog: competitor-benchmark

Each release entry lists the engagement artifacts it affects (`affects: none`, `all`, or names such as `findings, opportunities`). The start-of-session version check reads these lines.

## 1.0.0 - 2026-12-05
- affects: none
- Renamed to pm-toolkit. The engagement record moved from `engagement/record.json` to `workspace/record.json`, and in-house work keeps a record per initiative. No change in behaviour.

## 0.15.0 - 2026-11-30
- affects: none
- After a turn that saves a deliverable, the skill reviews it for lessons with `shared/scripts/lessons.py` (log each correction, fixed failure or shortcut, or record none). Lessons stay in a client repository's `notes/lessons.md`, or go to the `pm-toolkit-ops` lessons inbox for the weekly review; no card is posted. In Claude Code, the contract Stop hook checks this per turn. In a test of 10 two-turn sessions with a planted owner correction and 10 controls with routine follow-ups, all 10 corrections were logged as lessons and 10 of the 11 lessons were judged worth keeping in a blind review. The one lesson from a control was a tooling note, judged not worth keeping.

## 0.14.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` now lists the steps this skill's instructions already require (benchmark artifact validation and the run log). If a run ends without one, the plugin's Stop hook names it once and lets the run finish on the second try, recording a miss. Steps for client repositories or saved documents apply only then. The skill's instructions are unchanged. In a contracts-off against contracts-on test (two real-site conversion-design tasks and the kayak audit, four runs each), the density review and prototype check ran in 8 of 8 design runs with contracts against 7 of 8 without, scorer results were within run-to-run spread, and runs took 8% less time on average. Ten quick questions caused no blocks.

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
- Points the model to `shared/writing-standard.md` for answers and replies, in the user's voice. Patterns are short paragraphs; "why it fits these buyers" comes from supplied facts or is labelled general knowledge.
- Instruction text drops not-X-but-Y contrasts and dashes (shared/writing-standard.md); meaning unchanged.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
- Description covers your own company's journey as well as a client's; links `shared/in-house.md`.

## 0.9.0 - 2026-11-21
- affects: none
- Screenshots are captured with `shared/scripts/capture.py` (dated; Urlbox fallback when a site blocks automated browsers).

## 0.6.1 - 2026-11-15
- affects: none
- Narrowed to engagement work. Quick advice questions are excluded from the description: across three owner reviews, plain Claude was preferred on those.
- Slimmed to workflow, tools and output order, with a shared answer style: lead with the answer, no caveat or gaps sections, no process narration. In blind review the owner preferred plain Claude in 7 of 9 answers, citing caveats, length and actionability. The answer style sits in the skill itself, and answers match the size of the question.

## 0.6.0 - 2026-11-14
- affects: benchmark
- New skill. Writes cited, dated borrow, adapt or avoid patterns from a stated comparable set.
- Uses shared/design-principles.md as the design standard.
- Gate fixes: no process narration without a client folder; only captured details, generalizations labelled.
- Gate run 2 fixes: no features attributed to named businesses before capture.
