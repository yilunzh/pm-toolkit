# Review protocol

This is the house review for every skill's writing. Any saved document over 150 words gets it before delivery, as do substantial pitches, articles and PRDs at any length. Routine short work gets the writing check (`shared/scripts/writing_check.py`) and a self-check against the brief.

## Humanize first

Before the review, run the humanizer skill on the draft when it's installed, so the review judges a draft already free of AI phrasing. Keep every fact it would change.

## Who reviews

A fresh subagent, started in the foreground, using this skill in review-only mode. The writer commissions it; the reviewer reports back and never edits the artifact, starts another reviewer or hands work back to the writer. Where no subagent can be started, the writer does a deliberate second read after a break and reports the review as a self-check.

## What the reviewer gets

The purpose, audience, medium, the facts supplied, constraints and approved wording, and the complete draft. Also `shared/writing-standard.md`, which holds the three writers to write like, examples quoted from each and from Yilun, Yilun's adjustments and the before/after corrections. Leave out the writer's reasoning, earlier scores and any target score. Never leave out a user requirement to keep the review blind.

## What the reviewer returns

- Scores from 0 to 10 for clarity, conciseness, coherence, correctness and voice, each with the quoted lines behind it.
- Each problem as the exact passage, why it matters for this brief and the smallest fix. Misleading claims, invented facts and lost requirements come before style.
- AI tells, hedged openers and claims the facts don't support.
- Where the draft falls short of Paul Graham, Ben Thompson or Howard Marks, and what they would do instead.
- Strong material to keep.

The reviewer flags missing evidence and open decisions instead of filling them in, and doesn't invent faults to reach a quota.

## Passing and recording

The writer applies the fixes that the facts and the brief support, and may reject one that would break them. The review passes when correctness and voice both score 8 or more. Below that, the writer revises and a fresh reviewer runs a second round on the complete revised draft. After the second round, whatever is still open gets recorded and named in the summary to the user; don't keep polishing.

Record each round:

`python3 shared/scripts/writing_check.py record <file> --reviewer copy-reviewer --scores C,C,C,C --voice V --round N --open "what's still open"`

In Claude Code the plugin's hooks won't let a session finish until each long document has a review that passes or a recorded second round.

## The final version

Scores belong to the exact draft reviewed. A major revision (the argument, structure, tone, offer or a large part of the text) needs a fresh review of the final version; a check that the requested edits were made doesn't replace it. Typo and formatting fixes need only a check of the changed lines. Report voice fidelity separately from polish, and never average a voice or factual failure into a pass. A review score says the writing meets the standard. It says nothing about how customers will respond.
