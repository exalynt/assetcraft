---
name: docqet-gap-resolve
description: Help a person settle what to do about one of a repository's Docqet gaps, something that falls short of what's intended. Check it's really a gap, say what closing it would take and what leaving it costs, compare the ways to close it with accepting it as a tradeoff, narrowing it or leaving it for now, and recommend one. Once they've chosen, write what it became, in one change, and help plan the building it needs, but never build it. Use when someone asks how to close a gap, whether to close or accept it, whether it's still a gap, or which gap to take on next. For a tradeoff use docqet-tradeoff-evaluate, and for an open decision docqet-decision-make.
---

# Resolving a gap

A gap says something falls short, and is meant to be closed. The question is
what to do about it: close it, and how, or not to.

Read the `docqet-docs-maintain` skill first, in the folder beside this one:

- [SKILL.md](../docqet-docs-maintain/SKILL.md), with its
  [Deciding with the guide](../docqet-docs-maintain/SKILL.md#deciding-with-the-guide).
- [resolving.md](../docqet-docs-maintain/resolving.md), **the steps to
  follow**, from picking one to finishing, and what only a person can decide.
  The sections below add what's particular to a gap at steps 3, 4 and 6.
- [gaps-and-decisions.md](../docqet-docs-maintain/gaps-and-decisions.md), what
  the format holds for a gap.

## Step 3: what's being asked

- **The question** is what closing it would take, or whether it should be
  closed at all.
- **Say what leaving it open keeps costing**: its risk, which `docqet show`
  gives, and who it reaches.
- **Check it's still a gap**, with `docqet guide gap --choosing`. The code may
  have closed it since, it may be a bug to fix, it may be only what the
  capability's level says, or nobody may know what the software should do.

## Step 4: its directions

- **Close it**: one direction for each approach that differs in what it
  rules out or what it costs. It writes only what the approach settles that
  the code can't say, such as a mechanism, or a rule when what it means for
  people got sharper. The gap itself goes once the code is built.
- **Accept it**, as a tradeoff with its benefit and drawback.
- **Narrow it** to the part that's really meant to be closed, with the rest
  accepted or dropped.
- **Not a gap**: already closed, a bug to fix, or only what its level says,
  and deleted.
- **A question, not a gap**: nobody knows what it should do, so it becomes a
  decision, and the gap is deleted. Offer to answer it now, with
  [`docqet-decision-make`](../docqet-decision-make/SKILL.md)'s directions.
- **Not yet**.

## Step 6: what to write and delete

- **To close by building**: keep it until the code is built, and whoever
  builds it deletes it then. Reword it if it was narrowed, and re-rate it
  with `docqet guide gap impact`, `likelihood` and `reach` if its ratings no
  longer fit.
- **Accepted, or not a gap**: delete its file and its `docqet:gap`
  annotations, which `docqet show` lists. An accepted one becomes a tradeoff,
  with `docqet:tradeoff` where the gap's annotations were.
- **A question**: delete its file and its `docqet:gap` annotations, and write
  the decision in its place.
