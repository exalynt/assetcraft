---
docqet: capability
id: redraw-part-of-picture
name: Redraw a part of a picture
description: >-
  The agent has a hand or a color changed, or something added, and all the
  rest stays as it is.
stability: alpha
within: feature:pictures
used-by: [persona:coding-agent]
follows:
  - rule:partial-change-keeps-the-rest
  - rule:changed-picture-is-another-version
  - rule:made-on-own-computers
uses: [concept:draft, concept:published-asset]
---
