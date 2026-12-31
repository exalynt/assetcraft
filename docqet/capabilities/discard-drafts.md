---
docqet: capability
id: discard-drafts
name: Throw drafts away
description: >-
  One version, an asset's drafts or all of an object's drafts are deleted, and
  what's published stays.
stability: alpha
within: feature:publishing
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:drafts-change-nothing-published
  - rule:nothing-deleted-without-a-yes
uses: [concept:draft]
---

A draft that another draft is made from stays until that one is done.
