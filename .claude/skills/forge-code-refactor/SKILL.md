---
name: forge-code-refactor
description: Find what's worth refactoring in a path, a capability, or the current changes, judged by the project's own conventions and the stability level of what it touches, recommend it, then make the refactors the user picks without changing behavior, leaving them uncommitted. Better organization and simpler code, not new features, bug fixes, or hardening.
disable-model-invocation: true
---

# Refactor

The user's request is the input. It names a scope, and may name what to look
for, a refactor to make, or a stability level, for example "refactor
internal/billing", "refactor conversations: the handlers are doing too much",
"refactor my current changes", or "refactor: move the invoice queries into
the repository". The scope is files or folders, a capability, or the current
changes. If there's none, ask. For a whole repository, stop after the
recommendations in step 4, and the user can pick from them.

A refactor makes code better organized or simpler, and more like the rest of
the project, while it keeps doing exactly what it did. The best ones leave
less code. Finding nothing worth changing is a good result: say so, and don't
fill a list.

There are two phases. Steps 1–4 read and recommend, and change nothing. Steps
5–6 make only the refactors the user picked. Two requests go straight through:

- **A refactor the user named exactly**: do steps 1–3 for it, then make it
  without asking again. If they show it would change behavior or doesn't suit
  the level, say so and ask first.
- **"Refactor and apply"**: make the low-risk recommendations without asking,
  and list the rest for the user to pick from.

