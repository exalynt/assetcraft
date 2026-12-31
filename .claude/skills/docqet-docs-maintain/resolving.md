# Resolving a gap, tradeoff or decision

A gap, a tradeoff and an open decision each say "except here": something
falls short, something was given up, or something hasn't been answered.
Resolving one is choosing what becomes of it. You're helping a person
choose: you gather what bears on it, lay out where they could go and what
each way would change, and recommend one. They choose. You write what the
choice became in the docs, and when it needs building, you can help plan
that work. You don't do it.

Three skills do this, one for each, and all follow the steps below:

| Skill | For |
| --- | --- |
| [`docqet-gap-resolve`](../docqet-gap-resolve/SKILL.md) | A gap: whether to close it, how, or not to |
| [`docqet-tradeoff-evaluate`](../docqet-tradeoff-evaluate/SKILL.md) | A tradeoff: whether it still stands |
| [`docqet-decision-make`](../docqet-decision-make/SKILL.md) | An open decision, or a choice not written down yet: its answer |

This file has what they share. Each skill adds what's particular to its
type: what it asks, its directions, and what to write and delete.

**An item often turns out to be another type.** A gap nobody has settled is a
question, and a tradeoff that no longer stands can be a gap. Don't stop or
start again: carry on with these steps, taking the directions and the
writing for what it really is from that type's skill.

## What you can't decide

- **The choice is theirs.** Your recommendation is a proposal. Nothing is
  written until they choose. A decision you answered yourself is still open,
  and a gap you accepted yourself is still a gap.
- **So is the wording you write for them.** A new rule's kind and
  description, a tradeoff's `benefit` and `drawback`, a capability's name:
  show it as it would be written, and write it once they confirm it or change
  it.
- **What the code does isn't the answer.** The docs or code often lean one
  way already, sometimes because someone assumed the answer without saying
  so. Point it out, and let them confirm it or not.
- **Levels stay as they are**, unless they say otherwise. A choice can
  change what a capability does without changing its level.
- **You stop before building.** When the direction they choose needs code,
  you can help plan it, as step 7 says, but building it is separate work,
  done the project's own way. A gap stays open until the code closes it.

## 1. Pick what to resolve

