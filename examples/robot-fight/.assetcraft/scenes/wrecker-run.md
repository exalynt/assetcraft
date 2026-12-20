---
assetcraft: scene
id: wrecker-run
name: Wrecker runs
description: >-
  Wrecker runs in place, with a footstep each time a foot comes down.
size: [160, 144]
repeat: true
objects:
  - {shows: object:wrecker#run, at: [72, 140]}
script:
  - wrecker: {play: run, ms: 992}
    # Each sound stops with the loop, so that it starts over without a jump.
    add:
      - {shows: object:wrecker#step-sound, after: wrecker.step, ms: 868, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: wrecker.step-2, ms: 620, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: wrecker.step-3, ms: 372, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: wrecker.step-4, ms: 124, volume: 0.5}
---
