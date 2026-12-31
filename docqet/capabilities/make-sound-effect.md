---
docqet: capability
id: make-sound-effect
name: Make a sound effect
description: >-
  The agent has a noise made from what makes it, what it does and how it ends,
  with several to choose from.
stability: alpha
within: feature:sound-effects
used-by: [persona:coding-agent]
follows:
  - rule:sounds-made-equally-loud
  - rule:made-on-own-computers
uses: [concept:draft]
---

A set of sounds belongs together when the same words, for what they're made of
and how close they are, end each description.
