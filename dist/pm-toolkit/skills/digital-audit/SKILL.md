---
name: digital-audit
description: Audit a client's or your own company's website or digital customer journey to find what is costing them conversions, bookings, leads or trust, with evidence. Use for requests such as audit our site, why aren't people booking or buying, review our checkout or booking flow, what's hurting conversions, or a conversion, UX, accessibility or analytics audit before a redesign. Produces evidenced findings ranked by business impact. Exclude pure technical-SEO audits (use the seo skills), internal tools and staff workflows (process-audit), and copy-only edits (copy-reviewer). Not for quick yes/no or pick-one-of-two questions about these topics (such as should we match this claim, or which of two projects first): answer those directly without this skill.
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Digital audit

The judgment is in [the playbook](packs/playbooks/conversion-audit.md); read it first. This file sets the passes. **Every pass writes its section of `audit-worksheet.md` before you move on** (the follow-up log alone stays open from pass 3 until its observation window closes; see [follow-up.md](references/follow-up.md)). In a client repo, it goes at `01-audit/audit-worksheet.md`. The owner summary is written last, from the worksheet. Skipping a pass, or a section with nothing in it, means the audit isn't done.

A real audit takes hours. Where you can, run the buyer walkthroughs and the competitor work as parallel subagents. Each one writes its own worksheet section.

## Pass 1. Buyer map
Playbook §1. A table with one row per group that pays the business, with columns: the group, what they want, what they must see to say yes, their conversion action, and whether they have their own path on the site (yes / partly / no).

## Pass 2. First screens
1. Render every key page: home, the offer and listing pages, booking, contact. Serve a local copy first if needed (`python3 -m http.server 8000`), then run:

   `python3 scripts/render_check.py <url> [<url> ...] --out shots`

   If it reports a page as blocked (a bot check, 403, or an almost empty page), capture that page with `python3 shared/scripts/capture.py <url> --out shots/capture`, which falls back to the Urlbox render API when a key is set up, and audit from those screenshots. Don't try to get around a bot check any other way. Note in the worksheet which pages came from captures.
2. Open each `-first-screen.png`.
3. For **each page at each width,** write a verdict line answering these five questions:
   - Is the headline fully visible?
   - Is the main action visible without opening a menu?
   - Is there a price or offer?
   - Is there a proof point?
   - What is most of the screen showing?

   Use the script's `first_screen` measures (headline visibility, word count, image share) to back the verdict.

A first screen that is mostly image, a cut-off headline, or a missing action is a finding.

## Pass 3. Run the flow
Walk the booking or checkout path as a buyer, in a browser, at phone width. Log each action and what happened:
- change quantities, including 1 and the maximum, and check the total against price × quantity;
- pick dates and check them on the confirmation;
- leave a field empty to trigger an error, and see what is kept;
- go back, and refresh the confirmation page;
- open and close every pop-up or dialog, including with the keyboard;
- watch the analytics events and when they fire.

On a live site, stop before payment, and never submit forms or bookings unless told it's a demo or a test send is recorded in `authorizations` (see the follow-up log below). On a local copy, read the scripts as well.

The product is the whole experience, of which the site is one part ([shared/the-algorithm.md](shared/the-algorithm.md)):
- **Follow-up log.** Without the client's written grant for one test send, recorded in `authorizations`, don't send anything on the client's or anyone else's site, including an ordinary-looking inquiry. Record the confirmation and follow-up the site promises, put a test send in the access request, and list follow-up messages under `not_assessed`. With a grant, follow [follow-up.md](references/follow-up.md), which also covers re-running this skill for the follow-up log after the observation window closes.
- **Deletion candidates.** Fields, steps and pop-ups the buyer could do without become findings or quick fixes when they cost the buyer effort.

## Pass 4. Journeys per buyer
For each priority buyer, write the steps from arriving to converting, and note where they stall or what's missing (playbook §2).

