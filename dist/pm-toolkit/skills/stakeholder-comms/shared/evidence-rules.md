# Evidence rules

Every finding, pattern, vendor score, baseline and result cites evidence that someone else could check: `type`, `ref` and `captured_at` (see `schemas/common.schema.json`).

- **Observed, inferred and assumed are different things.** An observation needs evidence. An inference states the observation it rests on. An assumption is listed as one, for example in `business_case.assumptions`.
- **Record gaps in the artifacts; don't fill them.** If you couldn't access something, list it under `not_assessed`, a `null` baseline with a `gap`, or an `estimate` of `null`. Never fill a gap with a plausible number.
- **Screenshots and exports are saved files.** Keep them in the engagement repo and reference them by relative path. "I looked at it" is not evidence.
- **Dates matter.** Websites, prices and analytics change. Use the capture date, not the report date.
- **Public estimates are not baselines.** Third-party traffic or market estimates may inform prioritization, but they never become a KPI baseline or an experiment input.
- **Never claim what wasn't done.** Never describe a test, measurement, release or client confirmation that didn't happen. A prototype is not production, and a simulation score is not customer impact.
- **The founder's experience is not evidence.** Mention past clients, results or capabilities only when the task or client record supplies them.

## Answer style
Evidence discipline lives in the artifacts and in your wording, not in extra sections. The owner reads answers to decide and act.
- **Lead with the answer and the next action.** Give the shortest answer that is complete.
- **Mention a limit once, in one line, and only when it changes the decision.** No "gaps", "what I haven't seen", "no client folder" or "assumptions I made" sections. Don't restate what wasn't provided.
- **Use wording, not disclaimers, for uncertainty:** "likely costs bookings", "if the change lifts checkout by 5%".
- **Don't narrate process.** Leave out scripts, validators, stamps and files you did or didn't use, unless the user asked.
