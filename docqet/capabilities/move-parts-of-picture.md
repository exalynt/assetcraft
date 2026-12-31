---
docqet: capability
id: move-parts-of-picture
name: Move the parts of one picture
description: >-
  The agent has a machine, an animal or a standing person move by poses that
  it writes down, in the picture's own pixels.
stability: alpha
within: feature:animations
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:same-request-same-art
  - rule:published-asset-can-be-remade
uses: [concept:draft, concept:published-asset]
---

It's for what must not change by a pixel. A person's walk made this way is
stiff.
