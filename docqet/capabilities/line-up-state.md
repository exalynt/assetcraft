---
docqet: capability
id: line-up-state
name: Line up a state's effects and sounds
description: >-
  The game maker or the agent changes when, where and how loud each piece of a
  state comes on, and every scene with that state shows it so.
stability: alpha
within: feature:states
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:waiting-moves-with-its-moment
  - rule:breaking-change-refused
  - rule:doc-change-keeps-the-rest
uses: [concept:state, concept:cue]
---

A piece can wait for a cue, or follow a spot on the body. A still picture can
sway or turn without an animation. The state plays by itself, to hear and see
whether it's right.
