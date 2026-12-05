# Changelog: stakeholder-comms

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
- "What we learned" holds only what we now know; the open "why" moves to next steps as the work to answer it. Owner review: a readout's learnings opened with a question it couldn't answer.
- Readouts show the numbers in a small table (or a chart with the dataviz skill) with one sentence on the takeaway, and their next steps pursue the question the result raises; data checks are done before writing, or noted in the appendix. Owner review: prose walking through numbers lost the reader, and next steps that were all verification made the readout look unfinished.
- Placeholders appear in a document only for what it can't go out without; optional additions are left out and suggested in the reply. Owner review: a readout opened with "[What we'll try instead, if anything] [confirm]".
- The readout leads with the clearest call the evidence supports; caveats and open checks move to next steps, with owners. Owner review: caveats at the top discredited the readout. The weaker-result example is rewritten to match.
- When the user's conclusion goes further than the evidence, the reply says so before the draft and the draft is written to what the evidence supports.
- The executive readout gains an inconclusive-test example that names the unchecked downstream, speed and attribution explanations and what settles each, after a re-run still judged a chat widget on bookings alone.
- The executive readout puts the recommendation first, reports results across the journey (reply time, appointments, shows, sales, gross, satisfaction), says how other explanations such as attribution were ruled out, then what we learned. Owner review: the readout explained the obvious, buried the recommendation and judged a chat widget on leads alone.
- The executive readout follows a one-page structure adapted from Atticus Li's guide to reporting A/B test results to executives: business question, answer (direction, absolute size and money, plain-language confidence), recommendation with effort, what we learned, appendix. Losing and inconclusive results have their own framing. Owner review: the earlier readout was verbose and incoherent.
- Decision memo, executive readout, escalation, announcement and reply to a request each get a flow, a budget and a worked example; every format follows one contract (when to use, flow, budget, examples, what to leave out). The approved status-update correction moved here from the writing standard.
- Plain language: the win example says "We're on track to roll out to 40 more stores in March" instead of "makes the case for the regional rollout already in the Q1 plan"; the writing standard gains a plain-language rule and a third correction pair from owner review.
- Most status updates ask nothing: an ask appears only when the writer needs a decision above their authority, input or help; a call within their authority is stated with room to object. The win example has no ask. Owner review: not everything needs an approval.
- The status update's opening now covers three cases, with an example each from one project: on track (one sentence, no ask), a win (result and impact, what it unlocks, the ask if any) and a problem (problem and impact, solution, ask). Owner review: the template only covered bad news.
- The approved status update ("this is much better now") is the second before/after pair in shared/writing-standard.md.
- Problems are communicated in one flow: the problem and its impact, the solution, then the ask (shared/writing-standard.md). The status update opens with those three sentences instead of a longer narrative, and its budget is 120 words. Owner review: the narrative version was too long and verbose.
- The status update opens with a three-to-five-sentence narrative (what happened, what it means for the goal, what happens if nothing is done, what the ask unlocks and costs) before its sections; budget 200 words. Owner review asked for the impact and the implication of the ask.
- The status update is a fixed, scannable shape (subject with project, date and colour; status line; the ask first; Done, Next with owners and dates, Blocked with the help needed) with a worked example, after owner review found the prose version read like a memo. Structure adapted from WeekBlast's status-update templates.
- Long documents get the house review by copy-reviewer, which must pass (correctness and voice of 8, or a recorded second round); budgets have defaults by document type, and one over 1,500 words needs a stated reason (shared/writing-standard.md).
- Writing standard: Paul Graham, Ben Thompson and Howard Marks are the primary model, with what to take from each; views are stated as claims without hedged openers ("To me", "I think"), which the writing check now fails.
- New skill. Drafts internal product communications ready to send: status updates with defined colours, decision memos with a recommendation and reversibility, executive readouts, escalations, pre-reads, announcements for staff, and replies to requests. Leads with the ask; owners and dates on every risk; numbers carry their source; no invented commitments.
- Writing goes through `shared/scripts/writing_check.py` (dashes, not-X-but-Y, stock phrases, sentences about the document, bold-label lists, budgets), run automatically by the plugin's hooks in Claude Code; documents over 400 words need a declared budget and a recorded fresh-eyes review (shared/writing-standard.md). Views the writer hasn't given are drafted in their voice and marked `[confirm]`.
- Announcements and replies add no policy beyond what was supplied; a missing rule goes to the writer as a question. In the first eval round a staff announcement invented a rule for prices that look wrong.
