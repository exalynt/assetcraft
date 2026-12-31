---
docqet: capability
id: touch-up-picture
name: Fix a picture by hand
description: >-
  A few pixels are changed in a pixel art editor and taken back as another
  version. Colors that are new to it are named.
stability: alpha
within: feature:pictures
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:finished-art-is-true-pixels
  - rule:changed-picture-is-another-version
uses: [concept:draft]
---
