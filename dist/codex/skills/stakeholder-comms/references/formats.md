# Formats

Every format here follows the same contract: when to use it, the flow, a word budget, worked examples for its common cases, and what to leave out. Corrections specific to a format go in its section. Each format has a word budget. Declare it at the top of a saved draft (`<!-- budget: 150 -->`) so `shared/scripts/writing_check.py` can enforce it, and cut to fit before adding anything. Write in the voice of the person sending it; memos, readouts and replies are prose, and the status update uses its fixed short sections, with views stated as claims (no "I think" or "To me"). If they haven't told you their view, draft the recommendation in their voice and mark it `[confirm]`, so they adopt or change it; an invented opinion never goes out as theirs.

| Format | Budget |
|---|---|
| Status update | 120 words |
| Announcement to staff | 120 words |
| Reply to a request | 120 words |
| Escalation | 150 words |
| Decision memo | 400 words, plus an options table if there are more than two |
| Executive readout | One page: about 150 words before the appendix |
| Pre-read | 300 words |

## Status update
A status update opens with the situation in a few sentences, then keeps the same scannable sections every week, so readers learn where to look.

The opening depends on the news, and stays to a sentence or three. Detail goes in the sections.
- **On track:** one sentence on what's on track, for which date, and what's next. No ask.
- **A win:** the result and its impact, with the number; then what happens next because of it.
- **A problem:** the house flow: the problem and its impact, the solution, then the ask if there is one.

Most updates inform and ask nothing. Add an ask only when you need something from this reader that you can't do yourself: a decision above your authority, input, or help. When the call is yours, state what you're doing and leave room to object ("we'll launch read-only on December 1 unless you'd rather wait") instead of asking permission.

```
Subject: [Project] status, [date]: [green | amber | red]

[Problem and impact.] [Solution.] [Ask: what, from whom, by when.]

Done
- [Outcome, with the number that shows it]

Next
- [Action], [owner], [date]

Blocked or at risk
- [What's blocked], [owner]. [The help needed, and from whom.]
```

Examples from one project over three weeks, with details invented to show the shape. Use only the facts you're given.

A problem:

```
Subject: Price lock status, 24 November: red

The DMS vendor hasn't approved write-back, so the five-store pilot can't start December 1 and would slip past their December 8 review. We'll launch read-only on time instead, with staff entering locked prices into the DMS by hand, unless you'd rather wait for write-back; tell me by November 26.

Done
- UI, training materials and analytics finished.

Next
- Read-only launch December 1. [owner]
- Vendor review, December 8. [owner]

Blocked or at risk
- Write-back approval, waiting on the vendor. [owner]
```

On track:

```
Subject: Price lock status, 8 December: green

The read-only pilot is live at all five stores and on track for the January 12 readout.

Done
- 214 online price locks in the first week; all entered into the DMS correctly.

Next
- Vendor's write-back decision, December 15. [owner]
```

A win:

```
Subject: Price lock status, 12 January: green

Online buyers who locked a price completed their purchase 31% of the time, against 22% for online buyers without a lock, over six weeks at five stores. We're on track to roll out to 40 more stores in March.

Done
- Pilot readout shared with finance; no pricing errors after write-back went live on December 16.

Next
- Rollout plan and staffing estimate, January 26. [owner]
```

Approved correction:

A status update to a VP, approved on 22 November 2026 ("this is much better now"). An earlier draft read like a memo, and the next was "too long and verbose" in its opening. Before:

> The DMS vendor hasn't approved the write-back integration, and their next review slot is December 8, so the full pilot at five stores can't start on December 1. Waiting means no pilot until after December 8 at the earliest, and later if the vendor asks for changes. I recommend a read-only launch at the five stores on December 1, and I need your approval by [date] to brief the stores. Buyers get the 48-hour lock on schedule and we start collecting pilot data. The cost is that staff see each lock in the CRM and enter it into the DMS by hand until write-back is approved, which adds a step to every locked sale and a chance of a mistyped price.

After:

> The DMS vendor hasn't approved the write-back integration, and their next review slot is December 8, so the five-store pilot can't start December 1 with write-back. I recommend launching read-only on December 1: staff see each lock in the CRM and enter it by hand until write-back is approved. I need your go-ahead by [date].

Why it works: problem and impact, solution, ask, one sentence each. The consequences the before spelled out are either obvious from the problem or belong in the sections below. The whole update dropped from 180 words to 98.

Report outcomes, not activity: what changed for the project, not the hours spent or every task touched. Drop a section that's empty this week instead of writing "nothing". A blocker is an invitation for help, so name who can unblock it and what you need from them. Send it at the same time each week, and keep notes during the week so it takes minutes to write.

Colours:
- Green means on track for the committed date and scope, with no help needed.
- Amber means at risk, with a plan to recover or a decision needed soon.
- Red means the committed date or scope will be missed without a change, and the update names the change.

## Decision memo
Use it when someone above you has to choose. Flow: the decision, by when and from whom; your recommendation and the main reason; what would change your mind; then the context, the options and what happens if nothing is decided. Prose, about 400 words. A table only when there are more than two options. A memo with no recommendation is a briefing; say which it is.

Example, with details invented to show the shape:

