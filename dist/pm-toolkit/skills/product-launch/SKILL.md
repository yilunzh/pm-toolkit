---
name: product-launch
description: Plan and run a product launch or rollout inside a business, including launch readiness, pilots at a few stores or sites before a wider rollout, rollout waves, staff training and enablement, internal and customer communications, adoption tracking, and post-launch reviews. Use for requests such as plan the rollout to our stores, are we ready to launch, write the pilot plan, how do we get staff to actually use this tool, build the launch checklist, or run the post-launch review. Exclude the software release itself (build-release covers acceptance testing, the go/no-go on a build and rollback), and experiment design or readouts (measurement).
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Product launch

Get a finished product into real use: the right people know it's coming, can use it, and the business can tell whether it worked.

## Answer style
- **Match the size of the question.** "Are we ready?" gets a go, hold or no-go with the blocking items. Use the full plan only for a launch or rollout plan.
- **Lead with the decision and the next action.** No process narration.
- Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). Writing: [shared/writing-standard.md](shared/writing-standard.md). In-house work: [shared/in-house.md](shared/in-house.md).

## Size the launch
- **Tier 3 (small):** a change users barely notice. Release notes, a support heads-up, monitoring.
- **Tier 2 (medium):** a change to how a role works or what customers see. A pilot or staged rollout, training for affected roles, a readiness check.
- **Tier 1 (large):** new product, a change to money, pricing, credit or customer terms, or every store at once. Everything in [launch.md](references/launch.md), an executive owner, and a rollback or kill switch tested before launch.

## Full plan, in this order
1. **What's launching and the outcome it should move,** with the metric, baseline and source, and the guardrails.
2. **Readiness:** the checklist in [launch.md](references/launch.md) with an owner and status per line. Any open "must" item is a no-go.
3. **Pilot:** which stores or teams and why (a representative mix plus one willing champion; not only the best performers), entry criteria, duration, success and guardrail metrics, and the rule for expanding, fixing or stopping. Agree the rule before the pilot starts.
4. **Rollout waves:** order, size, dates and the gate between waves.
5. **Enablement:** for each affected role, what changes in their day, the training (short, hands-on, at the moment of use), job aids, a champion per site and where to ask for help. Check whether the change affects how anyone is paid or credited, and settle it before launch.
6. **Communications:** who hears what, when, from whom (stakeholder-comms drafts them). Customers hear only what's true at launch.
7. **Adoption and results:** active use by role and site, task completion, workarounds still in use, support tickets, and the outcome metric read at the agreed time (measurement owns the readout).
8. **Post-launch review** at a set date: what happened against the plan, what to keep, fix or stop, and the decision on the next wave.

## Rules
- **Ready means checked.** Each readiness line has evidence: a test run, a trained count, a signed approval. "Should be fine" doesn't count.
- **Pilot results are not network results.** Pilot sites differ and get extra attention; say so when you extrapolate.
- **Measure adoption.** A tool staff work around has failed, however well it works.
- **Keep the old way available until the new one is proven,** unless running both is unsafe or confusing; then say how cut-over and fallback work.
- **Don't launch on regulated ground without the reviewer.** Pricing, credit, disclosures, consent and privacy changes need their approval recorded before launch.
- **Hand the build to build-release.** This skill covers the business rollout; the software go/no-go, deployment and rollback live there.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill product-launch --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
