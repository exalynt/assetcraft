---
docqet: capability
id: animate-sprite
name: Animate a sprite
description: >-
  The agent has one picture made into an attack, a walk or a wave from a
  description, or tries it again with one thing changed.
stability: alpha
within: feature:animations
used-by: [persona:coding-agent]
follows:
  - rule:made-on-own-computers
  - rule:drawn-art-has-a-standard-size
  - rule:animation-keeps-its-sprite
uses: [concept:draft]
---

It keeps few drawings, and holds the poses that count. A movement can start
from the last pose of another one.
