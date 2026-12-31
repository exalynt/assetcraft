---
docqet: capability
id: make-music
name: Make music
description: >-
  The agent has a piece made from its style, instruments, mood, tempo and key,
  sung or not.
stability: alpha
within: feature:music
used-by: [persona:coding-agent]
follows:
  - rule:sounds-made-equally-loud
  - rule:made-on-own-computers
uses: [concept:draft]
---

The tempo isn't always kept to, and a piece can end before the time that was
asked for.
