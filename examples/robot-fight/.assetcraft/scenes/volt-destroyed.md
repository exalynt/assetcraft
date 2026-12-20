---
assetcraft: scene
id: volt-destroyed
name: Volt is destroyed
description: >-
  Volt breaks apart in small blasts, its core goes, and the pieces fall and disintegrate.
size: [240, 160]
repeat: true
objects:
  - {shows: object:volt#stand, at: [120, 152]}
script:
  - volt: {play: destroyed, stay: true}
    add:
      - {shows: object:volt#destroyed-sound, volume: 0.9}
  - wait: 800
---
