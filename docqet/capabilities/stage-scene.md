---
docqet: capability
id: stage-scene
name: Stage a moment of the project
description: >-
  The game maker or the agent says what's in a moment of the project, where
  each thing stands and what it does, step by step.
stability: alpha
within: feature:scenes
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:waiting-moves-with-its-moment
  - rule:unmade-asset-is-no-mistake
  - rule:breaking-change-refused
  - rule:doc-change-keeps-the-rest
uses: [concept:scene, concept:state, concept:cue]
---

Things act together or one after another. Effects and sounds can be added to a
step, and the view can move, with what's far away going by more slowly.
