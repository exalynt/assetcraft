---
docqet: gap
id: larger-sequence-not-placed-for-code
name: Code can't tell where a character is in a larger sequence
kind: product
on: [capability:describe-assets-for-code]
impact: inconvenient
likelihood: possible
reach: few
description: >-
  A sequence can have larger frames than the character's other animations. The
  manifest doesn't say where the character is in them, so code can draw it out
  of place.
---

One where a character falls apart is an example. The agent can ask about that one asset, and write the place in the code by
hand.
