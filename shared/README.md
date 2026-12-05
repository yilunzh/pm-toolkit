# Shared standards

Material that several skills use. Skills declare what they need in `source-manifest.json` under `includes`. The build copies those files into the skill's own folder, under the same relative path (for example `shared/schemas/findings.schema.json`), so every installed skill is self-contained.

| Path | Purpose |
|---|---|
| `schemas/` | JSON schemas for engagement artifacts. They define the interfaces between skills. |
| `scripts/validate_artifacts.py` | Validates artifacts and cross-checks IDs (`--folder` for a whole engagement). Read-only, standard library only. |
| `scripts/capture.py` | Dated phone and desktop screenshots of public pages: a normal browser first, then the Urlbox render API when a site blocks automated browsers and a key is set up. Never disguised. |
| `scripts/stamp.py`, `scripts/log_run.py` | The stamp every artifact carries (version, SKILL.md hash, host), and the client repository's run log, `notes/runs.jsonl`: one line per skill run and per owner rating or correction, with a summary by skill, host and version. |
| `evidence-rules.md` | What counts as evidence, and how to record it and mark gaps. |
| `competitor-research.md` | How competitor and vendor research may be gathered. |
| `design-principles.md` | Design standard for audits, specs and reviews, adapted from Apple's Human Interface Guidelines design principles. |
| `in-house.md` | How client-framed skills apply to work for your own company: substitutions, data handling, decision owners. |
| `the-algorithm.md` | Question, delete, simplify, accelerate, automate: the order for deciding what to build, fix or automate, adapted from Jon McNeill's *The Algorithm*. |
| `tests/` | Validator tests, plus a fictional engagement used as a contract-test fixture. |

## Artifact chain
`findings` (F) and `benchmark` (C, P) or `vendors` (V) → `opportunities` (O) → design specs → release evidence in `record` → `results` (R). The `kpi-tree` (K) defines the metrics referenced throughout.

Every result traces back to the evidence that justified the work. The validator enforces the links.

## Changing a schema
A schema change alters every skill that reads or writes that artifact.

- Bump the schema's `schema_version` constant when existing artifacts would stop validating.
- Update the fixture and tests.
- Add a `CHANGELOG.md` entry in each affected skill.

Prefer adding optional fields to making a breaking change.
