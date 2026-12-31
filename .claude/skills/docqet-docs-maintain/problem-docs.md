# Problem docs

What the format holds for personas and problems. Whether
something is one, and which, is `docqet guide problem-docs`, then
`docqet guide <type> --choosing`. How to write each field and the body is
`docqet guide <type> --writing`.

## Persona: `docqet: persona`

A type of person the software serves, written as one invented person, for the
whole project.

```yaml
---
docqet: persona
id: front-desk-clerk
name: Maria                        # the invented person's name
description: Runs the front desk: takes bookings, and checks guests in and out.
role: Front desk                   # optional: how they use the software
title: Front desk clerk            # optional: their job title
image: https://randomuser.me/api/portraits/women/68.jpg   # their picture: give every persona one
---
```

What they need goes in their problems. Never base a persona on a real
person's details. Choose their picture as `docqet guide persona image` says,
without waiting to be asked: `check` doesn't report a persona that has none.

## Problem: `docqet: problem`

A pain point one or more personas share, for the whole project. It's why
capabilities exist.

```yaml
---
docqet: problem
id: room-given-to-two-guests
name: Rooms given to two guests   # the problem as a headline: what goes wrong, in a few words
description: >-
  I take bookings at the desk and on the phone, interrupted all the time, and
  I can promise a room for a night it's already taken. I find out when the
  second guest is standing in front of me.
felt-by: [persona:front-desk-clerk]   # required: who feels it
---
```

It never names the software, its screens or its capabilities.
`docqet guide problem name` says how its headline is written, and
`docqet guide problem --choosing` when personas share one.

A problem is a person's call, like any intention: propose it, and write it
once they confirm it. The features solving it, those whose `solves` names
it, and the capabilities they rely on, are worked out.

What binds any answer to it, such as a law, isn't a problem doc: it's a
[rule](product-docs.md#rule-docqet-rule) with its `source`, which the
capabilities solving the problem follow.

## Gaps, tradeoffs and decisions

A persona or problem never has a gap or tradeoff: the problem
space never names the software, and nobody chose it. A question about one,
such as whether a pain is really one, can be a
product decision `on` it: see [gaps-and-decisions.md](gaps-and-decisions.md).
Each also shows the gaps and decisions of the capabilities serving it.
