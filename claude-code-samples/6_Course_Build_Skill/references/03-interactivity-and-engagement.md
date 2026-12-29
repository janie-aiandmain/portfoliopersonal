# Interactivity and engagement

Binding by default. Deviate only when the content genuinely will not support it,
and say so in the page comment.

## 1. Rotate the delivery modality

No lesson page is a wall of text with one activity bolted on the end. Content
is delivered through a rotation, not a single mode.

| Mode | Markup | Use it for |
|---|---|---|
| **Text** | prose + pop-over glossary | Definitions, the "why", anything the learner needs in linear order |
| **Video** | Synthesia placeholder + commented embed | Concepts better shown than read; instructor presence; 2 to 3 minutes. No transcript in the page: the script lives in the asset production guide and accessibility rests on the caption track |
| **Flip cards** | `dp-flip-card dp-flip-card-show-both` | Paired ideas: myth/reality, before/after, option A vs option B |
| **Accordions** | native `<details>` / `<summary>` | Parallel items the learner picks among: steps, scenarios, FAQs |
| **Tabs** | `dp-panels-wrapper dp-tabs-buttons` | A fixed set of same-shaped things: fields in a form, columns in a table |
| **Hot spots** | H5P iframe over a diagram | Anything with spatial structure: charts, networks, screenshots |
| **Image** | real PNG at 2x, never a styled HTML box. Deliver PNG only, no SVG | Structure and relationships the prose cannot carry |

**Rules**

1. **Three or more distinct modes per lesson page.** Two is a text page with
   decoration.
2. **Never two of the same mode back to back.** Two accordions in a row read as
   one long accordion.
3. **Rotate across the module, not just within a page.** If page 1 opens with a
   video, page 2 opens with something else.
4. **Modality follows content shape, not a variety quota.** Tabs for parallel
   fields, accordions for optional depth, flip cards for pairs, hot spots for
   spatial. If a mode does not fit, use a different one rather than forcing it.
5. **A table is a legitimate choice** when the learner needs to compare rows
   side by side. Convert a table to tabs only when each row is read independently.
6. **Visuals must carry information.** A styled HTML box that restates the
   adjacent paragraph is decoration, not instruction. Generate a real image
   file instead.

## 2. Rotate the activity tooling

Activities cycle across three build platforms so no single tool carries the
whole course.

**The cycle:** native Canvas / DesignPLUS → MindSmith → H5P → repeat

- **Native Canvas (DesignPLUS)**: Sort Items, Quick Check, flip-card checks.
  No external dependency, fastest to build, survives an export.
- **MindSmith**: guided build-and-assemble activities where the learner
  constructs an artifact. Preferred where it fits, because it is the least
  manual to produce.
- **H5P**: hot spots, drag-and-drop, branching. Best where the interaction is
  spatial or visual.

**Rules**

1. **One Explore Further activity per lesson page**, on a different platform
   than the previous page.
2. **Alternate the platform across modules too.** If module 2 ends on native
   Canvas, module 3 does not open on native Canvas.
3. Un-built activities ship as a **dashed placeholder box** with an
   `<!-- ASSET ... -->` marker, a description, numbered build steps, and a
   commented embed snippet for the moment the real thing exists.

**Writing a MindSmith brief.** Every recommended MindSmith activity ships with
the prompt to paste in, not a description of what to build. State the learner
outcome, the artifact they assemble, the source content it draws on, the number
of steps, and the feedback the activity should give at each step. A brief that
needs interpretation costs more time than building the activity by hand.

## 3. Knowledge checks: two tiers

| | Gauge Your Learning | Module quiz |
|---|---|---|
| **Where** | Embedded inline in the lesson page | End of module, Canvas New Quizzes |
| **How many** | 2 to 3 per module, at most one per lesson page | One per module |
| **Size** | A single question | Full coverage of the module |
| **Purpose** | Check one idea while it is fresh | Assess the module |
| **Markup** | `dp-qc dp-qc-si` Quick Check | Built in Canvas, not in HTML |

Never stack three or four Quick Checks at the end of a lesson page. That is the
module quiz's job, and duplicating it makes the lesson page feel like a test.

Place the Gauge question **after** the concept it tests and **before** the
Explore Further activity, so the learner self-corrects before applying.

## 4. Naming and icons (fixed)

| Element | Title format | Icon |
|---|---|---|
| Native Canvas pop-open question, not in a quiz | `Gauge Your Learning: {Topic}` | `gauge icon refresh.png` |
| Any H5P or MindSmith interactivity, including hot spots | `Explore Further: {Activity Title}` | `activity icon refresh.png` |
| Native Canvas interactivity (Sort Items etc.) | `Explore Further: {Activity Title}` | `activity icon refresh.png` |

Icons use the portable token form so they relink on import:

```
$IMS-CC-FILEBASE$/Icons/gauge%20icon%20refresh.png
$IMS-CC-FILEBASE$/Icons/activity%20icon%20refresh.png
```

Never hardcode `/courses/<id>/files/<file_id>/preview` for icons.

## 5. Page shape

```
banner
hero          (the problem, in the case-study voice)
[modality]    content block 1
[modality]    content block 2      <- different mode from block 1
[modality]    content block 3      <- different mode again
gauge         one question
explore       one activity, rotating platform
takeaways     3 to 4 bullets + a one-line "Next:" pointer
```

Not every slot is filled on every page. Target roughly 18 to 22 minutes per
lesson page. If a page runs longer, split it rather than compressing.

## 6. Engagement QA gates

1. Modality inventory: three or more distinct modes per lesson page, no repeats
   back to back
2. Gauge count: at most one per lesson page, two or three per module
3. Platform rotation: no two consecutive Explore Further activities on the same
   platform, within or across modules
4. Naming: every H5P/MindSmith/native interactivity reads `Explore Further:`,
   every inline question reads `Gauge Your Learning:`
5. Every placeholder carries an `<!-- ASSET ... -->` marker so it lands on the
   production punch list
