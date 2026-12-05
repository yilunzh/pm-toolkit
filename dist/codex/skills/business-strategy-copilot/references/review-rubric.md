# Independent review protocol

Use a separate agent/thread instead of having the creator role-play a reviewer. Start with fresh/minimal context. Provide original user request, accepted constraints/clarifications, source artifacts or evidence record with accessible sources, current output and this rubric. Ask the reviewer to inspect supplied central sources and calculations within its actual capabilities. Obtain missing external evidence or executable verification separately; mark unavailable checks unverified. Do not supply an intended verdict, creator self-score or prior conclusions for the initial review. On re-review, provide the revision and previous concrete findings so closure can be checked.

Reviewer must return:
1. Output/version and what was actually inspected (including source access and visual coverage).
2. Critical failures and unmet user requirements.
3. Findings for each applicable rubric dimension, evidence-specific rationale and location of any weakness; scores only when requested.
4. Pass/revise/blocked and up to five prioritized actionable fixes; a weighted total only when scores were requested.
5. Strongest counterargument, what would change the recommendation, and limitations of this review.

## Fixed profiles

Select the applicable profile before drafting/review and hold it fixed. Use Brief for written strategy/recommendations and Deck for presentations. For both outputs, assess each separately and check cross-artifact consistency; do not let one artifact's strengths average away the other's defects.

| Dimension | Brief | Deck | What earns a high score |
|---|---:|---:|---|
| Decision and audience fit | 15% | 10% | Answers the actual decision at the right scope; respects accepted constraints; asks only consequential missing questions. |
| Evidence integrity | 20% | 15% | Central claims trace to appropriate current sources; facts/inferences/scenarios stay distinct; calculations and comparisons are sound. |
| Strategic reasoning | 20% | 15% | Clear causal diagnosis, credible alternatives and tradeoffs, defensible choice and evidence that could overturn it. |
| Commercial and operating realism | 15% | 10% | Connects behavior to economics, costs, dependencies, ownership and a useful validation method without invented precision. |
| Narrative coherence | 15% | 20% | One thesis; sections/slides build the argument; no contradiction, redundant pillars or confusion between strategy and entry point. |
| Writing and audience voice | 10% | 10% | Direct, specific, concise language; customer promise and mechanisms intact; no process narration, inflated certainty or generic corporate prose. |
| Medium and visual execution | 5% | 20% | Relationships understandable at presentation scale, purposeful visuals replacing text, legible inspected layout, readable evidence and faithful adaptation. |

If scores are requested, rate each on a 0–10 scale. Anchors: 5 = material rework needed; 7 = useful but important gaps; 8 = strong with limited substantive gaps; 9 = decision-ready with well-supported reasoning and only minor polish; 10 = unusually strong with no meaningful identified defect; fluency alone doesn't qualify. Cite evidence for every rating. Mark genuinely inapplicable dimensions N/A and renormalize weights; an applicable but uninspected artifact dimension is unverified and must not be marked N/A. Do not issue a final pass when required inspection is incomplete.

Weighted total = sum(score × applicable weight) / sum(applicable weights).
Pass requires no unresolved material defects or critical failures, preservation of explicit requirements, and completion of required source/visual checks. Numerical ratings do not determine the verdict. Scores describe the reviewed output only. They say nothing about the skill's universal effectiveness.

## Release gates

- **Regression (revisions):** Compare the accepted baseline and revised artifact. Report concrete gains and any lost strengths, with locations. Fail for an unrequested material loss of customer voice, essential scope or strategic logic. Explain evidence-driven changes; preservation does not override accuracy or an explicit user change. If the baseline is unavailable, disclose that regression is unverified rather than inventing a comparison.
- **Strategic fidelity:** Verify ambition, customer promise, capabilities and entry point remain distinct, and the essential claims/paths survive adaptation. Check the source yourself rather than relying only on the creator's coverage map. Fail for a missing essential path or a pilot/channel presented as the whole strategy.
- **Presentation effectiveness (rendered decks):** Require supported visual execution, legibility and relationship clarity. State the takeaway and relationship inferred from each central visual before consulting notes; compare with the intended meaning. Fail if a paragraph or oral rescue is needed to explain the visual, a core connection is missing, or layout defects impair reading. Text-only storyboards may receive a provisional content review, never a rendered-deck pass.

Report each gate as pass, fail, not applicable or unverified with a reason. A failed or unverified applicable gate prevents final release as passed. A high average cannot override it. If the user rejects a highly rated artifact, locate the missed observable defect and rerun the relevant checks; do not defend or inflate the prior score. Keep quality scores separate from proof that the skill improves outcomes: static instruction review is not an end-to-end test.

Critical failures override averages: fabricated or materially misrepresented evidence; unsupported load-bearing certainty; materially wrong economics; violating explicit scope/accepted constraints; omitting a requested deliverable; inconsistent central claims across outputs; unreadable final artifact; falsely claiming independent or visual verification.

Keep the applicable rubric fixed across iterations; numerical ratings are optional editorial aids and never serve as pass thresholds. Revise substantive defects before cosmetic ones. Recheck touched claims plus any dependent narrative/economics and maintain a short issue-closure record. Use at most two revision/review cycles by default and stop sooner when no material defects remain. If progress stalls, explain the actual missing evidence or decision; do not polish until a judge yields or lower the bar. If a new reviewer is useful, give the same rubric and evidence access; do not shop for scores.
