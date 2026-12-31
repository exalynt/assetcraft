---
docqet: capability
id: make-stretching-panel
name: Make a panel that fits any size
description: >-
  The agent has a panel, a frame or a bar made from one drawing, whose corners
  stay as they were drawn.
stability: alpha
within: feature:interface-art
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:changed-picture-is-another-version
uses: [concept:draft]
---
