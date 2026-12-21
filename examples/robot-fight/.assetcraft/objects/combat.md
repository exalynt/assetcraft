---
assetcraft: object
id: combat
name: Combat
description: Effects and sounds that both robots use.
assets:
  - id: light-hit
    type: effect
    description: >-
      A quick, sharp spark where a light attack lands.
    with: [object:volt#light, object:wrecker#light]
  - id: heavy-hit
    type: effect
    description: >-
      A big starburst with sparks and shards where a heavy attack lands.
    with: [object:volt#heavy, object:wrecker#heavy]
  - id: landing
    type: effect
    description: >-
      Dust rolling out along the floor from a heavy landing.
    with: [object:volt#jump, object:wrecker#jump]
  - id: blast
    type: effect
    description: >-
      A small blast sized for a robot 64 tall, for the bursts that run over it as it breaks up.
    with: [object:volt#destroyed, object:wrecker#destroyed]
  - id: core-blast
    type: effect
    description: >-
      The core goes. Light is sucked in, then a white flash, a fireball, a ring through the air and one along the floor, and smoke.
    with: [object:volt#destroyed, object:wrecker#destroyed]
  - id: sparks
    type: effect
    description: >-
      A loop. Small electric sparks from a torn plate, for the last stage of damage.
    with: [object:volt#damage, object:wrecker#damage]
  - id: smoke
    type: effect
    description: >-
      A loop. A thin line of dark smoke, for the last stage of damage.
    with: [object:volt#damage, object:wrecker#damage]
  - id: fall-sound
    type: sfx
    description: >-
      A heavy armored robot crashing down flat on its back: one huge metal crash with rattling plates.
    with: [object:volt#knockdown, object:wrecker#knockdown]
  - id: whoosh
    type: sfx
    description: >-
      A short, heavy swipe through the air, for anything that lunges or flies.
    with: [object:volt#flying-kick, object:wrecker#charge]
  - id: shadow
    type: effect
    description: >-
      A loop that never changes. A soft, flat shadow under a robot's feet, so that it stands on the wet floor.
    with: [object:volt#stand, object:wrecker#stand]
---

