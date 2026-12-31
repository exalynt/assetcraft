---
docqet: capability
id: pack-small-sounds
name: Join small sounds into packs
description: >-
  The agent has an object's small sounds joined into a few larger files in
  storage, so that hundreds don't load one by one.
stability: prototype
within: feature:asset-hosting
used-by: [persona:coding-agent]
follows:
  - rule:hosted-files-never-change
uses: [concept:published-asset]
---

Music isn't joined, since it plays while it loads. Each sound is still there by
itself too.

An object's sounds go together, unless its description says which ones do, or
that none do. A sound that's moved to another pack leaves the one it was in.
