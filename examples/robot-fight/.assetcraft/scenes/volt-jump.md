---
assetcraft: scene
id: volt-jump
name: Volt jumps
description: >-
  Volt jumps straight up, and dust rolls out where it lands.
size: [160, 144]
repeat: true
objects:
  - {shows: object:volt#stand, at: [72, 140]}
script:
  - volt: {play: jump}
    add:
      - {shows: object:combat#landing, follows: volt, at: [60, 120], after: volt.land}
  - wait: 600
---
