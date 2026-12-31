---
docqet: capability
id: put-art-on-character
name: Put art on something that moves
description: >-
  Clothes, gear or dirt that's drawn once goes along with a character through
  all of its animations, or sits on a still picture.
stability: alpha
within: feature:overlays
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:outdated-art-is-told
uses: [concept:draft]
---

The animations themselves don't change. One piece can come in several versions,
such as more and more mud.