If they named one, take it. Otherwise choose one as
[Choosing what to take on](SKILL.md#choosing-what-to-take-on) says, narrowed
to the type they asked about, if they said. Take one at a time.

## 2. Gather what bears on it

- **The item itself**: `docqet show <reference>`, for what it's `on` and
  `affects`, a gap's or decision's ratings and what its risk counts on, a
  tradeoff's `benefit` and `drawback`, the `docqet:gap` or `docqet:tradeoff`
  annotations that mark it in the code, and what names it. Read its body
  too.
- **What it's on and what it affects**: `docqet show` each. For a capability,
  its level, rules, and its other gaps, tradeoffs and decisions.
  For an outcome or a rule, the capabilities it's expected of.
- **What's next to it**: `docqet list gaps --on <reference>`, and the same
  for `tradeoffs` and `decisions`, for each doc it's on. Another may be the
  same shortfall, choice or question. A gap and a decision about the same
  thing are one doc too many: settle which it is first, with
  `docqet guide gap --choosing` and `docqet guide decision --choosing`. A
  tradeoff may already assume an answer.
- **The code**: the evidence `docqet show` lists for what it's on, the code
  its annotations mark, and the code where the choice would land.
- **Why it was written**: `git log --format='%h %ad %s' -- <its file>`, and
  that commit's diff, for what the work was when it came up.
- **The rest of the product**, in a project that's part of one: the same
  commands with `--product`, since another project may declare what it's on,
  or have resolved something like it.

Keep this read-only. If a lot needs reading, read-only subagents can gather
it in parallel. Otherwise read it yourself.

## 3. Say what's being asked

Before any options, tell them:

- **The question**, in a sentence they can answer without your context. The
  skill says what it is for each type.
- **What's already assumed**: the docs and code that lean one way, each with
  its reference, and which way. When something written already takes an
  answer, such as a tradeoff whose benefit rests on it, resolving may just
  be confirming that.
- **Whether it's what it says it is.** Take it through
  `docqet guide <type> --choosing` again, such as `docqet guide gap --choosing`.
  When a yes leads elsewhere, or says not to write it, say so: that's a
  direction of its own. A question you can't answer from the docs and code
  is one to put to them.
- **Whether it's really one.** A gap may be two shortfalls, a tradeoff two
  choices, a decision two questions. A gap that's really an unsettled
  question is a gap and a decision. If so, say so, and propose splitting it.

## 4. Lay out the directions

Give two to four directions that really differ, each said as the person
would say their choice. Never add a direction just to be knocked down. The
skill lists what they can be for each type. The type's
`docqet guide <type> --revisiting` lists what it can become, and what to
delete and write when it does.

Offer "not yet" only when it's real, and say what leaving it keeps costing:
a gap's or rated decision's risk, and the maturity its unmet outcomes cost.
Its step, in `docqet status --for` the doc it's on, says how much readiness
that is.

For each direction, under the same headings so they can be compared:

- **What it becomes**: each doc it would write, change or delete, by type
  and proposed ID, on the item's side. A product one becomes product rules,
  capabilities, concepts, or product gaps or tradeoffs. A
  technical one becomes technical rules, mechanisms, components, or technical
  gaps or tradeoffs. Some choices, such as "no", become nothing.
- **What happens to what it touches**: each outcome or rule it
  affects: met again, left open, or now short.
- **What it means for the code**: nothing, a small change, or work to build,
  and whether the levels of the capabilities it's on allow that change, as
  [stability.md](stability.md) says.
- **What it rules out, and how hard it is to undo**: a doc is easy to
  delete. Data, formats and anything other teams or projects build on are
  not.
- **Who it reaches**: the personas it's for, and the other projects of the
  product.
- **What it opens**: new questions it would raise, and new gaps it would
  leave. Count each against the direction, and only those that get to
  "Every no" in `docqet guide gap --choosing` or `decision --choosing`: what's
  left of a gap that's closed in part is the same gap, narrowed, not
  a new one. A question it opens becomes a decision of its own, and isn't
  answered here.

Then recommend one, and say why, from what the repository shows. When torn,
recommend the one that's cheapest to undo.

Keep each direction short. Then ask, in one message, which direction they
choose, and whether the wording of anything new is right.

## 5. Take their choice

- **They chose a direction**: write it, as in step 6.
- **They chose something you didn't offer**: work out what it would change,
  as in step 4, and say so before writing it.
- **They chose for part of it**: write that part, and narrow the item to
  what's left: its question or description, `on`, `affects` and ratings.
- **They need time**: leave it. If the conversation sharpened it or found
  its options, offer to carry them: a decision's question and body, or a gap's
  or tradeoff's description and body. A gap or tradeoff that's turned out
  to be a question becomes that decision, and is deleted: never both.

## 6. Write what it became

In one change:

1. **Write what it became.** Take the choice through the guide's choosing
   from the top, `docqet guide --choosing`, as
   `docqet guide <type> --revisiting` says, and write each new doc as
   [docs.md](docs.md) and the file for its space say, each field as
   `docqet guide <type> --writing` says. Check what's already on the same
   docs first: each thing is said once.
2. **Change or delete the item**, as the skill says for the choice.
3. **Annotate code that already holds to it**, such as
   `docqet:implements rule:<id>`, where it's true, as
   [annotations.md](annotations.md) says. Code the choice needs that nobody
   has built yet is a gap, or the gap that's already there.
4. **Record the questions it opened**, with their agreement, each a decision
   of its own, rated with `docqet guide decision impact`, `likelihood` and
   `reach`.
5. **Run `docqet check --changed`**, and fix what fails it.

## 7. Help plan the building, if they ask

When the direction needs code, they may want help planning it. Give the
plan in the conversation, never in Docqet, which doesn't record order or
timing, and a gap never says how it's closed:

- **What changes**, step by step, and which code and components each step
  touches, from `docqet touches`.
- **What the level asks of the work**: the capabilities' levels, and what
  `docqet rubric` lists at them, so the plan neither falls short of a level
  nor builds past it.
- **What the build changes in Docqet**: the gap and its `docqet:gap`
  annotations deleted, the `docqet:implements` and `docqet:verifies`
  annotations it adds, and the outcomes it meets again.

If the project has its own way of planning or building, such as a skill for
implementing a change, name it, and plan in its terms. Then stop: building
it is separate work.

## 8. Finish

Follow [before you finish](SKILL.md#before-you-finish). Report what was
chosen and what it became, what's left to build, the gaps, tradeoffs and
decisions it opened or changed, with the ratings you gave, and what's still
waiting on someone.

Don't commit unless you're asked to.
