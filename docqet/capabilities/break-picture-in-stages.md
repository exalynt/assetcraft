---
docqet: capability
id: break-picture-in-stages
name: Show something breaking in stages
description: >-
  The agent has a picture of something damaged step by step, from whole to
  nearly gone, in a way that suits what it's made of.
stability: alpha
within: feature:pictures
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:same-request-same-art
  - rule:changed-picture-is-another-version
uses: [concept:draft]
---

The project's code is told where each hole is and when it opens, to put
something there, such as smoke. It's for what stands still or is moved as a
whole.
