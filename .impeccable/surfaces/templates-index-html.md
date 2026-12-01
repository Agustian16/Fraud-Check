---
version: 1
slug: "templates-index-html"
primary_target: "templates/index.html"
related_targets: ["templates/login.html"]
---

Scope: templates/index.html (daily inspection screen) and templates/login.html. Mode: Operate.
Audience/job: one fraud analyst; each day upload two CSVs, read Scamalytics results, tag each IP:Port Block or Whitelist, later search which day an IP was judged.

## Direction contract

THESIS: The day is a lot on an inspection bench; every IP:Port is an item with its reading, and the analyst's job is to hang a tag on it. Refuses the category default of sidebar + KPI cards + stock DataTables chrome.

OWN-WORLD: Hallmark Coral material on the bench: warm grey paper ground, cotton stock with lit-left edges, ink board for the one primary. Verdict tags are cotton tags with a punched eyelet; Block is pressed in coral-red ink, Whitelist pressed in print ink. Figures in a mono at tabular density; risk readings by weight and ink only; coral is spent on the Blocked tag, focus and link underlines. System sans throughout.

STORY: Analyst sees the lot's tally (awaiting / blocked / whitelisted / already on blocklist), works the awaiting queue top-down with B / W keys, exports, and can search every past lot by IP.

FIRST VIEWPORT: Top bar (product name, lot picker, upload, sign out). Under it the tally strip as one ruled line of large mono figures, the "Awaiting verdict" figure leading and clickable as a filter. Then the filter row (search, risk, verdict) and the table filling the rest; each row ends in its tag slot with two pressed-card buttons.

FORM: Inspection line, position 7 of the ordered grounded list; seed key 93491bde. Raise from declined data-sublime challenger: true data density with pure-contrast readings, no decorative chrome around numbers. Signature interaction: keyboard tagging (J/K move, B/W tag, U untag) with the tag pressing in.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
