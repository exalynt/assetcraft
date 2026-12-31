# Gaps, tradeoffs and decisions

These are where intention and reality differ. Each is a doc of its own, in
its own file, such as `docqet/gaps/calendar-needs-a-mouse.md`, with a free
Markdown body like any doc. It names the docs it's about in `on`, and those
docs never list it: `docqet show` works out a doc's gaps, tradeoffs and
decisions from what names it. Closing a gap, reversing a tradeoff or
answering a decision deletes one file, and its links go with it. To help a
person choose what becomes of one, follow the skill for it:
[`docqet-gap-resolve`](../docqet-gap-resolve/SKILL.md),
[`docqet-tradeoff-evaluate`](../docqet-tradeoff-evaluate/SKILL.md) or
[`docqet-decision-make`](../docqet-decision-make/SKILL.md).

Whether something is a gap, a tradeoff, a decision, a rule
instead, or nothing, is decided by the guide: `docqet guide gap --choosing`,
`docqet guide tradeoff --choosing` and `docqet guide decision --choosing`, each
leading to the others when it's one of them. How to write each field is
`docqet guide <type> --writing`, or one field, such as
`docqet guide gap impact`. What to change or delete when things change is
`docqet guide <type> --revisiting`. This file says what the format holds for
each, and how they fit with the rest of Docqet.

Their fields, in order:

| `docqet`   | Frontmatter                                                                                         |
| ---------- | --------------------------------------------------------------------------------------------------- |
| `gap`      | `docqet`, `id`, `name`, `kind`, `on`, `affects`, `impact`, `likelihood`, `reach`, `description`     |
| `tradeoff` | `docqet`, `id`, `name`, `kind`, `on`, `affects`, `description`, `benefit`, `drawback`               |
| `decision` | `docqet`, `id`, `name`, `kind`, `on`, `affects`, `impact`, `likelihood`, `reach`, `question`        |

`affects` is optional for all three, and so is a tradeoff's `benefit`, though
you always write one. A decision's ratings are all three or none. The rest
are required.

## What's worth writing down

Software always falls short somewhere. Docqet lists the shortfalls, choices
and questions that someone relying on the software, changing it or deciding
about it should know of, so they see them in time. It isn't a log of every
defect: a short list of real ones is worth more than a complete one. Risk
orders what's written, and never decides whether to write it, so a gap
whose risk is acceptable is still written when someone would assume
otherwise.

Whether one is worth writing is the guide's choosing: run
`docqet guide --choosing`, then `docqet guide gap --choosing`, `tradeoff --choosing` or
`decision --choosing`, and write it only when it gets to "Every no". Among its
questions: whether you only noticed it outside your work, whether fixing the
code would close it soon, whether anyone would assume otherwise, and whether
it bites only for people, uses or amounts the software might have one day,
that no initiative plans for and today's growth won't soon reach. One you
only noticed elsewhere goes in your report as a candidate, and the person
decides.

**One thing is one doc**: one of the three, of one kind. Before writing one,
list the gaps, tradeoffs and decisions already on the same docs, such as
`docqet list gaps --on capability:<id>`: if one already says it, change that
one. A candidate you report goes through the same test, so it's never a
second doc for something already written.

## Product or technical

Every gap, tradeoff and decision says its `kind`, `product` or `technical`,
and `on` names docs of that kind only:

- **A product one** is written in the business's words, for the people the
  product serves. It's on product or problem docs, and says what people get
  or don't, never how the software is built or what its screens look like,
  since the docs it's on stay the same however they're built.
- **A technical one** is written in the code's words, for engineers. It's on
  mechanisms and components.

Which kind it is: `docqet guide <type> kind`. What people see is product,
however it's shown.

The kind is declared, not worked out from `on`, so the audience is stated up
front, and `docqet check` can say what's wrong when `on` names the wrong side.
Mixing kinds in one `on` list is a finding.

**One thing is one doc, on the side where it's decided.** A shortfall with
a visible effect and a technical cause is never two docs, which would count
it twice and leave two to close:

- **People should get something and don't**: one product gap, written by
  its effect, with `docqet:gap` on the code that causes it. The annotation
  is its link to the code, so no technical gap goes beside it.
- **A choice about how it's built costs people something**: one technical
  tradeoff, or a technical gap if it's meant to change, whose description or
  drawback says in people's words what they see. It shows on every
  capability its component or mechanism serves.
- **Only someone working on the code would notice**: one technical gap or
  tradeoff.

## What each can be on

