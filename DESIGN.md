---
name: IP Fraud Check
description: Daily inspection bench for one fraud analyst; every IP:Port gets a reading and a hung verdict tag.
colors:
  paper: "oklch(97% 0.006 55)"
  paper-2: "oklch(94.5% 0.007 55)"
  paper-3: "oklch(91.5% 0.009 55)"
  cotton: "oklch(98.8% 0.0045 80)"
  desk: "oklch(94.3% 0.008 64)"
  ink: "oklch(21% 0.012 38)"
  ink-2: "oklch(29% 0.013 40)"
  muted: "oklch(47% 0.013 45)"
  print: "oklch(23% 0.012 38)"
  rule: "oklch(87% 0.009 55)"
  rule-2: "oklch(81% 0.011 55)"
  board: "oklch(22% 0.011 40)"
  board-type: "oklch(96.5% 0.006 70)"
  paid-coral: "oklch(55.5% 0.15 33)"
  underline-coral: "oklch(54% 0.165 29)"
  focus-coral: "oklch(54% 0.17 30)"
  caret-coral: "oklch(74% 0.125 30)"
  error: "oklch(52% 0.19 27)"
  success: "oklch(50% 0.12 150)"
typography:
  headline:
    fontFamily: "General Sans, Segoe UI, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.728rem"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.03em"
  title:
    fontFamily: "General Sans, Segoe UI, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.2rem"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.03em"
  body:
    fontFamily: "General Sans, Segoe UI, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "General Sans, Segoe UI, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
    lineHeight: 1.55
  figure-lead:
    fontFamily: "Geist Mono, ui-monospace, Consolas, monospace"
    fontSize: "calc(2.074rem * 1.45)"
    fontWeight: 600
    lineHeight: 1.1
    fontFeature: "tnum"
  figure:
    fontFamily: "Geist Mono, ui-monospace, Consolas, monospace"
    fontSize: "2.074rem"
    fontWeight: 400
    lineHeight: 1.1
    fontFeature: "tnum"
  figure-row:
    fontFamily: "Geist Mono, ui-monospace, Consolas, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    fontFeature: "tnum"
rounded:
  tag-hang: "4px"
  input: "6px"
  stock: "8px"
  groove: "12px"
spacing:
  3xs: "2px"
  2xs: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
  xl: "40px"
  2xl: "64px"
components:
  button-stock:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.print}"
    rounded: "{rounded.stock}"
    padding: "0 16px"
    height: "36px"
    typography: "{typography.body}"
  button-ink:
    backgroundColor: "{colors.board}"
    textColor: "{colors.board-type}"
    rounded: "{rounded.stock}"
    padding: "0 16px"
    height: "36px"
  button-stock-small:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.print}"
    rounded: "{rounded.stock}"
    padding: "0 12px"
    height: "28px"
  button-text:
    textColor: "{colors.ink-2}"
    padding: "0 8px"
  input:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.ink}"
    rounded: "{rounded.input}"
    padding: "0 12px"
    height: "36px"
  groove:
    backgroundColor: "{colors.paper-2}"
    rounded: "{rounded.groove}"
    padding: "4px"
  groove-option-pressed:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.ink}"
    rounded: "{rounded.stock}"
    height: "30px"
  verdict-tag-block:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.paid-coral}"
    height: "32px"
    padding: "0 16px 0 24px"
  verdict-tag-whitelist:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.print}"
    height: "32px"
    padding: "0 16px 0 24px"
  bulk-bar:
    backgroundColor: "{colors.board}"
    textColor: "{colors.board-type}"
    rounded: "{rounded.stock}"
    height: "44px"
    padding: "0 16px"
  sign-in-sheet:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.print}"
    rounded: "{rounded.stock}"
    padding: "40px 40px 24px"
    width: "24rem"
---

# Design System: IP Fraud Check

## Overview

**Creative North Star: "The Inspection Line"**

The day is a lot on an inspection bench. Every IP:Port is an item with its reading, and the analyst's work is to hang a verdict tag on it. The material is warm grey paper for the ground, cotton card stock for anything you can press, and one ink board for the single primary action. Light comes from the upper left: stock carries a lit top edge and casts a soft shadow down and to the right. Nothing glows, nothing is glass, and there is no decorative chrome around numbers.

