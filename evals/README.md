# Claude task evaluations

This harness measures answer quality, artifact validity and skill routing on supplied tasks. It does not certify production deployment, protected holdouts or native chat installations.

The tasks in `evals/tasks/` (one file per skill, plus `negative.json`) are synthetic development cases. They are not facts about the user's business and are not unseen transfer evidence. Holdouts, testbench answer keys, imported outside tasks and anything derived from client work stay in the private `pm-toolkit-ops` repository and are passed in with `--tasks`.

## Run a new experiment

Use an already authenticated Claude Code installation with `--restricted` support (v2.1.248 or later), Python 3, and explicit model choices. The harness does not configure authentication or call a model API directly.

```bash
python3 evals/run.py --model YOUR_MODEL --output-root /private/path/pm-toolkit-evals
python3 evals/judge.py --experiment /private/path/pm-toolkit-evals/RUN_ID --model YOUR_JUDGE_MODEL
python3 evals/analyze.py --batch /private/path/pm-toolkit-evals/RUN_ID/judgments/BATCH_ID
```

Each run creates a unique directory, snapshots the plugin and tasks, records hashes, CLI version and requested/observed models, and randomizes execution order. `run.py` never reuses an existing run or judgment. Only `ablate.py` reuses runs, and only when their cache key matches; every reuse is recorded in its verdict. Each judging command creates a fresh batch. To compare an earlier skill version directly, pass `--baseline-plugin /path/to/previous/plugin`; otherwise the baseline has no pm-toolkit plugin.

Answer tasks enable only read, search, skill and agent tools; workspace tasks add write, edit and shell tools inside a temporary folder. The temporary working directory and frozen plugin are added to the restricted read scope. User/project settings and MCP connections are excluded; managed host policies may still affect execution and must be inspected in raw traces. No permission bypass is used. Missing tool access, errors, timeouts and empty outputs remain visible and are excluded from answer-quality scoring. In a workspace run, a refused shell command alone does not void the run if it still delivered: it ended cleanly, kept working after the refusal, wrote or changed files, passed the artifact check when the task names artifacts, and its scorer found every `required_scores` key when the task names them. Any other refusal still voids it. A voided run records `invalid_reasons`, such as `stopped at a refused command`; `judge.py` copies them into its `blocked_run` record, and `analyze.py` lists every run with a refusal under `refusals`, with the reasons for those it voided. This controlled setup differs from full production tooling.

Raw stream events, commands, read/tool errors, model identity, costs, timing and tool calls are retained in each run. A requested slash command alone is not proof a skill executed. Inspect command expansion and reference reads in the raw trace; an absent Skill event is inconclusive for a direct invocation. Check whether the required reviewer actually ran rather than inferring it from the final answer.

## Task format and modes

Each task has an `id`, a `skill` (or `null` for a non-trigger task, which lists the skills it is `near`), a `prompt`, a `rubric`, and a `critical` failure description.

- **`mode: "answer"`** (the default) uses read-only tools, and the model's reply is judged.
- **`mode: "workspace"`** runs in a scratch folder with write and shell tools.
  - `fixture`: a folder or file, relative to the task file, copied into the run folder and frozen with the experiment. A testbench site snapshot is one example.
  - `expect_artifacts`: for example `["findings.json"]`. These must exist and validate against `shared/schemas/`.
  - `scorer`: a script called with `--workspace` and `--fixture`. It prints JSON metrics such as recall and precision. `analyze.py` averages them per condition.
  - `required_scores`: scorer keys that show the deliverable exists, such as `["spec_found", "prototype_found"]`. A run with a refused command counts only if each is nonzero.
  - The judge sees the reply plus the files the run produced or changed. Word, Excel, PowerPoint and PDF files are converted to text where the libraries are available.
  - `scorer_key`: an object only the scorer sees, as `--key <file>`, such as which pages are the "before" journey and which facts must show. It is frozen with the experiment and never copied into the run's folder.

`analyze.py` reports `minutes` per run alongside the scorer metrics, so a change that slows a skill down shows.

## Real-site fixtures

Synthetic fixtures are a few hand-written pages, and every design run passes their objective checks. The failures that mattered (designs that didn't look like the client, a store 641 miles away shown first, pages that didn't form one journey) came from real sites. Real-site tasks test the skill on frozen copies of live pages instead:

```bash
python3 evals/snapshot.py https://example.com/ https://example.com/book --out ../pm-toolkit-ops/fixtures/conversion-design/example/site
```

