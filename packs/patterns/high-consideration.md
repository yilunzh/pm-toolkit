# Patterns: making a big or uncertain purchase feel safe and simple

Patterns from companies that sell high-stakes purchases online: Opendoor (selling and buying a home), Airbnb (booking a stay in a stranger's home) and Carvana (buying a used car online, delivered). They apply to any purchase where the buyer is unsure about price, quality, fit or commitment: a $45 cake order as much as a $30,000 solar system. Use the pattern that answers the blocker; leave the rest.

Evidence: public pages captured 2026-11-20 and 2026-11-21 (`packs/patterns/captures/`, described in `captures/NOTES.md`; the screenshots stay in the repository and are not installed with the skill). Mechanisms below are hypotheses about why these patterns help, not measured results; the companies' own figures are their claims. Adapt, never copy text or imagery (`shared/competitor-research.md`).

## HC-1. One decision per step, earlier answers kept in view
**Observed.** Airbnb's search is three steps, one question each (Where, When, Who), with earlier answers collapsed into a summary above the current step and a clear Next (`airbnb-search-step1/2/3-*`). Opendoor tells sellers the whole process up front in 3–4 numbered steps, each with what happens and how long ("Offers are typically finalized within a few days") (`opendoor-how-it-works-*`, `opendoor-home-*`).
**Why it helps.** A large decision split into small, easy ones feels manageable, and seeing the whole path removes the fear of an endless form.
**Apply.** Ask only what the next screen needs, in the order the buyer thinks about it. Show the steps and what comes after the last one. Keep chosen options visible and editable. Defaults should be the common case (2 adults, the nearest slot).
**Pitfall.** Splitting a long form into many screens without deleting fields only hides the length. Delete first (`shared/the-algorithm.md`).

## HC-2. A real number before commitment or contact details
**Observed.** Airbnb listings and the booking card show the total for the stay with "Prices include all fees", and the price detail repeats it with "Pay $0 today" (`airbnb-listing-*`, `airbnb-booking-card-desktop`, `airbnb-price-breakdown-*`). Opendoor's home-sale calculator gives net proceeds with editable cost lines and no address or sign-up (`opendoor-home-sale-calculator-*`); its offers are described as showing "the cash up front, the fee, and an estimated range ... No commitment to accept" (`opendoor-cash-now-more-later-*`).
**Why it helps.** Price is the first question for most buyers. A number the buyer can see and adjust, before giving contact details, removes the suspicion that the price is bad or hidden, and qualifies the buyer to themselves.
**Apply.** Show the full price, with every mandatory fee, wherever the buyer chooses. When the final price needs a site visit or review, give an honest estimate range from the client's real inputs (size, options, per-unit price), say what can move it, and let the buyer adjust the inputs. Ask for contact details after the number, to save or book, not to see it.
Carvana's car page has a "Pay once" card: vehicle price $17,290, shipping fee $0, estimated tax, title and registration $546, total purchase price $17,836, with "Start Your Purchase" under the total. Beside it, "Pay monthly $295/mo" states its assumptions in small print (APR, term, $0 down, an autopay discount) and offers "Get personalized financing terms in 2 minutes, no hit to your credit score" (`carvana-vdp-price-details-phone`).
**Pitfall.** Never invent a price, fee or range; a range comes only from client-confirmed inputs and says it is an estimate. Don't let a fee appear for the first time at payment. An estimated tax line needs the client's own estimate (by ZIP or state); otherwise name what's extra without a number.

## HC-3. Remove the risk exactly where the buyer hesitates
**Observed.** Airbnb's booking card sits next to the Reserve button with "You won't be charged yet", "$0 today" and the free-cancellation date (`airbnb-booking-card-desktop`). Opendoor's buy card shows its three guarantee icons (early move-in, 100-day warranty, free cancellation) beside the buy button, with full terms and their caveat in the help center (`opendoor-listing-*`, `opendoor-buyer-guarantee-*`). Opendoor's reviews are marked "Verified Review" and filterable by buyer type, and include a review naming a tradeoff (`opendoor-reviews-*`).
**Why it helps.** Hesitation peaks at the moment of commitment. A reassurance shown there (what it costs today, how to back out, what's covered) answers the question as it's asked; the same promise on an About page doesn't.
**Apply.** Put the client's real policies (cancellation, refunds or exchanges, warranties, deposits, guarantees) next to the commit button, in one line, linked to the full terms with their limits. Put proof the buyer can check (reviews with counts, credentials, affiliations) next to the decision it supports. Match the claim to the policy exactly: an exchange is not a refund.
**Pitfall.** No invented guarantees, ratings or review quotes; missing proof stays a `[confirm: …]` placeholder. No fake urgency.

## HC-4. Compare for the undecided, a fast lane for the decided
**Observed.** Opendoor compares its two selling options side by side ("Maximum certainty: Cash" against "Maximize your equity: Cash Now, More Later"), each with its own button, and compares its timeline with a traditional sale (`opendoor-cash-now-more-later-*`, `opendoor-home-*`). It also puts the address field, the one-step start, on every page, and offers situation cards ("Buying your next home", "Settling an estate") so buyers find their case (`opendoor-cash-now-more-later-*`).
**Why it helps.** Undecided buyers leave to compare elsewhere if they can't do it here; decided buyers leave if they must wade through comparison to start.
**Apply.** Compare options on the few attributes that decide the choice, with who each is for, and one action per option. Keep the primary action reachable from every page. Give each buyer group its own entry point when their path differs (business roofs, trade accounts, workplace-injury patients).
**Pitfall.** A comparison table with every attribute is a spec sheet, not a decision aid.

## HC-5. Photos and decision details that answer "is this right for me?"
**Observed.** Airbnb listings open with a photo grid, then a summary line (guests, bedrooms, beds, baths), highlights, amenities with "Show all", a map, review sub-ratings and the house rules, cancellation and safety items before booking (`airbnb-listing-*`). Opendoor listings show photos, map, a facts table, school ratings, price history and similar homes, with an estimated monthly cost beside the price (`opendoor-listing-*`).
**Why it helps.** Buyers can't touch the product. Photos and structured facts replace the visit; facts placed before booking prevent the surprises that cause cancellations and bad reviews.
**Apply.** Put the client's real photos and the facts that decide the choice on the page where the buyer chooses: specs, inclusions, durations, sizes, allergens, location and access, who it suits. Use structured, scannable rows rather than prose, and the client's data feed where one exists. Translate the price into the unit the buyer budgets in (per month, per person) only when the inputs are confirmed.
Carvana's car page leads with a 360° gallery (Exterior, Interior, Features) above the title, mileage and price, and backs the choice with a CARFAX "No reported accidents" card, a single-owner card, key features by group, and a "150-Point Inspection" checklist of passed areas; owner reviews show a rating with a count (`carvana-vdp-first-screen-phone`, `carvana-vdp-desktop`).
**Pitfall.** Stock or placeholder photos labelled as the real thing. Mark missing photos as placeholders with what they should show.

## HC-6. Say what happens next, then do it
**Observed.** Opendoor lists what happens after each step and how long it takes, including what's in the final offer ("Review the cash offer, fees, and net proceeds") and when the buyer picks the close date (`opendoor-home-*`, `opendoor-how-it-works-*`). Airbnb tells guests before booking what they'll get after it ("Exact location will be provided after booking") (`airbnb-listing-*`).
**Why it helps.** Uncertainty about the next step reads as risk. A promise about timing that's kept builds trust for the rest of the journey.
**Apply.** On the confirmation, and before the commit, state what happens next, when, and through which channel. Design the confirmation and follow-up messages as part of the journey. Promise only timings the client can keep.

## HC-7. Say when they'll have it, from the first card
**Observed.** Carvana puts a delivery promise on every listing card and on the car page's first screen ("Free shipping · Get it Sunday"), and the car page has a "Pickup and Delivery" block with both options, a date each and the place (`carvana-listing-phone`, `carvana-vdp-first-screen-phone`, `carvana-vdp-delivery-phone`). Dates and locations changed between captures made from different places, so they're computed for the visitor.
**Why it helps.** For a distant or out-of-stock item, "when and how do I get it" is the question that stops the purchase. A concrete date turns a far-away product into an ordinary one.
**Apply.** Where the client can fulfil remotely (delivery, transfer between stores, shipping), show the earliest date and the cost on the card and beside the price, computed for the buyer's location. Where they can't, say what the buyer can do instead, plainly.
**Pitfall.** Only dates and costs the client's systems can actually promise; otherwise describe the option without a date and mark the rule to confirm.

## HC-8. Value the trade-in where the buyer decides
**Observed.** Carvana's price section on the car page includes "Sell/Trade your car: Get a real offer in less than 2 minutes" next to the pay-once and pay-monthly cards (`carvana-vdp-price-details-phone`).
**Why it helps.** For buyers with something to trade, the real price is the net of the trade; leaving it for later leaves the decisive number unknown.
**Apply.** Offer the trade-in value (or an instant estimate where the client provides one) beside the price, and carry it into the total and the monthly payment in checkout.
**Pitfall.** Don't estimate a trade-in the client hasn't valued; if it's appraised in person only, say so and show how it'll be applied.

## HC-9. Show why the price is fair
**Observed.** Carvana's "About the Price" section gives the original MSRP, a dated price drop ("We lowered our price by $300 on November 20, 2026"), and factory upgrades itemised with their original value ("Factory upgrades included with an original MSRP of $3,545"); the first screen shows "Includes: $3,545 in factory upgrades" under the price (`carvana-vdp-about-price-phone`, `carvana-vdp-first-screen-phone`).
**Why it helps.** A buyer comparing two similar listings needs a reason this one is worth its price; itemised value answers "why this one?" without haggling.
**Apply.** Use the client's own data: price history, included options and their value, inspection results, ownership history. Put the strongest one-line reason directly under the price.
**Pitfall.** No invented reference prices or savings. A "was" price needs the client's real price history.

## Carvana: not observed
- The checkout behind "Start Your Purchase" (it needs an account) and the return policy: no 7-day return or guarantee wording appeared in the car page's rendered text.
- Whether a buy button stays fixed on screen while scrolling: full-page captures don't show fixed bars reliably. On the captured page the main purchase button sits in the price section, partway down.
- Carvana's robots.txt is itself behind the bot check, so it couldn't be read. Only public listing and car pages were captured, with no account, form or purchase.
