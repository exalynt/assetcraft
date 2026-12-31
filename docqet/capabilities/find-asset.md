---
docqet: capability
id: find-asset
name: Find an asset
description: >-
  The agent finds one by any words in its name, its description or what it was
  made from, and sees how it was made and what the project has.
stability: alpha
within: feature:asset-catalog
used-by: [persona:coding-agent]
follows:
  - rule:status-told-by-files
  - rule:short-list-says-so
uses: [concept:asset]
---