`on` lists one doc or more, so one shortfall in several capabilities is one
gap on all of them, not one gap each.

| Doc                          | Gap       | Tradeoff  | Decision  |
| ---------------------------- | --------- | --------- | --------- |
| Capability                   | product   | product   | product   |
| Feature                      | no        | product   | product   |
| Area                         | no        | product   | product   |
| Persona, problem             | no        | no        | product   |
| Mechanism, component         | technical | technical | technical |
| Initiative                   | no        | no        | no        |
| Rule                         | no        | no        | no        |
| Concept, entry, archetype    | no        | no        | no        |

Where it can't be, and what to write instead:

- **No gap on a feature.** A capability it lacks is a draft capability, so it
  can be seen, given a level and planned. A shortfall across several of its
  capabilities is one gap on those capabilities.
- **No gap on an area.** A limit across an area is a rule, which the area can
  follow, or a tradeoff. A
  shortfall in several capabilities is one gap on all of them.
- **No gap or tradeoff on a persona or problem.** The problem
  space never names the software, and isn't chosen: it's the world the
  software answers to. A question about what they need can be a decision
  on them.
- **Nothing on an initiative.** It's deleted when its work is done, and
  anything on it would go with it. Put it on the capabilities, features or
  areas the work is about. Order and timing are planning, which Docqet
  doesn't do.
- **Nothing on a rule.** A rule is decided once its doc exists. What
  doesn't hold to it yet has a gap that `affects` the rule: a capability a
  product gap, and a mechanism or component a technical one. A rule not
  settled yet is a decision on what it would apply to. A tradeoff can't be about a rule:
  not holding it can't be a choice.
- **Nothing on a concept, entry or archetype.** None is built, so nothing falls
  short or is chosen in it. What falls short for an entry is a gap on the
  capability that uses it. An unsettled meaning is a decision on what uses the word. A
  question about a kind of component goes on a mechanism, or on the
  components.

A gap's or rated decision's risk counts on every capability its `on` docs
cover: a capability itself, a feature's or area's capabilities, those a
mechanism applies to or a component serves, and, for a decision, a persona's
or problem's capabilities.

## Gaps

A gap is something we intend to close. Docqet lists it so people know about
it. When and how it's closed is up to them, so a gap never says.

```yaml
---
docqet: gap
id: calendar-needs-a-mouse          # kebab case, and the file is named after it
name: Calendar needs a mouse        # what falls short, in a few words
kind: product                       # product or technical
on: [capability:room-booking]       # the docs it's about, of its kind
affects: [outcome:usability/beta/everyone]  # optional: what it leaves unmet, see below
impact: blocking                    # see below: how bad it is for those it reaches
likelihood: possible                # see below: how likely it is to bite within a year
reach: few                          # see below: how many of the people served it would reach
description: >-
  The room calendar can't be used from the keyboard, so a clerk who can't use
  a mouse can't pick dates. None of the clerks needs to today.
---
```

Its reference is `gap:calendar-needs-a-mouse`. Check what's there before
writing one: `docqet list gaps` lists them, and `--on <reference>` and
`--kind product` or `technical` narrow it, as for tradeoffs and decisions.
Write its fields as `docqet guide gap --writing` says: which docs it's `on`,
what it `affects`, and its description.

- **Relying on something less stable from outside the product**, such as a
  third party's preview API or another team's service, is from Alpha a gap
  on the capability that affects
  `outcome:security/alpha/stable-dependencies`. At Prototype it isn't a gap:
  the level expects nothing of what it relies on. Relying on another
  capability in the product is never a gap.
- **Mark where it shows in the code** with `docqet:gap gap:<id>` when there's
  a clear place, instead of a bare TODO.
- **When it's closed, accepted or found to be unsettled**,
  `docqet guide gap --revisiting` says what to delete and write. Closing it
  deletes its file and its `docqet:gap` annotations, which
  `docqet show gap:<id>` lists. A gap we decide never to close becomes a
  tradeoff, and that's a person's decision.

### Rating impact, likelihood and reach

Three ratings say what a gap could do, each by judgement about this
software's circumstances, as its docs declare them. Every gap has all three:
none has a default, and leaving one out is a finding `docqet check` reports.
None needs to be exact: they make the judgement visible, so a person can see
it and correct it.

Choose each with the guide, one field at a time:

```sh
docqet guide gap impact       # how bad it is for those it reaches, if it bit
docqet guide gap likelihood   # how likely it is to bite within the next year
docqet guide gap reach        # how many of the people the software serves it would reach
```