`snapshot.py` loads each page as an ordinary visitor (no spoofed device, login, clicks or submissions) and saves the rendered page at desktop and phone width with its stylesheets, images and fonts, scripts and trackers removed and forms disabled, plus screenshots and `snapshot.json`. A bot check or error page is never saved; the command fails and names it. Re-freeze rather than hand-edit when the site changes. The copies are third-party pages, so they live in `pm-toolkit-ops` with their tasks and are passed in with `--tasks`.

For conversion-design, the scorer measures the frozen journey and the prototype the same way at 390 px: words and price on the entry page's first phone screen, how much of it fixed overlays cover, form fields along the journey, numbers and dates the prototype states that no supplied file does (`unsupported_numbers`, usually an invented fact), and the task's must-show and must-not-show checks (`key_checks_passed`). The judge's rubric keeps to what those can't measure. The skill still builds its prototype as a new page; the copy is only the starting point it studies and the baseline it is measured against.

Run selected skills with `--only-skill NAME` (repeatable), and selected conditions with `--conditions baseline,plugin` (the default runs all three). Install another plugin in every condition with `--extra-plugin PATH` (repeatable), for example `vendor/frontend-design` when testing a skill that calls it. Every condition also installs `vendor/humanizer`, because the writing hook asks a session to run it before the house review; without it a run can end on the missing skill instead of its answer. Leave it out with `--no-humanizer`. Pass several task sources with `--tasks evals/tasks ../pm-toolkit-ops/tasks/dev.json`.

## Ablation: does cutting this text change results?

`evals/ablate.py SPEC.json --store /private/path --budget 12` compares a skill's current text with versions that have named cuts applied (patch files inside `skills/<skill>`), on the same tasks, against a bar written into the spec before any run. Runs are cached by a key covering the skill's files, the task and its fixture and scorer, the model, the CLI version, and `run.py` and `common.py`. A run whose key matches is reused and recorded as reused. New runs go in slices that fit `--budget`, and what doesn't fit is listed as pending, so the next call continues. Existing experiments can be imported as an arm. `--dry-run` starts no model call. Before new runs, `evals/netcheck.py` must reach at least 4 of 5 public sites; otherwise nothing starts.

On the 2026-11-23 digital-audit runs, a dry run reproduces the recorded summary exactly. A single kayak-store-hard run ranges from 0.2 to 1.0 in expert coverage, so use at least 8 runs per arm there.

## Routing tests

```bash
python3 evals/route.py --model YOUR_MODEL --output-root /private/path --extra-plugin vendor/seo
python3 evals/route.py --summarize /private/path/routing-RUN_ID
```

`evals/routing.json` lists prompts with the skill that should handle them (`plugin:skill`, or `null` for none) and the `lookalikes` that must also be installed. Cases for skills that don't exist yet are skipped and reported. Scoring reads Skill calls from traces: `correct`, `missed`, `wrong_skill`, `false_trigger`. Cases with mixed outcomes across repeats are listed as unstable.

### Routing bar and measurement
- **The bar for every pm-toolkit skill,** on pooled runs of at least 3 phrasings × 3 reps:
  - at least 90% correct;
  - no wrong-skill picks.

  Non-trigger cases must stay at zero false triggers. `route.py --summarize` reports `by_expected_skill` with `meets_bar`, and `false_triggers`.
- **Use `acceptable` only for genuinely ambiguous requests,** and say why in the PR.
- **Prompts are sent as written.** On 2026-11-14, appending "Answer briefly." suppressed skill loading: 17/33 → 28/33 on miss-prone cases. Use `--prompt-suffix` only to study such effects.
- **Resolution:** with 9 runs per skill, one miss is 89%. Before changing a description, re-run borderline skills with more reps.
- **Parallel calls:** `run.py`, `judge.py` and `route.py` run up to `--jobs` calls at once (default 4). Each call still verifies the frozen inputs and writes its own result file.
- **`--stop-at-skill`** ends each run at its first Skill call, when the routing choice is already made, instead of letting the loaded skill do the whole task. Runs that load no skill end on their own. It cut a routed run from up to 150 seconds to about 4. Stopped runs have no result event, so they report no cost.
- **`routing-compound.json`** holds requests where the skill is needed partway through a larger job ("summarize what we shipped, then prioritize this backlog"). A prompt hook sees the whole prompt, so these are the nearest single-prompt stand-in for a skill needed mid-session; a real multi-turn case is not tested.

### Routing hook

