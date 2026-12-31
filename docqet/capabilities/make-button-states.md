---
docqet: capability
id: make-button-states
name: Make all the states of a button
description: >-
  The agent has one drawing of a button made into how it looks normally,
  pointed at, pressed and disabled.
stability: alpha
within: feature:interface-art
used-by: [persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:changed-picture-is-another-version
uses: [concept:draft]
---

It fits any size, or keeps its own when it's round or has a picture on it.
Light can be made to run over a button or a title too.
