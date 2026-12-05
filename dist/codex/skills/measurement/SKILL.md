---
name: measurement
description: Define and measure the success of digital work, for a client or your own company's product. Use for KPI trees and baselines, analytics and tracking plans, conversion and funnel measurement, sample sizes and experiment design, A/B test results and readouts ("did the variant win?"), guarantee or success-fee eligibility, and internal-tool metrics such as time per task, errors and adoption. Exclude general market research, and data engineering unrelated to a product or client outcome.
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Measurement

Make claims about results only from measured evidence, and design measurement before the work it judges.

## What to produce
- **In the answer,** lead with the decision and the numbers behind it. No section about what wasn't checked or is still unknown; record gaps as `null` baselines with a `gap` in the artifacts, and mention a limit once, in one line, only if it changes the decision.
- **KPI tree** (`workspace/kpi-tree.json`): north-star metric, child metrics (for lead and booking flows, consider inquiry-to-reply time; [shared/the-algorithm.md](shared/the-algorithm.md) step 4), definitions, sources, baselines or stated gaps. Build it during the audit stage.
- **Measurement plan**, agreed before any test: primary outcome, eligible population and unit, qualification rules, attribution window, baseline, the meaningful effect, sample size and power, duration, decision rule, guardrails, exclusions, and how invalid or inconclusive results are treated.
- **Before calling a result,** follow the change through the whole journey and rule out the other explanations:
  - **Downstream:** each step after the one you changed (lead, reply time, appointment, show, sale, gross), plus customer satisfaction where it's measured. A lift at one step can vanish or reverse at the next, and a drop can be made up later.
  - **Attribution and tracking:** whether each outcome is credited to the right source (a chat customer who later submits a form, leads logged twice or not at all, different windows per channel). Check it in the raw records before trusting a comparison between channels.
  - **Who was compared:** whether the groups matched before the test, and novelty, season and chance.
  Say which were checked and how, and name any that weren't; an unchecked explanation that could reverse the call means the result is inconclusive.
- **Then ask why.** A result that holds usually raises a question about the mechanism (why do these leads convert worse?). Name it and plan how to answer it: that is the next step worth reporting, after the data has been checked.
- **For an executive audience,** write the readout in stakeholder-comms' executive readout format: the recommendation first, the results across the journey, what we learned, and the open checks as next steps.
- **Results** (`06-measure/results.json`): counts, absolute and relative differences, uncertainty, design, dates, guardrails and outcome (win, loss, inconclusive, invalid).

Read [measurement.md](references/measurement.md) for reconciling data, instrumentation, guarantees and decision rules.

## Sample size
`python3 scripts/sample_size.py --baseline 0.02 --target 0.03 --monthly-visitors 1000` gives an approximate two-proportion, fixed-horizon plan. Where you can't run scripts, compute it directly: n per arm = (1.96·√(2p̄(1−p̄)) + 0.84·√(p₁(1−p₁)+p₂(1−p₂)))² / (p₂−p₁)², with p̄ = (p₁+p₂)/2, for two-sided α = 0.05 and 80% power. For example, 2%→3% needs about 3,826 per arm. Show the inputs you used. It is a planning estimate and gives no evidence of uplift. If the sample cannot accrue within the agreed window, say so and offer a longer bounded period or a different success measure. Never manufacture traffic or loosen terms.

## Evidence checks
For qualification and measurement evidence in the engagement record: `python3 shared/scripts/evidence_check.py workspace/record.json --stage qualify` (or `--stage measure`). A pass checks completeness only; it doesn't verify truth.

## Rules
- Read actual analytics and order or booking data, or mark the access or data as missing. Public traffic estimates are never baselines.
- Pre/post comparisons are observational. Don't switch outcomes, cherry-pick periods or peek repeatedly at a fixed-horizon test.
- A positive difference doesn't meet an agreement that promises a minimum effect. Inconclusive or invalid is not a paid win.
- For internal tools, measure time per task, errors, completion, adoption, turnaround (such as request-to-quote; [shared/the-algorithm.md](shared/the-algorithm.md) step 4) or quote-to-sale; never force website conversion targets onto operational tools.
- In-house, work in the team's own analytics and data sources and skip the engagement files unless asked: [shared/in-house.md](shared/in-house.md).
- Writing: [shared/writing-standard.md](shared/writing-standard.md), in the user's voice, replies included.
- Follow [shared/evidence-rules.md](shared/evidence-rules.md), stamp artifacts with `python3 shared/scripts/stamp.py`, and validate with `python3 shared/scripts/validate_artifacts.py --folder <client repo>`.
- **Log the run.** In a client repository, finish with `python3 shared/scripts/log_run.py record --engagement <client repo> --task-class "<kind of task>" --outcome success|partial|failed|blocked`, adding `--artifact <path>` for each file you wrote. When the owner rates or corrects the result, add `log_run.py review --run <event_id> --rating ship|small-edits|redo --correction "<their words>"`. Outside a client repository, skip it. It is bookkeeping: never mention it in the answer or in a plan you give the owner.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill measurement --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
