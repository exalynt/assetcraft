# The memory file

`docqet-adopt.md`, beside `docqet.yaml`, carries an adoption across
sessions: its scope, what's been proposed, and what the person said. It's
written only when the person wants one.

- **It isn't a Docqet doc.** It has no frontmatter, so `docqet` never reads
  it, and nothing in it is declared. Only the docs written from it are.
- **It never holds annotation text.** `docqet` reads annotations from every
  file that isn't a doc, this one included, so write where code implements or
  verifies something as `path:line` and the reference, never as `docqet:`
  followed by a verb.
- **It's the person's file too.** They can edit it between sessions: confirm
  or reject an item, change its wording, answer a question. Take their edits
  as answers.
- **Commit it, if the person agrees.** The next session reviews everything
  changed since the commit it was last in, so work done between sessions,
  docs written by hand, code changed, isn't lost or contradicted. Don't
  commit it yourself unless asked.
- **Delete it when it's done**, once nothing in it is proposed or open, and
  the person agrees. What was declared is in the docs, and git keeps the
  rest.

## Format

```markdown
# Adopting Docqet

- Scope: feature Reservations, and src/billing/
- Started: 2026-12-01
- Reviewed at: 3f2c1a9

Proposals made by an agent from the code, tests and docs. Nothing here is
declared until it's written as a Docqet doc. Edit freely: change an item's
state or wording, or answer a question under it.

## Map

- Areas: guest-stays (confirmed)
- Features: reservations (confirmed), front-desk (proposed), housekeeping (rejected: not this project's)

## 1. Personas and problems

1. confirmed: persona:front-desk-clerk, Maria, runs the front desk. From the README's "Who it's for".
2. proposed: problem:room-given-to-two-guests, "I can promise a room for a night it's already taken". From issue #42, and the support FAQ.
3. rejected: problem:slow-check-in. The person said it isn't a real pain.

## 2. Features and capabilities

4. question: capability:group-bookings, draft or prototype? `src/groups/` exists, behind a flag that's off.

## Questions

- `src/bookings/save.ts:88` lets a booking end before it starts. Bug, or meant?
```

- **The header** has the scope, the date it was started, and `Reviewed at`,
  the commit the file was last brought up to date at. That commit is where
  the next session looks from if the file was never committed.
- **Each batch** is a section, in the order they're proposed. Map candidates
  go in their own section first, when there's a map pass.
- **Each item** has a state, its reference, its wording, and its sources:
  - `proposed`: shown, or about to be, and not answered.
  - `confirmed`: the person said yes. Written as a doc once its batch is.
  - `rejected`: the person said no. Keep the reason, so it isn't proposed
    again.
  - `question`: waiting on an answer.
- **Number items across the whole file**, so they can be named in a reply.
