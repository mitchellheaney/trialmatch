---
name: TrialMatch Landing
description: The eligibility screening form every coordinator fills in by hand, filling itself in.
colors:
  desk: "oklch(0.945 0.012 235)"
  paper: "oklch(0.993 0.003 230)"
  field: "oklch(0.972 0.01 232)"
  rule: "oklch(0.83 0.055 232)"
  rule-strong: "oklch(0.6 0.09 242)"
  ink: "oklch(0.25 0.055 262)"
  ink-muted: "oklch(0.44 0.04 255)"
  pen: "oklch(0.44 0.2 263)"
  pen-hover: "oklch(0.38 0.2 263)"
  pen-soft: "oklch(0.93 0.04 263)"
  highlight: "oklch(0.93 0.12 102)"
  met: "oklch(0.47 0.12 155)"
  notmet: "oklch(0.5 0.17 30)"
  unknown: "oklch(0.5 0.11 70)"
typography:
  display:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "5.25rem"
    fontWeight: 750
    lineHeight: 0.95
    letterSpacing: "-0.02em"
    fontVariation: "'wdth' 78"
  headline:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "3rem"
    fontWeight: 750
    lineHeight: 0.95
    letterSpacing: "-0.02em"
    fontVariation: "'wdth' 78"
  title:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.33
    fontVariation: "'wdth' 85"
  lead:
    fontFamily: "Public Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.3125rem"
    fontWeight: 500
    lineHeight: 1.6
  body:
    fontFamily: "Public Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.65
    fontFeature: "'tnum' 1"
  fine:
    fontFamily: "Public Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 600
    letterSpacing: "0.08em"
    fontVariation: "'wdth' 88"
  stamp:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 700
    letterSpacing: "0.06em"
    fontVariation: "'wdth' 92"
  margin-note:
    fontFamily: "Archivo, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 500
    lineHeight: 1.6
    fontVariation: "'wdth' 92"
rounded:
  none: "0px"
  tab: "3px"
spacing:
  cell-y: "12px"
  gutter: "16px"
  gutter-sm: "24px"
  part-gap: "64px"
  part-gap-sm: "96px"
  sheet-max: "1240px"
components:
  stamp-solid:
    backgroundColor: "{colors.pen}"
    textColor: "{colors.paper}"
    typography: "{typography.stamp}"
    rounded: "{rounded.none}"
    padding: "0 24px"
    height: "56px"
  stamp-solid-hover:
    backgroundColor: "{colors.pen-hover}"
    textColor: "{colors.paper}"
  stamp-solid-sm:
    backgroundColor: "{colors.pen}"
    textColor: "{colors.paper}"
    rounded: "{rounded.none}"
    padding: "0 16px"
    height: "40px"
  stamp-outline:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.stamp}"
    rounded: "{rounded.none}"
    padding: "0 16px"
    height: "40px"
  stamp-outline-hover:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
  field-chip-label:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink-muted}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0 8px"
  field-chip-value:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "4px 10px"
  field-chip-unknown-label:
    backgroundColor: "{colors.unknown}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
  part-header-letter:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.none}"
    width: "72px"
  case-tab:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink-muted}"
    rounded: "{rounded.tab}"
    padding: "10px 16px 12px"
  case-tab-selected:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
  verdict-box:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.none}"
    size: "20px"
---

# Design System: TrialMatch Landing

Scope: all of `apps/web`, the landing page (`(landing)` route group) and the app screens (`(app)`). Shared tokens, fonts and copy roles live in `src/styles/tokens.css` and `src/styles/fonts.ts`; `landing.css` adds the landing page's motion, `globals.css` the app's few extras. Shared components are in `src/app/_components/ui/` (Button and Stamp share `src/lib/stamp.ts`).

## Overview

**Creative North Star: "The Screening Form"**

