# Changelog: copy-reviewer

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

## Unreleased
- affects: none
- The record command the writing hook suggests now names the hook's ledger folder (`PM_TOOLKIT_WRITING_STATE=...`). The hook reads reviews from the plugin's data folder, but a shell running the suggested command didn't have that folder set and wrote to `~/.cache/pm-toolkit-writing`, so recorded reviews never counted and the hook kept asking for them.

## 0.12.1 - 2026-11-23
- affects: none
- The stop hook no longer blocks the reply. It ran after the reply was on screen, so a block made Claude write the reply a second time and users saw both. A prompt hook now adds the reply rules to Claude's context before it answers, and the stop hook logs each final reply's check to `replies.jsonl` in the hook state folder, so the reminder's effect can be measured.
- A saved document that needs the house review gets the request when it's written, once per file, so the review happens before the final reply. If the stop hook still has to block over a document, it tells Claude not to repeat the earlier reply and to answer with one line on what changed.
- The hook tests clear `PM_TOOLKIT_*` variables first, so a local setting such as replies turned off no longer fails `check.py`.

## 0.10.0 - 2026-11-21
- affects: none
- The stop hook gives the documents and the reply two retries each per turn, so a required document review no longer uses up the reply's retries. A trial reply kept a process line after the review used both retries.
- In Claude Code, a recorded review counts only when the session transcript shows the humanizer skill was invoked (when installed) and a subagent was asked to review with copy-reviewer. A trial recorded a copy-reviewer score after using a general reviewer and skipping the humanizer.
- The house review runs the humanizer skill on the draft first, and covers saved documents over 150 words (was 400), so short executive documents get it. Owner review: a 330-word readout went out without a voice review and sounded like AI.
- requirements.md and emails.md cover language only and point to product-spec and stakeholder-comms for structure, so each format has one home.
- The writing standard's Replies section is cut to the reply-specific rules (hand over the result, at most two lines on choices, no process account, never refer to undelivered content); the rules on `[confirm]` and general knowledge move to Yilun's adjustments, since they apply to every document.
- Replies fail the writing check when they narrate the process (checks passed, review rounds), and the stop hook allows a second retry per turn.
- The writing standard replaces the generic voice section and the context-free feedback list with exact quotes from Graham, Thompson, Marks and Yilun's product-management guide, three lines of adjustments, and before/after corrections. Corrections are now added as pairs.
- Its review protocol (references/review.md) is now the house review for every skill's writing: a fresh subagent using copy-reviewer in review-only mode, passing at correctness and voice of 8 or after a recorded second round, recorded with `writing_check.py record --reviewer copy-reviewer`. The recorded voice feedback moved into shared/writing-standard.md so every skill reads it; references/voice-preferences.md is removed. The skill-evaluation guide moved to learning-loop.
- Writing standard: Paul Graham, Ben Thompson and Howard Marks are the primary model, with what to take from each; views are stated as claims without hedged openers ("To me", "I think"), which the writing check now fails.
- Instruction text drops not-X-but-Y contrasts and dashes (shared/writing-standard.md); meaning unchanged.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
- Description hands PRD substance to product-spec and internal updates and memos to stakeholder-comms; wording edits to either stay here.

## 0.9.0 - 2026-11-21
- affects: none
- Writes to the new house writing standard, `shared/writing-standard.md`: clarity, conciseness, coherence and correctness, in the owner's voice, with an approved before/after from a client memo.

## 0.5.1 - 2026-11-14
- affects: none
- Trigger description now names the phrasings people actually use (routing-bar fix). The instructions are unchanged.

## 0.4.0 - 2026-11-14
- affects: none
- Change tracking starts. No change to this skill's instructions.
