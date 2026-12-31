---
docqet: capability
id: draw-picture
name: Draw a picture from a description
description: >-
  The agent has a character, an item or a background drawn, with several to
  choose from, and can give other pictures to go by.
stability: alpha
within: feature:pictures
used-by: [persona:coding-agent]
follows:
  - rule:made-on-own-computers
  - rule:same-request-same-art
uses: [concept:draft]
---

What comes out only looks like pixel art, until it's turned into it.