The whole page is one long eligibility screening sheet lying on a desk: a bright form-white page ruled in dropout blue, printed in navy ink, and marked by a single ballpoint blue pen. Everything a reader meets is a form device: ruled cells with small-caps field labels, numbered criterion rows (I1, I2, E1), lettered parts (Part A to Part F), and a signature line where the reader signs on at the close. There are no form numbers: a code the reader cannot decode is noise. The checklist fills itself in, row by row, against a synthetic patient note, so the product's argument (every criterion checked, every answer shown, unknown when the note is silent) is demonstrated rather than claimed.

Density is that of a working document: tight ruled cells, generous only where a part opens. Depth comes from the paper sitting on the desk and from rules, never from cards floating on a canvas. The page refuses the category default for health-tech marketing: teal gradient hero, product screenshot, stat counters, logo row and feature-card grid.

It is light only, on purpose. The reader is at a clinic workstation under daylight and fluorescent light, and a paper form is a light object; `color-scheme: light` is declared and no dark tokens exist.

**Key Characteristics:**
- One sheet (max 1240px) of form-white paper on a pale blue-grey desk, with a hairline border and a soft paper shadow.
- Hairline dropout-blue rules build every structure; square corners everywhere except folder tabs.
- Navy ink for print, one ballpoint blue for every mark the screener makes and every action.
- Verdicts carried by shape and column (tick, cross, open ring), never by colour alone.
- Motion is pen strokes drawing in and evidence lifting off the note, once, in order.
- Copy is typed by role: display, lead, body, fine print, plus FieldChip for facts and MarginNote for asides.

## Colors

A cool, low-chroma paper-and-ink palette with exactly one saturated voice (the pen) and three verdict hues used only as outcome text.

### Primary
- **Ballpoint Blue** (`pen`): the screener's pen. Verdict marks, the solid Stamp, links, the "now" pointer, the Match half of the wordmark, focus rings, margin notes, the caret. If the reader can act on it or the screener wrote it, it is pen.
- **Pressed Ballpoint** (`pen-hover`): hover state of solid Stamps and text links only.
- **Pen Wash** (`pen-soft`): the row-scan wash while a row is being checked, hover fill on folder tabs, the replay control and off filter segments and steppers, and fold summaries (light at rest, full on hover and while open).

### Secondary
- **Highlighter Yellow** (`highlight`): the highlighter stroke over quoted phrases in the source note, and text selection. Never a fill for UI chrome.

### Tertiary (verdict outcomes)
- **Chart Green** (`met`): outcome text when a row is good for the patient (an inclusion met, or an exclusion not met), and the index-freshness dot while the sync is on time.
- **Exclusion Red** (`notmet`): outcome text when a criterion rules the patient out (an exclusion met, or an inclusion not met).
- **Amber Unknown** (`unknown`): outcome text for Unknown, the Unknown column of the Part E example, the `unknown` FieldChip tone ("Request"), and the index-freshness dot once the sync is overdue.

### Neutral
- **Desk** (`desk`): the page ground behind the sheet, and the scrollbar track.
- **Form White** (`paper`): the sheet itself, Stamp outline fill, verdict boxes, FieldChip value cells.
- **Field Tint** (`field`): column-head rows, label cells, the findings conclusion row, unselected tabs, dashed aside boxes, outline-Stamp hover.
- **Dropout Rule** (`rule`): the default hairline. It is the global `border-color`, so every border is a form rule unless stated.
- **Strong Rule** (`rule-strong`): structural rules: sheet edge, header block bottom, Part header rows, column-head underline, verdict-box outlines, flow connectors, scrollbar thumb.
- **Navy Print** (`ink`): all primary type, the Part letter cell, signature and closing rules.
- **Muted Print** (`ink-muted`): field labels, body and fine copy, row codes, evidence quotes.

### Named Rules
**The One Pen Rule.** Ballpoint Blue is the only saturated colour used for chrome. Actions and marks share it because both are the screener's hand; nothing decorative borrows it.

