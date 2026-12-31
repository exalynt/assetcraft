---
name: forge-stability-review
description: Read-only review of a capability's work against its stability level (prototype, alpha, beta, ga) in a repository that has Docqet, flagging both what the level expects that's missing and premature engineering beyond it. Use to review a capability, a diff, or a promotion against a level, or, after fixes, to verify that an earlier review's findings are resolved. Can run inline or in a subagent.
---

# Stability Review

A stability level is both a quality expectation and an engineering investment
ceiling. Every review asks two questions with equal weight:

1. Does the work meet what the level expects? (Under-engineering.)
2. Does the work stay within what the level justifies? (Over-engineering.)

## Needs Docqet

What a level expects comes from Docqet's rubric, and a capability's level from
its Docqet docs (see forge's `AGENTS.md`, "Where intention lives"). Look for a
`docqet.yaml` at the working directory or above it, within the repository. If
there isn't one, stop and say the review needs Docqet: the repository can
adopt it with `docqet init` and `docqet kit`. If `docqet` isn't installed, ask
the user to install it.

## Running it

It can run inline, or in a subagent when your agent can run one, which keeps a
large review out of the main session. Whoever starts it passes the
capabilities or scope, the level to review against if it's not the current
one, the effort, and for a verification, the findings to check. Reviewing
several capabilities, run one review per capability, in parallel where your
agent can.

Don't modify files. Use only read-only commands: `docqet touches`,
`docqet show`, `docqet list`, `docqet rubric`, `git status`, `git diff`,
`git log`, `git show`, listing files, and existing read-only analysis such as
linters or type checkers. You can read public documentation, such as a host's
limits, without naming the project or sending anything from it. Never run commands that change the working tree,
install packages, or touch external systems.

The caller decides when it runs. Changes at a capability's current level
usually get one review, after the work. A promotion usually gets two, with
fixes made outside the review between them:

1. **Review**: what does this capability need to meet its level, and where
   are the gaps? Follow "Process" through "Report" below.
2. **Verification**: are the flagged findings resolved? Follow "Verification"
   at the end, not the full review.

## Process

1. **Find what the work touches.** Run `docqet touches` on the changed files,
   or `docqet touches --base <base>` for a branch. It lists the capabilities,
   each one's level, rules, gaps, tradeoffs, and open decisions. Read each
   capability with `docqet show capability:<id>`, and its rules with
   `docqet show`.
2. **Determine the stability level.** If the caller names a level to review
   against (for example a promotion target), use it. Otherwise use the user's
   word, then the capability's `stability` as Docqet reports it, in the
   domain the change is in. A part several capabilities share holds to the
   strictest of their levels. Say in the report which level you reviewed
   against and where it came from, including any evidence that pointed
   elsewhere.
3. **Settle the effort.** Use the one the caller gives, `low`, `medium`, or
   `high`, or `medium` without one (see "Effort").
4. **Read what the level expects.** Run `docqet rubric --level <level>`, or
   for a promotion `docqet rubric --for capability:<id> --to <level>`, which
   lists what the target expects that the current level doesn't, with the
   gaps, tradeoffs, decisions, mechanisms, and components on each outcome.
   `--level` also gives the level's examples, including what's likely
   overengineering at it, so read it once for a promotion too. At high, also
   read the next level's rubric, so you can recognize work that belongs later.
5. **Read the capability's context**: its description, rules, gaps,
   tradeoffs, and open decisions. For a prototype, identify the question it's
   answering from its description and decisions, and expect realism there and
   simplicity elsewhere.
6. **Read the technical docs** for the code you're reviewing, as far as the
   effort reaches: the components and mechanisms `docqet touches` names, and
   `docqet list mechanisms`, each with `docqet show`. Note their gaps and
   tradeoffs. A `docqet:tradeoff` comment marks code that's deliberate.
7. **Look at how the project already meets outcomes**, as far as the effort
   reaches: the mechanisms and components that meet them (the rubric's
   `--for` output lists them), and how other capabilities at the same level
   meet them. That's the default to judge against. Flag departures without a
   reason, and patterns that go past the level or break the baseline.
8. **Review the relevant implementation and current changes** (`git diff`,
   `git diff --staged`, or the range the caller gives you), as far as the
   effort reaches.

## Account for every outcome

List the outcomes before you review, and give each one a result in the
report's OUTCOMES. For a promotion, they're the ones
`docqet rubric --for capability:<id> --to <level>` lists. Otherwise, they're
the ones the level itself adds. Do this at every effort: effort decides how
many you check, never how many you list. Outcomes with the same result for the
same reason can share a line, each named.

- **met**: you checked, and say what shows it: a file, a test, a number, or
  what the caller ran.
- **unmet**: it's a REQUIRED NOW finding, or a gap, tradeoff, or decision
  already written covers it. Name which.
- **not applicable**: it doesn't fit the capability, such as accessibility for
  an API with no screens. Say why in a few words. It counts as met.
- **not reviewed**: you didn't check it, or couldn't. Say what would settle
  it.

Docqet counts an outcome nothing written affects as met. That's how it scores
silence, not evidence that anyone looked, so never give it as the reason an
outcome is met. A report that leaves an outcome out is incomplete.

**Judge efficiency by inference.** A review never runs a load test, and doesn't
need one. Work it out from the code and the project's context: what's loaded at
startup and its size, the queries each action makes and whether an index serves
them, what's paged or capped, how much data there is, and what the host allows.
Give the count or reasoning behind the result, not just that the code looks
reasonable. Then:

- **met** when what you worked out leaves plenty of room at the volumes the
  capability really sees.
- **unmet** when it plainly doesn't, or the work grows without a limit.
- **not reviewed** only when it's too close to call from the code. Name the one
  cheap check that would settle it, such as timing one query or opening one
  page. That's for the caller to decide on, and doesn't hold up the review.

Use a measurement when the caller or a QA run already has one.

## Where it breaks down

At Beta and GA, say what would give way first as use or content grows, so the
engineer can judge whether that's far enough off. They don't need to know how
much they have to support, and you don't need a plan from them to do this. At
Alpha, only mention what's already getting in the way. At Prototype, leave the
section out.

For whatever it uses, such as queries, requests, downloads, memory, storage,
or a service it calls, ask what grows, with what, and what stops or slows it
first. Report only the first few to give way, five at most, each with:

- **Today**: the count or size now.
- **Breaks down at**: roughly how much use or content, in terms the engineer
  knows, such as orders for one customer. Thousands, not millions, is a useful
  answer.
- **What happens**: it slows, fails, loses data, or costs more. A sudden
  failure needs more warning than a gradual one.
- **How it's known**: worked out or estimated from the code and context, or
  measured when someone already has, with the numbers behind it. If you can't
  tell, say unknown, with the cheapest check that would settle it. Never make
  a guess look like a measurement.

**What it shares.** Some limits belong to no capability: the database, the
build, CI, the deploy, the host, and the repository. For a move to Beta or
GA, look at those too, once for the project however many capabilities are
reviewed. Read the limits already written on the mechanisms and components
first, and recheck only what's missing or has changed. Then give each of these
one line under SHARED LIMITS, so none is passed over in silence:

- **Database**: disk, connections, and tables that only grow.
- **Servers**: how many, and the memory and CPU each is given.
- **Deploy and host**: what one deploy may hold, such as how many files, how
  big each is, and how big in all, and what the plan in use allows. Count
  what's shipped today, and look the host's limits up in its public docs.
- **Build and CI**: memory and time, from configuration and any past runs
  you're given.
- **Repository**: files and size.
- **Outside services**: their rate limits, quotas, and cost per use.

Compare each with the furthest target any initiative declares, not the current
or nearest one. Run `docqet list initiatives` in every project of the product
the repository holds, and read each one's body for numbers. Compare for the
whole project and not only this capability: a small capability can be one of
many that together go past a limit. Say which target you used. Far off takes a
few words. One you couldn't work out is "not checked", with what would settle
it.

Give the source of a limit: the page or the configuration. One you only
remember is "not checked" until you've looked it up, and never a gap.

**When one is a finding.** A breakdown point is information, not a shortfall,
unless:

- today's use is already there: classify it as you would anything else that
  fails an outcome
- a declared plan, such as an initiative's target, goes past it, or growth
  would get there before there's time to fix it: propose it as a gap, on the
  mechanism or component when it's shared. It doesn't fail the review, and
  nothing has to be built yet.

Knowing a limit is never over-engineering. Building for one that neither
today's use nor a declared plan comes near is.

At Beta, end the section by asking once whether those points are far enough
off. "I don't know" is a fine answer, not a gap. At GA, the rubric expects
agreed targets and known limits, so not having them is unmet.

## Effort

Effort sets how much you review, and so the review's time and cost. It
doesn't lower the bar: whatever you review is judged by the full level.

- **Low**: the diff only, or without one, the capability's primary workflow
  path. Check security and privacy, breaking changes, and the level's
  expectations the diff plainly touches. Flag over-engineering only where the
  diff shows it.
- **Medium**: the diff and the code it touches, such as its callers and the
  layers it crosses. Check every expectation of the level that applies to
  what changed.
- **High**: the whole capability, not just the diff: every layer, its tests,
  docs, and operations. Check every outcome the level's rubric lists, and
  look for premature work anywhere in the capability.

Some outcomes can't be seen in the repository, such as the client's agreement
or feedback, or an alert known to fire. Don't fail them for lack of evidence,
and don't pass them either: list them under NOT REVIEWED for the caller to
confirm.

At every effort, check the security and privacy baseline on everything you
review.

## Look for

- what the level expects that's missing
- from Beta, work or size that grows with each item without a limit: requests,
  queries, files loaded, or memory
- from Beta, everything loaded up front when only some of it is needed, and
  things kept after the person has left what needed them
- security and privacy violations: one tenant or client seeing or touching
  another's real data, or a real secret leaked anywhere
- breaking changes the level doesn't allow: any at GA, and any at Beta the
  user didn't direct
- implementation that exceeds the level, as the rubric's `overengineering`
  examples describe
- speculative abstractions
- premature generalization
- premature operational hardening
- unnecessary extensibility
- unnecessary scalability work
- code motivated primarily by hypothetical future requirements
- acceptance tests added, changed, or removed in the diff, including step
  definitions that change what a scenario checks and `docqet:verifies`
  annotations on their `Rule:`s, and rule docs changed. They need the user's
  explicit approval, so list each one for the caller to confirm

Over-engineering is a failed stability review, just like under-engineering.
Prefer removing unjustified complexity rather than merely documenting it.

An outcome that a gap, tradeoff, or decision already written in Docqet
affects isn't missing work: it's declared. Don't flag it as REQUIRED NOW, and
don't flag a capability's written gaps, or a component's or mechanism's, as
missing. None of them excuses the security and privacy baseline. Don't suggest
advancing to the next stability level unless explicitly asked.

## Classifying

- **REQUIRED NOW**: necessary to appropriately meet the level, and not
  already declared as a gap, tradeoff, or decision.
- **SECURITY/PRIVACY**: required regardless of level.
- **UNNECESSARY NOW**: reasonable engineering, but not justified at the
  level. Name the level where it would become appropriate. If it's already
  built and carries real cost, prefer removing or simplifying it.
- **ACCEPTABLE**: appropriate for the level, including gaps it declares and
  what the level doesn't expect yet.
- **NOT REVIEWED**: what the level expects that you didn't check, because of
  the effort or because the repository can't show it.

## Report

```
Capability: <id> (<domain>)
Stability reviewed against: <level> (source: <Docqet | caller | user>)
Effort: <low | medium | high>
Scope: <files, diff, or commit range reviewed>

OUTCOMES
- <outcome ref>: met | unmet | not applicable | not reviewed: <what shows it,
  the finding or doc, why, or what would settle it>

WHERE IT BREAKS DOWN (Beta and GA)
- <what> (<this capability | shared>): today <count>; breaks down at about
  <amount>; <what happens>; <measured | worked out | estimated | unknown>:
  <from what, or the check to run>; <far off | gap proposed on <doc> | finding>
SHARED LIMITS (Beta and GA)
- <database | servers | deploy and host | build and CI | repository | outside
  services>: <today against the limit, and at <the furthest declared
  target>>: far off | above | gap proposed on
  <doc> | not checked: <what would settle it> | not applicable
Question: are these far enough off for what you expect?

REQUIRED NOW
- <finding> (<file:line>): which outcome of this level it fails

SECURITY/PRIVACY
- <finding> (<file:line>): the risk

UNNECESSARY NOW
- <finding> (<file:line>): why it exceeds this level, where it would belong,
  and the recommended action (remove, simplify, or leave with a reason)

ACCEPTABLE
- brief notes on things appropriately scoped, and the gaps, tradeoffs, and
  decisions already written that cover what's unmet

NOT REVIEWED
- <outcome of this level, or part of the capability>: <not reviewed at
  <effort> effort | can't be seen here>, and the check or measurement to take

Verdict: PASS | FAIL (<effort> effort), <n> outcomes not reviewed
```

Omit empty sections, but never OUTCOMES, or SHARED LIMITS at Beta and GA. The verdict is FAIL if there is any REQUIRED NOW or
SECURITY/PRIVACY finding, or any UNNECESSARY NOW finding you recommend removing
or simplifying. A REQUIRED NOW finding can be resolved by recording it as a
gap the Docqet kit's way, with a person's agreement, instead of meeting it, so
say for each whether that would be reasonable. A SECURITY/PRIVACY finding
can't. A PASS covers only what was reviewed, at any effort, and NOT REVIEWED
lists what the level expects that you didn't check. Keep this format when the
review is combined with other work, such as QA. Be specific and
cite files. Don't pad the report.

## Verification

When asked to verify fixes, you're given the level and the findings to check.
Check only those findings, at their cited locations and wherever the fix moved
them. Don't review from scratch, raise new findings, or apply an effort level.
If no findings are given, say so instead of starting a full review.

```
Capability: <id> (<domain>)
Stability reviewed against: <level> (source: first review)
Scope: verification of the first review's findings

RESOLVED
- <finding> (<file:line>): what resolved it

NOT RESOLVED
- <finding> (<file:line>): what is still wrong

Verdict: PASS | FAIL (verification)
```

Omit empty sections. The verdict is FAIL if any finding is NOT RESOLVED.
