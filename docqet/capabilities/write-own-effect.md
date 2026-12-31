---
docqet: capability
id: write-own-effect
name: Write an effect of the project's own
description: >-
  When no ready-made effect fits, the agent writes one in code, and it's used
  like the others.
stability: alpha
within: feature:visual-effects
used-by: [persona:coding-agent]
follows:
  - rule:effect-code-is-confined
  - rule:published-asset-can-be-remade
uses: [concept:draft, concept:published-asset]
---

What was made with it stays as it was when its code changes.
