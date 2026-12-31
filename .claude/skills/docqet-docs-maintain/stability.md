# Stability

Every capability that's been started is at one of four levels. The level says
how much people can depend on it right now, not how good it is.

| Level     | Value       | How stable  | What it means                                                                                             |
| --------- | ----------- | ----------- | --------------------------------------------------------------------------------------------------------- |
| Draft     | `draft`     | Not started | Declared, with no work started. Not a level: nothing is expected of it.                                   |
| Prototype | `prototype` | Exploring   | Explores an idea so we can choose a direction. Data may be fake. May change completely or be thrown away. |
| Alpha     | `alpha`     | Developing  | Works, but still taking shape. Frequent breaking changes and bugs.                                        |
| Beta      | `beta`      | Refining    | Settled enough for real use. Occasional breaking changes and bugs; breaking changes announced ahead when we can. |
| GA        | `ga`        | Stable      | Keeps working as it does today. Breaking changes are rare, announced, and come with time to move over.    |

## Finding the level

1. **The user's word** wins. If it differs from the capability's `stability`,
   say so, and offer to update the doc.
2. **The capability's `stability`**, in the project the change is in, as
   `docqet touches` or `docqet show` reports it.
3. **Otherwise, infer it** from what the repository shows, tell the user the
   level and what it rests on, and offer to record it. Don't write an inferred
   level as declared.

A part several capabilities share, such as a table, an endpoint or a
component, holds to the strictest of their levels.

## What a change may break

- **Draft, Prototype, Alpha**: no compatibility promise. Take the quickest
  path, such as editing a migration and resetting the data.
- **Beta**: non-breaking, unless the user says otherwise.
- **GA**: non-breaking only. A breaking change is a new capability or version
  with its own level, while the current one keeps working. Ask before planning
  one.

A breaking change makes existing users, clients, data or deployments fail or
behave differently unless they change something: removing or renaming
something they use, changing a type or meaning, tightening validation,
reworking a workflow they've learned, or editing a migration that's already
run.

## The rubric

`docqet rubric` describes what each level generally expects, in ten
qualities, each a question someone asks before depending on the work.
`--level beta` shows what one level expects, with its examples, and
`<outcome ID>` one outcome with its own. It's part of the format, built into `docqet`, and the same
for every project.
Each level includes the outcomes below it, unless an outcome's `until` names
the last level it applies to. Each outcome is referred to as
`outcome:<quality>/<level>/<id>`, such as `outcome:reliability/beta/data-kept`.
`docqet show` reads one like a doc, with the capabilities whose level expects
it, where it stands for each, and what affects or meets it, and
`docqet list outcomes --stability beta` lists those a level expects.

- **It's a guideline, not a gate.** Work can be called a level, GA included,
  with outcomes unmet. What's unmet is a gap that affects the outcome, or a
  tradeoff if it's unmet on purpose. Whether to meet one at all, when nobody
  has decided, is an open decision that affects it.
- **An outcome that applies is met unless a gap or open decision affects
  it.** Then it's unmet, and its share comes off what the capability
  earns. One a tradeoff affects falls short by choice, and counts as met.
  An outcome that doesn't apply, such as accessibility for an API with no
  screens, counts as met.
- **A mechanism or component that meets an outcome** says so in `meets`. Its
  annotations are the evidence.
- **Judgment wins over wording.** What an outcome takes, and whether it
  applies, depends on the software and who relies on it.
- **An outcome's expectation is what it expects.** Its name is a short label
  for lists. Judge the work against the expectation, the sentence under the
  name.
- **The level is a ceiling as well as a floor.** Each outcome's
  `overengineering` examples show work that's likely too much at that level.
  Don't build ahead of the level without a concrete reason, such as the
  user's request, the project's own rules, or a security need. Tests are
  the common case: a rule that only Prototype capabilities follow gets no
  test yet, however well it would suit one.

## Promoting a capability

Only when a person tells you to. How the work toward the new level is
planned, reviewed and approved is the project's own way of working. What
Docqet needs:

1. **The capability, its current level and the target, confirmed.** A skip,
   such as Prototype to Beta, covers each level in between.
2. **What the target expects.** `docqet rubric --for capability:<id> --to
   <level>` lists what the target expects that the current level doesn't,
   and for each outcome the gaps, tradeoffs and decisions that affect it and
   the mechanisms and components that meet it, on the capability and on what
   it relies on. Each outcome nothing affects counts as met once the level
   changes, so check it against the code, or by running it where the code
   can't show it, such as how fast it is. Tell the person which ones nobody
   checked before the level changes. One a gap or decision affects
   stays unmet at the target.
3. **What's left unmet, written down.** Each outcome the target expects that
   the work doesn't meet is a gap, a tradeoff if it's unmet on purpose, or a
   decision. Which, and whether to meet it instead, is the person's call.
   Write it as `docqet guide <type> --writing` says.
4. **`stability` changed last**, once the docs say what's true at the target.

Moving down is fine before GA. A level never changes as a side effect of
other work.

## Where an app shows its levels

Some apps tell the people using them how stable each part is. Most don't, and
nothing here asks for it: add it only when a person wants it. Where one does:

- **When a level changes, up or down**, find where the app says it. Search its
  code for the capability's ID, and for the level's name beside what the app
  calls it. A level written by hand changes in the same change. One read from
  Docqet follows by itself, once the app is next built or deployed, so say in
  your report when that's another repository's app.
- **When you add a part with a level of its own**, mark it the way the app marks
  the others, naming its capability rather than its level where the app can.
