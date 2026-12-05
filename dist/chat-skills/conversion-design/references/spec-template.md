# Design spec template

Save as `04-design/<O-id>/spec.md` in a client repository, or `design/spec.md` standalone, beside `brand.md`, `current/` (the captures) and `prototype/`. Write for the person who builds it; the owner reads the summary and signs off. Every section is required. Write "none" where a section genuinely has nothing, and say why in one line.

```markdown
# <O-id or short name>: <the change, in plain words>

<stamp line from python3 shared/scripts/stamp.py, in a client repository>

## Owner summary
- **What changes:** one or two sentences a non-technical owner understands.
- **Why:** the blocker, for which buyers, and the evidence (F-/P- ids or saved screenshots).
- **What it should move:** the metric, as a hypothesis to measure, never a forecast.
- **What we need from you:** facts to confirm and decisions to make, from "Facts to confirm" below.
- **Effort:** rough size and what it depends on.

## Problem and mechanism
- Blocker: …  (links: O-…, F-…, P-…)
- Mechanism: why this change should move the buyer.
- Metric: K-… or plain-language metric, and the funnel step it is read at.
- Feeling to create: how the buyer should feel at the decision point (calm, sure, excited), and the one primary task.

## Buyer paths
| Buyer group | Find | Compare | Eligibility | Choose | Full price | Pay / inquire | Confirmation | Follow-up | Changed? |
|---|---|---|---|---|---|---|---|---|---|
One row per group. In each cell, the screen id or "unchanged", plus the gap it closes.

## Deleted and simplified
| Removed or merged | Who needed it | Why it can go, or where it moved |
|---|---|---|
Protected controls kept, and where they now sit: …

## Patterns used
| Pattern (pack id) | Where | How it is adapted here |
|---|---|---|

## Screens
| ID | Screen | Buyer question it answers | Reached from | Platform's own or custom |
|---|---|---|---|---|
| S1 | … | … | entry | … |

### S1. <screen name>
- **First screen, phone, top to bottom:** …
- **Copy:** headline, supporting line, labels, buttons, errors, as the buyer will read them.
- **Photos and decision details:** what the buyer needs to see to choose (specs, inclusions, location, ratings, sizes), with sources.
- **States:** empty, error, sold out or unavailable, loading.
- **Desktop differences:** …

## States
| ID | Screen | State | How to reach it in the prototype |
|---|---|---|---|
| ST1 | S… | e.g. slot just taken, item reserved, second person, error | … |
Every state named anywhere in this spec has a row. The prototype marks each with `data-state="ST1"`; a state you can't prototype says "not prototyped" and why.

## Content inventory
Budgets, from the benchmark at 390 px: words per card, and on each main screen's first phone screen.

| Screen | Current text | Buyer question it answers | Keep, shorten, move or cut | New text |
|---|---|---|---|---|
| S… | … | … | … | … |

## Analytics events
| Event | Fires when | Properties | Funnel step |
|---|---|---|---|

## Build plan
- Platform and approach (configure, plugin or custom), with reasons.
- Integrations and data each screen needs.
- Out of scope.

## Acceptance criteria
| ID | Screen | Criterion (testable) |
|---|---|---|
| AC-1 | S… | … |
Include: totals with all fees before commitment; back, refresh and errors keep input; errors beside the field and the commit button on phone, cleared once fixed; each threshold and time window tested just inside and just outside its edge; WCAG 2.2 AA (labels, contrast, focus, 24 px targets); works at 390 px and desktop; each analytics event fires once.

## Facts to confirm
| Placeholder | Where | Who confirms |
|---|---|---|
```

Keep the `## Screens` and `## States` headings and the S- and ST-ids exactly: `scripts/prototype_check.py` reads them.
