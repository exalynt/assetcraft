---
docqet: rule
id: hosted-files-never-change
name: What's in storage is never overwritten or deleted
kind: product
description: >-
  A version that's published later is another file beside the earlier one, so
  a project that's already released goes on loading what it was built with.
uses: [concept:published-asset]
---

A file that's damaged there isn't overwritten either. The user is told which it
is, and deletes it themselves before it's sent again. Files that nothing needs
anymore are the user's to delete too.
