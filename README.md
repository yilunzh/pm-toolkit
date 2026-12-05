<!-- budget: 2700 reason: install guide for five hosts plus the hooks, checks and vendored plugins -->
# pm-toolkit

Reusable workflows for writing, business strategy, sales, client engagements, release and measurement, and improving how you work with AI, growing into a product and consulting suite for digital transformation work: audit, benchmark, roadmap, design, build and measure, plus in-house product management. One shared source for Codex, Claude Code, Claude chat, and Cowork.

**Version 0.17.0 · Ready to try.** Package and installer checks pass. Native activation and task quality still need testing in each environment.

[Download the package](https://github.com/yilunzh/pm-toolkit/releases/latest/download/PM_Toolkit_Claude_Skills.zip) from the latest release, or build it from a checkout with `python3 bundle.py`.

## What’s included

| Skill | Use it to… |
| --- | --- |
| **Copy reviewer** | Draft or improve writing for its audience and format while preserving your meaning and voice. |
| **Business strategy copilot** | Research a business problem, weigh options, and develop a recommendation. |
| **Digital audit** | Audit a live site or app for what costs conversions: journey, trust, accessibility, measurement and performance, with evidenced, ranked findings. |
| **Competitor benchmark** | Compare direct competitors and best-in-class sites, and turn what they do into cited patterns to borrow, adapt or avoid. |
| **Conversion design** | Design the fix for a buying journey: every buyer's path, a build-ready spec with real copy and analytics, and a clickable prototype checked against it. |
| **Build and release** | Build, verify and release client software: acceptance evidence, go/no-go, rollback, urgent changes and incidents. |
| **Measurement** | KPI trees, baselines, tracking, sample sizes, experiment readouts and success-fee eligibility; internal-tool metrics too. |
| **Product discovery** | Plan and synthesize customer and staff research, and test the riskiest assumption before building. |
| **Product spec** | Write or review PRDs, user stories and acceptance criteria, with edge cases, metrics and rollout. |
| **Product planning** | Quarterly roadmaps, OKRs, scored prioritization, capacity and saying no with the trade-off. |
| **Stakeholder communications** | Status updates, decision memos, exec readouts, escalations and staff announcements, ready to send. |
| **Product launch** | Readiness, pilots, rollout waves, staff enablement, adoption tracking and post-launch reviews. |
| **Internal tool design** | Design staff tools and workflows: roles, states, permissions, integrations, screens and a prototype. |
| **Industry: automotive retail** | How dealerships and online car retailers work: buyer journey, economics, systems, metrics and regulatory touchpoints. |

Each skill includes instructions and supporting references. Some also include Python tools for checking evidence or planning experiments.

## Start with the shared repository

```bash
git clone https://github.com/yilunzh/pm-toolkit.git
cd pm-toolkit
```

This private repository requires GitHub access. Both agents contribute here. Shared instructions live in `source/`; platform differences live in `adapters/`. Read [the contribution guide](./CONTRIBUTING.md) before making improvements.

## Third-party plugin: Humanizer

The marketplace also offers `humanizer`, [blader's Humanizer skill](https://github.com/blader/humanizer) (MIT). It rewrites prose that reads as AI-generated, such as not-X-but-Y contrasts, one-line closers, forced triads, dashes and stock words, without changing what the text says. Ask for it by name ("run humanizer on this doc") when editing client-facing writing. It is not an pm-toolkit skill: `vendor/humanizer/` is an unmodified copy of upstream commit `a32f244` (v4.0.0), with only the skill, its README, changelog, license and plugin manifest. It has no scripts or hooks. Members enable it under **Customize → Plugins** after organization sync, or load it with `claude --plugin-dir vendor/humanizer`.

To update it, review the new upstream commit, replace those files with that commit's copy, then run `python3 vendor.py record humanizer <commit>` and the checks below.


## Use in Codex CLI or IDE

With Python 3 installed, run these commands from this repository:

```bash
python3 sync.py status --platform codex --target ~/.agents/skills
python3 sync.py install --platform codex --target ~/.agents/skills
```

Check that the skills are available and try `$copy-reviewer`. For one project's installation, use `/path/to/project/.agents/skills` as the target instead. Avoid installing a second copy of a skill already supplied by another source.

These commands manage local Codex files. ChatGPT Work's account skills use a separate installation process through Skill Creator; this repository cannot update those automatically.

## Use across Claude (recommended)

On a Claude Team or Enterprise plan, an organization Owner can sync this repository once. The `pm-toolkit` plugin then reaches Claude chat, Cowork and Claude Code, including cloud sessions, and updates on each push to `main`:

1. On claude.ai, open **Organization settings → Plugins & skills → Add → Sync from GitHub**.
2. Choose `yilunzh/pm-toolkit`, installing the Claude GitHub App on it if asked.
3. Leave **Sync automatically** on, choose the default access, and select **Create**.

Members find the plugin under **Customize → Plugins**, and its skills are namespaced, such as `pm-toolkit:copy-reviewer`. Sync reads `.claude-plugin/marketplace.json`. Bump `VERSION` for each release so clients detect the update. Once synced, skip the manual uploads and `--plugin-dir` below; they would load a second copy. See [organization sync](https://claude.com/docs/plugins/org-sync).

## Use in Claude Code cloud sessions on a personal account

Organization sync needs a Team or Enterprise plan. On a personal plan, install the plugin from this repository's marketplace with your cloud environment's setup script (claude.ai/code → environment settings):

```bash
if command -v claude >/dev/null 2>&1; then
  claude plugin marketplace add yilunzh/pm-toolkit || true
  claude plugin marketplace update pm-toolkit || true
  claude plugin install pm-toolkit@pm-toolkit || true
  claude plugin update pm-toolkit@pm-toolkit || true
fi
```

Keep the `update` lines as separate commands. `marketplace add` succeeds when the marketplace is already on disk, and `install` does nothing when the plugin is installed, so a script with only those two keeps whatever version it first installed. The script runs only when a session's container is built fresh. To update a running session, run the two `update` commands and start a new session. Check `/skills` for the version you expect.

## Use in Claude chat or Cowork

Without organization sync, upload the skills manually:

1. Download and extract the package above.
2. In Claude on the web, open **Customize → Skills → + → Create skill → Upload a skill**.
3. Upload individual ZIPs from `dist/chat-uploads/main/`. Start with `copy-reviewer.zip`; add the others as you need them.
4. Enable the uploaded skills and start a new conversation. For Cowork, use the same account and check that the skills are available in your session.

Try it with a real draft:

> Use copy-reviewer to improve this draft for [audience]. The goal is [purpose]. Preserve my meaning and voice, and flag any claims that need evidence.

Upload each skill ZIP separately. The complete package contains multiple skills and cannot be installed as one skill. Some tasks also require code execution, file creation, or a connected service.

## Use in Claude Code

With Git and Claude Code installed, and Claude signed in:

```bash
python3 sync.py install --platform code --target ~/pm-toolkit-plugin
claude plugin validate ~/pm-toolkit-plugin
claude --plugin-dir ~/pm-toolkit-plugin
```

Run these commands from the repository or the extracted download. `~/pm-toolkit-plugin` is a dedicated installation folder; choose another unused folder if needed.

The plugin loads for that session. Check `/skills` and `/agents`, then invoke a skill such as `/pm-toolkit:copy-reviewer`.

Claude Code also gets a separate, read-only reviewer. It can inspect supplied files; browser testing and visual checks need additional tools. Avoid loading both a local and an account-synced copy of the same skill.

## Writing check

Every document and reply is held to the house writing standard (`shared/writing-standard.md`). `shared/scripts/writing_check.py` fails on dashes, not-X-but-Y contrasts, stock phrases, sentences about the document, bold-label lists and missed word budgets. A saved document over 150 words also needs a declared budget and the house review: the humanizer skill, then a fresh copy-reviewer review that scores clarity, conciseness, coherence, correctness and voice.

In Claude Code the `pm-toolkit` plugin enforces this with hooks. Each prose file Claude writes (`.md`, `.txt`, `.rst`, `.adoc`) is checked when it's saved, and a file over 150 words gets the review request as soon as it needs one. Claude can't finish a turn until every document over 150 words it wrote has a recorded review. Skill and agent files, changelogs, `CLAUDE.md`, `AGENTS.md` and dependency folders are skipped, as is anything listed in a project's `.writing-check-ignore`. Replies aren't blocked: a hook can only see a reply after it's on screen, so a block would make Claude write it twice. Instead each prompt adds the reply rules to Claude's context, including the 500-word limit (`PM_TOOLKIT_REPLY_WORDS` changes it), and each final reply's result is logged to `replies.jsonl` in the hook state folder. Set `PM_TOOLKIT_WRITING_CHECK=off` to turn it all off, or `PM_TOOLKIT_WRITING_REPLIES=off` to drop the reply reminder and log. The hooks need Python 3. Claude chat, Cowork and Codex can't run hooks, so there the skills tell the model to run the same check and review. Word and PowerPoint files aren't checked yet.

## Routing hook

In Claude Code, when your prompt matches one of a skill's trigger phrases, the `pm-toolkit` plugin adds a line telling Claude which skill to load. If Claude loads it, it says so in one line. The phrases live in each skill's `contract.json`. The match is a word comparison with no model call, so the same prompt always gets the same answer. Prompts that start with `/` and messages from other agents are never routed, and a skill already loaded in the session isn't named again. Each decision is logged to `routing.jsonl` in the hook state folder. Set `PM_TOOLKIT_ROUTING=off` to turn it off. Claude chat, Cowork and Codex still choose skills from their descriptions.

## Skill contracts

In Claude Code, a skill's `contract.json` can list steps its SKILL.md already asks for: a check script that must pass, an artifact that must validate, a fresh reviewer that must run, or the run logged in a client repository. When Claude tries to finish a skill's run without one of them, the `pm-toolkit` plugin's Stop hook blocks once and names what is missing. The next stop is allowed and recorded as a miss. A step that truly doesn't apply can be waived with a reason, which the record shows. Items apply only where they make sense: in a client repository, when a document was saved, or when a matching file was written, so quick questions are never blocked. Outcomes go to `contracts.jsonl` in the hook state folder. Set `PM_TOOLKIT_CONTRACTS=off` to turn it off.

## Lessons review

Every working skill ends a turn that saved a deliverable by reviewing it for lessons: a correction the owner made, a failure it fixed, or a shortcut worth keeping. `shared/scripts/lessons.py log` records each one, and `lessons.py none` records that there was nothing new. In a client repository, lessons go to `notes/lessons.md`. Elsewhere they go to `notes/lessons-inbox.jsonl` in `pm-toolkit-ops`. Without `pm-toolkit-ops` attached, Claude asks the owner to attach it. Logging never posts a card: the weekly review reads the inbox and decides. In Claude Code, the contract Stop hook checks this per turn, because corrections come after the first draft. In a test of 10 planted corrections and 10 controls, all 10 corrections were logged, 10 of 11 lessons were judged worth keeping, and one control logged a tooling note that was judged not worth keeping.

## Start-of-session checks

In Claude Code, when a session starts in a client repository, or in a folder directly above one as in cloud sessions, the `pm-toolkit` plugin runs the checks the client `CLAUDE.md` asks for and tells Claude only what needs saying. It reports skills that changed since the engagement's artifacts were made and which stages they affect, the record's `next_action`, a weekly review offer when the newest entry in `notes/weekly.md` is seven or more days old, and a follow-up re-run offer when a test-send authorization has expired while the audit still lists follow-up as not assessed. It reads only and never changes files. Outside a client repository it says nothing. Set `PM_TOOLKIT_START=off` to turn it off.

## What you’ll need to connect

Skills carry the workflow instructions. Connectors, credentials, ChatGPT memories, project files, hosting, and scheduled jobs need separate setup. Host-specific services are not bundled. Conditional runtime guidance explains capability limits when those services are needed.

Captured lessons stay in the workspace's `notes/lessons.md`, or in the hook state folder outside a workspace; no external ledger or repository connection is required.

## Keep installations in sync

After an approved change merges, pull the new release and rerun the installation command for each environment:

```bash
git pull --ff-only
python3 sync.py status --platform codex --target ~/.agents/skills
python3 sync.py install --platform codex --target ~/.agents/skills
python3 sync.py install --platform code --target ~/pm-toolkit-plugin
```

The installer records the version and exact file hashes. It preserves unrelated skills and stops if a managed copy has local edits. Reconcile those improvements into the shared source before updating. Claude chat and Cowork uploads still need to be replaced explicitly. Check the skill in a fresh session before calling it activated.

`status` compares against your checkout, so pull first. There is no background watcher or automatic account-to-account sync.

## Improve or add a skill

Make a branch, edit `source/` or `adapters/`, and run:

```bash
python3 sync.py manifest
python3 build.py
python3 check.py
```

Submit the source and generated changes together for review. For releases, increment `VERSION` before building. Both agents read the same contribution rules through `AGENTS.md` and `CLAUDE.md`.

GitHub Actions verifies reproducible packages and helper tests on pushes and pull requests, and provides downloadable build artifacts. Meaningful behavior changes also need actual output comparisons under the [evaluation process](./evaluations/README.md). Passing code checks does not approve a learned change.

| Location | Purpose |
| --- | --- |
| `source/` | Canonical skill instructions and supporting files |
| `adapters/` | Host-specific tools, storage and review instructions |
| `dist/` | Generated Codex skills, Claude plugin and chat ZIPs |
| `dist/release.json` | Shared version, build identity and package hashes |
| `vendor/` | Pinned, unmodified third-party plugins and their recorded hashes |
| `shared/` | Standards several skills share: artifact schemas and validator, evidence and competitor-research rules, contract clauses, deliverable style, design and Algorithm standards. Skills declare what they need under `includes` in `source-manifest.json` |
| `packs/` | Proprietary material: the conversion-audit playbook (digital-audit), the high-consideration pattern pack (conversion-design) and its source captures, which stay in the repository. Kept separate so it can move to a private companion repository later |
| `templates/client/` | Starting layout for a client engagement repository; fill one with `templates/apply_client_template.py` |
| `evals/` | Evaluation harness: per-skill tasks in `evals/tasks/`, routing cases in `evals/routing.json`, coverage policy in `evals/coverage.json`, GDPval importer (on demand; not part of the gate) |
| `evaluations/` | Evaluation procedure; private evidence stays with its authorized project |

## Testing status

The package passed file-integrity and reference checks (0.12.1). 45 unit tests cover the skills' own scripts, such as the sample-size calculator and the prioritization scorer. 49 build, installer, evaluation-harness, template and vendor tests and 53 shared-standard tests cover updates, recovery, shared includes, evidence capture, workspace and routing runs, artifact schemas, version checks and the run log. See [the verification record](./SCRIPT_CHECKS.md) for scope and details.

Next, run the skills on real tasks in Claude. Compare the finished work with a known baseline, checking factual accuracy, voice, missed requirements, and corrections needed. Independent review requires a separate execution; if the session cannot provide one, label the result as self-reviewed. Existing checks do not yet establish equivalent performance across platforms.

Installation references: [Codex skills](https://learn.chatgpt.com/docs/build-skills) · [Claude plugins](https://code.claude.com/docs/en/plugins).

## Evaluate changes in Claude

The [evaluation harness](./evals/README.md) creates fresh, versioned experiments, retains raw execution evidence, and reports missing or blocked runs. It supports both no-plugin baselines and earlier-plugin comparisons. Local harness tests passed; a new native Claude comparison has not been run for this release.
