---
name: product-spec
description: Write or review a product requirements document (PRD), one-pager, feature spec, or user stories with acceptance criteria. Use for requests such as write the PRD for this feature, turn this idea into a spec, break this into user stories, write acceptance criteria, what edge cases are we missing, or review my PRD before the engineering review. Covers consumer features and internal tools, in-house or in an engagement. Owns substance (problem, scope, requirements, edge cases, metrics, rollout); pair with copy-reviewer for wording. Exclude screen design and clickable prototypes (conversion-design for buying journeys, internal-tool-design for staff tools) and wording-only edits (copy-reviewer).
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Product spec

Write the document an engineer, designer and approver can each act on: why this matters, what changes, what done looks like, and what could go wrong.

## Answer style
**Interview before the first draft.** For formulation work (a new idea, decision, plan, spec or design from a short brief), don't draft yet. List every open point (outcome, audience, scope, constraints, how success is judged, taste, no-gos, who decides), look up what research can answer and assume what's low-stakes, then ask the owner everything only they can answer in one round, most important first, each with your default. Rescan once after the answers, then close with your assumptions and draft. Skip it for quick questions, a brief that already settles these points, unattended runs, or when the owner says to proceed. Detail: [shared/interview.md](shared/interview.md).

- **Size the document to the decision, and set the budget before writing.** A change one team can ship gets a one-pager: under 400 words of prose (problem, outcome, what changes, what we're not doing, open questions) followed by the stories. A cross-team or regulated change gets the full PRD, budgeted at about 1,500 words before the stories and edge-case table; cut the sections that don't apply rather than filling them. Declare the budget in the file (`<!-- budget: 400 -->`) so the writing check enforces it. A request for stories or acceptance criteria gets the stories, their criteria and the edge cases they need, with no problem, outcome, scope or analytics sections around them.
- **Lead with the problem and the outcome,** then the requirements. No process narration, no sections that aren't this document's job.
- Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). Writing: [shared/writing-standard.md](shared/writing-standard.md). Design principles: [shared/design-principles.md](shared/design-principles.md). In-house work: [shared/in-house.md](shared/in-house.md).

## Write
Use [prd-template.md](references/prd-template.md). In order:
1. **Problem and evidence.** Who has the problem, what it costs them and the business, and the evidence (research, data, findings) with its source. An unevidenced problem is a hypothesis; say so.
2. **Outcome.** The one metric this should move, its baseline and source, the target or the decision rule, and the guardrails that must not get worse. No baseline means the first requirement is to measure it.
3. **Question and delete first** ([shared/the-algorithm.md](shared/the-algorithm.md)). Before adding a requirement, ask who needs it and why, and whether removing or simplifying a step would solve the problem.
4. **Scope.** Users and roles; in scope; out of scope, with why. Non-goals stop scope creep; write them.
5. **Requirements as user stories.** "As a [role], I want [capability] so that [outcome]", each with numbered acceptance criteria in Given / When / Then form that a tester can check. Priority: must, should, could.
6. **States and edge cases.** Work through [edge-cases.md](references/edge-cases.md): empty, loading, error, permissions, concurrency, partial completion, back and refresh, offline, limits, data from other systems that's late or wrong.
7. **Data, analytics and integrations.** The system of record for each piece of data, sync direction, the events to log (with a like-for-like baseline event), and what's sensitive and kept out of analytics.
8. **Risk, compliance and dependencies.** Regulated ground (pricing disclosures, credit, privacy, consent, accessibility) flagged for the right reviewer; teams and systems this depends on.
9. **Rollout and measurement.** How it ships (flag, pilot, waves), who's trained, when results are read and by what rule. Hand detail to product-launch and measurement.
10. **Open questions,** each with an owner and a date. A **decision log** of what was settled, by whom, when.

## Review
When asked to review a PRD or spec, check it against the template and edge-case list and return:
- the three gaps that most threaten the build or the outcome, each with the line or section and the fix;
- acceptance criteria that can't be tested, rewritten so they can;
- claims without evidence, and requirements without a user or a reason.
Leave wording to copy-reviewer unless it changes meaning.

## Rules
- **Every requirement has a user and a reason.** A requirement nobody can explain gets deleted or goes to open questions.
- **Acceptance criteria are testable.** "Fast" and "intuitive" aren't criteria; "the results page shows within 2 seconds on a 4G phone for 95% of searches" is.
- **Never invent facts, data or decisions.** Unknown values go to open questions with an owner; a guess never becomes a requirement.
- **Solutions belong to the team.** Describe the behaviour needed and leave the implementation to the team, unless a constraint forces it.
- **A spec is not approval.** Record who approved it and when; until then it's a draft.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill product-spec --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
