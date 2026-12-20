# Data reference

Everything a diagram says lives in its **data region**, between the `DATA START` and `DATA END` comments. The engine around it reads that data; it never needs editing for a new project. The sample, `sample/dog-ear-books.html`, uses every field below: when a field's shape is unclear, read how the sample uses it.

## The file

| Lines | What | Touch it? |
| --- | --- | --- |
| Head, style, header markup | the engine's look | no |
| `DATA START` … `DATA END` | the structures and `DIAGRAM` | yes: all of a project's work |
| The engine's script | behaviour | no, unless a project needs a feature the engine lacks |
| The last script, after `pele 1.7.0, inlined` | the renderer, one 680 KB minified block | never; reading it only fills context |

Read the region with `scripts/get_data.py <file>` and write it with `scripts/set_data.py <file> <data-file>`. Both fail unless each marker comment appears exactly once.

## Structures: one Mermaid flowchart per view

```html
<script type="text/plain" class="structure" data-view="today">
flowchart TB
  accTitle: The system, today
  accDescr: Two or three sentences a screen reader reads instead of the picture.

  subgraph api["orders API: api/"]
    orders_api["`**order routes**
the basket, an order, its status`"]
  end
  orders[("`**orders**
one row per order`")]

  orders_api -->|"one transaction"| orders
</script>
```

- **Structure only:** boxes, clusters (`subgraph`) and edges. No `classDef`, `class`, `style` or `linkStyle`: the engine writes those from the areas and dimensions.
- **Ids** are `[A-Za-z_]\w*`, and a box keeps its id in every view: the comparison between views, the deep links and the descriptions all key on it.
- **Labels** are markdown strings: a backtick-quoted string whose first line is the bold name and whose next line, after a real line break, is a short description, 3 to 7 words. The engine draws the description muted and smaller. A box with no description: ``["`**name**`"]``.
- **Shapes:** `["…"]` a component, `[("…")]` stored data, `{{"…"}}` a contract or a check, `(["…"])` a person or an outside party. Keep to these four.
- **Edges:** `a --> b` flows or is used by; `a <--> b` both ways; `a -.- b` is held to a contract or check; `a -->|"label"| b` names it, in 1 to 4 words. An edge may end on a cluster's id to mean the whole cluster.
- **Direction:** `flowchart TB` for a flow read top to bottom, the usual case; `flowchart LR` when the chain is long and shallow.
- **Size:** about 30 boxes is the most a view reads well. Past that, split it into two views, or fold detail into one box and keep it for the detail panel.
- **Labels with quotes, `#` or `;`** go inside the markdown string; plain text outside a string must avoid `()[]{}|<>"`.

A view finds its structure through `data-view`; it defaults to the view's own id, and `structure: "<id>"` in the view points elsewhere.

## DIAGRAM

A plain object in the second script. It may be preceded by `const` helpers, such as shared links (`const DOCS = "docs/";`).

### Top level

| Field | Required | What |
| --- | --- | --- |
| `title`, `subtitle` | title | the header and the browser tab |
| `areas` | yes | how boxes group and colour by default |
| `nodes` | yes | every box any view draws |
| `views` | yes | the first one is the **baseline**: every other view is compared with it |
| `chips` | no | marks: small badges on a box's top edge |
| `dimensions` | no | other ways to colour the boxes, under "Colour by" |
| `topics` | no | trade-offs and decisions, under the topic picker |
| `stats` | no | counts in the legend for the baseline view, after the box count |
| `clusters` | no | tints a cluster no area owns, such as a nested one: `{ run: "data", "ph_*": "work" }` (a trailing `*` matches a prefix) |
| `layout` | no | `{ wrappingWidth: 360, nodeSpacing: 20, rankSpacing: 34 }`, the defaults |
| `lines` | no | the legend's words for edges: `{ flow, held, planned }` |
| `topicWord`, `areaWord`, `help` | no | the topic picker's label (default: Trade-off, Decision or Topic, from the kinds), the first Colour by option (default "area"), the caption's last line |

### areas

```js
areas: {
  api:   { label: "orders API: api/", color: "#2a78d6", cluster: "api" },
  check: { label: "contracts", color: "#4a3aa7", dashed: true, check: true },
}
```

`cluster` names the subgraph the area tints. `dashed` dashes its boxes' borders. `check: true` makes the detail panel say "Holds" for the boxes held to it. `chips: ["id"]` gives every box in the area a mark. Area ids are `[A-Za-z_]\w*`.

### nodes

```js
orders_api: { area: "api", name: "order routes",
  what: "What it does and why it is there, in two or three sentences.",
  chips: ["pii"],
  dims: { status: "building" },
  sections: [["Run it", ["make api"]], ["Files", ["api/orders.py"]], ["Technology", "Python 3.13, FastAPI"]],
  docs: [["The outbox pattern", "https://…"], ["Runbook", "docs/runbook.md#orders"]] },
```

`area`, `name` and `what` are required. A **section** is `[title, text]` for a paragraph or `[title, [items]]` for code chips; pick the titles the project uses. `docs` links resolve from the HTML file's own folder. `dims` overrides a dimension's value for this box.

### views

```js
next: {
  label: "Next: search (not built)", short: "Next", pill: "not built",
  caption: `<h3>…</h3><p>…</p>`,          // HTML; <b> and <a data-node="id">name</a> work
  scope: "Where this view comes from.",    // HTML, the caption's small print
  nodes: { catalogue: { what: "How it works in this view.", dims: { status: "planned" } } },
  changed: ["catalogue"],                   // works differently from the baseline: drawn in both
  planned: [["catalogue", "books"]],        // edges not settled yet, drawn dotted
  areaLabels: { data: "the database, after the move" },
  stats: [{ label: "contracts", area: "check" }],
  traces: [ … ],
},
```

