---
docqet: capability
id: restore-published-files
name: Get published files back
description: >-
  The agent gets the published files that aren't on this computer back from
  storage, or checks that all of them could be had back.
stability: prototype
within: feature:asset-hosting
used-by: [persona:coding-agent]
follows:
  - rule:restored-files-are-the-published-ones
uses: [concept:published-asset]
---

When a file in storage is missing or damaged, the check says which.
