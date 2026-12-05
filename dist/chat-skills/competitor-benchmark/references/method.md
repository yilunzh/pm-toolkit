# Benchmark method

## What to capture at each stage
| Stage | Capture |
|---|---|
| Discovery and offer list | How offers are compared (cards, table, filters), whether price and duration are shown, the first-screen call to action at phone width |
| Offer page | Price clarity ("from" vs. total), what's included, logistics, eligibility, proof (reviews with source, credentials, media), FAQs, policies near the decision |
| Booking or checkout | Steps and fields, guest vs. account, availability display, how fees and totals are shown, upsells and how they're dismissed, payment options, error handling |
| Confirmation and follow-up | Reference, details, what to bring, change and cancel options, reminders |
| Trust and service | Response promises, contact options, cancellation and weather terms, guarantees as stated |

For each, note the URL and capture date, and a screenshot path if you saved one. Save screenshots with `python3 shared/scripts/capture.py <url> [<url> ...] --out <folder> --reuse <client repo>`, which reuses any capture of the same page from the last 4 weeks (an audit saves its competitors in `01-audit/competitors/`), records the date, and falls back to the Urlbox render API when a site blocks automated browsers. If a page still can't be captured, say so; never disguise a browser to get past a bot check.

## Assessing a pattern
- **Borrow:** works for the client's buyers as it is, and is cheap or clearly valuable.
- **Adapt:** the idea transfers, but needs changing for the client's offer, scale, brand or constraints. Say what to change.
- **Avoid:** common but harmful. Examples:
  - drip pricing;
  - forced accounts;
  - fake scarcity;
  - upsell dialogs that trap the buyer.
- **Neutral:** noted for completeness, with no recommendation.

Rank the shortlist by fit with the client's buyers and their biggest gaps. How often a pattern appears doesn't decide its rank.

## Common traps
- **Copying the market leader's choices without asking why.** Big brands can afford friction small ones can't.
- **Benchmarking only direct competitors.** In mature industries they often share the same weaknesses.
- **Mistaking claims for facts.** "Best price guarantee" and "#1 rated" are claims to report as claims. Don't repeat them as facts.
- **Stale evidence.** Re-capture pages before a client presentation if the evidence is more than a few weeks old.
