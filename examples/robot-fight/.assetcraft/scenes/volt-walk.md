---
assetcraft: scene
id: volt-walk
name: Volt walks
description: >-
  Volt walks in place, with a footstep each time a foot comes down.
size: [160, 144]
repeat: true
objects:
  - {shows: object:volt#walk, at: [72, 140]}
script:
  - volt: {play: walk, ms: 992}
    # Each sound stops with the loop, so that it starts over without a jump.
    add:
      - {shows: object:volt#step-sound, after: volt.step, ms: 868, volume: 0.5}
      - {shows: object:volt#step-sound, after: volt.other-step, ms: 372, volume: 0.5}
---
