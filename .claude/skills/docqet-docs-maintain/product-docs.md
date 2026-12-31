# Product docs

Written in the business's words, for anyone with a stake in the software.
They never name the implementation. This file says what the format holds for
each type. Whether something is one, and which, is
`docqet guide product-docs`, then `docqet guide <type> --choosing`. How to
write each field and the body is `docqet guide <type> --writing`, or one
field, such as `docqet guide capability name`.

## Area: `docqet: area`

A grouping of features, so a large product can be seen a part at a time. It
has no language of its own: rules and concepts are the product's, whatever
area uses them. Features name their area; small projects can have none.

```yaml
---
docqet: area
id: guest-stays
name: Guest stays
description: Looking after guests from their booking to their check-out.
follows: [rule:no-double-booking]   # optional: the product rules every feature in it keeps to
---
```

`follows` is for a rule every feature in the area keeps to, taken as a whole,
such as the design rules all the games in an arcade share. New features keep
to it without saying so, no capability has to list it, and
`docqet show area:<id>` says how each feature stands on it. Most areas have
none. A rule only some features keep to stays on their capabilities. Where a
feature doesn't hold to one yet, write a gap on its capabilities that fall
short, affecting the rule: `docqet guide area follows`.

A question about the area as a whole, whose answer becomes a rule or
concept, is a decision on it. A choice across all of it is a tradeoff on it.

## Feature: `docqet: feature`

A part of what the product offers, such as Reservations: what someone comes
to the software for, and would name, with a noun. It keeps its identity as
capabilities come and go. Whether something is a feature, a capability of
one, or neither, is `docqet guide feature --choosing`.

```yaml
---
docqet: feature
id: reservations
name: Reservations
description: Taking bookings and handling changes to them, before the guest arrives.
within: area:guest-stays   # optional: the area it's in
solves:                    # why it exists; its personas are its problems'
  - problem: problem:room-given-to-two-guests
    how: Clerks see every night of a stay at once before they book a room.   # optional
    through: [capability:room-booking]   # optional: when the answer doesn't rely on all its capabilities
  - problem:late-cancellations-leave-rooms-empty   # just the problem, when there's nothing more to say
---
```

**It says which problems it solves**, because a problem is solved by a
feature's capabilities together, not by one of them. Each is the problem,
with `how`, a sentence on how the feature solves it, and `through`, the
capabilities in it the answer relies on, when it's not all of them: the one
that answers the problem and those it needs. Without `through`, every
capability in the feature solves the problem. A draft named in `through`
holds the claim back: only the drafts solve it until they start. A feature
that solves no problem yet is an advisory finding: shown, but never failing
`docqet check`, and it serves nobody until it solves one.

A feature has no level, rules or gaps. Its maturity and readiness come from
its capabilities, its rules are theirs and any its area follows, and a capability it lacks is a draft
capability. A capability we've decided not to
build is a tradeoff on it, and a question about it is a decision on it, each a
doc of its own: see [gaps-and-decisions.md](gaps-and-decisions.md). Its capabilities name it; it lists
none, and readers show them by name.

## Capability: `docqet: capability`

One result the product produces, part of how its feature solves its
problems, and the only doc with a stability level.

Its name is a verb phrase that reads with its feature, such as
Reservations: Book a room, and it's one action: `docqet guide capability`
says how to tell, and how to write each field. A part the software does on
its own, such as working out what a finished job earns, is a capability of
its own too, with nobody in `used-by`.

```yaml
---
docqet: capability
id: room-booking
name: Book a room
description: Clerks book a free room for a guest's stay.
stability: beta      # required: draft, prototype, alpha, beta or ga
within: feature:reservations   # optional: the feature it's in, at most one
used-by: [persona:front-desk-clerk]   # the personas who take its action themselves
included-in: []
follows: [rule:no-double-booking, rule:minimum-stay]   # the product rules it keeps to
uses: [concept:booking]   # the concepts it works with, and any entries
---

# Includes

- Clerks book a room for a guest on the phone, as they would at the desk.
```

