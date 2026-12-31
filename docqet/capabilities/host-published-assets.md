---
docqet: capability
id: host-published-assets
name: Send published assets to storage
description: >-
  The agent sends each published asset to storage of the user's own, from
  where the finished project loads it.
stability: prototype
within: feature:asset-hosting
used-by: [persona:coding-agent]
follows:
  - rule:hosted-files-never-change
  - rule:storage-keys-never-in-the-project
  - rule:one-place-holds-up-no-other
uses: [concept:published-asset]
---

It works with any provider of S3-compatible storage, and none is ever needed.
The user gives the keys for it themselves, once on each computer.

What's published later goes there by itself. What couldn't be sent can be sent
afterwards.
