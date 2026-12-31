---
docqet: capability
id: copy-published-assets
name: Copy published assets into the project
description: >-
  The agent puts each published asset where the project loads it from, and
  again each time a new version is published.
stability: alpha
within: feature:handoff
used-by: [persona:coding-agent]
follows:
  - rule:hand-changes-not-lost
  - rule:nothing-deleted-without-a-yes
  - rule:one-place-holds-up-no-other
  - rule:assets-never-share-a-place
uses: [concept:published-asset, concept:project-copy]
---

The place is said once for the whole project, or for a group, an object or one
asset. More folders can have copies too. Each copy is the published file,
unchanged.
