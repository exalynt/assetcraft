---
docqet: capability
id: put-on-one-timeline
name: Make one animation of several things
description: >-
  The agent has a character fall apart or a chest spill its coins: pictures,
  animations and effects are thrown, moved and played together.
stability: alpha
within: feature:sequences
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:same-request-same-art
  - rule:published-asset-can-be-remade
uses: [concept:draft, concept:published-asset]
---

Parts can be taken off a finished picture for it. What glows can be on a layer
of its own, for the project to draw lighter.
