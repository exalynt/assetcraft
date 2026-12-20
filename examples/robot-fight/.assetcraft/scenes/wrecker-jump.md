---
assetcraft: scene
id: wrecker-jump
name: Wrecker jumps
description: >-
  Wrecker jumps straight up, and dust rolls out where it lands.
size: [160, 144]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [72, 140]}
script:
  - wrecker: {play: jump}
    add:
      - {shows: object:combat#landing, follows: wrecker, at: [58, 120], after: wrecker.land}
  - wait: 600
---