**The Shape Before Colour Rule.** A verdict is read from its mark's shape and the column it lands in (Met, Not met, Unknown). Verdict hues tint only the short outcome line under the evidence; the marks themselves are always pen.

**The Exclusion Inversion Rule.** Colour follows the patient's outcome, not the verdict word: an exclusion that is "not met" is green, an exclusion that is "met" is red. An inclusion reads the straight way: "met" is green, "not met" is red. A criterion the trial does not label as either is always amber. The rule lives in `src/lib/screening.ts`.

## Typography

**Display Font:** Archivo, variable width axis (with ui-sans-serif, system-ui)
**Body Font:** Public Sans (with ui-sans-serif, system-ui)

**Character:** Archivo, condensed through its `wdth` axis, is the printed form's typesetting: tight bold headlines, small-caps field labels and stamp lettering. Public Sans, a plain government-form sans, carries everything a person reads at length. Tabular numerals are on for the whole body (`tnum`).

### Hierarchy
- **Display** (Archivo 750, `wdth` 78, 2.75rem mobile, 3.75rem from sm, 5.25rem from xl, line-height 0.95, -0.02em, balanced): the hero headline set inside the title field. One per page.
- **Headline** (same face and settings, 1.875rem / 2.25rem / 3rem): each Part header title and the closing headline (2.25rem / 3.75rem, max 16ch). One per part.
- **Title** (Archivo 700, `wdth` 85, 1.25rem to 1.5rem): flow-step titles, with the step number in pen and tabular.
- **Lead** (Public Sans 500, 1.125rem, 1.3125rem from sm, line-height 1.6, ink, max 52ch): the one sentence a part exists to say.
- **Body** (Public Sans 400, 0.9375rem, line-height 1.65, ink-muted, max 60ch): supporting detail, quieter and shorter than the lead.
- **Fine** (Public Sans 400, 0.75rem, line-height 1.55, ink-muted, max 50ch): disclaimers and small print, always led by an "Important" field label.
- **Label** (Archivo 600, `wdth` 88, 0.6875rem, 0.08em, uppercase, ink-muted): field labels on every cell, column head and caption.
- **Margin note** (Archivo 500 italic, `wdth` 92, 0.9375rem, line-height 1.5rem, pen, max 44ch): asides written in the margin.

Row codes (I1, E1, F1) and verdict outcome lines use Archivo semibold/bold condensed (`wdth` 85 to 88); outcome lines are 0.75rem uppercase at 0.05em.

### Named Rules
**The Copy Role Rule.** Every block of text is exactly one role: display, lead, body, fine, a FieldChip (a fact) or a MarginNote (an aside). A fact stated as a field never appears as a sentence of body copy, and commentary never sits in the lead.

**The Printed Label Rule.** Uppercase is reserved for field labels, stamp lettering and verdict outcome lines, the parts a form prints. People's sentences are always sentence case.

## Layout

The page is one sheet, centred, max 1240px, on the desk with 20px/24px desk margin from sm and 32px/40px from lg; on phones the sheet runs edge to edge with no border. Inside, structure is a ruled grid, not whitespace: the hero and both checklists split a 12-column grid 8/4 at lg (checklist left, source note right; the note stacks above the checklist below lg). Horizontal gutters are 16px, 24px from sm. Cells take 12px vertical padding. Parts are separated by 64px, 96px from sm, and each opens with a full-width Part header row.

The checklist row grid is fixed: a code column (2.5rem, 3rem at lg), the criterion, three verdict columns (2.5rem, 4.5rem at lg), and at lg an evidence column; below lg the evidence wraps under the criterion. Below lg the verdict column heads are the marks themselves, because "Unknown" does not fit a 2.5rem column.

Breakpoints are Tailwind's defaults: sm 40rem, md 48rem, lg 64rem, xl 80rem. Smooth scroll with 1.5rem scroll padding for the in-page navigation.

