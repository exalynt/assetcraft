# Briefing a reviewer

Each reviewer is a subagent that starts knowing nothing. Give it this brief,
filled in, and the paths to read. If it can't read files, paste the parts it
needs.

```text
You're reviewing part of a repository so its intention can be written down
with Docqet. You are read-only: read and search, but change no files and run
nothing that writes.

Your part: <paths, or "the README, docs and issues">
Pass: <map or deep>
Already declared, don't propose again: <IDs from docqet list, or "nothing">
Other reviewers have: <the other parts, so you leave them alone>

First read placing.md, in the `docqet-docs-maintain` skill's folder, for the map of
spaces and types. Then decide each candidate's type with the docqet
command's guide, which only reads: run `docqet guide --choosing` for where
choosing starts, then `docqet guide <type> --choosing` for the type it leads to, such
as `docqet guide capability --choosing`. Ask its numbered questions in order,
and the first yes decides: it may lead to another type, or say to write
nothing. Word each candidate as `docqet guide <type> --writing` says. Ask
for only the part you need. Where you can't answer one of its questions
from what you read, list it under Questions rather than guessing. Then
read this brief's rules below.
```

## What to look at

- **The README and docs** for who uses the software and why, in their words.
- **Entry points**: commands, routes, pages, jobs and handlers, for what the
  software lets people do.
- **Tests**, their names and what they assert, for what's meant to hold.
  A test named for a promise, such as "rejects a second booking for the
  same night", is the best evidence of a rule there is.
- **Validation and errors**, for what must never happen, and bounds such as
  maximums and minimums.
- **Calculations**: prices, fees, taxes, discounts, totals, dates and
  scores, for the formulas the business works by. These hold most of a
  business's rules, and they're easy to miss.
- **Status checks and transitions**, for what may happen to something at
  each stage, such as a closed bill that can't change.
- **Permission checks and roles**, for who may do what, where it's the
  business that decides it.
- **Event handlers and jobs**, for what must follow when something happens,
  such as a refund after an overpayment.
- **Comments**, TODOs, FIXMEs and skipped tests, for gaps and for choices
  made on purpose.
- **Config and flags**, for what's unfinished or limited by choice.

## Rules

- **Code shows what the software does, not what it's for.** Every candidate
  says what it rests on, and how sure you are.
- **Never state a rule only because the code does it.** If nothing says it's
  meant, it's a candidate with low confidence, or a question.
- **Code that looks wrong is a suspected bug.** List it apart. Never turn it
  into a rule or a capability.
- **Product candidates name no code**: no screens, pages, buttons, endpoints,
  commands, services, tables, jobs, functions, files or vendors. Write them
  in the business's words, and put the code's names in the evidence. A
  surface the people served choose and would name themselves, such as the
  API or the command line of a tool for engineers, can be named; what's
  inside it can't. A shortfall people see in how something is shown is a
  product gap, written by its effect on them, not by the screen.
- **Problem candidates never name the software.** They'd still be true if it
  didn't exist. If you can't say one without naming the software, it's a
  capability, or a question for the person.
- **Features are nouns and capabilities verb phrases**, as
  `docqet guide feature name` and `docqet guide capability name` say.
- **Personas and problems come only from what people wrote**: the README,
  docs, issues, or comments quoting users. Never invent one from code.
- **Most code needs no technical doc.** Propose a component or mechanism only
  for what a competent reader couldn't learn from the code in a few minutes.

## What to return

Return only this, as Markdown, with every list present, saying "none" where
there's nothing.

**On the map pass**, for each candidate, its proposed ID, name, a one-line
description, evidence (`path:line`, or a doc), and confidence (high, medium,
low):

- Areas
- Features, each with the area it seems to be in
- Personas, with where the repository says who they are
- Problems, with who has them and where it's said
- Rules from outside, with their source: a law, a contract or a policy set
  elsewhere, which neither the business nor the team could change by
  deciding to, and any document or clause the repository names for it, with
  its link where the repository gives one

**On the deep pass**, the same fields for each candidate, and:

- **Features**: the problems each seems to solve, how it solves each in a
  sentence, and the capabilities each answer relies on when it's not all of
  them.
- **Capabilities**: the description as one sentence saying who or what does
  what, the feature it's in, a proposed level
  (draft, prototype, alpha, beta or ga) and what that rests on, such as tests,
  flags, warnings in the README, or how much is unfinished.
- **Rules**: the rule's name, kind and description, as
  `docqet guide rule --writing` says, with the reason if anything says it, the
  edges the code settles, such as what happens at exactly a bound, the
  capabilities that follow it, or the area when every feature in it does, or
  the mechanisms and components for a technical one, and whether the code holds it everywhere.
  Take each through `docqet guide rule --choosing`: what it says is a
  tradeoff, a gap or nothing goes there instead.
- **Concepts**: the word, what it means here, and any other word or meaning
  it's confused with. Not each item on a list, such as every amenity:
  `docqet guide concept --choosing` says which are, and which are entries.
- **Gaps**: what falls short, as people using it would notice, and where it
  shows in the code, only those that get to "Every no" in
  `docqet guide gap --choosing`.
- **Tradeoffs**: what was chosen over what, its benefit and its drawback, and
  where it shows.
- **Evidence for annotations**: which code implements and which tests verify
  each capability or rule above, as `path:line`.
- **Suspected bugs and contradictions**: what looks wrong, where, and what it
  contradicts.
- **Questions**: what you couldn't tell, and who'd know.
- **Technical notes**, only if something in your part would surprise whoever
  changes it, or was chosen on purpose: a candidate component or mechanism,
  with what the code can't say.
