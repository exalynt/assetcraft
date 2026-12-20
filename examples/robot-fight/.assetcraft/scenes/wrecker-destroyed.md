---
assetcraft: scene
id: wrecker-destroyed
name: Wrecker is destroyed
description: >-
  Wrecker breaks apart in small blasts, its core goes, and the pieces fall and disintegrate.
size: [240, 160]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [120, 152]}
script:
  - wrecker: {play: destroyed, stay: true}
    add:
      - {shows: object:wrecker#destroyed-sound, volume: 0.9}
  - wait: 800
---
