---
docqet: capability
id: compare-assets-on-boards
name: Compare assets side by side
description: >-
  The game maker puts any of the project's art and sounds beside each other on
  boards, at their true size, to choose between them.
stability: alpha
within: feature:canvas
used-by: [persona:game-maker]
follows:
  - rule:hand-changes-not-lost
  - rule:only-this-computer-uses-the-canvas
uses: [concept:board, concept:draft, concept:published-asset]
---

All the versions of an asset are shown together, what's published among them.
A new version comes up by itself beside the others. Each board is left as it
was when another is opened.
