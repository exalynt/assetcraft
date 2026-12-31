---
docqet: feature
id: animations
name: Animations
description: >-
  Movement from one sprite, with its timing changed and its pixels fixed
  without making it again.
within: area:art
solves:
  - problem: problem:characters-change-shape
    how: >-
      Every movement comes from the same sprite, in its own colors and at its
      size.
  - problem: problem:small-change-starts-over
    how: >-
      How long a pose is held, or a wrong pixel, is changed in the animation
      that's there.
---
