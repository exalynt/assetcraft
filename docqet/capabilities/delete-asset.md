---
docqet: capability
id: delete-asset
name: Delete an asset
description: >-
  An asset is taken out of the project, with its drafts and what it was made
  from.
stability: alpha
within: feature:publishing
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:nothing-deleted-without-a-yes
  - rule:hand-changes-not-lost
  - rule:asset-in-use-not-deleted
uses: [concept:draft, concept:published-asset]
---
