---
name: internal-tool-design
description: Design internal tools and staff workflows (store, field, back-office and operations tools) covering who does what, the workflow and its states, roles and permissions, integrations with systems of record, screens and a build-ready spec, with a clickable prototype when asked. Includes mapping the current process the tool replaces. Use for requests such as design the workflow and screens for a staff app, redesign our appraisal, desking, reconditioning or service-lane tool, design an app for technicians or salespeople, or turn this back-office process into a tool. Exclude consumer buying journeys (conversion-design), and requirements documents without screens (product-spec).
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Internal tool design

Design the tool staff will choose to use because it makes their job faster and less error-prone than the workaround they have today.

## Answer style
- **In chat, give the summary** from the spec template (the change, who it helps, what it removes, the metric) and where the spec and prototype are. Not the whole spec.
- **Report the design.** Leave out your process, and say only what you checked.
- Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). Design principles: [shared/design-principles.md](shared/design-principles.md). Writing: [shared/writing-standard.md](shared/writing-standard.md). In-house work: [shared/in-house.md](shared/in-house.md).

**Interview before the first draft.** For formulation work (a new idea, decision, plan, spec or design from a short brief), don't draft yet. List every open point (outcome, audience, scope, constraints, how success is judged, taste, no-gos, who decides), look up what research can answer and assume what's low-stakes, then ask the owner everything only they can answer in one round, most important first, each with your default. Rescan once after the answers, then close with your assumptions and draft. Skip it for quick questions, a brief that already settles these points, unattended runs, or when the owner says to proceed. Detail: [shared/interview.md](shared/interview.md).

## Passes
Write each into `spec.md` ([spec-template.md](references/spec-template.md)) before moving on. In an engagement, write to `04-design/<O-id>/`; in-house, to the team's workspace.

1. **Roles and jobs.** One row per role that touches the work: their goal, how often they do this, where (at a desk, on the lot, in the service lane, with a customer watching), on what device, and what they're measured or paid on. Include the roles downstream who receive the output.
2. **Today's workflow.** From observation, interviews or the supplied process: each step, who does it, the system or paper used, the time it takes, where data is typed twice, where it waits, and the errors and workarounds. Mark what's observed versus reported. If nothing was observed, say the workflow is reported and suggest product-discovery's shadowing.
3. **Question, delete, simplify, then automate** ([shared/the-algorithm.md](shared/the-algorithm.md)). For each step, field and approval: who needs it and why. Delete or merge first, simplify second, speed up third, automate last. Keep controls that protect money, customers or compliance (approvals on price or credit, audit trails, consent) and say where they sit now.
4. **Workflow and states.** The object the work moves (an appraisal, a deal, a repair order, a vehicle in reconditioning), its states, who can move it between them, and what triggers notifications. A state table in the spec.
5. **Roles and permissions.** Who can view, create, edit, approve and delete, per state. Audit trail for prices, money, credit and customer data. What happens when someone leaves or covers for someone else.
6. **Integrations.** For each piece of data: the system of record (the DMS, CRM, inventory or lender system), whether the tool reads or writes, how often it syncs, what happens on conflict or when the other system is down, and what never gets copied. A tool that makes staff type the same thing into two systems has failed pass 3.
7. **Screens.** Ordered by how often each task happens. For each: the primary task, what's on the first screen, the fewest taps or keystrokes for the common case, and states (empty, loading, error, offline, no permission, stale data). Design for the real setting: one hand and gloves on the lot, scanning a VIN or barcode instead of typing, glare, a customer looking at the screen, poor connectivity. Dense is fine for experts if it's scannable; consistent beats clever.
8. **Metrics.** Time per task, errors and rework, turnaround (for example appraisal request to offer), adoption by role and site, and workarounds still in use, each with how it's measured and the baseline source. Measurement owns the readout.
9. **Rollout.** Pilot sites, training per role, the old way's fallback, and any change to pay or credit. Hand detail to product-launch.
10. **Acceptance criteria.** Numbered, testable, tied to screens and roles, including permissions, sync failures and the edge cases in pass 7.
11. **Prototype, when asked.** One self-contained `prototype/index.html` where each spec screen is an element with `data-screen="S1"` and navigation uses `data-goto="S2"`, as in conversion-design's prototype contract. The company's internal look if one exists, otherwise a clean neutral style. Mark each `## States` row in the prototype with `data-state="ST1"`, or write "not prototyped" and the reason in that row. If conversion-design is installed, find its `scripts/prototype_check.py` among the installed skills and run it with absolute paths (`--spec <abs>/spec.md --prototype <abs>/prototype/index.html --out <abs>/prototype/shots`); fix what it reports. Otherwise click every path and state by hand at the device widths the roles use, and say the automated check didn't run.
12. **Walk each role's job, by fresh eyes.** Give a fresh reviewer (a subagent where you can start one, in the foreground) the brief, the spec and the prototype, without your reasoning. Ask them to do each role's most common task end to end, plus one failure (sync down, wrong permission, a record changed by someone else), and report where it breaks, where it's slower than today, and where data is entered twice. Fix and repeat, at most twice.

## Rules
- **The workaround is the competition.** If the new tool is slower than the spreadsheet, text or paper it replaces for the common case, staff won't use it. Show the time per task for both.
- **Never invent the current process, volumes or times.** Label reported and estimated numbers; unknowns go on the spec's open questions.
- **One system of record per piece of data.**
- **Don't design around a control.** Approvals, audit trails and compliance steps stay; make them faster and keep them required.
- **Ask about pay early.** If the tool changes who handles a customer or gets credit for a sale, the comp question goes to the owner before the design is final.
- **A prototype is not production,** and a reviewer's walkthrough is not adoption.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill internal-tool-design --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
