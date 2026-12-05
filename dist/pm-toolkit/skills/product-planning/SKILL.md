---
name: product-planning
description: Plan and prioritize a product team's work, including quarterly or annual roadmaps, OKRs, backlog prioritization (RICE, cost of delay, impact-confidence-effort), capacity planning, trade-off calls and saying no to requests. Use for requests such as build our Q3 roadmap, write OKRs for my team, prioritize this backlog, what should we cut to fit capacity, make a now-next-later roadmap, or how do I push back on this stakeholder request. For an in-house product team, or a client's product team. Exclude company or business strategy (business-strategy-copilot).
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Product planning

Decide what the team works on, in what order, and what it won't do, so that the work adds up to the outcomes the business needs.

## Answer style
- **Match the size of the question.** "Which of these three first?" gets a ranked answer and the reason. Use the full structure only for a roadmap or a planning cycle.
- **Lead with the plan and the trade-off.** What's in, what's out, and the one assumption that would change it. No process narration.
- Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). Writing: [shared/writing-standard.md](shared/writing-standard.md). In-house work: [shared/in-house.md](shared/in-house.md).

## Inputs
Company or department goals, the outcomes the team owns, evidence (discovery, data, findings), commitments already made, dependencies on other teams, and capacity. If the goal the team serves isn't stated, ask for it or state the one you're assuming; don't plan without it. [planning.md](references/planning.md) covers each method.

## Full output, in this order
1. **The plan in one paragraph:** the outcomes this period, the bets that serve them, and what was cut.
2. **OKRs** (when asked or when the cycle needs them): 1–3 objectives, each with 2–4 key results that measure outcomes a customer or the business would notice. Each key result has a baseline with its source, a target and how it's read. A key result with no baseline starts as "establish the baseline by [date]".
3. **Roadmap:** now (committed, scoped), next (likely, being shaped), later (direction only). Each item names the outcome it serves and the evidence for it. Dates only for commitments the team can keep.
4. **Prioritization:** the scoring table, with every input shown and labelled as data, estimate or guess. Where judgment overrides the score (a dependency, a compliance deadline, a strategic bet), say so in one line.
5. **Capacity:** the team's real capacity after support, maintenance, on-call and holidays; the plan fits within about 70–80% of it. Name what's at risk if capacity drops.
6. **Not now:** what's deferred or declined, why, and when it'll be reconsidered.

## Scoring
Compute scores with the script, never by eye:

`python3 scripts/prioritize.py items.csv --method rice` (or `--method cd3`, `--method ice`)

The CSV columns are in [planning.md](references/planning.md). Where you can't run scripts, compute every score in a table, showing the arithmetic, and recheck the order.

## Rules
- **Outcomes first.** A roadmap item says what it changes for a customer or the business as well as what gets built.
- **Every plan says no to something.** If nothing was cut, the plan isn't prioritized.
- **Scores support judgment; they don't replace it.** Confidence follows evidence: a guess is low confidence however strongly a stakeholder holds it.
- **Don't invent baselines, reach or effort.** Use the team's data and engineering estimates, or label the number a guess.
- **Delete and simplify before you build or automate** ([shared/the-algorithm.md](shared/the-algorithm.md)).
- **Say no with the trade-off.** When pushing back on a request, name what it would displace, what evidence would move it up, and when it'll be reconsidered. Draft the reply with stakeholder-comms when asked.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill product-planning --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
