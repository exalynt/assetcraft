---
docqet: capability
id: show-work-on-board
name: Show work on a board
description: >-
  The agent puts what it's asking about on a board, and gives the game maker
  the link to it.
stability: alpha
within: feature:canvas
used-by: [persona:coding-agent]
follows:
  - rule:only-this-computer-uses-the-canvas
  - rule:agent-leaves-own-boards-alone
  - rule:board-links-keep-working
uses: [concept:board]
---

Each round of changes goes on the same board, and whatever the agent makes
later comes with the link to the board that has it. What the game maker is
looking at stays where it is.
