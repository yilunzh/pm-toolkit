# Changelog: industry-auto-retail

Each release entry lists the engagement artifacts it affects (`affects: none`, `all`, or names such as `findings, opportunities`). The start-of-session version check reads these lines.

## 1.0.0 - 2026-12-05
- affects: none
- Renamed to pm-toolkit. The engagement record moved from `engagement/record.json` to `workspace/record.json`, and in-house work keeps a record per initiative. No change in behaviour.

## 0.13.0 - 2026-11-30
- affects: none
- Claude Code only: `contract.json` lists trigger phrases the plugin's routing hook matches against your prompt, so Claude is told which skill to load. The skill's instructions are unchanged. In a hook-against-no-hook test on 63 routing cases, two runs each, the right skill loaded in 126 of 126 runs with the hook and 118 of 126 without, with no new false triggers.

## 0.10.0 - 2026-11-21
- affects: none
- New knowledge skill for automotive retail: the buyer journey and where buyers drop out, store economics (new, used, F&I, fixed operations, gross per vehicle), departments and roles, the systems landscape (DMS, CRM, inventory, appraisal, digital retailing, lenders, service), metrics by department, regulatory touchpoints to route to legal, the competitive landscape, and recurring product problems as hypotheses. Writes no artifacts.
