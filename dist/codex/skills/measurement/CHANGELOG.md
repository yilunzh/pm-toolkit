# Changelog: measurement

Each release entry lists the engagement artifacts it affects (`affects: none`, `all`, or names such as `findings, opportunities`). The start-of-session version check reads these lines.

## 1.0.0 - 2026-12-05
- affects: none
- Renamed to pm-toolkit. The engagement record moved from `engagement/record.json` to `workspace/record.json`, and in-house work keeps a record per initiative. No change in behaviour.

## 0.15.0 - 2026-11-30
- affects: none
- After a turn that saves a deliverable, the skill reviews it for lessons with `shared/scripts/lessons.py` (log each correction, fixed failure or shortcut, or record none). Lessons stay in a client repository's `notes/lessons.md`, or go to the `pm-toolkit-ops` lessons inbox for the weekly review; no card is posted. In Claude Code, the contract Stop hook checks this per turn. In a test of 10 two-turn sessions with a planted owner correction and 10 controls with routine follow-ups, all 10 corrections were logged as lessons and 10 of the 11 lessons were judged worth keeping in a blind review. The one lesson from a control was a tooling note, judged not worth keeping.

## 0.14.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` now lists the steps this skill's instructions already require (the evidence check, artifact validation and the run log). If a run ends without one, the plugin's Stop hook names it once and lets the run finish on the second try, recording a miss. Steps for client repositories or saved documents apply only then. The skill's instructions are unchanged. In a contracts-off against contracts-on test (two real-site conversion-design tasks and the kayak audit, four runs each), the density review and prototype check ran in 8 of 8 design runs with contracts against 7 of 8 without, scorer results were within run-to-run spread, and runs took 8% less time on average. Ten quick questions caused no blocks.

## 0.13.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` lists trigger phrases the plugin's routing hook matches against your prompt, so Claude is told which skill to load. The skill's instructions are unchanged. In a hook-against-no-hook test on 63 routing cases, two runs each, the right skill loaded in 126 of 126 runs with the hook and 118 of 126 without, with no new false triggers.

## 0.11.0 - 2026-11-22
- affects: none
- Each run in a client repository ends with a line in `notes/runs.jsonl` (`shared/scripts/log_run.py record`), and the owner's rating or correction is added with `log_run.py review`. Artifact stamps now record the host (claude-code, claude-code-cloud, claude-chat, cowork, codex). Old stamps without a host still validate.
- **Fix:** references to `shared/the-algorithm.md` and `shared/evidence-rules.md` are now links, as in the other skills. In a 0.9.0 eval run (measure-kpi-tree, 1 of 12) the model read `shared/the-algorithm.md` from the plugin root instead of the skill folder, and the read failed.

## 0.10.0 - 2026-11-21
- affects: none
- After checking a result, name the question it raises about the mechanism and plan how to answer it; that is the next step for the readout.
- Executive readouts put open checks in next steps after the recommendation.
- Before calling a result, follow the change through the whole journey (downstream conversion and satisfaction), check attribution and tracking in the raw records, and check how the groups compared; name what wasn't checked, and call the result inconclusive if an unchecked explanation could reverse it.
- Readouts for executives use stakeholder-comms' executive readout format.
- Long documents get the house review by copy-reviewer, which must pass (correctness and voice of 8, or a recorded second round); budgets have defaults by document type, and one over 1,500 words needs a stated reason (shared/writing-standard.md).
- Writing standard: Paul Graham, Ben Thompson and Howard Marks are the primary model, with what to take from each; views are stated as claims without hedged openers ("To me", "I think"), which the writing check now fails.
- Points the model to `shared/writing-standard.md` for answers and replies, in the user's voice. Answers lead with the decision and carry no section about what is still unknown.
- Instruction text drops not-X-but-Y contrasts and dashes (shared/writing-standard.md); meaning unchanged.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
- Description covers your own company's product as well as client work; in-house work uses the team's own analytics and data sources per `shared/in-house.md`.

## 0.8.0 - 2026-11-20
- affects: none
- Adds turnaround (such as request-to-quote) to internal-tool measures, and inquiry-to-reply time as a possible KPI-tree child metric for lead and booking flows, per shared/the-algorithm.md step 4.

## 0.6.1 - 2026-11-15
- affects: none
- Picks up the shared answer style in shared/evidence-rules.md: lead with the answer, no caveat or gaps sections.

## 0.5.0 - 2026-11-14
- affects: kpi-tree, results
- New skill, split from software-delivery-agency. Gate fixes: clearer trigger description, a formula fallback when scripts can't run. Artifacts it writes carry stamps and validate against the shared schemas.
