# Page delivery checklist

Run before handing any page over. A failure is a fix, not a note.

## Writing

- [ ] Reads top to bottom as continuous prose
- [ ] No more than three `<p><strong>Label.</strong>` paragraphs on the page
- [ ] Average body paragraph 40 words or more
- [ ] No accordion or tab panel shorter than two sentences
- [ ] No narration frames: *the instructor*, *he says*, *in his words*, *he
      adds*, *one learner asked*, *the class was asked*
- [ ] Page opens on the problem, not a table of contents
- [ ] Video intro says when to watch, what it does, one thing to notice; runtime
      on its own line
- [ ] Zero em dashes and en dashes
- [ ] US English sweep clean (`-ise`, `-our`, centre, judgement, licence,
      cancelled, whilst, amongst; *analyst / specialist / realistic / realism /
      analysis* are fine)

## Engagement

- [ ] Three or more distinct delivery modes
- [ ] No two of the same mode back to back
- [ ] Different opening mode than the previous page
- [ ] At most one Gauge Your Learning, placed after the concept and before the
      Explore Further activity
- [ ] Exactly one Explore Further activity, on a different platform than the
      previous page
- [ ] Naming: `Gauge Your Learning: {Topic}` and `Explore Further: {Title}`
- [ ] Icons use `$IMS-CC-FILEBASE$/Icons/...` token form
- [ ] Every placeholder has an `<!-- ASSET ... -->` marker
- [ ] Page runs 18 to 22 minutes; split if longer

## HTML

- [ ] Header component matches page position: module opener on the `N.0` page,
      standard header on every page after it
- [ ] Header leaves `dp-wrapper` open; the file's final `</div>` closes it
- [ ] `<!-- CANVAS-PAGE ... -->` marker present and complete
- [ ] `item_title` is unique course-wide and numbered `N.P | Title`
- [ ] `dp-wrapper` string count equals 2
- [ ] Tag balance clean
- [ ] No `<style>` or `<script>`
- [ ] Every hex in the USF palette or the documented exception list
- [ ] Pop-over trigger ids match content ids, both directions
- [ ] Informational images have real alt text; banners, textures and icons
      `alt=""`
- [ ] Headings are structure, not styling
- [ ] `box-sizing: border-box` on any `width: 100%` block with padding
- [ ] Wide tables in an `overflow-x: auto` wrapper with `min-width`
- [ ] Every `$IMS-CC-FILEBASE$/Resources/<name>` exists on disk

## Runtime

- [ ] `python3 tools/gates.py` exits 0
- [ ] `python3 tools/ovf.py` clean at 390, 768, 1200
- [ ] `python3 tools/audit_contrast.py` clean
- [ ] Visual pass at 1100px on every new component

## Before authoring a new module

- [ ] Count files per module prefix. A new module's `P0_Overview`,
      `P5_Wrap-Up-and-Tools` and `P6_Assignment-...` filenames are identical
      across modules and will overwrite the module currently at that number
- [ ] Check the new page titles against the live course. `N.0 | Module Overview`
      and `N.5 | Wrap Up and Tools to Take Away` already exist for whichever
      module holds that number, and push matches by title
- [ ] Confirm the displaced module has been renamed in Canvas and renumbered
      before merging the new rows into the manifests

## Provenance

- [ ] Every teaching claim traces to the source or to a recorded SME ruling
- [ ] Nothing imported from a framework the source does not teach
- [ ] Case-study material is clearly distinguishable from taught content
- [ ] If a builder generated this page, the change was made in the builder