Density is high and calm. The tally is one ruled line of large mono figures, with the awaiting count leading at a wider column and a larger size. Under it sit the filter row and a full-bleed table of 40px rows at 13px. Risk is the one place colour grades a value (owner's request): a tinted pill per level. Coral is the house ink, but it is spent sparingly: on the settled Blocked state, on focus rings, and on the underline of a selected or hovered text control.

The signature is the verdict tag. It is a small cotton tag with a punched eyelet and a string, hung at a slight tilt, with the verdict word pressed into the stock through an ink filter. Each row's tag slot holds two small stock buttons until a verdict is given. Once one is given, the tag presses in.

**Key Characteristics:**
- Warm grey paper ground, cotton stock controls lit from the upper left with a cast falling right and down.
- One filled primary per screen, on the ink board.
- Coral is reserved for Blocked, focus, and active underlines.
- Figures are set in mono with tabular numerals. Readings are graded by weight, not hue.
- Hung verdict tags with eyelet, string and pressed ink. They are the one ornament, and they carry data.
- Keyboard-first: J/K move, B/W tag, U clears, X selects, `/` searches, with a visible key legend on desktop.

## Colors

Warm, low-chroma paper and ink neutrals (hue 38-80), with a single coral family that does real work.

### Primary
- **Ink Board** (`board`): the one filled primary control (Upload day) and the bulk-selection bar. Type on it is **Board Type** (`board-type`).

### Secondary
- **Paid Coral** (`paid-coral`): settled Blocked state only. Used for the Blocked tag's pressed ink and the Blocked tally figure.
- **Underline Coral** (`underline-coral`): the underline on a hovered text control and on the active tally filter label.
- **Focus Coral** (`focus-coral`): every 2px focus outline.
- **Caret Coral** (`caret-coral`): the text caret, and the selection wash at 22% mixed into transparent. It is too light for text or fills.

### Neutral
- **Paper** (`paper`): page ground, the sticky top bar, sticky table headers.
- **Paper 2** (`paper-2`): row hover, the groove well.
- **Paper 3** (`paper-3`): selected rows, skeleton bars.
- **Cotton** (`cotton`): stock surface for buttons, inputs, tags, keycaps and the sign-in sheet. Always laid over the cotton fibre texture.
- **Desk** (`desk`): felt ground behind disclosure drawers and the sign-in page. Laid over the felt texture with a cotton-coloured light pool from the top left.
- **Ink** (`ink`) / **Ink 2** (`ink-2`) / **Muted** (`muted`): text in three depths. Muted covers labels, column heads, decided rows and low-risk readings. Muted is also the input border.
- **Print** (`print`): text printed on stock, including the pressed Whitelist verdict.
- **Rule** (`rule`) / **Rule 2** (`rule-2`): 1px hairlines between rows and tally cells; Rule 2 is used under table heads and for the tag string and eyelet ring.
- **Error** (`error`) / **Success** (`success`): form messages and invalid input borders only.

### Named Rules
**The Spent Coral Rule.** Coral means a settled Block, focus, or an active underline. It never fills a button and never decorates; risk uses its own red, which is a separate token.

**The One Board Rule.** One ink-board control per view. Every other control is cotton stock or a text control.

## Typography

**Display / Body Font:** General Sans 400/500/600, self-hosted from static/fonts (falling back to Segoe UI, ui-sans-serif, system-ui).
**Figure Font:** Geist Mono 400, self-hosted (falling back to ui-monospace, Consolas), always with tabular numerals. Only weight 400 ships; the lead figure gets its emphasis from size, never from a synthesized bold.

**Character:** a plain grotesk for words and a working mono for every count, score and IP:Port. The mono carries the data, and the sans stays out of its way.

### Hierarchy
- **Headline** (600, 1.728rem, 1.05, -0.03em): used for the sign-in sheet title. The top bar's product name uses the same face and weight at 1.2rem.
- **Title** (600, 1.2rem / 1rem, 1.05): section heads in drawers and empty, error and loading states, at 1rem.
- **Body** (400-500, 0.875rem, 1.55): table cells, controls, field labels at 500, and drawer copy. Sign-in inputs and buttons step up to 1rem.
- **Label** (400, 0.75rem): tally notes, the key legend and keycaps.
- **Figure lead** (mono 600, about 3rem): the Awaiting verdict count only.
- **Figure** (mono 400, 2.074rem; 1.728rem at 60rem and below): the other tally counts.
- **Figure row** (mono 400, 0.875rem): IP:Port and other figures in the table.

### Named Rules
**The Mono Figure Rule.** Every count, score and address is set in the figure face with tabular numerals. Words never are.

**The Risk Pill Rule.** Risk shows as a pill tinted 12–13% of its own colour on paper: very high red (--risk-very-high, 600), high orange (--risk-high, 600), medium ochre (--risk-medium, 500), low green (--risk-low, 500), lookup failed as a muted outline. Every level holds 4.5:1 on its pill. On decided rows the pill drops to 60% opacity.

## Layout

The layout spans the whole screen width (no max, so every column fits at 1920) with a 24px gutter, dropping to 16px at 60rem and below. A sticky 64px top bar holds the product name, the day picker, the primary action, a secondary stock button and a text sign-out. Upload and password open as inline disclosure drawers under the bar on the felt desk. They are not modals and not routes.

The tally is a six-column ruled grid. The first column is 1.8fr and holds the lead. It reflows to 3 columns at 60rem and 2 columns at 40rem, with the rules redrawn so every cell keeps one hairline edge. Below it is a wrapping toolbar (search, verdict groove, risk select, exports pushed to the end), then the key legend (hidden at 60rem and below), then the table. Table rows are 44px with sticky heads under the bar. Optional columns drop out at 40rem, and the table scrolls horizontally at 60rem and below.

Rhythm comes from a 4px-based scale (2, 4, 8, 12, 16, 24, 40, 64). Controls are 36px tall on desktop and 44px at 60rem and below. Rows are 44px.

## Elevation & Depth

This is a hybrid system. The page and table are flat paper separated by hairlines. Only pressable stock is lifted, and depth is physical and directional: the light sits upper left, so the cast falls to the lower right. Recessed wells (the groove, and the pressed state of an open disclosure) are inset with the same light.

### Shadow Vocabulary
- **Stock edge** (`edge-stock`): a lit 1px inner top edge, a faint shaded bottom edge, a 0.5px hairline ring and a 1px bottom lip. Used on every cotton surface.
- **Stock cast** (`cast-stock`, `6px 5px 10px -6px` shade at 30%): the resting shadow of stock.
- **Stock lift** (`cast-stock-lift`, `12px 10px 18px -8px` shade at 30%): stock on hover, and the sign-in sheet.
- **Groove** (`press-groove`): inset well. Used for the verdict filter track and for a disclosure button while its drawer is open.

### Named Rules
**The Upper-Left Light Rule.** All casts fall right and down, and all lit edges are on top and left. A shadow is never centred, never coloured, and never hard-edged.

**The Pressed-Is-Selected Rule.** Pressing stock into the groove means selection or open state. Lifting it means it can be pressed.

## Shapes

Corners are gently rounded and consistent. Stock (buttons, tags, sheet, groove options) uses 8px. Inputs and keycaps use 6px. The groove track uses 12px. The verdict tag is asymmetric: 4px on the hung (left) edge and 8px on the free edge. The eyelet is a punched circle with an inset shadow and a rule-coloured ring. The string is a 1px rule line angled -14deg off the left edge. Tags hang at -2deg. Everything else is square to the grid.

## Components

### Buttons
Tactile cotton card that lifts on hover and sinks on press.
- **Shape:** gently rounded stock (8px), 36px tall, 16px inline padding, 500 weight, never wraps.
- **Stock (default):** cotton over fibre texture, print-colour text with a lit text emboss, stock edge plus stock cast.
- **Ink:** the board fill with board type and a cast only. One per view.
- **Hover / Active:** hover lifts 1px and moves to stock lift. Active sinks 1px and drops the cast. Hover and active use 220ms ease-out.
- **Open disclosure:** a button with an open drawer sits in the groove (inset), not lifted.
- **Small:** 28px, 12px padding, label size. Used for the per-row Block and Whitelist buttons.
- **Text:** no stock. Ink-2 text with a Rule 2 underline that turns underline coral on hover.
- **Disabled / Busy:** 55% opacity with no cast, or 75% opacity with a progress cursor.

### Verdict groove (segmented filter)
A recessed paper-2 track (12px, 4px padding) holding plain text options in muted 500. The pressed option rises out as a cotton stock chip with edge and cast. It wraps on narrow screens.

### Inputs / Fields
- **Style:** cotton fill, 1px muted border, 6px corners, 36px tall (44px on file inputs and the sign-in sheet). The label sits above at 0.875rem/500 in ink-2. A reserved hint line sits below in muted.
- **Focus:** a 2px focus coral outline, inset by 1px.
- **Error / Disabled:** the border turns the error colour, with the message below in error. Disabled is 55% opacity.
- **Checkbox:** native control at 16px with the board accent colour.

### Tally strip
One ruled line of figures with no cards. Cells are separated by 1px rule hairlines, and the first cell has no rule or left padding. Filterable cells are buttons that hover to paper 2. When active, the label goes to ink with an underline coral underline. The Blocked figure is in paid coral.

### Table
Rows are 40px minimum with Rule hairlines. Heads are muted 500 and sticky under the bar, and sortable heads show a small sort mark. Rows hover to paper 2, show paper 3 when selected, and take an inset 2px focus coral outline under keyboard focus. Once a verdict is given, the row's cells fall to muted except the tag. Every field is its own column; there are no expandable rows. The table scrolls sideways inside its own frame: the checkbox and IP:Port are pinned left (a rule on their right edge), Verdict and Reason are pinned right (a rule-2 edge with a soft cast to the left), and the evidence columns scroll between them. Text wraps inside capped column widths instead of truncating, and dates wrap to date over time, so the evidence columns stay compact. AbuseIPDB (score pill graded like risk, report count, a green "AbuseIPDB whitelisted" note), usage type, domain, Shodan hostnames and Shodan tags with ports sit just before the pinned Verdict column, which holds a single Whitelist action. Below 60rem only the left pin stays.

### Bulk bar
An ink board band (8px, 44px) that appears above the table when rows are selected. It holds board-type text and underlined text controls.

### Keycap
Inline mono label-size key on cotton with the stock edge and 6px corners. It is used in the key legend.

### Verdict Tag (signature)
A cotton tag on fibre texture with stock edge and cast. It hangs at -2deg with a punched eyelet and a string to the left. The verdict word (600, 1rem) is pressed into the stock through the inline SVG `#press-ink` filter, which uses fractal-noise ink loss plus a 1.2px offset bite. Block is pressed in paid coral, and Whitelist is pressed in print. A newly given tag animates in over 420ms ease-out, going from scale 1.08 and 40% opacity to rest. "Already on blocklist" is not a hung tag. It is a flat outlined label in muted 500 with no eyelet, string or tilt, because the analyst did not decide it.

### Sign-in sheet
A single cotton sheet (max 24rem, 8px) with stock lift, on the felt desk with a light pool. The title is in headline. Inputs and the full-width ink button are 44px at 1rem.

## Do's and Don'ts

### Do:
- **Do** lay every cotton surface over the cotton fibre texture and every desk surface over the felt texture. Both textures are generated SVG noise in the repo.
- **Do** cast stock shadows to the lower right with the stock tokens, and lift on hover by 1px.
- **Do** set every figure in the mono figure face with tabular numerals.
- **Do** grade risk with the four risk pills (red, orange, ochre, green); keep coral for the Blocked tag only.
- **Do** keep one ink-board primary per view and make everything else stock or text.
- **Do** keep every action reachable by keyboard and show the key legend on desktop.
- **Do** raise controls to 44px at 60rem and below.

### Don't:
- **Don't** spend coral on anything but a settled Block, focus, or an active underline. It must never be a fill, a risk grade or decoration.
- **Don't** wrap figures in cards or KPI tiles. The tally is one ruled line.
- **Don't** hang a tag on something the analyst did not decide. Pre-listed items get the flat outlined label.
- **Don't** use centred, coloured or hard-offset shadows. Light comes from the upper left.


## Reason field

Each row carries a Reason text field next to the verdict tag: a 30px input on transparent ground with a rule-2 border, filling in cotton once it has text or focus. It saves on Enter or blur, and R jumps to it from the focused row. The reason travels into the whitelist export (IP, Port, Reason) and overrides the generated reason in the blocklist export.
