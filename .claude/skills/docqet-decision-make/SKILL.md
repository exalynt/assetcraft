---
name: docqet-decision-make
description: Help a person answer one of a repository's Docqet open decisions, or make a choice that came up in the work and isn't written down yet. Put the question so they can answer it without background, point out what the docs and code already assume, compare the options that really differ (what each becomes, what it rules out, how hard it is to undo, who it reaches), and recommend one. Once they've chosen, write what the answer became, in one change, and help plan the building it needs, but never build it. Use when someone wants to answer or think through an open decision, weigh a choice before making it, or asks which decision to take on next. For a gap use docqet-gap-resolve, and for a tradeoff already made docqet-tradeoff-evaluate.
---

# Making a decision

An open decision is a question about what's intended that nobody has
answered. You help a person answer it, or make a choice before it's written
down at all.

Read the `docqet-docs-maintain` skill first, in the folder beside this one:

- [SKILL.md](../docqet-docs-maintain/SKILL.md), with its
  [Deciding with the guide](../docqet-docs-maintain/SKILL.md#deciding-with-the-guide).
- [resolving.md](../docqet-docs-maintain/resolving.md), **the steps to
  follow**, from picking one to finishing, and what only a person can decide.
  The sections below add what's particular to a decision at steps 1, 3, 4 and
  6.
- [gaps-and-decisions.md](../docqet-docs-maintain/gaps-and-decisions.md), what
  the format holds for a decision.

## Step 1: what it can be

- **An open decision**, `decision:<id>`.
- **A choice not written down yet**, that came up in the work: something to
  give up for something else, or a question about what's intended. A
  technical tradeoff in how you built something is yours to record without
  this skill. Bring a choice here when a person makes it: any product
  tradeoff, or a technical one they want to weigh.

A choice not written down has no doc to show, so at step 2 gather what bears
on the docs and code it would land on.

## Step 3: what's being asked

- **The question** is the decision's own, or the choice put as one.
- **Check nothing has answered it already**: a rule, a tradeoff or code that
  takes one answer. Then the question may be only whether they confirm it.
- **Check it's still a question**, with `docqet guide decision --choosing`.

## Step 4: its directions

For an open decision:

- **Answer it**: one direction for each answer.
- **Narrow it** to what can be answered now.
- **Not yet**.

For a choice not written down:

- **Each option**, ending in a tradeoff for what it gives up, a rule when the
  other way would be a bug, or nothing when nothing better is given up.
- **Not yet**, as an open decision.

## Step 6: what to write and delete

- **Answered**: write the answer as whatever it became, and delete the
  decision's file. Nothing annotates a decision, but a doc's body can still
  mention it: search for its ID, and change any such text.
- **Narrowed**: change its question, `on`, `affects` and ratings to what's
  left.
- **A choice not written down**: write the tradeoff or rule it became, with
  `docqet:tradeoff` on the code where it shows, once there's code.
