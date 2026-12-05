# Conversion-audit playbook

How to audit a business's website. This is the owner's judgment, drawn from real audits and redesigns. A plain-model audit tends to come back as a competent but generic list of fixes. This playbook adds the judgment that turns it into recommendations the client would act on.

## The stance
- **The audit is the pitch.** The client should finish it and see a clearly better business, not a list of defects. Aim for "visibly better, not a cosmetic reskin".
- **The biggest risk is a competent but generic audit.** Every top recommendation should say something only someone who studied *this* business could say.

## 1. Map every buyer before reading pages
The single most important step. List every group of people who pay this business, including the lines the website barely mentions. Those are often the highest-margin ones: corporate and group events, B2B or fleet, government, rentals, gift buyers, parents booking for children.

For each group, write down:
- what they're trying to do;
- what they need to see before saying yes;
- the action that counts as conversion (book, inquire, request a quote, call).

Put them in priority order by revenue and fit.

**Then check: does the site give each group its own path?**
- a landing page in that group's language;
- a form that qualifies the lead and is 5 fields or fewer.

A buyer group that has to phone or email a general address is a top finding. "Your site serves one buyer; you have six" is the kind of insight a redesign is built on.

## 2. Walk each priority buyer's journey
Walk it on a phone (about 390px) and a laptop, with screenshots (`scripts/render_check.py`).

**First screen of every key page:**
- an outcome-focused headline;
- one proof point;
- one primary action that is visible without opening a menu;
- the price or "from $X" when there is a price.

**Choosing:**
- Can a buyer compare the offers by who each is for, length, price, what's included and the next date?
- Is there a book button on each offer?
- Prose pages describing several programmes at once are a finding.

**Booking:**
- Does booking stay on the business's own site, or does it bounce to a third-party front page?
- How many steps does it take?
- Is there a running total, and is it clear what happens next?
- Are policies visible at the moment of decision?

**Trust near every action:**
- credentials, affiliations and specific, verifiable proof;
- the person and phone number behind the business.

## 3. Judge the proposition, not just the defects
- **Sell the experience.** What will the buyer feel, see and do? Imagery and copy of the actual product, place and people, not stock or generic claims.
- **Make the place and the product the identity.** The specific track, venue, craft or equipment should anchor the brand.
- **Distinctive headlines.** Could a competitor say the same headline? If so, it's not doing its job.
- **Honest urgency only.** Flag fake scarcity, and never recommend it.

## 4. Freshness and correctness
These are fast, embarrassing and costly. Find them first, but don't lead the report with them.
- **Out-of-date dates,** banners, calendars and "coming soon" notices.
- **Broken widgets** and forms, and stray test pages.
- **Name, address, phone and town** consistent across the site, social profiles and maps listings.
- **Prices and policies** that agree across pages.

## 5. Benchmark against competitors, stage by stage
An audit without a benchmark tells the owner what is wrong but not what good looks like in their market.
- **Choose 3–5 comparables:**
  - 2–3 direct competitors that the same buyers also consider;
  - 1 strong adjacent business;
  - 1 best-in-class journey from any industry for the same job. For example, how a hotel or airline handles date-first booking.
- **Compare the same journey stages** for the client and each comparable:
  - first screen;
  - choosing between offers;
  - price and what's included;
  - proof;
  - booking steps;
  - confirmation and what happens next;
  - paths for groups and businesses.
- **Capture it** with URLs and dates, and screenshots where you can.
- **Show it as a short table:** stage × business, then one line on the client's gap.
- **Use it in the recommendations.** Every big move should cite where the market already does it better ("Skip Barber shows the next three dates on every program"). Equally, say where the client already leads, so they keep it.
- **Copy no text or images.** Report competitors' claims as claims.
- **For a fictional or test business,** benchmark real businesses of the same kind and size.

## 6. Discoverability and market position (use real data when available)
- **Local and category search:** where the business ranks for the searches buyers actually make.
- **The basics:** structured data, page titles, review footprint.
- **AI assistants:** whether ChatGPT, Gemini, Perplexity and Google's AI answers mention or cite the business, and whether they get its town, name and prices right.
- **The hidden advantage.** Compare prices and offers with 3–5 real competitors, captured with dates. Look for where the client is genuinely strongest: the cheapest professional route to a goal, a unique facility, an unusual format. Often the site never says it. Making that advantage visible is usually a top recommendation.
- **Verify disputed claims yourself** (a real search, a real assistant query). The client must be able to reproduce every number.

## 7. Synthesise into a few big moves
- **Group findings into 3–5 themes,** for example:
  - The site is built for one type of customer, but the business has six.
  - There are no upcoming dates, so people can't book.
  - The business is cheaper than its competitors, but the site never says so.
  - It doesn't show up when people search on Google or ask ChatGPT.

  Don't hand over a bug list.
- **Rank by revenue impact, then confidence, then effort.**
- **Show what fixing looks like.** Offer options, not a mandate:
  - **Option A:** fix the current site in days.
  - **Option B:** rebuild, in weeks.

  Add a concept or a sketch when you have one.

## 8. Write it for the owner
- **Open with what's strong and the opportunity,** then the fixes. Never open with a reprimand ("your site has nothing to book"); it puts the client off immediately.
- **Plain language, no jargon, no "AI voice".** Be concise. Leave out anything internal: tools, re-runs, method notes, internal labels.
- **Every number carries its source and date.** Single-run checks are labelled as such. No invented composite scores.
- **No cost estimates.** Describe effort and who does the work, assuming AI drafts most of the writing.
- **Options and "potential next steps", not decisions to fund.** The client decides. Write as a respectful peer, not a judge.
- **End by asking for access:** analytics, search console and maps listings, so the next step can be measured.

## 9. Review before it goes out
Get a fresh reviewer who hasn't seen your reasoning to walk the site and read the draft as:
- the owner;
- a rival consultant;
- a fact-checker.

Fix what they find, and stop after two rounds or when nothing material remains. A score is not evidence of client impact.
