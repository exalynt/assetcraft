---
assetcraft: scene
id: volt-crouch
name: Volt crouches
description: >-
  Volt drops into its low guard and stays there for a moment. No effects belong to it.
size: [160, 144]
repeat: true
objects:
  - {shows: object:volt#stand, at: [72, 140]}
script:
  - volt: {play: crouch, stay: true}
  - wait: 800
---
