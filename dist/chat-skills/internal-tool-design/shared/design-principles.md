# Design principles

The design standard for audits, design specs and reviews of consumer experiences and internal tools. It follows the eight groups in Apple's Human Interface Guidelines, [Design principles](https://developer.apple.com/design/human-interface-guidelines/design-principles), read 2026-11-14. The wording below is our own, adapted for websites, booking and checkout flows, and staff tools on any platform.

These principles help weigh tradeoffs; they aren't a checklist score. A finding cites the principle it breaks, but it states the business impact in the owner's terms. "Breaks the hierarchy principle" is not an impact.

## 1. Purpose
- **Create value.** What is this page or tool for, and does every element serve it? On a commercial site the purpose is the buyer's decision and the business goal it serves.
- **Keep focused.** Make the most important tasks great before adding more, for example booking the main offer, or the staff member's most frequent job.
- **Show what sets the offer apart.** Learn from existing solutions and competitors rather than re-creating them. Say plainly how this offer differs and whom each option is for.

## 2. Agency
- **Stay out of the way.** Take people straight to the task or content. Interruptions such as pop-ups, upsells and forced accounts must earn their place.
- **Let people explore.** Don't lock people into a flow. Guided steps need a visible way to skip, close or go back.
- **Forgive mistakes.** Actions can be undone. Errors keep what people entered. Back and refresh don't cost work or create duplicates.

## 3. Responsibility
- **Be transparent.** State prices, fees, terms and what an add-on actually does before people commit. Explain why each piece of information or permission is asked for.
- **Protect people's data.** Collect only what the step needs. Honour consent choices. Handle personal data with care.

## 4. Familiarity
- **Use known conventions.** Use the patterns people know from other sites, apps and the real world, for example calendar date pickers, a basket, a confirmation reference.
- **Be consistent.** The same element looks and behaves the same everywhere, and the same fact (price, policy, address) reads the same on every page.
- **Give clear feedback.** Show what's available, what changed and what happened: totals updating, selections confirmed, errors explained, success confirmed.

## 5. Flexibility
- **Design for everyone.** Accessibility from the start (WCAG 2.2 AA as the floor), for the full range of buyers and staff.
- **Preserve context.** Content and controls stay in predictable places across widths and devices. Selections carry forward between steps.
- **Support every input.** Touch, mouse, keyboard, screen readers, voice and autofill.
- **Give every platform equal care.** Phone and desktop each get the same level of design and checking.

## 6. Simplicity
- **Include what's necessary.** Simplicity isn't minimalism. Keep what matters close and drop the rest, such as fields, steps and choices the stage doesn't need.
- **Be concise.** Use the exact words that explain the offer or label the control.
- **Establish hierarchy.** At every width, the first screen makes clear what this is, why it matters and what to do next. Structure tells people where they are and what comes next.

## 7. Craft
- **Quality sets the tone.** Visuals, imagery, wording and motion show how much the business cares, and buyers read that as trust.
- **Iterate and test in real conditions.** Prototype, test on real devices and real data, and discard what doesn't work.
- **Keep it current.** Shipping isn't the end. Maintain quality and keep up with platform patterns.

## 8. Delight
- **Choose the feeling.** Name the emotion the experience should create (excitement for an adventure tour, calm for a spa, confidence for a financial service) and let copy and imagery create it.
- **Create defining moments.** Confirmation pages, error messages and small interactions can carry the brand's character.
- **Delight is not decoration.** It never gets in the way of the task.
- **Consider the whole.** Delight comes from the sum: freedom to act, safety to explore, familiar patterns and smooth transitions.

## How each skill uses this
- **digital-audit:** judge the rendered experience against all eight groups. Tag each finding with its principle(s) in `category` or the observation.
- **competitor-benchmark:** note which principles a competitor's pattern does well, and why that transfers.
- **Design skills** (conversion-design, and internal-tool-design once it ships): a spec states the feeling to create (Delight), the primary task (Purpose) and the hierarchy of the first screen (Simplicity), and its acceptance criteria cover Agency, Responsibility and Flexibility.
- **Internal tools:** the same principles apply, weighted toward Purpose, Agency, Familiarity and Simplicity for speed and accuracy in repeated daily work.
