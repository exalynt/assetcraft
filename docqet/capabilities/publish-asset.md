---
docqet: capability
id: publish-asset
name: Publish the chosen version
description: >-
  The agent makes the version that was picked the one the project has, kept
  with what it was made from, and the other versions go.
stability: alpha
within: feature:publishing
used-by: [persona:coding-agent]
follows:
  - rule:published-asset-can-be-remade
  - rule:drafts-change-nothing-published
  - rule:nothing-deleted-without-a-yes
  - rule:several-versions-need-one-named
  - rule:hand-changes-not-lost
uses: [concept:draft, concept:published-asset]
---

Versions are told apart by a letter, or by a few words for what makes one
different, so that the agent and whoever picks mean the same one.

All that has only one version can be published at once: a whole object, or all
that's in a scene. One can also be published under another name, and then the
other versions stay to choose from.

An asset that would add more than 1 MB to the project is only published once
that's confirmed, since the project keeps it for good.
