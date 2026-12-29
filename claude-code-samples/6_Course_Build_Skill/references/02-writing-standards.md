# Writing standards

The rule this document exists to defend: **rotating the delivery modality must
not fragment the writing.** When the engagement standard and this document
conflict, this document wins.

## Prose, not notes

Write in flowing, descriptive paragraphs. The learner should be able to read a
page top to bottom as continuous prose. Every idea gets a full sentence and
every sentence connects to the one before it.

**The pattern to avoid** is a bold label followed by a clipped sentence,
repeated down the page:

> ~~**Clarity for your stakeholders.** People can see the whole project on one page.~~
> ~~**Accountability for who is doing what.** Every box can carry an owner.~~
> ~~**Complete coverage.** If it is not in the WBS, it is not in the project.~~

That reads as somebody's meeting notes. As prose it becomes:

> Doing it properly buys you three things, and together they are the reason it
> is worth the hours. The first is clarity, because your stakeholders can see
> the whole project on one page and argue with it, which is far better than
> discovering the disagreement in month six. The second is accountability,
> because every box in the structure can carry an owner. The third is coverage:
> if it is not in the WBS, it is not in the project, and that one sentence will
> save you more arguments than anything else in this module.

**Components hold paragraphs, not labels.** An accordion panel, a tab panel or
a callout body gets two to four real sentences that flow. If a tab panel is one
clipped line, the content did not want to be a tab. Flip cards are the one
exception, because a card face is short by nature, but even there write a
complete sentence rather than a fragment.

**Use lists sparingly.** Build steps, required fields and submission
instructions are lists. Reasons, trade-offs, properties and explanations are
prose. When in doubt, write the paragraph.

**Never let a heading or a bold lead-in carry meaning that belongs in a
sentence.** If deleting all the bold from a page would lose information, the
page is written as notes.

## Teach directly

The recordings are source material for an async course, not its subject. A
learner who chose not to attend the live session should never be made to feel
they are reading a summary of one they missed.

Strike every narration frame: *the instructor*, *he says*, *in his words*, *he
adds*, *his summary is*, *one learner in the session asked*, *he puts it this
way*, *the class was asked*. State the teaching as instruction, on the course's
own authority.

> ~~The instructor is clear about the conditions where it is the correct
> choice. He adds a sharper version of the same test.~~

> It is the right choice when scope is stable and requirements are genuinely
> known. There is a sharper version of that test worth applying: predictive
> excels when failure carries significant operational, financial or regulatory
> impact.

Anecdotes stay, because concrete stories teach. Tell them as stories rather
than as things somebody said on a recording. "A CFO once put it in one
sentence: all I want is the bullet points" works. "The instructor recalls a CFO
who told him" does not. Keep the specific detail (Tuesdays at two o'clock,
twelve years of records, 110 vendor contracts) and drop the meta-frame.

Questions the SME posed to a live class become questions the page poses to the
reader. Answers a live class gave become the page's own explanation.

## Page openings

Every page opens with a plain-language intro that sets up what follows and
connects it to the page before. A module overview page opens on why the module
exists at all, in the case-study voice. A lesson page opens on the problem, not
on a definition.

The opener earns the page. "Most people think project management is Gantt
charts and certifications. It is really about leading work to a result" is an
opener. "This page covers the five life-cycle phases" is a table of contents.

## Video intros orient, they do not catalog

The paragraph under a video heading answers why the learner should watch and
what to notice, not what topics it lists. Runtime goes on its own muted line,
not inside the persuading sentence.

> ~~Three minutes on the metaphor, what it implies about going backwards, and
> where the approach came from.~~

> Watch this before reading on, because the picture it builds is what makes the
> rest of the page obvious. It draws the phases as a cascade and then shows what
> it costs to push work back up a step. If you take one thing away, take the shape.

Three things make an intro work: **when** to watch relative to the page, **what
it does** in concrete terms, and **one thing to notice** while watching. Where
the video feeds an activity or the portfolio task, say so, because that is the
strongest reason to press play.

## Mechanics

- **No em dashes or en dashes.** Anywhere, in any deliverable, including
  images and alt text. Rewrite the sentence. Regular hyphens in compound words
  are fine.
- **US English.** Write center, organize, organization, analyze, behavior,
  color, judgment, license, prioritize, realize, skeptical, summarize,
  canceled, program, defense, toward, among, while. *Analyst*, *specialist*,
  *realistic*, *realism* and *analysis* are correct in both; do not "correct"
  them.
- **Second person, present tense, direct address.** "You will meet Meridian
  Regional Health." Not "learners will meet."
- **Name the learner's world.** Concrete role nouns beat abstractions:
  analysts, coordinators, team leads, specialists whose boss handed them
  something important.

## Target rhythm

- Body paragraphs averaging 40 to 55 words
- Varied sentence length
- No more than two or three bold lead-in paragraphs on a whole page
- No accordion or tab panel shorter than two sentences

## Prose QA gates

Run these on every lesson page before conversion:

1. Count paragraphs matching `<p><strong>Label.</strong>`. More than three on a
   page is a fail; rewrite as prose.
2. Average body paragraph length below 40 words usually means the writing has
   fragmented.
3. Grep for the narration frames listed above. Any hit is a fail.
4. Em dash and en dash count equals zero.
5. Run the US English sweep across every page, every SVG, and every docx.
