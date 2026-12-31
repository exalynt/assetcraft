---
docqet: tradeoff
id: stretching-loses-the-middle
name: What stretches keeps only its corners
kind: product
on: [capability:make-button-states, capability:make-stretching-panel]
description: >-
  A button or a panel that fits any size repeats one line of pixels between
  its corners, instead of keeping all of the drawing.
benefit: >-
  One drawing fits every label and window, and no pixel is ever scaled.
drawback: >-
  A crack or a nail in the middle of an edge is lost, unless a button keeps the
  size it was drawn in.
---
