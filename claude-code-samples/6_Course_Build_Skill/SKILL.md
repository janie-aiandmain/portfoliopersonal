---
name: usf-course-build
description: Build a USF CTPE self-paced Canvas course from live-session source material, in any subject. Use when authoring or revising a course outline for SME review, writing module content, designing interactivities, writing video scripts, converting content to Canvas LMS HTML, or running the VS Code/Python push to Canvas.
---

# USF CTPE Course Build

This skill turns recorded live sessions, slide decks, and SME material into a
self-paced Canvas course: outline, content, interactivities, video scripts,
Canvas HTML, and the scripted push into a Canvas course shell.

It is subject-agnostic. It was refined across the HR certificate courses and
the Project Management certificate, but nothing in it assumes a subject. Where
a rule exists because of a specific failure, the failure is named, so you can
tell a real constraint from a preference.

## Non-negotiables

These apply at every stage, in every subject. They are the ones that have
actually been broken and cost rework.

1. **Write prose, not notes.** Flowing paragraphs, 40 to 55 words on average,
   every sentence connected to the one before it. Never a bold label followed
   by a clipped sentence, repeated down the page. See `references/02-writing-standards.md`.
2. **Teach directly, on the course's own authority.** No "the instructor
   says," no "in the recording," no "one learner asked." A learner who chose
   the async course should never feel they are reading a summary of a session
   they missed.
3. **No em dashes or en dashes.** Anywhere, including images, alt text, docx
   deliverables, and quiz feedback. Rewrite the sentence.
4. **US English.** USF is a US institution. Watch the `-ise` and `-our`
   families, `centre`, `judgement`, `licence`, `cancelled`, `whilst`,
   `amongst`. Note that *analyst*, *specialist*, *realistic*, *realism* and
   *analysis* are correct in both and must not be "corrected."
5. **Source fidelity.** Teach what the SME teaches. Do not import generic
   industry frameworks the source material does not contain. Where the SME
   explicitly declines a topic, leave it out rather than filling the gap, and
   log it. Every gap between a promised objective and the available source
   becomes an SME question, not invented content.
6. **The builder is the source of record** wherever one exists. Edit the
   builder and re-run it; never hand-edit generated output. This has silently
   reverted work three times.
7. **Nothing publishes itself.** Pages, assignments, and quizzes import
   unpublished. Every script has a dry run, and the dry run gets read.

## The pipeline

```
source material            approved outline           authored content
(recordings, decks,   ─►   + SME review sheet    ─►   (pages, activities,
 SME interviews)            + gap register              scripts, toolkits)
                                                             │
                                                             ▼
   Canvas course        push scripts (VS Code)         Canvas HTML
   (unpublished)   ◄──  relink → dry run → commit  ◄──  + markers + QA gates
```

Each arrow is a handoff you control. The stages are:

| Stage | What happens | Reference |
|---|---|---|
| 1. Audit and outline | Read all source, map objectives to evidence, draft the outline for SME review | `references/01-course-design-and-outline.md` |
| 2. SME review | Ship the outline plus a review sheet of ranked questions; record rulings | `references/01-course-design-and-outline.md` |
| 3. Author | Write module content to the writing standards | `references/02-writing-standards.md` |
| 4. Engage | Place interactivities, knowledge checks, and modality rotation | `references/03-interactivity-and-engagement.md` |
| 5. Media | Write video scripts and the asset production guide | `references/04-video-and-script-writing.md` |
| 6. Convert | Build Canvas-safe HTML with markers and templates | `references/05-canvas-html.md` |
| 7. Assess | Write module quizzes and the final assessment; package as QTI | `references/07-assessment-and-quizzes.md` |
| 8. Package | Build toolkits, the portfolio workbook, and the capstone | `references/08-toolkits-and-portfolio.md` |
| 9. Push | Run the gates, relink, dry run, commit | `references/06-build-and-push.md` |

Read the reference for the stage you are in. Do not load them all.

## Where things live

The working repository is `HR-Canvas-Pipeline/` (OneDrive, University of South
Florida). Despite the name it holds every course, HR and otherwise.

```
HR-Canvas-Pipeline/
├─ templates/library/        the authoritative Canvas template library (32 templates)
├─ canvas-import/            the push scripts and the Canvas runbook
├─ docs/                     engagement standard, file markers, placeholder snippets
├─ Course<N>-<Name>/         one folder per course: HTML pages, Resources, Quizzes,
│                            builders, tools, infographics, manifests
└─ skill/usf-course-build/   this skill
```

Credentials live in `~/.hr-canvas/.env`, never in the repo and never in chat.

Starter templates for a new subject are in `templates/` beside this file. They
are the HR and PM deliverables with the subject stripped out.

## Starting a new course

1. Copy `templates/` into a new `Course<N>-<Subject>/` folder.
2. Read every piece of source material before writing anything. Count how
   often each promised topic actually appears; thin coverage is an SME
   question, not a writing problem.
3. Draft the outline. Ship it with the SME review sheet.
4. Author only after the SME rulings are recorded in the gap register.
5. Convert, gate, push.

## What to ask before starting

Janie runs these builds. Confirm before authoring, because each one changes
the shape of the deliverable:

- Canvas course id for the destination shell, and whether DesignPLUS is on
- Module count and whether the certificate is standalone or part of a stack
- Which interactivity platforms are in play (MindSmith preferred, then native
  Canvas/DesignPLUS, then H5P; Synthesia for video)
- Whether the SME is available for a review round, and by when
- Whether a portfolio workbook and capstone are in scope