Walk each list in order and stop at the first yes. Its first question for
impact is whether it only bites in conditions nobody has declared: rate only
on what the docs show, or a person has said, and ask about the rest. Read
the personas before rating reach: the same gap can reach differently in
different software. When a rating rests on an assumption, the description
says what it is, so a person can correct the assumption, not just the
rating.

`docqet` orders gaps by risk, worked out from the three ratings alone, from
0 to 100: `acceptable` below 33, `tolerable` from 33 to 66, and
`unacceptable` from 67. The level of what it's on, and what it affects,
never change it. `docqet show` and `docqet list gaps --sort risk` show it. Rate each gap you
add, and say in your report how you rated it, so a person can correct it.

## Tradeoffs

A tradeoff is something chosen over an alternative and lived with. One
tradeoff is one choice. Whether something is one, rather than a rule, a gap,
a decision or nothing, is `docqet guide tradeoff --choosing`.

```yaml
---
docqet: tradeoff
id: balance-worked-out-on-read
name: Balance summed on read, not stored   # what we chose, in a few words
kind: technical
on: [component:ledger]
affects: [outcome:efficiency/beta/bounded] # optional: outcomes it falls short of on purpose
description: >-
  A bill's balance is added up from its lines every time it's asked for, not
  stored on the bill.
benefit: >-
  The balance can never disagree with the lines, and there's nothing to keep
  in step when a line is added.
drawback: >-
  Opening a bill gets slower as lines are added to it, which shows once a bill
  grows to thousands of lines, as on a long company stay.
---
```

Write its fields, `benefit` always among them, as
`docqet guide tradeoff --writing` says.

- **Mark the code** with `docqet:tradeoff tradeoff:<id>` where it looks wrong
  on purpose, so nobody "fixes" it.
- **A technical tradeoff you made while building is yours to record**, when
  the guide's choosing says to write it. A product tradeoff is a person's
  choice: record it once they've made it.
- **A tradeoff isn't rated.** It carries no risk: someone already weighed its
  drawback and chose to live with it.
- **When it's reversed or questioned**, `docqet guide tradeoff --revisiting`
  says what to delete and write. Never keep a tradeoff and the decision
  that questions it.

## Decisions

A decision is a question about what's intended. That includes questions that
building something is meant to answer, which are most common while a
capability is a prototype.

```yaml
---
docqet: decision
id: second-instance
name: Second instance               # what it's about, in a few words
kind: technical
on: [mechanism:deployment]
affects:                            # optional: the outcomes it leaves open
  - outcome:reliability/ga/recovery
question: >-
  Once there's a second server, do releases switch over all at once, or one
  server at a time?
---
```

A rated one adds `impact`, `likelihood` and `reach` after `affects`, all
three or none: see below.

- **Its reference is `decision:<id>`.** Nothing in the code annotates one.
- **Every decision written down is open**, and shows with the gaps as
  what's open.
- **Never a gap or a tradeoff too.** Writing two counts what's at stake
  twice, so a decision never affects a gap or a tradeoff, and
  `docqet check` says so. Whether it's a decision at all is
  `docqet guide decision --choosing`. Put it on what the answer would change,
  and write its fields as `docqet guide decision --writing` says.
- **Answer one** only with a person's answer.
  `docqet guide decision --revisiting` says what follows: delete its file,
  and take the answer through choosing from the top, in the same change. To help a person get
  to an answer, follow the
  [`docqet-decision-make` skill](../docqet-decision-make/SKILL.md).
- **Stay on the decision's side.** A product decision becomes product docs,
  or product gaps or tradeoffs. A technical one becomes mechanisms,
  components, or technical gaps or tradeoffs. A question whose answer is a
  mechanism or component is technical from the start.

### Rating a decision

A decision uses a gap's three ratings, `impact`, `likelihood` and `reach`,
and has a risk worked out from them the same way, which counts in exposure
and so lowers readiness. Answering it is then one of the steps that
would raise readiness. The ratings are optional, but all three or none.

- **Whether to rate it, and each rating**, is the guide's:
  `docqet guide decision impact`, `likelihood` and `reach`. Read them about
  the change its answer could bring, not about something biting. Never leave
  one unrated to keep it out of exposure.
- **What it `affects` never gives it risk.** An outcome it leaves open is
  unmet, which costs maturity instead, so answering it is a step too,
  rated or not.

Say in your report how you rated each decision you add, so a person can
correct it.

