# Course design and the SME review outline

## The design premise

The learner is a working professional who chose not to attend a live session.
They are paying with time they do not have, for a career outcome they can name.
Every design decision follows from that:

- **Portfolio over quiz.** Each module ends with a real work sample the learner
  can use at their job the next day, not a passive knowledge check. The quiz is
  a checkpoint, not the deliverable.
- **One running case study.** A single invented organization carries the whole
  course, module to module, so the learner builds one coherent artifact instead
  of seven disconnected exercises. The case is clearly fictional and stays
  consistent with the SME's industry grounding. Meridian Regional Health did
  this for Project Management; pick one for the subject and hold it.
- **Their own project, in parallel.** Alongside the case study the learner
  applies each step to something they actually run. That is what makes the
  capstone worth keeping.
- **Chunk to 18 to 22 minutes.** A lesson page longer than that gets split, not
  compressed. A module is 3 to 6 lesson pages plus an overview, a wrap-up, and
  a portfolio assignment.

## Audit before you outline

Read every recording transcript, deck and handout in full before drafting. Then
build the evidence base that the outline and the SME sheet both rest on:

1. **Count the terms.** For every topic the marketing description or the draft
   objectives promise, count how many times it actually appears in the source.
   "Crucial conversation appears 11 times, all of them pointers, none of them
   method" is the sentence that turns a writing problem into an SME decision.
2. **Flag inconsistencies rather than resolving them.** Where the SME states a
   figure two different ways across sessions, record both and ask.
3. **Separate practice from convention.** When the SME says "I add thirty
   percent," do not write "experienced project managers add thirty percent."
   That converts one person's habit into an unsourceable claim about a
   profession. Either attribute it to them or ask for the source.
4. **Watch for copyrighted method.** A named commercial framework mentioned in
   passing cannot be reconstructed from pointer-level mentions, and should not
   be reproduced even if it could. Signpost it as further reading and rewrite
   the objective around what the course actually teaches.

## Outline structure

The outline is the SME's document. It is written to be read and marked up by
someone who has never seen a course build, and it is the artifact that gets
approved before a single page is authored.

**Front matter**
- Course snapshot table: format, completion window, fee, certificate,
  prerequisites, tools, target audience, structure, estimated hours, authoring
  tools, credential alignment, status, prepared-for date. Mark unknowns
  "confirm" rather than guessing.
- How to use this document, naming the two review boxes by color
- Source note: exactly what the draft was built from, and what changed since
  the previous draft
- Engagement and delivery model
- The course-wide AI position (see below)
- Course description, What You'll Learn, What Makes This Course Different,
  Who This Course Is For, What You'll Walk Away With
- Learning objectives, LO1 through LO6 or so, each a single doable verb
- Competency requirements mapped to whatever standard the field uses
- **Learning-objective coverage matrix**: every objective, and the modules
  that teach it. This is the artifact that catches an objective nothing
  delivers.

**Per module**
- Module title and the objectives it delivers, tagged LO#
- Content flow, page by page, with the intended modality for each
- Interactivities, with platform named
- The portfolio deliverable
- The toolkit contents
- Recommended AI application, tool, and prompt
- A green **SME Review box**: approved / approved with edits / needs discussion
- A gold **SME AI Contribution box**: add, refine or replace the AI content

**Back matter**
- Assessment blueprint
- Capstone specification
- Open questions

## The AI layer

Every course now carries an AI thread, and it is the section SMEs most want to
contribute to. Keep it to a four-point habit stated once course-wide and then
applied per module:

- **Work smarter**: use AI to accelerate real deliverables, with reusable
  prompt templates the learner keeps and grows.
- **Verify (human in the loop)**: check outputs before use; the professional
  owns the result.
- **Protect data**: never paste confidential employer, client, or personal data
  into unapproved tools. If the source material contains no guidance on this,
  say so in the SME sheet rather than inventing policy. This is the one topic
  where thin guidance can cause a real problem at work.
- **Keep human accountability**: AI drafts the options, the professional makes
  the decision and stands behind it.

Then per module: one recommended agentic workflow with a subject example and a
required human checkpoint.

Model and tool positioning goes stale within months. Date it, name where you
checked, and include a short section on how the learner checks for themselves.
That last part is the durable half of the document.

## The SME review sheet

A separate document from the outline. The outline asks "is this the right
course"; the review sheet asks the specific questions that block the build.

**Shape**
- A short, non-defensive framing paragraph. None of the questions is a
  criticism of how the sessions were run.
- A contents table: ID, priority, one-line question.
- Priorities: **Required** (blocks publication), **Recommended**, **Optional**.
  IDs `R1..`, `C1..`, `O1..`.
- An "if you only have twenty minutes" panel naming the Required few.
- One page per question, always in the same four parts:
  1. **Evidence table** with rows like *What the objective says*, *What the
     recordings contain*, *What the course currently does*, *Why it matters*.
     Give raw counts. Show your working.
  2. **Options**, three or four, each a real choice, ending with "Something
     else. Tell us in the box."
  3. **An answer box** with a specific prompt, sized to the answer you need.
     "How do you actually open a conversation you know will be difficult?
     Three or four sentences is plenty."
  4. A sign-off and return page.

**Why this shape works.** It costs the SME judgment, not drafting. They pick an
option or write four sentences. Every question already contains the evidence
they would otherwise have to go find, and every question is answerable without
opening the course.

Include questions where you already made a change on their behalf. "We changed
a definition and you should see it; if you disagree we will change it back" is
a required question, not an optional one.

## The gap register

A spreadsheet, one row per gap, carried from audit through to launch. Columns:
id, module, page, the gap, severity, source evidence, the SME question it maps
to, the ruling, the resolution, status.

Two rules learned the hard way:

- Once the SME has ruled, **the register is the source of record** and its
  generator becomes stale. Rename any builder that would overwrite rulings to
  `STALE_DO-NOT-RUN_*` and edit the file directly.
- Gaps that are not closed at push time go in the push runbook, in plain
  language, above the publish instructions. "Fifteen pages tell the learner to
  take a module quiz and only the final assessment exists" belongs where
  someone about to publish will read it.