On phones: form fields use 16px text (15px from sm) so iOS does not zoom on focus, and on touch screens (`pointer-coarse:`) standalone links, small stamps, steppers, filter segments and pager links grow to a 44px tap height while mouse layouts stay as drawn. The results' Filter rail and a trial's rank column give way below sm: the filter bar runs full width, and an opened checklist spans under the rank as well, so the criterion column has room.

**The Ruled Cell Rule.** Group with rules and cells, not with gaps and cards. If two things belong together they share a ruled box; if they are separate a rule divides them.

## Elevation & Depth

Flat paper on a desk. The sheet is the only lifted object, with a two-layer navy-tinted shadow (a tight 2px contact shadow and a long 24px-offset, 60px-blur ambient). Everything on the sheet is flat; depth inside the form comes from tint (Field Tint cells against Form White) and rule weight (Dropout Rule against Strong Rule).

### Shadow Vocabulary
- **Paper on desk** (`box-shadow: 0 2px 4px -2px oklch(0.25 0.055 262 / 0.12), 0 24px 60px -24px oklch(0.25 0.055 262 / 0.28)`): the sheet only.
- **Stamp double rule** (`box-shadow: inset 0 0 0 2px var(--pen), inset 0 0 0 3px var(--paper)` on solid; `inset 0 0 0 2px var(--paper), inset 0 0 0 3px currentColor` on outline): an inset second rule that makes a button read as a rubber stamp. It is a rule, not elevation.

### Named Rules
**The One Sheet Rule.** Only the sheet casts a shadow. Nothing inside it floats.

## Shapes

Square corners. Every cell, field, chip, stamp, verdict box and Part header is a right-angled ruled rectangle (0px). The single exception is the folder tab on the case-file switcher (3px top corners), because a folder tab is rounded in the world it comes from. Circles appear only as drawn marks (the Unknown ring and small ring bullets for "unknown" notes) and as the index-freshness dot.

Borders are hairline (1px) by default; Stamps take a 2px border plus the inset second rule; the closing section is bounded by 2px navy rules top and bottom, like the signature block of a printed form. Dashed borders mark asides and set-aside material ("Set aside", "Kept on file", unknown notes). Hand-drawn SVG strokes (ticks, crosses, rings, arrows, the signature) use round caps and joins, 1.8px to 2.4px at icon size.

## Components

### Buttons (Stamp)
The page's only button shape: a rubber-stamped box.
- **Shape:** square (0px), 2px border with an inset second rule 2px inside.
- **Solid:** Ballpoint Blue fill, Form White lettering, Archivo bold uppercase at 0.06em, `wdth` 92. Large is 56px tall with 24px side padding and 0.875rem lettering (primary actions: "Start screening"); small is 40px with 16px padding and 0.75rem lettering ("Sign up and screen").
- **Outline:** Form White fill, navy border and lettering; used for navigation-weight actions (the header "Sign up").
- **Hover / Focus / Active:** solid deepens to Pressed Ballpoint; outline fills with Field Tint; 150ms ease-out on background, transform and shadow; pressing nudges it down 1px. Focus is the global 2px pen outline, offset 4px.
- **Secondary action:** a pen text link with a 1px underline at 0.2em offset ("See four example screenings", "I already have an account"), never a second stamp.
- The closing Stamp has the disclaimer printed beneath it; the hero Stamp relies on the footer's full disclaimer.
- **Google sign-in is not a Stamp.** When a Google client ID is configured, `/login` and `/signup` show Google's own rendered button (outline, large, rectangular, "Continue with Google", 200 to 400px wide). Google's branding rules forbid restyling it, so it stays as Google draws it; without a client ID it falls back to an outline Button with the Google mark.

### Chips (FieldChip)
A fact set as a filled-in form field.
- **Style:** a label cell (small-caps label on Field Tint) joined to a value cell (Form White, 0.875rem medium), in one Strong Rule box, square.
- **Tones:** `ink` (default), `pen` (label cell filled pen, white label), `unknown` (label cell filled amber, used for "Request").
- Used for inputs, outputs, sources and requests: anything stated as fact rather than argued.

