---
docqet: capability
id: filter-sound
name: Change how a sound sounds
description: >-
  The agent has a sound come out as over a radio, through a wall, in a cave or
  from a robot.
stability: alpha
within: feature:sound-editing
used-by: [persona:coding-agent]
follows:
  - rule:sound-edits-make-another-version
  - rule:sounds-made-equally-loud
uses: [concept:draft]
---

What was done to a sound is kept with it, and the same again gives the same
sound.
