---
docqet: capability
id: layer-sound
name: Put one sound on another
description: >-
  The agent puts beeps between the words of a line, a whir before it or a hum
  under it, and it plays as one sound.
stability: alpha
within: feature:sound-editing
used-by: [persona:coding-agent]
follows:
  - rule:sound-edits-make-another-version
uses: [concept:published-asset, concept:state]
---

What's put on is a published sound or a plain tone. Two sounds that the project
can play at once are a state instead.
