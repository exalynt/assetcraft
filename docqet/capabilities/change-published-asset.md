---
docqet: capability
id: change-published-asset
name: Change a published asset
description: >-
  The agent makes a new version from what a published asset was made from,
  months later or on another computer.
stability: alpha
within: feature:publishing
used-by: [persona:coding-agent]
follows:
  - rule:published-asset-can-be-remade
  - rule:drafts-change-nothing-published
  - rule:partial-change-keeps-the-rest
uses: [concept:draft, concept:published-asset]
---
