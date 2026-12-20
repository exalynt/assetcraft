---
assetcraft: scene
id: wrecker-walk
name: Wrecker walks
description: >-
  Wrecker walks in place, with a footstep each time a foot comes down.
size: [160, 144]
repeat: true
objects:
  - {shows: object:wrecker#walk, at: [72, 140]}
script:
  - wrecker: {play: walk, ms: 744}
    # Each sound stops with the loop, so that it starts over without a jump.
    add:
      - {shows: object:wrecker#step-sound, after: wrecker.step, ms: 651, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: wrecker.other-step, ms: 279, volume: 0.5}
---