Work in the current checkout, on the current branch. Don't create a branch or
worktree, commit, push, or open a pull request. If the user wants the refactor
in a worktree or a pull request, `../forge-code-implement/SKILL.md` (from this
skill's directory) says how, and does the refactoring as this skill describes.

## 1. Find the level

The level decides what's worth refactoring and how much checking it calls for.
It never loosens the rule that behavior stays the same. Find it as forge's
`AGENTS.md` "Where intention lives" says:

- **With Docqet**: run `docqet touches` on the files in scope. It lists the
  capabilities they belong to, with each one's level, rules, gaps, tradeoffs,
  and open decisions. For a scope given as a capability, start from
  `docqet show capability:<id>` and find its code. Read the components and
  mechanisms it names, with `docqet show`. Then read what each level involved
  expects with `docqet rubric --level <level>`, including its overengineering
  examples. Maintainability, functionality, and compatibility matter most
  here.
- **Without Docqet**: use the level the user gave. If they gave none, ask only
  when the answer would change what you recommend. Otherwise go on without
  one, and keep to simplifying and to conventions the project already follows.

Code that several capabilities use is held to the highest level among them.
Code that belongs to no capability, such as tooling, has no level: judge it by
the project's conventions and its existing tests. Tell the user which levels
you found and where they came from.

## 2. Learn how the project does it

Read this before judging any code. For each topic, the first of these that
covers it decides:

1. **The project's own instructions and docs**, and with Docqet its recorded
   tradeoffs and decisions. Code a `docqet:tradeoff` comment marks is
   deliberate: leave it alone.
2. **The pattern most of the project's code follows.** Read code beyond the
   scope that does the same kind of thing, and count: "7 of 9 handlers map
   errors in one place, and these 2 don't". One other example isn't a pattern.
3. **Forge's conventions**, starting from the most specific skill installed
   for the code.

General advice on clean code, or your own preference, isn't on the list.

- When the code is split with no clear pattern, and nothing above it settles
  which is right, ask the user. Don't pick one and spread it.
- When the project as a whole does something differently from forge, follow the
  project. Mention it once at most, and don't recommend migrating.

Also run `git status --short`. Uncommitted changes already there aren't yours:
don't stash, revert, or commit them.

## 3. Find what's worth refactoring

Look for:

- **Simplification**: dead code, wrappers that add nothing, abstractions and
  options with a single use, needless nesting or indirection, and code that
  reimplements a helper, library, or component the project already has.
- **Organization**: code in the wrong layer or folder, a file or function
  doing several unrelated jobs, and shared code in one part's own folder.
- **Consistency**: names, error handling, or structure that departs from how
  the project does it.
- **Duplication**, when the copies are the same thing and have to change
  together. Code that only looks alike stays apart.

Prefer removing code to adding an abstraction. Before calling code dead, look
for what a search for its name misses: reflection, generated code, templates,
configuration, scripts, and for a library or a shared package, other
repositories.

Keep a finding only if it passes all of these:

- **It has a source from step 2**, or it plainly leaves less to understand.
- **The level calls for it.** With Docqet, name the outcome it serves, from
  what the level expects. Drop it if it serves none, or if it's like one of
  the level's overengineering examples. At a prototype that leaves very
  little: only complexity that's in the way now. At GA it rules out rewriting
  working code just to look cleaner.
- **It belongs to this level, not a later one.** Leave work a later level
  expects out of the list. At most, say in one line that it belongs to a
  promotion.
- **Behavior can stay the same, and you can show it did** (see "Keeping
  behavior the same").
- **It's worth the reviewer's time.** Leave out what a formatter or linter
  handles, and small matters of taste.

Bugs, security problems, and missing features aren't refactoring. Report them
separately, and don't fix them here. Report a security or privacy problem
first, whatever the level.

## 4. Recommend

Give a short list, the most worthwhile first:

```
Scope: <what was read>
Level: <each capability and its level, and where it came from>

1. <the refactor, in a few words>
   Where: <file:line, …>
   Problem: <what's wrong with it now>
   Why here: <the convention it breaks, with its source or the count of code
   that follows it, and the outcome of the level it serves>
   Change: <what moves, merges, or goes>
   Size and risk: <files touched; low, medium, or high, and why>
   Checked by: <existing tests, or how else>

Not refactoring
- <bugs and other problems found along the way>
```

Leave out empty sections. Low risk means the change stays inside one part of
the code, touches nothing callers outside the scope rely on, and existing
checks cover it or a tool proves it, such as a compiler does for a rename.

Say which ones you'd do, and which depend on each other. Then ask which to
make, and wait for the answer. Picking a refactor that moves existing code is
asking for that move.

## Keeping behavior the same

Behavior is anything someone or something outside the code can notice:

- public functions, types, and exports others import
- endpoints, requests, responses, status codes, and error messages
- commands, flags, output, and exit codes
- schemas, stored data, events, and configuration
- log messages, metrics, and traces something may search or alert on
- what people see and do in a UI, including with a keyboard or screen reader
- side effects, their order, transactions, and noticeable speed

This holds at every level, including those that allow breaking changes. If a
refactor is only worthwhile with a change to one of these, it isn't a
refactor: describe the change and suggest the `forge-code-implement` skill.

**Tests** follow the `forge-conventions-testing` skill, and how many there
should be follows the level:

- **Existing tests have to pass, whatever the level.** Unit and integration
  tests may follow code that moved or was renamed, but what they assert stays
  the same. If an assertion has to change, behavior changed. When a test only
  checks internals the refactor removes, say so and ask before changing or
  removing it.
- **Acceptance tests don't change.** Step definitions may follow the code as
  long as every scenario checks exactly what it did.
- **When a test the level expects is missing** and the refactor relies on it,
  propose adding it first, passing against the code as it is now. An
  acceptance test needs the user's explicit approval. Add tests only for what
  the refactor touches, not to fill the capability's other gaps.
- **When the level doesn't expect a test**, don't add one. Compare before and
  after another way: run the main path, or write a temporary check outside
  the project and delete it afterward.
- **When nothing would show that behavior held**, recommend against the
  refactor and say why.
- **Tests beyond what the level expects** still have to pass. You can mention
  them, but don't remove them as part of a refactor.

## 5. Make the changes

1. **Get a baseline.** Run the project's checks (lint, format, build, tests,
   as its instructions list them) before changing anything, and note what
   already fails. If a failure hides whether a refactor is safe, tell the user
   before going on. Record the "before" of any comparison you'll make by hand.
2. **Add the tests the user agreed to**, and see them pass on the old code.
3. **Make one refactor at a time**, and run the checks that cover it before
   starting the next. Update every caller in the same step, and leave no old
   copy, alias, or re-export behind unless something outside the repository
   needs it.
4. **If a check fails, the refactor is wrong**, not the test. Fix it, or undo
   your own edits for it by hand, without touching changes that were already
   there, and report it as not done.
5. **Stay with what was picked.** Put anything else you notice in the report.
   If a refactor turns out bigger or riskier than you described, stop and ask.

With Docqet, keep annotations with the code they describe when it moves, and
update docs that name what moved, as the `docqet-docs-maintain` skill says.
Rules, levels, and gaps don't change in a refactor. If it resolves a gap that's
written down, say so and let the user confirm before updating it.

## 6. Check and report

Run all the project's checks again and compare them with the baseline. Then
read your whole diff once, looking only for these, and fix what you find:

- behavior that changed, going through the list above
- anything the level doesn't call for, such as a new layer, option, or
  single-use interface
- code left behind that nothing uses now
- tests whose assertions changed

This takes the place of a stability review, so don't run one unless the user
asks. With Docqet, also finish the way the `docqet-docs-maintain` skill's
"Before you finish" describes.

Leave the changes uncommitted. Report:

- each refactor made, and what's simpler now
- how you know behavior held, and plainly what you couldn't check
- the checks, including what already failed before you started
- what was picked but not done, and why
- bugs and other problems found along the way, not fixed

The user can follow up with the `forge-git-commit` skill, which keeps moves and
renames in their own commits, or the `forge-git-pr` skill from a branch other
than the default.
