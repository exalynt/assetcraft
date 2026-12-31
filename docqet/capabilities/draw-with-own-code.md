---
docqet: capability
id: draw-with-own-code
name: Draw with the project's own code
description: >-
  What has to be exact is drawn by code that the agent writes. The code is
  kept with what it drew, to be changed and run again.
stability: alpha
within: feature:code-drawn-art
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:same-request-same-art
  - rule:published-asset-can-be-remade
uses: [concept:draft, concept:published-asset]
---

Code that stops halfway makes nothing, and what comes out as it's published
already isn't a draft again. Code that came with the project is only run once
someone has read it and asks for it.
