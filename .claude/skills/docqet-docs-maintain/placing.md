# Placing a doc

Before writing anything, work out which space it's in, then which type.
Most mistakes in Docqet docs are something written in the wrong space: a
problem that names the software, or a capability that names the code.
`docqet guide` decides both, as
[Deciding with the guide](SKILL.md#deciding-with-the-guide) says. This file
is the map it works on.

## Two spaces

| Space              | Docs                                                                            | Say                                                    | In whose words                |
| ------------------ | ------------------------------------------------------------------------------- | ------------------------------------------------------ | ----------------------------- |
| **Problem space**  | **Problem docs**: personas and problems                                         | **Why**: the pain, and who has it                      | The persona's                 |
| **Solution space** | **Product docs**: areas, features, capabilities, product rules, concepts, entries and initiatives | **What** the software does, seen from outside          | The business's                |
|                    | **Technical docs**: mechanisms, components, archetypes and technical rules      | **How** it's built, seen from inside                   | The code's                    |

- **Problem docs never name the software.** They'd still be true if it
  didn't exist, so they stay true whatever solves them.
- **Product docs never name the implementation.** They'd be the same if the
  software were rebuilt any other way, so a rewrite doesn't make them wrong.
- **Product and technical docs differ by what can be seen, not by detail.**
  "A room is never booked twice for one night" is detailed, and still
  product: anyone using the software can see it hold. "Each release replaces
  the running one only once it's healthy" is broad, and still technical:
  nobody using it can tell.
- **Links only point toward why**: technical docs link to capabilities,
  and features to the problems they solve, never the other way. See [links](docs.md#links).
- **The spaces say what a doc describes, not who decides it.** Engineers
  write problems, and product people write capabilities.

## Choosing the type

Run `docqet guide --choosing` first. It asks whether to write anything at
all, then leads to one of the spaces: `docqet guide problem-docs --choosing`,
`product-docs --choosing` or `technical-docs --choosing`. Each of those asks
which type it is, and leads to `docqet guide <type> --choosing`, which asks
whether it's really that type, or something else, or nothing. The first yes
decides at every step.

## Said once

What must hold, what's chosen, what's missing and what's unsettled are each
written once, as one kind of doc. One thing is never two docs. What must
hold is a rule, product or technical, never both. A gap, a
tradeoff and a decision are three answers to whether the software should do
something, so one thing is never two of them, and a choice is a tradeoff or
a rule, never both. Which it is, or whether it's none of them, is settled by
`docqet guide gap --choosing`, `tradeoff --choosing`, `decision --choosing`
and `rule --choosing`: each leads to the others when
it's one of them.

None of them has a state: each is open while its file exists. When the
answer changes, delete the one that no longer fits and write what it became,
in the same change. `docqet guide <type> --revisiting` says which.

Before writing one, `docqet list` the others on the same docs, such as
`docqet list tradeoffs --on capability:<id>`, and `docqet show` the rules
its capabilities follow: if one already says it, change that one instead.
Docs of different kinds link rather than repeat: a gap affects a rule
that what it's on doesn't hold to yet, and a decision affects an
outcome it leaves open. A decision never affects a gap or a tradeoff:
`docqet check` reports it.

## Words that don't belong

Each space keeps to its own words. `docqet guide problem-docs`,
`product-docs` and `technical-docs` say which, under Writing, and each
type's `docqet guide <type> --writing` says it again with examples of what's
written wrong, what's right, and why. In short:

- **Problems and personas** never name the software, its
  screens, features or capabilities, or anything it does.
- **Product docs, product rules among them, and product gaps, tradeoffs and decisions**, never name
  screens, endpoints, tables or anything else in the code, except a surface
  the people served choose between and would name, such as the API of a
  tool for engineers. A shortfall in how something is shown is written by
  its effect on people.
- **Mechanisms, components and technical rules** use the code's own names.
