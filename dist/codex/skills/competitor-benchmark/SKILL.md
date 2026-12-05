---
name: competitor-benchmark
description: Benchmark a client's or your own company's customer journey against competitors and best-in-class examples to find patterns worth borrowing, adapting or avoiding. Use for requests such as how do competitors handle booking or checkout, compare our site with the best in our industry, what are others doing better, or find examples to learn from before a redesign. Produces cited, dated patterns. Exclude choosing software vendors or build-versus-buy (software-selection) and SEO competitor-page writing (the seo skills). Not for quick yes/no or pick-one-of-two questions about these topics (such as should we match this claim, or which of two projects first): answer those directly without this skill.
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Competitor benchmark

Show the client what competitors and the best businesses in other industries do well, and what to borrow, adapt or avoid.

## Answer style
- **Match the size of the question.** A direct question gets a direct answer in a few lines. Use the full structure below only when asked for a full benchmark.
- **Lead with the answer and the next action.** Mention a limit once, in one line, only if it changes the decision. No caveat or "gaps" sections, and no process narration. Don't open or close with what you weren't given, didn't do, or could do next ("X wasn't provided", "I didn't create a file", "I can also…"). Leave missing values blank, or mark them "not yet defined" in place.
- Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). In-house work: [shared/in-house.md](shared/in-house.md). Writing: [shared/writing-standard.md](shared/writing-standard.md), in the user's voice, replies included.

## Full output, in this order
1. **The patterns worth adopting** (3–5): what it is, where it's seen (source and date), why it fits these buyers (from the supplied facts, or labelled as general knowledge), and what it would take. Write each pattern as a short paragraph; use a table only to compare the same attribute across competitors.
2. **What not to copy,** and why.
3. **Who to look at,** if research is still to do: types of business, or named candidates to check.

When working in a client repo, also write `02-benchmark/benchmark.json` (schema: `shared/schemas/benchmark.schema.json`):
- `C-###` competitors;
- `P-###` patterns, each with evidence (URL and date), an assessment (borrow, adapt, avoid or neutral), a rationale, and the `client_gap` it addresses.

Validate it with `python3 shared/scripts/validate_artifacts.py <file>`.

## How
- **Choose 3–6 comparables:** direct (same offer and buyers), adjacent (same buyer moment), and best-in-class (the best journey for the same job in any industry). Use `01-audit/findings.json` when it exists.
- **Tear down the same journey on each,** stage by stage. [method.md](references/method.md) says what to capture.
- **Follow `shared/competitor-research.md`:** public pages only, no fake accounts or bookings, a URL and date for every claim.
- **Name the design principle** (`shared/design-principles.md`) a pattern serves when it explains why the pattern transfers.

## Rules
- **State only what was captured.** Don't attribute features, prices or practices to a named business you haven't checked.
- **Report competitors' claims as claims; don't present them as facts.**
- **Use competitors for inspiration; don't copy them.**
- **Log the run.** In a client repository, finish with `python3 shared/scripts/log_run.py record --engagement <client repo> --task-class "<kind of task>" --outcome success|partial|failed|blocked`, adding `--artifact <path>` for each file you wrote. When the owner rates or corrects the result, add `log_run.py review --run <event_id> --rating ship|small-edits|redo --correction "<their words>"`. Outside a client repository, skip it. It is bookkeeping: never mention it in the answer or in a plan you give the owner.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill competitor-benchmark --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
