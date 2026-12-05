---
name: build-release
description: Build, verify and release software for a client engagement or your own company's product: booking flows, lead capture, internal tools, integrations and site migrations. Use for implementation decisions, acceptance testing, software release readiness ("is the build ready to go live?": tests, deployment, rollback), go/no-go calls on a build, rollback plans, urgent changes to production ("push it live tonight"), especially changes touching payments, refunds or pricing, and production incidents. Exclude design work before scope is settled, pure code questions with no release involved, and the business rollout to staff and stores (product-launch).
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Build and release

Ship a working, verified version within the client's actual authorization, and leave evidence that someone else can check.

## Before building
- Read the actual project and its instructions. Keep the established hosting, build and release workflow, and the agreed boundary: replacing a system, improving its front end, or capturing leads. Never change that boundary silently.
- **Routine authorized changes** (content, copy, configuration, or implementing agreed scope) go straight to the normal release path.
- **Additions beyond the agreed outcome** (new features, fields, steps, approvals, integrations or automation not in the record's `scope` or `decisions`) go to the owner as a scope change, with timeline and cost and a draft client question. Apply [shared/the-algorithm.md](shared/the-algorithm.md) in that question: who needs it and why, whether something simpler would do, and whether any automation sits on a simplified process. Hold the item until approved, record it in `decisions`, and keep building the rest. Protected controls already agreed are never held or dropped; a newly required legal one goes to the owner at once and holds the release.
- Propose releasing in small increments where the agreed boundary allows. Each increment meets the acceptance table for its surface and still needs release authorization, evidence and a rollback.
- A design isn't a booking or ordering system until inventory, payment states, records, notifications and staff operations all work. For a new or rebuilt booking, ordering or lead flow, go through the staging candidate as a customer, including each automated message's trigger and scheduled time, and record it under `confirmation_delivery` (ordering uses the `booking` surface) or `lead_delivery`. A smaller change covers only the messages it touches.

## Size the process to the risk
- **Routine, low-risk changes** (text, images or content on a site with previews and a one-step rollback, nothing touching layout, forms, tracking, prices or money): get written approval of the exact content, check the preview on a phone and a desktop, publish, check the live page, and keep the previous deploy as the rollback. That is the whole process. Skip performance runs, accessibility audits, independent review and evidence logging.
- **Everything else** gets the acceptance and release steps below.

## Acceptance and release
Read [engineering-release.md](references/engineering-release.md). It covers:
- data and payment-state modelling;
- idempotent webhooks;
- roles and tenants for internal tools;
- the acceptance evidence each surface needs (all, leads, booking, internal tool, migration).

**Evidence.** Inspect the actual candidate version. When the engagement has `workspace/record.json`, record its evidence there under `evidence`, keyed by check id, with `status`, `artifact`, `observed_at`, `reviewer` and `release_id`, then run the check below. Otherwise list the evidence to keep in plain terms, without commenting on what's missing; don't name files or scripts you haven't seen.

`python3 shared/scripts/evidence_check.py workspace/record.json --stage release`

A pass means the evidence is complete. It does not mean the tests passed or that release is authorized.

**Independent check.** Have someone other than the builder check consequential releases. Delegate that when you can; otherwise say the review wasn't independent.

**Releasing:**
- Release only with actual authorization.
- Verify public behaviour afterwards and record the deployment id.
- Keep a tested rollback ready, and use it when needed.

## Urgent changes and incidents
- **A late-night "push it live" request that touches money** (refund rules, pricing, payment handling) still gets a staging test of the money path and a check of which existing orders or bookings it applies to. Ask the client about those whenever the terms change.
- **When the client hasn't answered,** apply the narrower, reversible option. For example, apply a new policy to new bookings only.
- **In an incident, contain the harm first:**
  1. Pause the failing path.
  2. Verify against the system of record, such as the payment dashboard, before refunding.
  3. Reconcile affected customers within authorization.
  4. Send a calm first message with a time for the next update.
  5. Afterwards: root cause, a test for the case, and a short incident note.

## Rules
- In-house, follow the company's own change-management and release approvals in place of the engagement record: [shared/in-house.md](shared/in-house.md).
- Writing: [shared/writing-standard.md](shared/writing-standard.md), in the user's voice, replies included.
- Follow `shared/evidence-rules.md`. An inaccessible system never gets a made-up pass.
- Keep secrets server-side and record only their names.
- Collect only the personal data that's needed.
- Stamp any artifact you write with `python3 shared/scripts/stamp.py`.
- **Log the run.** In a client repository, finish with `python3 shared/scripts/log_run.py record --engagement <client repo> --task-class "<kind of task>" --outcome success|partial|failed|blocked`, adding `--artifact <path>` for each file you wrote. When the owner rates or corrects the result, add `log_run.py review --run <event_id> --rating ship|small-edits|redo --correction "<their words>"`. Outside a client repository, skip it. It is bookkeeping: never mention it in the answer or in a plan you give the owner.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill build-release --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
