# PRD template

## One-pager
For a change one team can ship. Flow: the problem and its evidence, the outcome and how it's measured, what changes, what we're not doing, then the stories and open questions. Prose under 400 words, then the stories.

Example, with details invented to show the shape:

```
# Reserve a used car online

About one in five online leads asks whether the car is still there (sales manager estimate), and some buyers drive in to find it sold to a walk-in. Buyers who can't be sure the car will be there wait, or buy elsewhere.

We'll let a buyer reserve a specific car with a $500 refundable deposit, held for 72 hours. The share of online leads that reach a test drive should rise; we'll compare it with the same stores' last quarter, and watch cancellations and gross per vehicle. Stripe already takes service prepayments, so taking deposits needs configuration only.

We're not holding cars for buyers who haven't paid the deposit, and we're not changing how walk-in buyers reserve.

US-1 (must). As an online buyer, I want to reserve a car with a deposit so that it's still there when I arrive.
1. Given a car listed as available, when I pay the $500 deposit, then the car shows as reserved on every listing within 1 minute.
2. Given a reserved car, when 72 hours pass without a sale, then the reservation ends, the deposit is refunded in full and the car is listed as available again.

Open questions
- Is the deposit refundable if the buyer simply changes their mind? [owner], [date]
- Can a store override a reservation for a walk-in buyer? [owner], [date]
```

## Full PRD
For cross-team or regulated changes. Delete any section that doesn't apply.

```markdown
# [Feature name]
Status: draft | in review | approved by [name] on [date]
Owner: [PM] · Design: [name] · Engineering: [name] · Approver: [name]

## 1. Problem
[Who, what it costs them and the business, in two or three sentences.]
Evidence: [research, data or findings, with source and date]

## 2. Outcome
| Metric | Baseline (source, date) | Target or decision rule | Read on |
|---|---|---|---|
Guardrails: [metrics that must not get worse]

## 3. What we're not doing
[Steps, fields or features deleted or simplified, and why.]

## 4. Scope
Users and roles: […]
In scope: […]
Out of scope: […] (why)

## 5. Requirements
### US-1 [short name] (must)
As a [role], I want [capability] so that [outcome].
1. Given [state], when [action], then [result].
2. …

## 6. States and edge cases
| ID | Situation | Expected behaviour |
|---|---|---|

## 7. Data, analytics and integrations
| Data | System of record | Read or write | Sync and conflicts |
|---|---|---|---|
| Event | Fires when | Properties (nothing sensitive) |
|---|---|---|

## 8. Risk, compliance and dependencies
| Item | Why it matters | Reviewer or team | Status |
|---|---|---|---|

## 9. Rollout and measurement
[Flag, pilot, waves; training; when and how results are read.]

## 10. Open questions and decisions
| Question | Owner | Due |
|---|---|---|
| Decision | Decided by | Date | Evidence |
|---|---|---|---|
```

## Good and bad requirements
- Bad: "The appraisal tool should be easy to use." Good: "US-3: As an appraiser, I want the VIN to fill year, make, model and trim so that I don't type them. 1. Given a valid 17-character VIN, when it is scanned or typed, then year, make, model and trim fill within 2 seconds. 2. Given a VIN that decodes to several trims, then the appraiser picks from those trims only."
- Bad: "Show the monthly payment." Good: "Given a vehicle price, when the buyer opens the payment estimate, then the estimate shows the term, APR, down payment and fees it assumes, labelled as an estimate, and changes when any of them changes."
