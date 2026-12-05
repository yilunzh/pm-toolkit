# Client engagement repository

This repo holds one client engagement or one in-house workspace. Work here uses the `pm-toolkit` plugin skills. Client material stays in this repository.

## At the start of every session
In Claude Code with the `pm-toolkit` plugin, a start hook runs steps 2, 4 and 5 and tells you what they found. Act on what it reports and don't run them again.

1. Read `workspace/record.json`: client, tracks, stage, scope, authorizations, `learning_consent`.
2. Run the version check from any installed pm-toolkit skill that bundles it:
   `python3 <skill>/shared/scripts/version_check.py --engagement .`
   If it reports `changes_affect_artifacts`, tell the owner in two or three lines: what changed and which stage it affects. Offer to re-run **only** those stages. Never redo work without being asked.
3. Continue from `next_action` in the record unless the owner asks for something else.
4. If `notes/weekly.md` has an entry marked `Status: draft (scheduled shadow run)`, offer it for review in one line; the owner rates it with `log_run.py review`. Otherwise, if the newest dated entry is seven or more days old, offer a weekly review in one line. With no file or no dated entry, don't offer unless asked.
5. If a test-send authorization's `expires` has passed and `01-audit/findings.json` still lists follow-up under `not_assessed`, offer the digital-audit follow-up re-run in one line.

## Working rules
- **Artifacts first.** Skills write their JSON artifacts (`01-audit/findings.json`, `03-roadmap/opportunities.json` and so on) and validate them with `shared/scripts/validate_artifacts.py --folder .` before rendering deliverables into `deliverables/`.
- **Evidence.** Save screenshots and exports in the stage folder and reference them by relative path.
- **Permissions.** Only act within `authorizations` in the record. Drafting is not sending; a staging deploy is not a production release.
- **Secrets.** Never commit credentials. Record only the names of secrets or connectors in `access_references`.
- **Run log.** Every skill run that writes or changes work here ends with one line in `notes/runs.jsonl`, written by `shared/scripts/log_run.py record` (skill, version, host, task, outcome). When the owner rates the result (ship as is, small edits, redo) or corrects it, add `log_run.py review`. Never edit earlier lines, and don't mention the log in answers. `log_run.py summary --engagement .` shows corrections by skill, host and version.

## "Log this": capturing lessons
When the owner says "log this", or corrects your work in a way that would matter beyond this client, capture it with `python3 <skill>/shared/scripts/lessons.py log` from any installed pm-toolkit skill:
- **Client-specific** lesson: append it to `notes/lessons.md` with the date.
- **General** lesson: only if `learning_consent` allows it, write an anonymized version (no client name, people, numbers, URLs or identifying details) and post it as a pending card on the owner's review page (`review_page_url` in the record). If the record has no review page, save it to `notes/lessons-pending.md` and tell the owner. If consent is `none`, keep it in `notes/lessons.md` only.

Nothing leaves this repository without the owner's approval.