## Pass 4b. Proposition verdicts
Write one verdict line for each question below, with the page and the words or images that prove it (playbook §3, `shared/design-principles.md`):
- **Sells the experience?** Does the site show what the buyer will feel, see and do, with real imagery of this product and place?
- **Proof where people decide?** Are credentials, affiliations, results or reviews next to the main actions, or buried?
- **Objections answered before booking?** Experience needed, what to bring, weather, safety, cancellation, total cost.
- **Choosing made easy?** Can buyers compare the offers by who each is for, length, price and next date?
- **Distinctive?** Could a competitor use the same headline?

## Pass 5. Facts and freshness
A table of facts that must agree across pages, with each value and where it appears:
- prices and "from $X" claims;
- dates;
- policies;
- age and eligibility rules;
- name, address and phone.

Also list:
- out-of-date banners and calendars;
- broken pieces and stray pages.

## Pass 6. Competitive benchmark and market position
Playbook §5–6. Capture 3–5 comparables' public pages for the same stages, with URLs and dates, and never submit forms or bookings. Write a **stage × business table** in the worksheet, with one line on the client's gap or lead per stage. Name the client's hidden advantage, note their search and AI-assistant presence with whatever tools you have, and verify anything disputed yourself.

Cite each comparable in that section by its domain. Then run `python3 scripts/worksheet_check.py <worksheet> --client <client domain>` and don't start pass 7 until it passes. Writing "not done" without trying fails it. If fetching really fails, add a line `Web access failed: <URL tried> <error it returned>` for the attempts; the check then reports `blocked`, and the owner summary states the limit once.

## Pass 7. Themes and review
1. Group everything into 3–5 themes, ranked by revenue impact (playbook §7). Each theme cites at least one competitor example from pass 6 showing what better looks like. The themes must carry these through:
   - **Every buyer group marked "no" or "partly" in pass 1** that could bring meaningful revenue gets a recommendation: its own page in its language, and a short qualifying inquiry or booking path. Include it even if the client asked about a different group; put it after their question.
   - **Every proposition verdict that failed in pass 4b** is fixed in a theme or a quick fix.
   - **The concrete problems from passes 2, 3 and 5** appear as quick fixes.
2. Have a fresh reviewer, or a deliberate second read, check the worksheet against these common misses:
   - every buyer group;
   - each first screen at both widths;
   - the flow log;
   - contradictions between pages;
   - selling the experience;
   - the hidden advantage;
   - buyer groups without a path that got no recommendation;
   - failed proposition verdicts with no fix;
   - the follow-up log (sent test or promised messages) and deletion candidates.
3. Fix what it finds.

## Outputs
- **`owner-summary.md`,** written to playbook §8. The concrete problems from passes 2–5 must appear, either in the themes or as quick fixes.
- **`findings.json`** when asked or in a client repo (schema: `shared/schemas/findings.schema.json`). One finding per concrete problem, with evidence, confidence and severity by business impact, plus `not_assessed`. Validate with `python3 shared/scripts/validate_artifacts.py <file>`.

## Rules
- In-house, write the findings to the team's workspace and use the company's own analytics: [shared/in-house.md](shared/in-house.md).
- Writing: [shared/writing-standard.md](shared/writing-standard.md), in the user's voice, replies included.
- **Absent from what you saw isn't absent from the site.** With excerpts, a few pages or a partial capture, write "not in the pages supplied" for a missing path, product or proof (gift vouchers, a group path, reviews); a buyer group with no visible path is a question for the owner until a full walk confirms it.
- Evidence and answer style: [shared/evidence-rules.md](shared/evidence-rules.md).
- Hand prioritization to product-planning, a chosen fix to conversion-design, and the write-up for leadership to stakeholder-comms.
- **Log the run.** In a client repository, finish with `python3 shared/scripts/log_run.py record --engagement <client repo> --task-class "<kind of task>" --outcome success|partial|failed|blocked`, adding `--artifact <path>` for each file you wrote. When the owner rates or corrects the result, add `log_run.py review --run <event_id> --rating ship|small-edits|redo --correction "<their words>"`. Outside a client repository, skip it. It is bookkeeping: never mention it in the answer or in a plan you give the owner.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill digital-audit --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
