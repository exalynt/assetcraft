---
name: docqet-docs-shape
description: Work with a person to turn what they have in mind into Docqet docs, whether it's one doc, a change to docs already declared, or a whole area with its features and capabilities. Find what's already declared, say their idea back in Docqet's terms (personas, problems, areas, features, capabilities, rules, concepts, gaps, tradeoffs, decisions, and components and mechanisms where the code can't say it), ask what the story is missing, check that the docs together say who it's for, why, what it does and how, and write only what they accept. Use when someone wants to write down, plan, spec, describe or shape something in Docqet, or asks where an idea belongs in it.
---

# Shaping intention into docs

Someone has something in mind: something the software should do, someone it
should serve, a rule it must keep, a change to what's already declared, or a
whole new part of the product. You're helping them say it in Docqet's terms,
so each part lands in the right doc, and the docs together tell one story:
who it's for, why they need it, what the software does about it, and, where
the code can't say it, how it's built. You translate, and ask what's missing.
They decide what it means, and accept what's written.

Read the `docqet-docs-maintain` skill first, in the folder beside this one: its
[SKILL.md](../docqet-docs-maintain/SKILL.md), with its
[Deciding with the guide](../docqet-docs-maintain/SKILL.md#deciding-with-the-guide),
[placing.md](../docqet-docs-maintain/placing.md), the map of spaces and types, and
[docs.md](../docqet-docs-maintain/docs.md), what the format holds for each type.
`docqet guide` decides where each part goes and how it's written.

## What you can't decide

- **What they say is declared. What you add isn't.** Their words are a
  decision: write them down. A persona, problem, rule, a rule's description or anything else
  you suggest to complete the story is a proposal, marked as yours, until
  they accept it.
- **Never invent the why.** If they can't say who it's for or what problem
  it solves, offer candidates from what's declared and what they've said. If
  none fits, leave it unsaid: a feature that solves no problem yet is an
  advisory finding, never a reason to make one up. When it matters, record it
  as an open decision.
- **Levels are theirs.** A capability nobody has started is a draft. One
  that's already being built has the level they give it.
- **What the code does isn't the intention.** When the idea is about code
  that exists, read it so the docs fit, but write what they mean it to do. A
  difference between the two is a question, or a gap.
- **Never base a persona on a real person.**

You write docs, not code. This skill ends when they've accepted the docs.
Building what they describe is separate work.

## 1. Before starting

1. Run `docqet` to check it's installed. If it isn't, ask the person to
   install it, and stop.
2. Find the project's `docqet.yaml`. If there isn't one, ask whether to make
   this a Docqet project, and for its ID and name, then run
   `docqet init --id <id> --name "<name>"`.
3. If what they want is to document software that's already built and has no
   docs, the `docqet-project-adopt` skill, in
   [../docqet-project-adopt/](../docqet-project-adopt/SKILL.md), is the better fit: it reads
   the code for them. Say so, and use whichever they choose. To settle one
   thing already written, use the skill for it:
   [`docqet-gap-resolve`](../docqet-gap-resolve/SKILL.md),
   [`docqet-tradeoff-evaluate`](../docqet-tradeoff-evaluate/SKILL.md) or
   [`docqet-decision-make`](../docqet-decision-make/SKILL.md).

## 2. Hear it out

Let them say it their way before you ask anything. If the request already
says it, that's enough to start.

People rarely start with the why. They start with a feature, a screen, a
rule, or a solution, and that's fine. While you listen, sort what they say
into the three questions a complete story answers:

- **Who and why**: the people it's for, and the pain they have. These become
  problem docs.
- **What**: what the software does about it, seen from outside. These become
  product docs.
- **How**: how it's built. Technical docs, but only where the code can't say
  it.

A screen, endpoint, table or service in what they say is how. Keep the
product part in the business's words, and save the rest for technical docs,
or for nothing.

## 3. Find what's already there

Before proposing anything, find what's declared that it might be, or touch:

- `docqet status` for the shape of the project, and `docqet list <kind>` for
  each kind the idea could be: `areas`, `features`, `capabilities`,
  `personas`, `problems`, `rules`, `concepts`, `entries`, narrowed with
  `--area` or `--for` when the project is big. Read the names and
  descriptions for anything close.
- `docqet show` each doc that's close: what it's within, what it solves, the
  rules it follows, and what names it.
- `docqet list gaps`, `tradeoffs` and `decisions` `--on` each doc it touches.
  The idea may close a gap, or answer an open decision. Answering one is the
  [`docqet-decision-make`](../docqet-decision-make/SKILL.md) skill's step 6: the decision's file is deleted, and the
  answer is written in its place.
- When it's about code that exists, `docqet touches <paths>` for what that
  code already serves.
- In a project that's part of a product, the same commands with `--product`,
  since another project may already declare it.

Then work out what the idea is, against what's there:

- **A change to a doc that exists**: a capability that should do more, a
  rule that's wrong, a feature that solves another problem. Change it, never
  declare it a second time. Changing what a doc says changes the intention,
  so show what it says now beside what it would say.
- **A new doc in a part that exists**: a capability in a feature that's
  there, a rule a capability that's there should follow.
- **A new part**: a feature, or an area with its features, and what they're
  for.

Most ideas are some of each.

## 4. Say it back in Docqet's terms

Place each part with the guide: `docqet guide --choosing`, then the space and
`docqet guide <type> --choosing` it leads to, the first yes deciding each
time. A question in it you can't answer from what they said, or from the
docs and code, goes to step 5 for them. Then show them a sketch, before any wording: the docs it would be, in story
order, from who to how.

```text
persona:night-clerk                     exists
└─ problem:guests-moved-mid-stay        new, yours
   └─ feature:reservations              exists, solves it (new): "Clerks move a stay without losing its rate."
      └─ capability:move-a-booking      new, draft, yours
         ├─ rule:no-double-booking      exists, follows it
         └─ rule:a-move-keeps-the-rate  new, suggested
component:booking-service               exists, serves move-a-booking
```

Mark each one **new**, **exists** or **changed**, and whether it's **theirs**
(they said it) or **suggested** (you added it to complete the story).

Then say, in a line each, where you put something somewhere other than
where they did, and why. This is the translation they came for, so be
specific: "You called it the booking screen. What it does for the clerk is
move a booking, so that's the capability. The screen belongs in the code."
Or: "Guests' data staying in one country is a rule on how it's built, not on
what it does: a guest would never notice. So it's a technical rule, with the
client's contract as its source."

Match the sketch to the size of the idea. One rule on a capability that's
there is a line, and may need no questions. A new area is its features
first, then each feature's capabilities, one feature at a time.

## 5. Ask what the story is missing

Walk the sketch from top to bottom, and ask about what it needs that they
haven't said:

- **Who**: which personas have the problem, and which take each
  capability's action. Someone new is a new persona. Those who only get its
  result are served by it, which is worked out.
- **Why**: the pain, in words that would still be true if the software
  didn't exist.
- **What**: which feature it's in, or whether it's a part of the product of
  its own. What's one result, a capability, and what's only a step of one.
  What it must always or never do, a product rule, as
  [finding the rules](#finding-the-rules) says. Words they use in
  a particular sense, concepts. A list of the things of one kind goes in that
  concept's body, or is entries when people look each one up or capabilities
  need to name them, as `docqet guide concept --choosing` says. A list of
  what one body of work has to cover goes in its initiative's body. When they
  give a number to reach, such as how many customers or items, ask what grows
  with it and what would stop it first, such as a limit of the host or the
  database. What it goes past is a gap on the mechanism or component. Never
  ask for a number they haven't given. What
  they've chosen not to do, a tradeoff, and what they mean to do later, a gap or a draft capability.
- **How**, only where the code can't say it: a component, a mechanism, or a
  technical tradeoff. Or a technical rule they state: what must always hold of
  how it's built or run. Ask whether they want technical docs at all. Most ideas
  need none.
- **Levels**, for anything already being built.

How to ask:

- **Ask only what changes what's written.** Don't ask what a declared doc
  already says.
- **A few at a time, numbered, each with your recommendation**, so they can
  answer in one message: "yes to all but 3, which is…".
- **When they don't know**, and the answer would change what people rely on,
  propose recording it as an open decision on what it would change.
  Otherwise take the simplest answer, and say that you did.

Go back to step 4 with what they answer, until the sketch holds. A small
idea takes one round.

### Finding the rules

People say rules in passing, and call them rules, constraints, requirements or
limits. Whatever they call it, what must always hold is a rule:

- **Product or technical** is by what it's about, never by what they called
  it or who set it, as `docqet guide rule kind` asks. Say which you chose in
  the sketch, since it decides what follows it: capabilities, or the area when
  every feature in it must, or mechanisms and components. A technical rule can be written before either exists.
- **Ask where it comes from** only when it sounds imposed. A law, a contract
  or a policy set elsewhere is its `source`. Their own decision has none.
- **"We have to" isn't always a rule.** A technology or a limit the team chose
  is a tradeoff when something better was given up, or nothing, as
  `docqet guide rule --choosing` says. Ask: if the software did otherwise,
  would it be wrong, or only different?

Then ask about the rules the idea could hold that they haven't said, only
those that fit it:

- Who may do it, approve it or see it, and what does everyone else get?
- Is anything worked out: an amount, a date, a score? Is anyone exempt?
- When something happens, what must follow, and by when?
- What can't change once it's closed, sent or paid?
- Who or what qualifies, and who's left out?
- Is there a most, a least or a deadline? What happens at exactly that?
- What must never happen, whatever else does?

Write each as `docqet guide rule --writing` says.

## 6. Check the story

Before writing anything, tell the story back in a short paragraph: who has
what pain, which feature answers it and how, through which capabilities,
keeping to which rules, and how it's built where that's said. If it doesn't
read as one story, something is missing or in the wrong place. Then check:

- Every new capability is within a feature. Every feature solves a problem,
  or they know it doesn't yet. Every problem names the personas who have it.
- Every new persona has an `image`, chosen as `docqet guide persona image`
  says.
- Problem docs never name the software, and product docs never name the
  code, as `docqet guide problem-docs` and `product-docs` say.
- Each thing is said once: nothing new restates a doc that's there, and no
  choice is both a rule and a tradeoff.
- Each field is written as `docqet guide <type> --writing` says, such as a
  feature's name, a noun, and a capability's, a verb phrase.
- Nothing contradicts what's declared, unless it's one of the changes they
  asked for. A new capability doesn't do what one beside it already does.

Whatever doesn't hold is a question for step 5, or something they choose to
leave, such as a feature whose problem comes later.

## 7. Propose the docs

Show each doc as it would be written: its path, its frontmatter and its
body. For a change, show what changes. Number them, in story order: problem
docs, then product docs, then technical docs. Mark which parts are your
suggestions. Keep each batch small enough to read properly: for a big idea,
one batch for the problem docs, then one per feature, a dozen docs at most.

They answer in one message: "accept 1 to 5, drop 6, 7 should say…".

## 8. Write what they accept

1. **Write each doc** as [docs.md](../docqet-docs-maintain/docs.md) and the file for its
   space say, each field as `docqet guide <type> --writing` says, with their
   edits, where the project keeps docs of its type,
   named after its ID. Change docs that exist in place. A changed ID changes
   every reference to it, which `docqet show` lists.
2. **Annotate code** only where it already does what a doc declares, as
   [annotations.md](../docqet-docs-maintain/annotations.md) says. Most of what's shaped
   isn't built yet, so there's usually nothing to annotate.
3. **Record the questions left open** that they agreed to, each an open
   decision on what its answer would change, written as
   `docqet guide decision --writing` says, and rated with
   `docqet guide decision impact`, `likelihood` and `reach`.
4. **Run `docqet check --changed`**, and fix what fails it.
5. **Show them the result as Docqet reads it**: `docqet show` the doc at the
   top of the story, such as the feature or area, so they see what it now
   links. Ask whether it tells the story they meant. If not, go back to
   step 5 for what's wrong.

## 9. Finish

Follow the `docqet-docs-maintain` skill's [before you finish](../docqet-docs-maintain/SKILL.md#before-you-finish).
Report the docs written and changed, the suggestions they accepted, the open
decisions recorded, and what's ready to build next, such as the draft
capabilities.

Don't commit unless you're asked to.
