---
docqet: capability
id: give-character-voice
name: Give a character a voice
description: >-
  The agent designs a voice from a description, and once the game maker has
  picked one by ear, saves it for the character.
stability: alpha
within: feature:voices
used-by: [persona:coding-agent]
follows:
  - rule:character-keeps-its-voice
  - rule:real-voice-only-with-agreement
  - rule:made-on-own-computers
uses: [concept:saved-voice]
---

A robot, a radio or a ghost is a plain voice that every line is changed in the
same way after. When that way is changed later, the lines the project has stay as
they were, and it's said how to make each again.
