---
assetcraft: scene
id: wrecker-shoot
name: Wrecker shoots
description: >-
  Wrecker fires out of its claw, with the flash, the shot and the sound.
size: [240, 160]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [76, 152]}
script:
  - wrecker: {play: shoot}
    add:
      - {shows: object:wrecker#muzzle, follows: wrecker, at: [110, 70], after: wrecker.fire}
      - {shows: object:wrecker#shot, at: [130, 94], to: [290, 94], ms: 700, after: wrecker.fire}
      - {shows: object:wrecker#shoot-sound, volume: 0.7}
  - wait: 600
---
