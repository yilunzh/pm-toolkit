# Prototype contract

One self-contained file, `prototype/index.html`, next to `spec.md`, with its images in `prototype/img/`. Inline CSS and JS; web fonts from Google Fonts are fine. No other external scripts, no trackers, and no forms that send anything.

## Structure
- **One element per spec screen,** `data-screen="S1"`, using the ids in the spec's `## Screens` table. No screens the spec doesn't have.
- **One screen visible at a time.** The first screen in the spec is visible on load.
- **Mark the entry page's screen with `data-entry`:** the page the buyer lands on (the car or program page). The checker fails it when its first phone screen carries more than 45 words.
- **Mark each commit screen with `data-commit`:** the screen where the buyer pays, books or sends the request. The checker reports taps to commit, the screen-to-screen clicks on the shortest path from the first screen, as information; it sets no target, and word budgets come first.
- **Navigation through `data-goto="S2"`** on buttons and links. Every screen must be reachable by clicking from the first. Back links use `data-goto` too.
- **Every state in the spec's `## States` table is built and marked** with `data-state="ST1"` on the element that shows it, reachable by clicking (states the buyer can't trigger, such as a slot taken by someone else, go in the review layer below), and behaves as specified, for example a reserved item that can't be paid for again. A state that only exists in the spec isn't designed.
- **Real behaviour where it decides the buyer's choice:** totals that update with quantity and options, dates that carry to the confirmation, errors that keep what was typed, a sold-out state. A minimal router is enough:

```html
<style>[hidden] { display: none !important; }</style>
<script>
document.addEventListener('click', e => {
  const t = e.target.closest('[data-goto]'); if (!t) return;
  const form = t.closest('[data-screen]')?.querySelector('form');
  if (form && t.dataset.validate !== undefined && !form.reportValidity()) return;
  document.querySelectorAll('[data-screen]').forEach(s => s.hidden = s.dataset.screen !== t.dataset.goto);
  window.scrollTo(0, 0);
});
</script>
```

## Look
The bar is the client's next release, good enough to show them as is. A wireframe fails it.
- **The client's brand, from `brand.md`:** define its colours, type, radius and spacing as CSS variables at the top and use only those. Match their buttons, cards, inputs and header so the prototype and a capture of their site look like the same company. Keep their page's existing sections and controls (gallery tabs, feature lists, badges) unless the design removes them on purpose, and use their real badge and partner assets rather than redrawing them. Note in the spec where you approximated a typeface.
- **The client's real images.** Use photos from their own site (product and listing photos, locations, team), saved in `prototype/img/` with the page each came from noted in the spec. Crop them from the captures when they can't be downloaded. Use a neutral placeholder only where no image exists, sized and styled like the real thing and labelled with what it should show. No large grey boxes standing in for photos that exist.
- **Finished craft:** a clear type scale (a few sizes, used consistently), generous and consistent spacing, aligned edges, one primary button style per screen, real icons rather than text stand-ins, and states (hover, focus, disabled, error, loading) styled like the rest.
- **In the client's own frame:** keep their real header, menu, breadcrumbs and footer, styled as on their site, so the redesigned part sits where it would really live. The frame's home, menu and listing links lead to a simple version of the entry page (the home page, the listing or the services page, built from the captures), so the find step can be walked from it into the redesigned flow. Other links that leave the flow can be inert, but don't drop the frame.
- **Phone first,** 390 px wide with no sideways scrolling, then desktop, where the layout uses the width instead of stretching the phone column.
- **Real draft copy** from the spec, with no lorem ipsum.
- **Accessible:** every input has a label, contrast meets WCAG 2.2 AA, focus is visible, tap targets are at least 24 px.

## Client view and review layer
The prototype opens in the **client view**: what a buyer would see, with nothing about the prototype itself.
- **No placeholder text in the client view.** Each placeholder carries fallback wording that is true without the missing fact, and the placeholder itself shows only in the review layer:
  `<span class="confirm"><span class="fb">Call the store</span><span class="ph">[confirm: store phone]</span></span>`.
  Write the fallback the way the client would if the fact didn't exist, and keep the element it belongs to: a confirmation still has its "Store address and hours" block, a listing still has its "Options" row and a reviews slot, with a line that's true without the fact and promises nothing the facts don't give. Never leave a silent gap, an empty card or a contact card with no contact. Remove an element only when the design is better without it, and say so in the spec. The checker fails any `[confirm` text it can see in the client view. The full question goes in the spec's facts-to-confirm table.
- **Sample data says so, quietly.** Times, slots, availability, order numbers or anything else you made up to show behaviour gets one small muted "Example" caption per section (not a badge on every item), or lives only in the review layer. A made-up "Taken" slot or order number must never read as fact.
- **Everything about the prototype goes in the review layer:** state switchers, jump links between screens, a "prototype" banner and notes. Give those elements `class="proto-only"`. They're hidden in the client view and shown, with placeholders highlighted, when the "Review notes" toggle is switched on. The toggle sits in normal page flow below the client's footer, never fixed over content:

```html
<style>
  body:not(.review) .proto-only, body:not(.review) .confirm .ph, body.review .confirm .fb { display: none !important; }
  body.review .confirm .ph { background: #fff3b0; color: #3a2e00; }
  .review-toggle { display: block; margin: 24px auto; font: 12px/1 system-ui, sans-serif; padding: 6px 12px;
    border-radius: 999px; border: 1px solid #ccc; background: transparent; color: #666; }
</style>
<button type="button" class="review-toggle" aria-pressed="false"
  onclick="this.setAttribute('aria-pressed', document.body.classList.toggle('review'))">Review notes</button>
```

Every screen must be reachable through the buyer's own buttons and links in the client view; jump links in the review layer don't count.

## Word budgets
Declare the budgets from the content inventory in the markup, and the checker enforces them at 390 px in the client view:
- `data-budget="22"` on a repeated element such as a search card (add `data-budget-label="search card"` to name it in the report);
- `data-budget-first="55"` on a `data-screen` element, for the words on that screen's first phone screen.

Review-layer text doesn't count. Raising a budget to make a screen pass needs a reason in the spec.

## Check
`python3 scripts/prototype_check.py --spec spec.md --prototype prototype/index.html --out prototype/shots`

It fails on: spec screens missing from the prototype, screens no click path reaches, `data-goto` targets that don't exist, links or buttons that go nowhere (`#`, `javascript:`, alerts), sideways scrolling, page errors, more than one screen shown at once, and any element or first screen over its word budget. It reports each screen's word count. A prototype with a `data-entry` screen also fails when `brand.md` has no `## Positioning` section with a `Words to avoid` line, when a screen's copy uses one of those words, when it declares no budgets, when no density review is recorded, and when a first screen says more (or a page is over 10% longer) than at the recorded review. Record the review after pass 13 with `--density-reviewed "<reviewer>"`; it writes `density-review.json` beside the screenshots, which is kept with them. Cutting words never needs a new review. It warns about unlabeled inputs, small tap targets and steps whose first screen shows no action; fix those too. It also writes `screens.md`, the rendered text of every screen at phone width, for the fact audit. The checker fills required fields with test values when it clicks through, so validation alone won't block it. It runs in the client view. It doesn't judge whether the screens look good or read well: look at the screenshots beside the captures of the current site.
