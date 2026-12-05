# Edge-case checklist

Walk each one for every user story. Write the expected behaviour, or "not applicable" with the reason.

## Data and state
- Empty: no results, no history, first use.
- Loading and slow: what shows, what's disabled, timeouts.
- Errors: validation (shown beside the field), system failure, a partner system down (DMS, CRM, lender, payment).
- Stale or conflicting data: a record changed elsewhere since it was loaded (the car sold, the price changed, the appointment moved).
- Limits: longest name, largest number, most items, zero, negative, decimals, currency rounding.
- Thresholds and time windows: just inside and just outside each edge; time zones; daylight-saving changes; public holidays.

## People and permissions
- Each role: who can see, create, edit, approve, delete.
- Two people editing the same thing at once.
- Hand-offs between people or shifts; who owns it now.
- Audit trail for money, prices, credit and customer data.
- Someone who leaves the company; access removed.

## Journey
- Back, refresh, closing and returning, switching device (started online, finished in store).
- Partial completion and saved progress; how long it's kept.
- Cancel and undo; what's reversible.
- Duplicate submissions (double-click, retry).
- Notifications: what's sent, when, to whom, and what happens if it fails.

## Environment
- Phone, tablet and desktop; poor connectivity or offline (the lot, the service drive).
- Accessibility: keyboard, screen reader, contrast, tap targets (WCAG 2.2 AA).
- Language and locale where the business serves them.

## Business and compliance
- Prices, fees, taxes and payments: which price, which assumptions, disclosure before commitment.
- Consent: contact, credit pulls, data sharing; captured and stored.
- Sensitive data kept out of logs and analytics.
- Region- or store-specific rules.
