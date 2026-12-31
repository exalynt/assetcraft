---
docqet: capability
id: touch-up-animation
name: Fix an animation by hand
description: >-
  A few wrong pixels are changed in a pixel art editor and taken back into the
  animation. Colors that are new to it are named.
stability: alpha
within: feature:animations
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:partial-change-keeps-the-rest
  - rule:hand-changes-not-lost
uses: [concept:draft]
---