`used-by` names the personas who use it: those who take its action
themselves, a direct relationship. Its description usually says who already
("Clerks book…"), so name the persona it means. One the software runs names
none. A persona's readiness counts only the capabilities they use, so one
nobody names in `used-by` has none.

Who it serves is another thing, worked out, never written: the personas
who have a problem it solves, directly, through its feature, or
indirectly, as something that feature's answer relies on, whoever uses it.
Someone who only gets its result is served, not a user: the clerk who sees
a room is ready is served by the housekeeper marking it clean, and the
client waiting on a job by the engineer finishing it. Never name someone in
`used-by` to make them look served.

What a capability doesn't do goes elsewhere: a rule, a gap, a
tradeoff, or another capability, as a draft, as
`docqet guide capability --choosing` says. Gaps, tradeoffs and decisions are
docs of their own that name the capability in `on`, and it never lists
them. Following a rule claims the capability holds to it,
unless one of its gaps affects it. Its body says what else people do with
it, never how it's shown or built, as `docqet guide capability --writing`
says.

A capability never lists `solves` or `personas`: the problems it solves are
those of its feature's claims that rely on it, and the personas it serves
are theirs, so either field fails the check. One in no feature, or left out of every
`through` in its feature, solves nothing, an advisory finding. Moving an
older project over, move each capability's `solves` to its feature, as one
claim per problem, with `through` naming the capabilities that solved it
when they aren't all of the feature's, write the problems any `personas`
stood for, and name in `used-by` those of them who use it.

## Rule: `docqet: rule`

