# Working on pm-toolkit

Read CONTRIBUTING.md before changing skills or adapters. `source/` is the canonical skill source; `adapters/` holds host-specific instructions; `shared/` and `packs/` hold material skills include at build time; `templates/client/` is the client repository template. `dist/` is generated. Keep learned candidates outside installed paths.

Start from current main and use a branch for a bounded change. Read current source and preserve concurrent edits. For an improvement discovered in an installed copy, capture its diff and reconcile it into source; never overwrite local edits to force a sync.

For behavioral changes, run the affected eval tasks on the current version and the candidate, and attach actual baseline/candidate output evidence. Infrastructure checks do not establish skill quality. Preserve promotion gates, authorization and rollback requirements. Changes to triggers, dependencies and adapters can change behavior too.

After approved source edits: `python3 sync.py manifest`, `python3 build.py`, `python3 check.py`. Bump VERSION for a release and regenerate packages. Include source, adapter, manifest and generated changes together. Do not claim installation or native activation from a successful build.

Keep private project evidence and holdouts out of this reusable repository. Save evidence with the current task or authorized project; do not duplicate schedules or provision model APIs. Do not edit provider-owned skills, including third-party plugins in `vendor/`; update them only from a reviewed upstream commit with `python3 vendor.py record`.

The complete download (`PM_Toolkit_Claude_Skills.zip`) and `adaptation.diff` are generated and gitignored; don't commit them. Merging a new `VERSION` to main publishes the zip as a GitHub release. Run `python3 bundle.py` locally only to inspect the download.
