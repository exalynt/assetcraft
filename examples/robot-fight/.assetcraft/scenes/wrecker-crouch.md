---
assetcraft: scene
id: wrecker-crouch
name: Wrecker crouches
description: >-
  Wrecker drops into its low guard and stays there for a moment. No effects belong to it.
size: [160, 144]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [72, 140]}
script:
  - wrecker: {play: crouch, stay: true}
  - wait: 800
---