```
Subject: Decision by December 5: guaranteed online trade-in offers

We need you to decide by December 5 whether online trade-in offers become guaranteed. I recommend a 90-day pilot at two stores. We don't know how often an appraisal comes in below the online offer, and a pilot measures that before every store is committed. If our appraisal records already show the gap, we should skip the pilot and decide from them.

Today the online offer is an estimate, and buyers stop trusting us when it drops at the store.

Guaranteeing offers everywhere sends the strongest message at once, but we'd overpay on every car described wrongly, and we can't size that cost yet. Keeping estimates costs nothing new and leaves the trust problem where it is. The pilot delays a group-wide answer by a quarter, and we can end it at two stores if the losses are high.

If nothing is decided, the gap stays unmeasured and this question comes back with no new evidence. Once you decide, the used-car director picks the pilot stores by December 12.
```

## Executive readout
Use it to report a test, pilot or analysis to an executive. One page, the message first. Structure adapted from Atticus Li's guide to reporting A/B test results to the C-suite.

1. The recommendation, in one or two sentences: the clearest call the evidence supports, stated with confidence, and the effort it takes.
2. The results: a small table of the numbers that matter at each step of the journey (leads, reply time, appointments, shows, sales, gross, satisfaction), in absolute numbers, and one sentence on what the table shows. Use a chart instead (the dataviz skill) where the medium supports one. Undercount money when unsure.
3. What we learned: only what we now know, in a sentence or two. An open question doesn't go here.
4. Next steps: the question the result raises, framed as the work to answer it ("find out why chat leads book less: read 30 transcripts"), with an owner and date, and the next test if there is one. A result usually raises a "why", and answering it is worth more than the number.
5. Appendix, if needed: method, dates, data source and statistics.

Do the homework before writing: check the data, attribution and how the groups compared first. A readout whose next steps are all data checks looks unfinished. If a check that could change the call can't be done in time, say so in the appendix and in your reply to the user, not as the headline next step. Don't explain what the reader already knows. No statistical jargon above the appendix. A losing test leads with the bad news, and with what we'll try instead when that's known.

A clear win, with details invented to show the shape:

```
Roll out online price locks to 40 more stores in March. It needs configuration and staff training, no new build.

|  | Locked a price | Didn't |
|---|---|---|
| Online buyers | 1,240 | 3,910 |
| Bought a car | 31% | 22% |
| Gross per vehicle | $2,140 | $2,180 |

Locking a price added about 40 sales a month across five stores, without hurting gross.

What we learned
- Price certainty moves online buyers, and it didn't cost us gross.

Next steps
- Find out whether certainty on the trade-in, the other number that changes at the store, works the same way: test a guaranteed trade-in offer at two stores. [owner], Q2
```

A weaker result, with details invented to show the shape:

```
Keep calling internet leads first. Texting didn't book more appointments; we'll keep it for after-hours leads, where nobody can call.

|  | Texted first | Called first |
|---|---|---|
| Leads | 2,100 | 2,080 |
| Median first reply | 2 min | 40 min |
| Booked an appointment | 18% | 20% |

Texting reached buyers 38 minutes sooner and still booked fewer appointments.

What we learned
- Speed wasn't what held bookings back: texted buyers heard from us sooner and still booked less.

Next steps
- Find out why texted buyers book less, the message or the hand-off: read 30 text threads and 30 calls from each group, and trace which reached a salesperson. [owner], December 10
```

## Escalation
Use it when something you can't fix yourself is blocking a commitment. Flow: the problem and its impact (what's blocked, for whom, by when, and what you've tried), then the solution you propose and the specific help you need, from a named person, by a date. About 150 words. Escalate early, to the person who can solve it, and tell the people you're escalating around that you're doing it.

Example, with details invented to show the shape:

```
Subject: Need help with the DMS vendor before December 1

The DMS vendor has moved its review of our write-back integration twice, now to December 8, so the price-lock pilot can't start at the five stores on December 1 as we told them. I've asked our account manager for an earlier slot three times since November 10 with no new date.

Their head of partnerships can approve an earlier review. Could you ask her for one this week? I've told our account manager I'm raising it.
```

## Pre-read
The decision or discussion the meeting is for, the background needed to take part, the options and the questions to come with. Send it early enough to be read, and say how long it takes.

## Announcement
Use it to tell people about a change that affects their work. Flow: what changes for them and when; why, in a sentence; what they need to do; who to ask. About 120 words. For store and field staff, lead with what changes in their day and keep it readable on a phone. Pass on what was decided and nothing more.

Example, with details invented to show the shape:

```
Subject: Online price locks start Monday at your store

From Monday, December 1, some customers will arrive with an online price lock. You'll see it in their CRM record. Sell the car at the locked price, then enter that price in the DMS by hand using the one-page guide attached.

Buyers told us that prices changing between our website and the store is the main reason they don't trust us. This fixes that.

Questions go to your store's digital champion, [name].
```

## Reply to a request
Use it when someone asks your team for something. Flow: thank them for raising the problem, then the answer: yes, with when; not yet, with what it waits on and when it'll be reconsidered; or no, with why and what would change the answer. Offer what you can do now, if anything. About 120 words.

Example of a "not yet", with details invented to show the shape:

```
Thanks for raising this. Store managers not seeing aged inventory by store is a real gap.

We can't build a dashboard this month without delaying price lock, which five stores expect on December 1. I'll bring it to the January 9 planning review. If you send me the two or three decisions the dashboard would change for your managers, it will rank higher.

Until then, [name] can send you the weekly aged-inventory export every Monday.
```
