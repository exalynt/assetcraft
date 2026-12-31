---
docqet: capability
id: retime-animation
name: Change an animation's timing
description: >-
  The agent picks which drawings are kept and how long each is shown, without
  having it made again.
stability: alpha
within: feature:animations
used-by: [persona:coding-agent]
follows:
  - rule:partial-change-keeps-the-rest
uses: [concept:draft, concept:published-asset]
---

It can go back to how it was timed at first, or to an earlier try.
