---
assetcraft: scene
id: wrecker-heavy
name: Wrecker heavy attack
description: >-
  Wrecker slams its claw down, and the floor cracks where it lands.
size: [240, 160]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [76, 152]}
script:
  - wrecker: {play: heavy}
    add:
      - {shows: object:wrecker#slam, follows: wrecker, at: [108, 120], after: wrecker.hit}
      - {shows: object:wrecker#heavy-sound, volume: 0.7}
  - wait: 700
---
