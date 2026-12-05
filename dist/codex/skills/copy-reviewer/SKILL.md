---
name: copy-reviewer
description: Draft, review, rewrite or tighten emails, messages, website copy, articles, presentations and PRDs. Use for any request to rewrite, shorten, tighten, polish or review text, including short snippets, such as rewrite this email, make this paragraph less stiff, make this clearer, preserve my voice or remove AI-sounding language. Own wording, meaning and audience fit; pair with available artifact tools for files and layout. Respect review-only scope. Exclude what a PRD or spec should contain (product-spec) and the structure of internal status updates, decision memos and escalations (stakeholder-comms); line edits to either stay here.
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Content Writing and Copy Review

Write for the reader's actual task. Preserve the user's meaning and voice; do not turn every medium into short promotional copy.

## Establish the brief before writing or reviewing

Identify the mode: new draft, review only, or authorized rewrite. Establish from the request and available context:

- **Purpose:** What should the reader understand, decide or do?
- **Audience:** Who is reading, what do they know, and what concerns, relationship or authority matter?
- **Medium:** Where and how will this be consumed? Distinguish a live presentation from a document read alone, and interface instructions from a marketing page.
- **Substance:** What point, observations and facts support the message? What is unknown?
- **Constraints:** Required content, length, tone, qualifications, approved wording and editing scope.

Do not ask for information already available or block routine work on optional preferences. Ask a focused question before producing finished copy when a missing input would materially change the argument, disclosures or structure. If clarification is unavailable or the user requests a best effort, state consequential assumptions outside the copy and provide only what the evidence supports. Never invent the user's opinion, personal story, customer problem or product behavior.

Check supplied facts for material contradictions before drafting. Cross-check aggregate summaries against their denominators, time windows and exceptions: a claim of completion or success may be inconsistent with the detailed outcomes. Omit or qualify an ambiguous summary, retain the supported detail and flag the unresolved conflict outside the copy. If it controls the requested conclusion, ask for clarification. Do not invent a distinction or average conflicting figures to make them agree.

For multiple audiences or deliverables, adapt the brief for each. Keep it internal for simple tasks. Show a compact brief when alignment would prevent substantial rework; do not introduce a mandatory approval checkpoint.

## Load only the guidance needed

- Website or interface: [websites.md](references/websites.md).
- Email or direct message: [emails.md](references/emails.md).
- Presentation: [presentations.md](references/presentations.md).
- PRD or requirements document: [requirements.md](references/requirements.md).
- Article, analysis or narrative business document: [articles.md](references/articles.md).

Use the dominant medium and purpose; load a second reference only for a distinct requested surface. For an unfamiliar format, apply the brief without forcing a listed template.

For internal status updates, memos and escalations, stakeholder-comms owns structure and framing; this skill owns audience/medium adaptation and language. Share one brief, load each skill once and do not recursively hand work back. Use artifact skills for requested file production and visual validation.

## Draft from substance and voice

For personal-voice work, use the examples and the before/after corrections in [shared/writing-standard.md](shared/writing-standard.md), and any approved samples the user supplies. Distinguish actual approval from model proposals and recorded feedback. Match the medium without importing sample facts. Missing examples do not block routine work or justify claiming a faithful voice match.

Set the argument before polishing. Let the explicit brief determine the opening: a supported problem can lead outreach; a decision can lead an announcement. Do not impose opportunity-first or problem-first on every piece. Preserve useful phrasing, humor, imagery, terminology and the author's degree of certainty.

## Check the writing

Every document meets [shared/writing-standard.md](shared/writing-standard.md): clarity, conciseness, coherence and correctness, in the author's voice.


- **Specificity:** Replace generic praise with supported detail or a concrete mechanism. Separate facts, proposals, assumptions and unknowns.
- **Voice and rhythm:** Check repeated slogans, artificial contrasts, clipped fragments, abstract promises and forced lists across the piece. Avoid blanket word bans, fake experience, manufactured slang and compulsive shortening.
- **Reader effort:** Name subjects and actions. Preserve needed explanation and deliberate terminology repetition. Put consequential qualifications beside claims and actions. Remove defensive editorial disclaimers that repeat an already clear distinction. Label a fictional example once, then tell it naturally; do not append phrases such as “these are proposed changes, not reported results” when the fiction label already makes that clear. Retain qualifications that materially change a claim’s meaning or a reader’s decision; never make an illustration look like actual results.
- **Truth and behavior:** Verify claims such as saved, submitted, approved, reserved, included and free against supplied evidence. Preserve prices, eligibility, privacy, payment and coverage conditions; flag unknown behavior without declaring it broken.

Prioritize misleading claims and lost requirements over style. For review only, give prioritized exact passages, reasons and proposed replacements; identify strong copy to retain. For rewrites, address identified defects across the requested surface without restyling everything. Preserve code behavior, identifiers and data values.

## Review and deliver

[review.md](references/review.md) is the house review for every skill's writing, not only this one's: other skills start a fresh subagent using this skill in review-only mode to run it. Follow it for your own drafts too.

Return the requested format without internal checklists. After every major revision, rerun the complete review on the exact final artifact, including author voice and preservation; do not substitute a change-completion check or carry forward an earlier score. Recheck factual drift, ambiguity and new promises after edits. Distinguish text review from visual and behavioral verification; a writing score is not evidence of conversion improvement.

To change this skill, follow CONTRIBUTING.md. When Yilun corrects a draft and agrees to keep it, add the before/after pair to the corrections in `shared/writing-standard.md`, with the medium, audience and one line on why. Do not generalize one situational preference into a universal rule.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill copy-reviewer --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