### Part Header
A form part's header row: the part letter (A to F) in its own Navy Print cell (3.5rem wide, 4.5rem from sm; Archivo bold 1.5rem, `wdth` 80, white), the headline beside it, and an optional aside cell at the right from sm. Strong Rules above and below. Every section opens with one.

### Form Header
The sheet's header block: wordmark ("Trial" in ink, "Match" in pen, Archivo extrabold `wdth` 85), then navigation cells divided by rules. Nav items are 0.875rem medium; hover fills the cell with Field Tint and turns the text pen. Below lg only the wordmark, "Sign in" (from sm) and the outline Stamp remain. On the landing page a signed-in reader sees a square initial cell (Pen Wash fill, pen ink, Archivo bold) linking to the account and a "Log out" cell instead; until the browser knows the session, the guest cells hold their space invisibly. In the app, signed-in users get the main nav ("Find trials", "History") directly right of the wordmark, a flexible gap, then the account cells (email from md, "Log out") at the right; the current page's cell turns pen with a 3px pen bar over the header's bottom rule.

### Checklist and Verdict Marks
The signature component, shared by the landing page and the match results: numbered inclusion (I1), exclusion (E1) and unlabelled (C1) rows under a Field Tint column-head row.
- Each row has three verdict columns holding a 20px Form White box ruled in Strong Rule; the mark lands in exactly one box. A tick overflows its top edge like a real pen tick; a cross or ring sits centred in the box.
- **Marks by shape:** tick (met), two-stroke cross (not met), open ring (unknown), drawn as pen strokes at 2.4px with round caps. Static marks in column heads are ink-muted and do not draw.
- Beneath or beside each row: the quoted evidence (ink-muted) and an uppercase outcome line coloured by patient outcome.
- On the landing page a result row closes the list: "Result" label and the result in Archivo bold pen, with a "Run check again" replay control.
- Screen readers get the verdict as text inside the criterion; the marks are `aria-hidden`.

### Match Results
The ranked trials of a saved run at `/history/<id>`, opened by a Part header. A run from `/match` is saved and opened there, so a refresh keeps it.
- Above the results, a closed "Patient note" fold holds the note the run searched as a quotation: Archivo medium italic in ink (its italic is loaded; Public Sans has none) behind a hanging pen opening quote, line breaks kept.
- A filter toolbar sits under the Part header, set apart as chrome: a navy Filter cell with a drawn funnel in the rank column, a desk-tinted band closed by a 2px navy rule, the trial verdicts as one joined segmented control (sentence case with counts, filled pen with a check when on, paper when off, never verdict hues or marks), a min score field with − and + steps of 0.05 from Any to 1.00, and "Showing X of N" with Reset while a filter is set. Filtering hides trials but keeps their original ranks.
- Each trial is a ruled row, not a card: the rank in pen in a cell that runs the row's full height, the title, then the VerdictBadge and FieldChips for the study link and score.
- Its checklist sits in a `Fold` (a native `<details>`) in the content column beside the rank, so an open checklist reads as inside its trial. The summary counts the criteria in favour, ruling out and open, and every trial starts closed.
- Folds are secondary controls: the summary rests on a light Pen Wash in muted print, with a pen chevron, and deepens to full Pen Wash with ink text on hover and while open.
- The checklist is static here: nothing in the app draws in.

