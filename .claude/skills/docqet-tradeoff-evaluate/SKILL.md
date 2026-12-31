---
name: docqet-tradeoff-evaluate
description: Help a person evaluate whether one of a repository's Docqet tradeoffs, something given up on purpose for something valued more, still stands. Find why it was chosen and what has changed since, weigh its benefit against its drawback now, and recommend keeping it, rewording it, reversing it or reopening it as a question. Once they've chosen, write what it became, in one change, and help plan the building it needs, but never build it. Use when someone asks whether a tradeoff is still worth it, questions a deliberate choice, wants to reverse one, or asks which tradeoffs to look at again. For a gap use docqet-gap-resolve, and for an open decision or a choice not made yet docqet-decision-make.
---

# Evaluating a tradeoff

A tradeoff says something better was given up, on purpose, for something
valued more. The question is whether that's still worth it. Often it is:
keeping it is a good result, and may change nothing.

Read the `docqet-docs-maintain` skill first, in the folder beside this one:

- [SKILL.md](../docqet-docs-maintain/SKILL.md), with its
  [Deciding with the guide](../docqet-docs-maintain/SKILL.md#deciding-with-the-guide).
- [resolving.md](../docqet-docs-maintain/resolving.md), **the steps to
  follow**, from picking one to finishing, and what only a person can decide.
  The sections below add what's particular to a tradeoff at steps 3, 4 and 6.
- [gaps-and-decisions.md](../docqet-docs-maintain/gaps-and-decisions.md), what
  the format holds for a tradeoff.

## Step 3: what's being asked

- **The question** is whether what it gives up is still worth what it gets.
- **Say why it was chosen**, from its `benefit`, its body and the commit that
  wrote it, and **what has changed since**: the levels of what it's on, who
  uses it, the code around it, and what it was chosen over.
- **Check each side against what's there now.** Is the benefit still real, and
  is anything still relying on it? Has the drawback grown, or is someone
  running into it? Say what shows it, and what you couldn't tell.
- **Check it's still a tradeoff**, with `docqet guide tradeoff --choosing`.

A tradeoff has no ratings and no risk, so never say how risky it is. Say who
bears its drawback.

## Step 4: its directions

- **Keep it**, as it is, or reworded where its benefit or drawback no longer
  reads true.
- **Reverse it**, as a gap to close, or a rule when doing otherwise has become
  a bug.
- **Question it**, as a decision in its place, when it isn't settled any more.
  Offer to answer it now, with
  [`docqet-decision-make`](../docqet-decision-make/SKILL.md)'s directions.

There's no "not yet": a tradeoff left alone is kept.

## Step 6: what to write and delete

- **Kept**: reword it if they asked to. Otherwise nothing changes.
- **Reversed**: delete its file and its `docqet:tradeoff` annotations, which
  `docqet show` lists, and write the gap or rule it became, a gap rated with
  `docqet guide gap impact`, `likelihood` and `reach`.
- **Questioned**: delete its file and its `docqet:tradeoff` annotations, and
  write the decision in its place, its body saying what the choice is now.