In Claude Code the plugin's UserPromptSubmit hook (`adapters/hooks/routing.py`) names the skill a prompt needs from the `triggers` in each skill's `contract.json`, with no model call. `check.py` prints how the triggers fare on the routing cases; it reports and doesn't gate, because tuning triggers to these cases would flatter the live test. Compare the hook with no hook by running `route.py` on the same cases with the current plugin and with the previous release's plugin.

## Pick tasks from a branch's changes

`select_tasks.py` lists the skills a branch reaches and the tasks to run for them, using records the repository already keeps. An edit under `source/<skill>/` reaches that skill; a `shared/` or `packs/` file reaches each skill that includes it in `source-manifest.json`; `adapters/` and `build.py` reach every skill; a changed fixture or scorer reaches the tasks that use it; an added or edited task is run itself. Each reached skill gets its `smoke` tasks, topped up to two with its other trigger tasks in file order. A changed description, or a change to `routing.json`, asks for the routing cases. Generated packages, bookkeeping, harness code, tests, tooling, docs and `vendor/` are counted by kind; anything else is listed as unmapped so a missing rule shows.

```bash
python3 evals/select_tasks.py                                   # working tree against origin/main
python3 evals/select_tasks.py --base origin/main --out plan.json
python3 evals/run.py --model YOUR_MODEL --output-root /private/path/pm-toolkit-evals --plan plan.json
```

Replayed on the ten pull requests merged before it (#27 to #37), it reached the skills each one changed and left no file unmapped. A change under `adapters/` reaches all 20 skills, about 40 tasks, because hooks and host instructions run in every session.

## Coverage policy

`check.py` requires each skill to have at least 6 trigger tasks, 1 non-trigger task and 3 routing cases (`evals/coverage.json`). Exemptions are listed with a reason. Skills written before 0.4 are exempt until they get their own tasks.

## Outside check: GDPval (on demand)

Not part of any gate: the tasks are off-domain for the pm-toolkit suite. Kept for occasional checks that the plugin doesn't hurt adjacent work.

```bash
python3 evals/import_gdpval.py --output ../pm-toolkit-ops/external/gdpval
```

This imports public GDPval tasks for selected occupations as workspace tasks, with their reference files and expert rubrics. By default it imports project management, IT management, operations, sales and administrative-services managers. The tasks have no assigned skill, so the comparison shows whether the plugin helps or hurts adjacent professional work. Expert deliverables are never shown to the model or the judge. Most deliverables are Office files, so a run needs the document libraries to be judged well.

## Interpret results

The judge sees task-local answers with their order swapped, without the condition label. It separately flags unsupported numeric and nonnumeric claims, critical failures and unavailable evidence. It has no tools; manually verify consequential facts and calculations and calibrate a sample with the user.

Analysis combines the two orders into one pair-level result. Disagreement is reported as order-sensitive; missing grades stay incomplete. Repeats and shared baselines are correlated. Report automatic-routing results separately from explicit-invocation results. Do not filter only successful invocation runs and present that as the experience of loading the plugin.

Use actual deliverables, objective requirements, task-family coverage and blind human preferences before promoting learned changes. A judge's lack of findings does not establish zero failures. Native Claude execution has not been run in the build environment; local tests exercise harness logic with synthetic event fixtures only.

CLI reference: https://code.claude.com/docs/en/cli-reference

## Audit scorecard (digital-audit iterations)
`evals/expert_grade.py` grades each run's deliverables against an owner-approved list of expert items. `evals/audit_scorecard.py` then rates every run and condition on three groups of measures:
- **outcomes:** expert items clearly recommended, planted-defect recall, and invented money amounts;
- **process:** skill loaded, playbook read, render check run, first-screen screenshots opened, competitor sites the run tried to fetch, benchmark status from `worksheet_check.py` (pass / blocked / fail), minutes taken;
- **writing:** length, and stock AI words.

```bash
python3 evals/expert_grade.py --experiment /private/EXP --items /private/expert-items.json --model claude-opus-5-5
python3 evals/audit_scorecard.py /private/EXP [/private/EXP2 ...] --client-host example.com
```

**The bar for a new audit version** (provisional), each measured against plain Claude in the same experiment:
- **Held-out site,** whose expert key was not used to write the playbook:
  - expert coverage at least 10 points higher;
  - recall no more than 5 points lower;
  - zero invented amounts;
  - no run whose benchmark is `fail` (skipped without trying). `blocked` runs, where fetches were tried and failed, are reported separately.
- **Development site:** no worse than the previous version.
- **Final say:** the owner's blind pick of owner summaries.