A constraint on the solution that must always hold, one rule per file. If the
software broke a rule, that would be a bug. A **product rule** is on what the
software does, so someone using it, or running the business, could notice it
broken. A **[technical rule](technical-docs.md#technical-rule-docqet-rule-kind-technical)**
is on how it's built. What it's about decides, never who set it:
`docqet guide rule kind`. Whether something is a rule, or a tradeoff, a
concept or nothing, is `docqet guide rule --choosing`. Rules can be
kept in folders of their own, such as one per part of the business, like
`rules/booking/`, never one per capability or feature. The folders mean
nothing to tools. A rule's ID doesn't change as what follows it changes.

```yaml
---
docqet: rule
id: late-cancellation-fee
name: A late cancellation costs the first night   # the rule, finishing "It must always be true that…"
kind: product                                     # required: product or technical
description: >-
  A booking cancelled less than 48 hours before check-in is refunded all but
  its first night, since the room usually can't be rebooked so late.
# source: Tax law    # only for a rule from outside: the law, contract or policy it comes from
# references:        # optional: the documents or clauses it comes from
#   - name: VAT Directive 2006/112/EC, Article 226
#     url: https://eur-lex.europa.eu/eli/dir/2006/112/oj   # http or https only, left out when there's no public link
uses: [concept:booking]
---

A booking cancelled exactly 48 hours before check-in is refunded in full.
```

Its name is a claim that finishes "It must always be true that…", and its
description states it exactly, in at most 200 characters:
`docqet guide rule --writing` says how to write each, and its body. Settle its
edges, such as which side of 48 hours exactly 48 hours falls on, since
those are the cases its evidence checks.

- **Its test waits for its level.** A rule makes a good test, but writing
  the rule doesn't call for one. Write it only once a capability that
  follows the rule is at a level that expects tests. The rule holds to the
  strictest of their levels. Draft and Prototype expect none, and
  `docqet rubric --level <level>` says what the others expect. Annotate any
  test that checks it, as [annotations.md](annotations.md) says.

- **Its `source` is only for a rule from outside**, which neither the business
  that owns the software nor the team building it could change just by
  deciding to: `docqet guide rule source`. Each thing a law or contract makes
  the software do is a rule of its own, with the same source.
- **Who can follow it**: capabilities follow product rules, or an area does
  for every feature in it, and mechanisms and components technical ones.
  `docqet check` reports the wrong kind.

Every product rule needs at least one capability or area that follows it.

### What its body gives

What a rule needs its body to settle, and its test to check, depends on what
it says. These aren't kinds, and nothing records them:

| It says | Such as | Its body gives, and its test checks |
| --- | --- | --- |
| Who may do something | Only a manager can waive a cancellation fee | Who may, and what everyone else gets: one allowed, one refused |
| How something is worked out | A deposit is the first night's rate; Children pay no city tax | The formula and a worked example, its edges included |
| What must follow something | A late cancellation costs the first night | What sets it off and what follows: one case either side of its condition |
| What a stage allows | A closed bill can't change | The stages and what ends them: what's allowed and refused at each |
| What qualifies | Only named guests' bills go to a company | What qualifies: one in, one out |
| A bound | A company can't go over its credit limit | The bound, and which side is allowed: at it and just past it |
| What's always or never true | A room can't be double-booked; Moving charges keeps the total | What it covers, and the cases most likely to break it |

An exception with a reason of its own is a rule of its own. One that's part of
how a rule is defined stays in its body.

### Rule or capability

A capability is a result someone gets; a rule is what must be true of that
result, in every capability that produces it, such as a formula. Which it
is: `docqet guide capability --choosing`. A capability's body never holds a
formula or a threshold.

## Concept: `docqet: concept`

What a word means in the product. Each word means one thing: where the business
uses one word for two things, they're two concepts with their own IDs, each
naming the other in `confused-with`, such as a booking and a billed stay.

```yaml
---
docqet: concept
id: bill
name: Bill
description: >-
  Everything a guest owes for one stay, and everything they've paid towards
  it.
confused-with:
  - term: Invoice                 # a word that isn't a concept in the docs
    summary: what a company is sent for a month of its staff's bills.
  - concept: concept:payment      # or a link to a concept
    summary: one amount paid towards a bill, not the bill itself.
---
```

A concept is a word someone needs the meaning of. One of the things it names,
such as one of the amenities a room can have, goes in its body, or is an
[entry](#entry-docqet-entry) when people look it up or capabilities need to
name it. Which it is, and how to write `confused-with` and its body, is
`docqet guide concept`.

## Entry: `docqet: entry`

One of the known things a concept names, such as card, a payment method, so
people can understand what each takes in, how they relate, and what uses
them. Most products need none: they're for many things of one kind, that come
up in different capabilities.

```yaml
---
docqet: entry
id: card
name: Card
description: Paying with a credit or debit card, at the desk or by link.
is: concept:payment-method   # required: what kind of thing it is
within: entry:electronic     # optional: the bigger entry it's part of
---
```

Capabilities name it in `uses`, beside their concepts, and it never lists
them. An initiative's entries are those its capabilities use. Like a concept,
it's there to be read, not tracked: it has no level or readiness, and nothing
is ever `on` it. A gap goes on the capability that uses it. What people add while using the
software, such as a booking, isn't an entry. Nor is a vendor the people
served never choose. Whether something is one is
`docqet guide entry --choosing`, and adding one is a person's call: ask first.

`docqet list entries` says how many capabilities use each, narrowed with
`--is <concept>` or `--within <entry>`, and `docqet show initiative:<id>` lists
the entries a body of work uses.

## Initiative: `docqet: initiative`

A body of work, so it can be seen on its own, such as the MVP or what comes
after it. It's for the whole project, and cuts across features.

```yaml
---
docqet: initiative
id: busy-season
name: Busy season
description: >-
  Handling full nights: groups, a waitlist, and turning rooms over faster.
for: [persona:front-desk-clerk]   # the personas its work is for
---
```

The body is optional, and can say more, such as why the work is being taken
on, what it has to cover and what it leaves out. What stays true once the work
is done goes in a concept, a rule or a capability instead, as
`docqet guide initiative --writing` says.
Capabilities link to it with `included-in`, and it names the personas its
work is for with `for`. It has no level, gaps, tradeoffs or decisions, and no
dates or order. A capability or persona in no initiative shows only when
everything does.

An initiative is a person's call: ask before creating one or adding a
capability or persona to one. Once the work no longer needs seeing on its
own, remove the link from its capabilities and delete the doc.
