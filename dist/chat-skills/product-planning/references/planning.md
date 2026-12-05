# Planning methods

## OKRs
- **Objective:** qualitative, inspiring and tied to a company goal. "Make buying a used car online as trustworthy as buying in store."
- **Key results:** 2–4 per objective, outcomes a customer or the business would notice, each with a baseline, target, source and owner.
  - Good: "Share of online deals delivered at the online price: 62% → 85% (DMS deal audit, monthly)."
  - Output, which belongs on the roadmap: "Launch price-lock feature."
  - Hard to game: pair a speed metric with a quality guardrail (faster lead response and appointment show rate).
- A team usually owns 1–3 objectives a quarter. More is a wish list.
- Grade at the end of the period against the baseline and source named at the start; don't change the metric mid-period.

## RICE
Score = Reach × Impact × Confidence ÷ Effort.
- **Reach:** people or events affected per period (for example buyers per quarter who reach the trade-in step), from data.
- **Impact:** 3 massive, 2 high, 1 medium, 0.5 low, 0.25 minimal.
- **Confidence:** 1.0 high (data), 0.8 medium (some evidence), 0.5 low (a guess).
- **Effort:** person-months (or person-weeks; use one unit throughout).

CSV columns: `name,reach,impact,confidence,effort`.

## Cost of delay (CD3)
CD3 = cost of delay per week ÷ duration in weeks. Best when items carry money or a deadline (a compliance date, a season, a manufacturer program). Cost of delay is the value lost each week the item isn't live, from the business case or a labelled estimate.

CSV columns: `name,cost_of_delay,duration`.

## ICE
Score = Impact × Confidence × Ease, each 1–10. Quick and subjective; use it for a first pass on a long list and decide with RICE or CD3.

CSV columns: `name,impact,confidence,ease`.

## Roadmap formats
- **Now, next, later:** the default. Commitments only in now.
- **Outcome roadmap:** grouped by key result rather than by feature.
- **Timeline:** only where outside dates force it (a launch event, a regulation, a system cut-over). Mark which dates are commitments and which are estimates.

## Capacity
Start from people × working days in the period. Subtract holidays, on-call and support, maintenance and tech debt (often 20–30%), and meetings. Plan to 70–80% of what remains. Note dependencies on other teams as risks with an owner.

## Handling requests
For each incoming request: the problem behind it, who has it, evidence, the outcome it serves, rough size, and what it would displace. Then accept (into next or now, with the trade-off stated), park (with what evidence would move it), or decline (with the reason). Keep a visible log so requesters can see where their item stands.
