---
docqet: capability
id: cut-sound
name: Keep a part of a sound
description: >-
  The agent keeps one word of a line, a hit without the silence before it, or a
  tune that ends sooner.
stability: alpha
within: feature:sound-editing
used-by: [persona:coding-agent]
follows:
  - rule:sound-edits-make-another-version
  - rule:sounds-made-equally-loud
uses: [concept:draft]
---

When a sound is heard is said, but not where a word starts, so the game maker
picks among cuts by ear.
