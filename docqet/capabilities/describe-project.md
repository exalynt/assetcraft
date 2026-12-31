---
docqet: capability
id: describe-project
name: Say what everything has to fit
description: >-
  The theme, look, colors, movement and sound are written down, and what to
  avoid, for the whole project, a part of it, or one character.
stability: alpha
within: feature:project-guide
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:doc-change-keeps-the-rest
  - rule:breaking-change-refused
  - rule:user-word-wins
uses: [concept:object, concept:collection]
---
