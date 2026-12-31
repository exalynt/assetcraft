---
docqet: capability
id: recommend-assets
name: Get ideas for what something needs
description: >-
  The game maker gets a numbered list of described assets for a character, a
  place or the whole project, and picks from it.
stability: prototype
within: feature:recommendations
used-by: [persona:game-maker]
follows:
  - rule:user-word-wins
  - rule:nothing-made-before-picked
uses: [concept:asset, concept:object, concept:collection]
---

It's all instructions for the agent, and nothing checks that they're followed.
