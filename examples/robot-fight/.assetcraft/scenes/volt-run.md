---
assetcraft: scene
id: volt-run
name: Volt runs
description: >-
  Volt runs in place, with a footstep each time a foot comes down.
size: [160, 144]
repeat: true
objects:
  - {shows: object:volt#run, at: [72, 140]}
script:
  - volt: {play: run, ms: 992}
    # Each sound stops with the loop, so that it starts over without a jump.
    add:
      - {shows: object:volt#step-sound, after: volt.step, ms: 868, volume: 0.5}
      - {shows: object:volt#step-sound, after: volt.step-2, ms: 620, volume: 0.5}
      - {shows: object:volt#step-sound, after: volt.step-3, ms: 372, volume: 0.5}
      - {shows: object:volt#step-sound, after: volt.step-4, ms: 124, volume: 0.5}
---
