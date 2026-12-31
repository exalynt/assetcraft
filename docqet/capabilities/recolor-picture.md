---
docqet: capability
id: recolor-picture
name: Give a picture other colors
description: >-
  The agent has each color changed for another, a range from dark to light put
  on it, or an outline drawn round it.
stability: alpha
within: feature:pictures
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:changed-picture-is-another-version
uses: [concept:draft]
---

Something that moves keeps its frames and its timing.
