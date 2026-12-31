---
docqet: feature
id: handoff
name: Handoff
description: >-
  The files, timings and states that the project's code loads.
within: area:delivery
solves:
  - problem: problem:code-out-of-step-with-art
    how: >-
      The code is told each asset's frames and times, and told again when they
      change, so none of them is written in the code.
    through: [capability:describe-assets-for-code, capability:copy-published-assets]
  - problem: problem:hits-out-of-step
    how: >-
      The code is told when and where each piece of a state comes on, so a hit
      lands in the project as it was lined up.
    through: [capability:describe-assets-for-code]
---
