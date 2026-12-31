---
docqet: capability
id: turn-into-pixel-art
name: Turn a picture into true pixel art
description: >-
  The agent has a large picture made into a finished one: without its
  background, in few colors, its own or another picture's.
stability: alpha
within: feature:pictures
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:drawn-art-has-a-standard-size
  - rule:changed-picture-is-another-version
uses: [concept:draft]
---

Pictures that belong together can share their colors and the size of a pixel.