## Ratings, worked

Where the guide's questions land for one piece of software: a hotel's
front-desk software, whose clerks book rooms and take payments, at one hotel
or several of a group's, used only by the hotels' staff. Each answer is the
first question in the guide's list that says yes, and the reasons say which
one. The last rows aren't written at all.

| Item | Impact, likelihood, reach | Why |
| --- | --- | --- |
| Gap: a clerk at one hotel can open and cancel another hotel's bookings | `damaging`, `possible`, `all` | Someone can do what they shouldn't, which is `damaging`. Every hotel's bookings are open to every other hotel's clerks: `all`. Nobody has yet, and you wouldn't bet on it: `possible`. |
| Gap: a booking saved as the server restarts can be lost, and nothing tests it | `damaging`, `unlikely`, `few` | Data lost, and the clerk may not know. Restarts mid-save are rare, and reach only the guest being booked. Rare and few lower likelihood and reach, never impact. |
| Gap: the room calendar can't be used from the keyboard | `blocking`, `possible`, `few` | A clerk who can't use a mouse can't pick dates by any route. None needs to today, though one could: `possible`. Were an accessibility duty a declared constraint, the gap would affect it, and leaving it unmet would be legal exposure: `damaging`. |
| Gap: bookings can't be found by the guest's name, so clerks scroll the day's list | `inconvenient`, `certain`, `most` | The booking is still found, with extra time. It's happening every day, to the usual clerk. |
| Decision, on a Prototype: may a clerk see the guests of the group's other hotels? Today they can | `damaging`, `possible`, `all` | If the answer is no, guests' details were seen by people who shouldn't have, which can't be undone. Its level never lowers its ratings. |
| Decision, on a Beta: does a cancelled room in a group go back to the group, or to everyone? | `inconvenient`, `possible`, `some` | Clerks would work a new way, with nothing left wrong. It could go either way, and reaches only group stays. |
| Decision: is a guest's time with the hotel called a stay or a visit? | none | Its answer changes nothing anyone relies on, so it's left unrated. |
| Cancelled bookings are never cleared out, though nobody sees them | Not written | Nobody relying on it or changing it would be misled, and nothing anyone relies on changes, however untidy. |
| Signing in can be tried without limit | Not written | Only the hotels' staff can reach it, so it bites only in circumstances the software doesn't have. Once guests can reach it, it's a gap. |
| An error message could say more | Not written | Nobody would assume otherwise, and what people get still comes out right. |

## What `affects` says

A level expects every outcome the rubric lists at it, and following a rule
says the rule holds. A gap, a tradeoff and a decision are the three ways of
saying "except here", and `affects` says which outcome or rule
each is about. Its meaning comes from what's
doing the affecting:

| `affects` → | An outcome | A rule |
| --- | --- | --- |
| **Gap** | Not met yet | Not held yet |
| **Tradeoff** | Not met, by choice | |
| **Decision** | Open: unmet until it's answered | |

What each kind may name:

| | Product | Technical |
| --- | --- | --- |
| Gap | outcomes, product rules | outcomes, technical rules |
| Tradeoff | outcomes | outcomes |
| Decision | outcomes | outcomes |

- **Write references**: `outcome:<quality>/<level>/<id>` (`docqet rubric`
  lists them) or `rule:<id>`.
- **Never anything else.** What an item is on is already what it's about, so
  it never affects a capability, feature or persona. Nothing affects a gap,
  a tradeoff or a decision: which to close first is for a task tracker, and
  one thing is never two docs. A tradeoff never affects a rule: a rule can't
  be broken by choice, so either the rule changes or it's a gap.
- **An outcome a gap or open decision affects is unmet**, rated or not, on
  each capability it's on, or built on what it's on, whose level expects it.
  The outcome's share comes off what that capability earns. An outcome
  a tradeoff affects counts as met: someone weighed it and chose.
- **A product rule a gap affects** shows as not held on each
  capability it's on that follows it, and from Alpha leaves
  `outcome:functionality/alpha/holds-its-rules` unmet there, once however
  many it affects. Docqet works that outcome out: never name it in
  `affects` or `meets`, which `docqet check` reports. Name the rule. A technical rule a gap affects shows as not held on
  the mechanism or component it's on, and leaves no outcome unmet by itself.
- **`affects` never changes risk.** A gap's or decision's risk comes from its
  own ratings, whatever it affects.
- **Closing, reversing or answering** deletes the file with its `affects`, so
  nothing is left pointing anywhere.
