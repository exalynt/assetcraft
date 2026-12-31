---
docqet: capability
id: balance-sounds
name: Balance the project's sounds
description: >-
  The game maker or the agent says how loud each sound is beside the others.
stability: alpha
within: feature:sound-balance
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:sounds-made-equally-loud
  - rule:doc-change-keeps-the-rest
uses: [concept:state, concept:scene]
---

It goes for a sound wherever it plays, and what a state or a scene says comes on
top. The project's code is told the result. The agent only suggests where to
start, and the game maker changes it by ear. A quieter copy of one sound can be
made too, when the sound itself should differ.
