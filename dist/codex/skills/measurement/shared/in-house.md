<!-- budget: 480 -->
# Working in-house

Most of these skills were written for client engagements. When the work is for the company you work at, apply them with these substitutions.

| Engagement term | In-house meaning |
|---|---|
| Client | Your company, or the part of it you're working on |
| Owner | The user you're working with. They make the call within their authority, or take it to the business owner of the area (a VP, GM or the product's executive sponsor) |
| Engagement record, `authorizations` | The workspace record, `workspace/record.json`: the initiative's scope, decisions, approvals and next action. Its `authorizations` hold the company's approvals (for a test send or a release), and its decisions are the team's decision log. |
| Client repository | The team's workspace: a folder or repository holding `workspace/record.json`, one per initiative. Wikis, trackers and shared drives hold finished work but aren't workspaces |
| Proposal, fee, success fee | Headcount, budget and the team's committed goals |
| Release authorization | The company's change-management and launch approvals |

## Rules
- Company data stays where it lives. Reusable skills, eval tasks and this repository hold methods and public knowledge only. Never copy internal metrics, customer data, unreleased plans or vendor terms into them. Work products stay in the company's own systems.
- Use company-approved tools for company data. If you don't know whether a tool, connector or AI service is approved for a kind of data, ask before sending it. Customer personal and financial data is the strictest case.
- The baseline is the company's own data. Pull it from the agreed source (analytics, the data warehouse, the system-of-record report) and name the source and date. Industry benchmarks are context, never a baseline.
- Decisions have owners. Record who decided, when and on what evidence, in the team's decision log. A PM recommends; the accountable owner decides unless the decision is delegated.
- Write for the reader's role. An executive gets the decision and its cost; an engineer gets the behaviour and edge cases; store staff get what changes in their day. `shared/writing-standard.md` applies to all of them.
- Legal, privacy and compliance review belongs to the company's reviewers. Flag where a change touches regulated ground (credit, pricing disclosures, advertising, privacy, consent) and route it to the right reviewer. Don't present a legal conclusion as settled.
- Company context comes from the company's context skill (such as `autonation-context`) when one is installed. Load it when the work depends on the company's strategy, terms, systems or metric definitions. Don't invent a company fact it doesn't hold; ask, and suggest adding the answer to it.
- Lessons stay inside the company. In a workspace, captured lessons go to its `notes/lessons.md`. Share a general lesson with the toolkit only as a pull request written without company data, and only when the record's `learning_consent` allows it.