### Match wait
While a run is in flight on `/match` (`match.run` reports nothing until it returns), a ruled Form White cell opens under the disabled "Finding trials…" stamp, growing from zero height so nothing below jumps. At its left a 28px verdict box in Strong Rule where the pen keeps marking: a tick, a ring, then a cross, each drawn, held and lifted off along its own stroke. The ring holds longest and the cross only briefly, so no mark reads as the outcome. Beside it one line about what a run does (Public Sans 500, ink). The cell never says how long a run takes or has taken: no estimate, no elapsed timer, and no "longer than usual". The lines follow the pipeline once, 5 seconds each (read the note, write the queries, search, filter on age and sex, rerank), then cycle facts about the criterion check, the longest stage, 6 seconds each, so a line repeats only after 90 seconds. They describe the work and never claim a stage, or the run, is done: no bar, percentage or ticked steps, and general facts ("Finished runs are saved to your history") rather than promises about this run. Every number in them comes from the agent's code or the trial index, and each line is at most 50 characters, so it wraps to at most two rows at 320px, where the line box reserves two rows and the cell keeps one height; from `sm` up every line fits one row. The copy lives in `src/lib/matchProgress.ts`. Once the run is saved a single tick draws in and the line reads "Saved to your history. Opening the ranked trials…". The cell is `aria-hidden`; a visually hidden status announces the start ("Finding trials.") and the save. An error removes the cell and shows the FormMessage.

### History list
`/history` lists saved runs newest first as a ruled list on the trial rows' code column: the day in pen display type over the short month in that column, then the title (Archivo bold) and a fine line with the time and trial count, and a pen arrow at the right. Each row is one link; hover fills it with Field Tint. A delete cell sits beside the link behind a vertical rule: a muted drawn trash can that darkens on Field Tint when hovered and opens a centred confirm dialog (a Form White sheet with the paper shadow over a 40% ink scrim) naming the run, with a solid Delete stamp and an outline Cancel; Cancel, Escape or a click on the scrim closes it and returns focus to the trash can. Times are in the reader's timezone (UTC, named, in the prerendered HTML). The list shows only titles; the note and trials load when a run is opened. The list is paged, 25 runs by default, with the page and size in the URL (`?page=2&size=50`, defaults left out) so refresh, back and shared links keep the page. A ruled bar under the list shows the range ("26–50 of 63") and a "Per page" select (10, 25 or 50; changing it returns to page 1), then outline Previous / Next links with pen arrows around "Page 2 of 3" when there is more than one page; at either end the dead link is a dimmed label. A page past the end redirects to the last page.

### Source Note
The synthetic patient note on ruled lines (a 1.75rem repeating Dropout Rule), captioned "Source document" and "Example · synthetic patient". Phrases the checker quotes carry a Highlighter Yellow stroke sitting low (60%) on the line, in step with their row.

### Margin Note
An aside in the margin: a hand-drawn pen arrow pointing back at the content, then pen italic Archivo. For "why this matters" commentary only; one per part at most.

### Case-file Tabs
Folder tabs (3px top corners) over the case sheet. Selected tab is Form White with a Strong Rule border that merges into the sheet; unselected tabs are Field Tint, overlap by 1px, and wash to Pen Wash on hover. Arrow keys move between tabs. Switching pulls a new sheet from the folder via a view transition. Below `sm` the tabs become a ruled list, one full-width row per case file, each led by a square box that the open case fills with a pen square; arrow up and down move between rows there.

### Signature Block
Ruled lines with labels beneath ("Screener signature", "Date") between 2px navy rules at the close, where a pen signature draws itself in as it scrolls into view. The closing Stamp and disclaimer sit above and below it.

### Index freshness
In the hero's "Trials on file" cell: an 8px dot and "Refreshed 23 Dec, 5:00 pm AEDT", the last time the daily sync refreshed the trial index, in the reader's own timezone (UTC in the prerendered HTML). The dot pulses Chart Green while the sync is on time (under 36 hours) and turns Amber Unknown, still, once it is overdue. It is hidden when the agent cannot say. The pulse is the page's one looping motion, allowed because it reports a live system (user decision, 2026-12-24).

