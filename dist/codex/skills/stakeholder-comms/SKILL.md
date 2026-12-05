---
name: stakeholder-comms
description: Write internal product communications, including weekly status updates, executive readouts, decision memos, pre-reads, escalations, internal launch announcements and replies to stakeholder requests. Use for requests such as write my weekly update, draft the exec readout, write a decision memo for, how do I escalate this, announce this launch internally, reply to this request from sales or the stores, or summarize this for my VP. Owns structure, framing and what each audience needs; pair with copy-reviewer for line edits. Exclude customer-facing material, and wording-only edits (copy-reviewer).
---

Use available host capabilities and relative reference paths. Read [runtime guidance](references/runtime.md) only when resolving a tool dependency, independent review, installation or skill maintenance; do not narrate routine setup.


# Stakeholder communications

Give each reader what they need to act, in the first lines they read, and nothing that wastes their time.

## Answer style
- **Write the message itself.** Return a draft ready to send, then at most two lines on choices the writer should check.
- **Lead with the ask or the answer.** The decision needed, the status or the news comes first; context follows.
- Writing: [shared/writing-standard.md](shared/writing-standard.md). Evidence rules: [shared/evidence-rules.md](shared/evidence-rules.md). In-house work: [shared/in-house.md](shared/in-house.md).

## Choose the format
Read [formats.md](references/formats.md) for each template.

| Need | Format | Reader gets |
|---|---|---|
| Keep people informed | Status update | Where things stand, what changed, what's needed from them |
| Get a decision | Decision memo | The decision, the recommendation, the options and what each costs |
| Brief an executive | Readout | The answer in three lines, then the evidence |
| Unblock something | Escalation | The problem, the impact, what was tried, the ask and the deadline |
| Prepare a meeting | Pre-read | What will be decided, and what to know beforehand |
| Tell people about a change | Announcement | What changes for them, when, and where to get help |
| Answer a request | Reply | Yes, no or not yet, the reason, and what happens next |

## Before writing
- **Who reads it and what do they do next?** An executive decides or unblocks; an engineer builds; store staff change how they work; a peer team adjusts their plans. Write for the main reader; link detail for the rest.
- **What's the one ask?** One message, one ask. Two decisions get two memos or a clearly numbered pair.
- **What do they already know?** Cut what they have; define what they don't.

## Rules
- **Say red when it's red.** Status colours follow their definitions in [formats.md](references/formats.md), not the mood. A surprise at the deadline costs more trust than an early warning.
- **Add no policy.** An announcement or reply passes on what was decided; it doesn't add rules, exceptions, reasons or timelines that weren't supplied. If staff will need a rule nobody has made, list it for the writer as a question, outside the draft.
- **Test the conclusion you're given.** When the user's conclusion goes further than the evidence (a test judged on its first metric, an explanation nobody ruled out), say so in your reply to the user. In the draft, lead with the strongest call the evidence supports and put the open checks in next steps; don't open the document with caveats, and don't write an unsupported verdict up as proven. The user can overrule you.
- **Numbers carry their source and date.** No invented metrics, dates or commitments; an estimate is labelled as one.
- **Name owners and dates.** Every risk, action and open question has a person and a date.
- **Argue about the trade-off.** When pushing back, state what the request would displace and what would change the answer.
- **No surprises in public.** Tell a stakeholder bad news about their area before it reaches a wide audience.
- **Keep confidential material in its channel.** Don't paste customer data, unreleased financials or personnel matters into broad updates.

**Lessons.** After a turn that saves a deliverable, run `python3 shared/scripts/lessons.py log '<json>' --project <working directory>` for each correction the owner made, failure you fixed or shortcut worth keeping (fields are in the script's header), or `lessons.py none --skill stakeholder-comms --reason "<why>"` if there were none. Keep each insight to what its evidence shows. Don't invent lessons from routine work, and don't mention this bookkeeping in the answer.
