---
docqet: capability
id: speak-line
name: Have a character say a line
description: >-
  The agent has a line spoken in the character's own voice, as often as it takes
  to get it right.
stability: alpha
within: feature:voices
used-by: [persona:coding-agent]
follows:
  - rule:character-keeps-its-voice
  - rule:sounds-made-equally-loud
  - rule:made-on-own-computers
uses: [concept:saved-voice, concept:draft]
---