### Motion grammar
- **Pen-stroke draw:** SVG paths set `pathLength=1` and animate `stroke-dashoffset` 1 to 0 (520ms, `cubic-bezier(0.16, 1, 0.3, 1)`).
- **Evidence lift:** opacity, 0.35rem rise, 3px blur and a left-to-right clip reveal (700ms, same ease).
- **The checking run:** inside `.run`, each row is scanned (Pen Wash, ease-in-out over one step), the "now" pointer visits, the note phrase is highlighted (+120ms), the mark draws (+260ms, second cross stroke +420ms), the evidence lifts (+380ms), then the result lifts after the last row. Timing is driven by `--start` (500ms hero, 250ms case files), `--step` (900ms hero, 650ms case files) and `--row`. It plays once; replay remounts it.
- **Scroll reveals:** flow connectors, the Part E example's Unknown mark and the closing signature draw on a CSS view timeline (`entry 10%` to `cover 45%`); findings rows and flow steps lift (`entry 0%` to `entry 60%`). Only where `animation-timeline: view()` is supported.
- **Case switch:** view transition, old sheet out 220ms ease-in rising 0.5rem, new sheet in 420ms expo rising from 0.75rem.
- **Match wait:** the box's pen mark loops on an 8s cycle, each mark drawn on the expo ease and lifted off along its stroke (`stroke-dashoffset` 0 to -1) in 400ms on an ease-in, its opacity reaching 0 80ms before the dash leaves the path so the round cap leaves no dot. The tick starts at 0s (draw 600ms, hold 1.2s), the ring at 2.4s (draw 700ms, hold 2s), the cross at 5.8s (each stroke draws in 500ms, the second 160ms behind, hold 600ms), then the box rests empty about half a second. The line changes every 5s through the pipeline, then every 6s: the old line leaves in 220ms (fade, 0.4rem up, ease-in), the new one arrives 180ms later in 600ms expo (fade, rising 0.4rem), then one band of lighter ink (ink-muted, 2.1:1 against the ink) crosses it once, 900ms in, over 1.6s ease-in-out. The cell opens in 420ms expo (`grid-template-rows` 0fr to 1fr). Under reduced motion nothing moves: the box holds a still ring whose opacity pulses 1 to 0.55 and back every 2.4s, lines swap by opacity only (200ms out, 240ms in), and nothing sweeps or grows.
- **Reduced motion:** every animation is gated behind `prefers-reduced-motion: no-preference`, except the match wait's opacity-only line swap and ring pulse. The marks, evidence and highlights are in their finished state by default, so no-JS, reduced motion and print all see the completed form. Smooth scroll and view transitions are switched off under `reduce`.

## Do's and Don'ts

### Do:
- **Do** build every new section as a lettered form part opening with a Part header, and group its content in ruled cells.
- **Do** type every block of copy as display, lead, body, fine, a FieldChip or a MarginNote, at the sizes and measures above.
- **Do** carry verdicts by mark shape and column (tick, cross, open ring) with the outcome as text; colour is a third, redundant channel.
- **Do** render finished state by default and animate only under `prefers-reduced-motion: no-preference`, drawing strokes with `pathLength=1` and the expo ease.
- **Do** put the disclaimer beside every primary Stamp, and label every example patient as synthetic.
- **Do** use the global 2px pen focus outline; never remove it.

### Don't:
- **Don't** use the category default: teal gradient hero, product screenshot, stat counters, logo row or feature-card grid.
- **Don't** round corners, float cards or add shadows inside the sheet; the folder tab's 3px corners and the sheet's own shadow are the only exceptions.
- **Don't** introduce a second saturated accent, or use verdict hues for anything but outcome text, the Unknown column, the unknown chip tone and the index-freshness dot.
- **Don't** add dark-mode tokens; the form is a light object by decision.
- **Don't** loop or repeat motion: the check runs once per mount, and scroll reveals are tied to the view timeline. Two exceptions report live work: the index-freshness pulse on the landing page and the match wait's pen mark (a ring pulse under reduced motion), which stops when the run ends.
- **Don't** use raw palette colours; use the semantic tokens above.
