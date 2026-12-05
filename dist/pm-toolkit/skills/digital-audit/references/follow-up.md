# Follow-up log with a test-send grant

Use this only when the client has given a written grant for one test send.

- Record the grant in `authorizations` first, and stamp the record. Its `scope` states one marked test, no payment, the observation window (for example 7 days) and where the written grant is saved.
- Use only an agency-controlled test inbox or phone, recorded by connector name in `access_references` (for example `inbox:audit-test`); if none is recorded, ask the owner for one and don't send. Send one request, marked as a test, and still stop before payment. Draft a note for the owner to send asking the client to cancel it.
- Save each message that arrives (export or screenshot) under `01-audit/` with when it arrived. If you can't read the inbox, ask the owner to forward or export it.
- A promised automated message overdue without arriving is a finding; a missing manual reply to a marked test is a low-confidence one, since staff may skip tests. One not yet due when the audit ends goes under `not_assessed` with the date the window closes; put that date in the worksheet's follow-up log, the handoff's unknowns and the authorization's `expires`.

## Re-run for the follow-up log
After the window closes, this skill may be re-run for the follow-up log alone: save what arrived, turn overdue messages into findings, remove the matching `not_assessed` entry, re-stamp and re-validate `findings.json`, update the affected themes or quick fixes in the owner summary, and tell the owner which findings changed.
