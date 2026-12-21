---
assetcraft: object
id: combat
name: Combat
description: Effects and sounds that both robots use.
assets:
  - id: light-hit
    type: effect
    status: accepted
    description: >-
      A quick, sharp spark where a light attack lands.
    with: [object:volt#light, object:wrecker#light]
  - id: heavy-hit
    type: effect
    status: accepted
    description: >-
      A big starburst with sparks and shards where a heavy attack lands.
    with: [object:volt#heavy, object:wrecker#heavy]
  - id: landing
    type: effect
    status: accepted
    description: >-
      Dust rolling out along the floor from a heavy landing.
    with: [object:volt#jump, object:wrecker#jump]
  - id: blast
    type: effect
    status: accepted
    description: >-
      A small blast sized for a robot 64 tall, for the bursts that run over it as it breaks up.
    with: [object:volt#destroyed, object:wrecker#destroyed]
  - id: core-blast
    type: effect
    status: accepted
    description: >-
      The core goes. Light is sucked in, then a white flash, a fireball, a ring through the air and one along the floor, and smoke.
    with: [object:volt#destroyed, object:wrecker#destroyed]
  - id: sparks
    type: effect
    status: accepted
    description: >-
      A loop. Small electric sparks from a torn plate, for the last stage of damage.
    with: [object:volt#damage, object:wrecker#damage]
  - id: smoke
    type: effect
    status: accepted
    description: >-
      A loop. A thin line of dark smoke, for the last stage of damage.
    with: [object:volt#damage, object:wrecker#damage]
---

