---
name: docqet-project-adopt
description: Review an existing repository, or part of it, with read-only subagents, and propose what its software is for as Docqet docs (personas, problems, areas, features, capabilities, rules, concepts, gaps and tradeoffs, then optionally components and mechanisms), in batches a person confirms, writing only what they confirm. Use when bringing Docqet to a repository or part of one that has no docs yet, when asked to adopt Docqet, or to document what the software does and for whom. It can be scoped to a feature, an area, a capability, some paths, or the whole repository, and carried across sessions in a memory file.
---

# Adopting Docqet

You're bringing Docqet to software that's already built: reviewing its code,
tests and docs, proposing the intention they suggest, and writing down only
what a person confirms. You find and propose. They decide.

Read the `docqet-docs-maintain` skill first, in the folder beside this one: its
[SKILL.md](../docqet-docs-maintain/SKILL.md), with its
[Deciding with the guide](../docqet-docs-maintain/SKILL.md#deciding-with-the-guide), and
[placing.md](../docqet-docs-maintain/placing.md), the map of spaces and types.
Everything you propose has to pass `docqet guide`'s choosing, and is worded
as its writing says.

## What you can't decide

Intention read from code repeats what the code does, bugs included. So:

- **Nothing you infer is declared until a person confirms it.** Propose it,
  with where it came from, and write it once they say yes, or as they changed
  it.
- **Levels are theirs.** Propose each capability's level from what the
  repository shows, and say what that rests on. They give it.
- **Personas and problems are usually only theirs to say.** Propose them from
  what the README, docs or issues say about who uses the software and why.
  Never invent them from code, and never base a persona on a real person.
- **Code that looks wrong is a question, not a rule.** Ask about it. Don't
  propose a rule that would make a bug intended.

## 1. Before starting

1. Run `docqet` to check it's installed. If it isn't, ask the person to
   install it, and stop.
2. Find the project's `docqet.yaml`. If there isn't one, ask for the
   project's ID and name, and run `docqet init --id <id> --name "<name>"`. If
   the repository holds several pieces of software, ask which one, or whether
   each is a project of its own.

## 2. Resume or start

Look for **`docqet-adopt.md`** beside `docqet.yaml`. It's the memory of an
adoption in progress, described in [memory-file.md](memory-file.md).

If it's there, an adoption is under way, and the repository may have changed
since it was last worked on. Before anything else:

1. Read it: its scope, its batches, and what's still proposed or open.
2. Find where to look from: the commit it was last committed in,
   `git log -1 --format=%H -- docqet-adopt.md`, or, if it was never
   committed, the `reviewed-at` commit in its header.
3. See what changed since: `git log --oneline <commit>..HEAD`,
   `git diff --stat <commit>`, `git diff <commit> -- docqet/`, and
   `git diff <commit> -- docqet-adopt.md` for what a person changed in the
   file itself.
4. Bring the file up to date with it:
   - A proposal that's now a doc is **confirmed**. If the doc says something
     different, the doc wins: a person wrote it.
   - A doc someone wrote or changed by hand wins over any proposal it
     overlaps. Drop or rework the proposal.
   - A proposal whose evidence changed, code moved, deleted or rewritten, is
     checked again before it's shown.
   - New code in the scope is reviewed with the rest of what's left.
   - Edits the person made to the file are their answers. Take them as
     given.
5. Tell the person what changed and what you did with it, then carry on from
   the next open batch.

If it isn't there, start with the scope.

## 3. Scope

Take the scope from what the person asked for: a feature, an area, a
capability, one or more paths, or the whole repository. If they didn't say,
ask, and recommend starting with one feature they care about. A whole
repository is a lot to confirm, and a first feature shows them what Docqet
gives them.

Then ask whether they want a **memory file**, `docqet-adopt.md`, to carry
the work across sessions. Recommend it for the whole repository or anything
larger than one feature. Say that it's plain Markdown they can edit, that
Docqet never reads it as declared, and that committing it lets the next
session see what changed since. Without it, proposals live only in this
conversation, and what's unconfirmed when it ends is lost.

## 4. What's already there

- Run `docqet status` and `docqet list <kind>` for the kinds the scope could
  touch. Anything already declared is reused, never written a second time,
  and never re-proposed unless the code contradicts it, which is a question.
- In a product of several projects, check `--product` before proposing any
  product doc another project may already declare, and propose only what no
  other project declares. For a capability another project declares that
  this one builds part of, propose a contribution, and a gap where its part
  falls short of the capability's level, rather than a second declaration.
- Read the README, and any docs, decision records, wiki exports or issue
  templates in the repository. Note what they say about who it's for and why.
  If the project keeps intention somewhere outside the repository, ask the
  person what to bring in, and offer to leave a pointer there rather than
  keeping two copies.

## 5. Review with subagents

Reviewers are read-only subagents, each owning one part of the code or docs,
briefed with [reviewers.md](reviewers.md). Run independent ones at the same
time. If you can't run subagents, do the same reviews yourself, one after
another, writing down each one's result before the next.

**Map pass**, for the whole repository or a scope bigger than one feature:
one reviewer per top-level part of the code, and one for the existing docs,
README and issues. Each returns the map candidates in reviewers.md: areas,
features, personas, problems and rules from outside, with their evidence. Merge
them into one map that fits on a screen: areas, the features in each, who
they seem to serve. The person corrects it and picks what to go deeper on.
Skip this pass when the scope is one feature or a few paths.

**Deep pass**: one reviewer per chosen feature, or per part of the code when
a feature spreads across several. Each returns the full candidate list in
reviewers.md.

## 6. Merge and place

Reviewers see one part each, so their results overlap and disagree. Before
showing anything:

1. **Merge duplicates.** The same capability, rule or concept found in two
   parts of the code is one doc. Choose one ID, check it against what's
   declared, and keep the evidence from both.
2. **Place each candidate with the guide**: `docqet guide --choosing`, then the
   space and `docqet guide <type> --choosing` it leads to, the first yes
   deciding each time. Move what it says is in the wrong space or type, and
   drop what it says not to write. Keep each thing once: never a rule and a
   tradeoff for the same choice. Name each feature and capability as
   `docqet guide feature name` and `docqet guide capability name` say.
   Where you can't tell a question's answer from the code and docs, it's a
   question for the person, with the rest of the batch's.
3. **Rewrite leaks.** Problem docs never name the software. Product docs
   never name screens, endpoints, services, tables or anything else in the
   code, as `docqet guide problem-docs` and `product-docs` say. Rewrite the
   wording, and leave the code's names for annotations and technical docs.
4. **Turn disagreements into questions**: code that contradicts the docs,
   two parts of the code that behave differently, and every suspected bug.

## 7. Propose in batches

Show one batch at a time, in this order, since each builds on the last:

1. **Personas and problems**: who it's for, and what they need solved. Each
   persona comes with an `image`, chosen as `docqet guide persona image` says.
2. **Areas, features and capabilities**: each feature with the problems it
   solves and how, each capability with a proposed level, what that
   level rests on, and the personas who take its action. Each capability
   is one action, as `docqet guide capability --choosing` says: code that
   manages something usually holds several. Capabilities wanted but not
   started are drafts.
3. **Rules**, each with its kind, product or technical, its description, and
   its source when it's from outside, as `docqet guide rule --writing` says.
   Technical rules wait for the mechanisms and components that follow them. A rule nobody can give a reason for,
   when it needs one, is worth asking about.
4. **Concepts**: the business's words, and any that mean two things.
5. **Gaps and tradeoffs** people would notice, each a product doc of its own
   `on` the capabilities, features or areas it's about. Propose only what
   gets to "Every no" in `docqet guide gap --choosing` or
   `docqet guide tradeoff --choosing`: the scope you're adopting is the work,
   so what's in it counts. Rate each gap with `docqet guide gap impact`,
   `likelihood` and `reach`, and say what each rating rests on. One
   shortfall in several capabilities is one gap on all of them.

For each item, show its proposed ID, its wording as it would be written, and
its sources: `file:line`, a doc, an issue, or "you said". Number the items so
the person can answer in one message: "confirm 1 to 6, drop 7, 8 should
say…". Put the questions, suspected bugs among them, after the items, with
your recommendation for each. Don't stop at every item.

Keep batches small enough to read properly: a dozen items, not fifty.

## 8. Write the confirmed batch

1. Write each confirmed doc as [docs.md](../docqet-docs-maintain/docs.md) and the file for
   its space say, each field as `docqet guide <type> --writing` says, with the
   person's edits, where the project keeps docs of its type.
2. Add annotations on the code and tests that implement or verify what the
   batch declared, as `docqet guide annotation --choosing` and
   [annotations.md](../docqet-docs-maintain/annotations.md) say. Only where they're true.
3. Run `docqet check --changed` and fix what fails it. Advisory findings,
   such as a feature that solves no problem yet, are fine until a later
   batch answers them.
4. Run `docqet status` to show the person what Docqet now says.
5. Update the memory file, if there is one: each item's state, and
   `reviewed-at` set to `HEAD`.

Rejected items are recorded as rejected, so they aren't proposed again.
Questions left open that would change what's written are asked again before
the batch that needs them. Others become open decisions, each a doc of its
own `on` what its answer would change, with the person's agreement.

## 9. Technical docs, if they want them

Once the product batches are done, offer a last batch of technical docs. Only
where the code can't say something: a choice made on purpose, something that
would surprise whoever changes it, or a gap only someone working on the code
would notice. Most code needs none. Take each through
`docqet guide technical-docs` and the type's choosing it leads to.

- **Components** for the few big parts that run, such as a CLI, a server and
  a web app, and parts within them that need saying, each serving its
  capabilities.
- **Mechanisms** for what works across the whole project, such as deployment
  or authentication.
- **Archetypes** when a component first needs one.
- **Technical gaps and tradeoffs**, each a doc of its own `on` its components
  or mechanisms. Where a product gap from batch 5 has a technical cause, the
  cause isn't a second doc: propose `docqet:gap` on the code that causes it.

## 10. Finish

When the scope is done, or the person stops:

1. Follow the `docqet-docs-maintain` skill's [before you finish](../docqet-docs-maintain/SKILL.md#before-you-finish).
2. Report what was declared, what was rejected, the questions left open, and
   what's left in the scope.
3. With a memory file, leave it up to date. When nothing in it is proposed or
   open, offer to delete it.

Don't commit unless you're asked to.
