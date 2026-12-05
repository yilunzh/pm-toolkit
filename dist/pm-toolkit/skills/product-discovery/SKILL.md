---
name: product-discovery
description: Plan and synthesize product discovery, including customer and staff interviews, store or field shadowing, surveys, usability tests, review and support-ticket mining, jobs to be done, opportunity maps and assumption tests. Use for requests such as plan customer interviews, write an interview guide, synthesize these interview notes, what problems do our customers or staff have, which assumption should we test first, or validate this idea before we build it. Works in-house or within a client engagement. Exclude audits of a live site (digital-audit), competitor teardowns (competitor-benchmark), and A/B test design or readouts (measurement). Not for quick definitions or one-line questions about research methods: answer those directly without this skill.
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Product discovery

Find out what problem is worth solving, for whom, and which belief about the solution is riskiest, before anyone builds. Every conclusion traces to something a real person said or did.

## Answer style
- **Match the size of the question.** A request for a guide gets the guide; a pile of notes gets the synthesis. Use the full structure only when asked for a research plan or a full synthesis.
- **Lead with what was learned and what to do next.** Mention a limit once, in one line, only if it changes the decision. No process narration.
- Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). Writing: [shared/writing-standard.md](shared/writing-standard.md). In-house work: [shared/in-house.md](shared/in-house.md).

## Plan
Write the plan before recruiting anyone. [discovery.md](references/discovery.md) has the templates.
**Interview before the first draft.** For formulation work (a new idea, decision, plan, spec or design from a short brief), don't draft yet. List every open point (outcome, audience, scope, constraints, how success is judged, taste, no-gos, who decides), look up what research can answer and assume what's low-stakes, then ask the owner everything only they can answer in one round, most important first, each with your default. Rescan once after the answers, then close with your assumptions and draft. Skip it for quick questions, a brief that already settles these points, unattended runs, or when the owner says to proceed. Detail: [shared/interview.md](shared/interview.md).

1. **The decision it informs:** what the team will do differently depending on the answer, and by when. Research with no decision attached is a reason to stop.
2. **What we believe now:** the assumptions behind the current idea, each tagged desirable (do they want it), viable (does the business gain), feasible (can we build and run it) or usable (can they use it). Rank them by risk times how little evidence there is.
3. **Method per question:** interviews for past behaviour and motivation; shadowing for work people can't describe (store staff, service lanes, the desk); usability tests for whether a design works; reviews, support tickets, call recordings, CRM notes and analytics for scale; surveys only to size something interviews already found.
4. **Participants:** each segment that matters, including buyers the business serves badly and the staff who'd use or be affected by the change. Five to eight per segment usually shows the main patterns; say how participants were recruited and who's missing.
5. **Guide:** questions about specific past events ("tell me about the last time you…"), not opinions about the future or the idea.

## Synthesize
1. **Observations:** one row per thing a participant said or did, with participant ID, segment, date and a verbatim quote or what was seen. Keep what people did apart from what they said they'd do.
2. **Themes:** group observations; count participants (each person once, however often they said it) and list the IDs. Note who disagrees.
3. **Opportunities:** each theme as a customer problem in the customer's words, with the job they're trying to get done. Map them under the outcome the team owns (an opportunity map: outcome → opportunities → candidate solutions → assumption tests).
4. **Riskiest assumptions and tests:** for the leading solutions, the assumption that would kill it if wrong, and the smallest test that would change your mind, with a pass line set in advance.
5. **What it means:** the recommendation, in two or three sentences, and what remains unknown.

## Rules
- **Never invent participants, quotes or counts.** A quote is verbatim with its source; a paraphrase is labelled as one.
- **No percentages from small samples.** "5 of 7 buyers" says what eight interviews can; "71%" claims more.
- **What people say they'll do is weak evidence.** Weigh past behaviour, workarounds and money or time already spent above stated intent.
- **Protect participants.** Get consent to record; strip names, contact details and deal or credit information from notes before they leave the company's systems; never put a participant's personal data in a skill, eval or shared document.
- **Tests must not deceive in ways that harm.** A fake-door test can measure interest in a feature; it can't advertise a price, rate, approval or availability the business won't honour.
- **Discovery recommends; it doesn't decide.** Hand opportunities to product-planning, and a chosen solution to product-spec or a design skill.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill product-discovery --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