`label` is the menu's text; `short` names the view in comparisons. A view's `nodes` override the top-level boxes for that view only: a box new in this view is described there, or at the top level. New boxes and the baseline's boxes this view leaves out are found automatically.

### traces

```js
{ id: "order", label: "An order (POST /orders)", title: "An order, placed",
  edges: [["checkout", "orders_api"], ["orders_api", "payments"]],
  steps: [["checkout", "posts the basket and the card token."], ["payments", "charges the card once."]],
  note: "Optional small print.", added: [], changed: [] },
```

A trace is one path through a view: 3 to 7 steps. Each step is a box and the rest of a sentence that starts with that box's name. Each `edges` pair must be joined by an edge in the structure, in either direction. `added` and `changed` badge boxes for this trace only, for example to show what one change touched.

### chips

```js
chips: { pii: { text: "personal data", legend: "holds or sends names, addresses, emails" } },
```

A box lists chips in `chips`, or inherits its area's. Keep to two or three kinds per diagram.

### dimensions

```js
dimensions: [
  { id: "team", label: "team", section: "Owned by",
    values: {
      backend: { label: "backend: code", color: "#1baf7a", strong: true, about: "The backend team: its code." },
      schema:  { label: "backend: schemas", color: "#1baf7a", strong: true, dashed: true, about: "…" },
      outside: { label: "outside the teams", color: "#c9ced8", neutral: true, about: "…" },
    },
    byArea: { api: "backend", data: "schema", vendors: "outside" },
    default: "backend" },
],
```

A box's value comes from its own `dims`, else its area in `byArea`, else `default`; a box with none stays white. The detail panel shows every dimension, under `section`, with the value's `about`. `strong` fills the box darker, to stand out; `dashed` splits one colour in two (code and not code); `neutral` is white with a grey border, for what nobody here owns. Common dimensions: who builds or owns it (teams), its status (built, in progress, planned), where it runs, how sensitive its data is.

### topics

Two kinds. A **trade-off** compares the views job by job:

```js
{ id: "search", kind: "tradeoff", label: "Where search runs", title: "Where a reader's search runs",
  ask: "The question, in a sentence.",
  rows: [
    { job: "How a search runs", lines: { today: "…", next: "…" } },
    { job: "When to switch", text: "One line for every view." },
  ],
  fallback: { aws: "postgres" },   // a view with no line of its own emphasises another's
  line: "The conclusion, in one sentence.",
  boxes: { today: ["catalogue"], next: ["catalogue", "search_index"] },
  sources: [["Label", "href"]] },
```

A **decision** offers options and marks one; `decided: true` once the team has settled it:

```js
{ id: "charge", kind: "decision", decided: true, label: "Charge before reserving (decided)",
  title: "Charge the card before or after reserving the stock?", ask: "…",
  options: [{ name: "charge, then reserve", proposed: true, text: "…" }, { name: "reserve, then charge", text: "…" }],
  line: "…", boxes: { today: ["payments"] }, sources: [] },
```

`boxes` lists, per view, the boxes the topic is about; the topic box links them.

### stats

`{ label, area }`, `{ label, chip }` or `{ label, dim: ["team", "backend"] }` counts the boxes that match. Without `stats` the baseline shows its box and area counts; every other view shows new, changed and not in this view.

## Colours

The palette, validated for contrast and colour blindness on the page's canvas:

| Colour | Hex | Typical use |
| --- | --- | --- |
| blue | `#2a78d6` | the main application |
| aqua | `#1baf7a` | a second component: workers, specialists |
| orange | `#eb6834` | data: databases, files, snapshots |
| yellow | `#eda100` | the user interface |
| violet | `#4a3aa7` | contracts and checks, dashed |
| red | `#e34948` | people, or what must stand out |
| green | `#008300` | content or knowledge |
| slate | `#5b6b82` | a platform or services someone else runs |
| grey | `#8a8f98` | what sits outside the system |

- Areas next to each other in the layout get different colours. Red next to orange, and green next to aqua, read alike: keep those pairs apart.
- Everything outside the system (vendors, other departments, the user's browser) is grey, so the system's own colours carry the picture.
- A dimension uses at most five colours plus `neutral`; past five, group values, or split one colour with `dashed`.
- Colour never carries meaning alone: every box has a name, every area a label, every value a legend entry.

## Writing

- Plain sentences in the project's own words and language. Name things as the code and the team name them.
- A box's `what` says what it does and why it's there, in two or three sentences; the "why" is what the code doesn't tell a reader.
- A caption gives the whole view in three or four short paragraphs, then tells the reader what to try.
- A trace step is one line that continues the box's name: "**payments** charges the card once."
- What the sources don't confirm is marked in the text ("to confirm", "proposed"), never stated as fact.

## What the page checks

On load the page lists, in a banner under the header, every reference that points at nothing: a box drawn without a name, area or description; an area, chip or dimension value that isn't defined; a described box no view draws; a changed box not in both views; a planned edge, trace step or trace edge with no match in the structure; a topic box not drawn in its view; a structure that doesn't parse; a syntax error in `DIAGRAM`. The `<html>` element carries `data-diagram="ready"`, `"problems"` or `"failed"`, which `scripts/check.py` reads.
