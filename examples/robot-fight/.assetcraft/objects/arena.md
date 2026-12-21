---
assetcraft: object
id: arena
name: The arena
description: Where the fight is, a wet rooftop in a neon city of the future, with a storm over it.
look: >-
  Colorful science fiction, sleek and cool. A violet and blue evening sky, dark towers with cyan, pink and amber neon, and a wet floor that mirrors them. Never cute or cartoonish
never: A scrapyard, dull browns and grays, anything childish.
assets:
  - id: arena
    type: backdrop
    description: >-
      427x240, standing still. A wet rooftop between neon towers, with a wide sky for the storm and a flat, clear, mirroring floor along the bottom quarter.
  - id: rain-far
    type: effect
    description: >-
      A loop, 427x240. Thin, slanted rain behind the robots.
  - id: rain-near
    type: effect
    description: >-
      A loop, 427x240. Fewer, longer drops in front of the robots, that splash on the floor.
  - id: rain-far-ends
    type: effect
    description: >-
      Under 2 s, once. The rain behind the robots as it stops, with fewer and fewer drops. It goes on from the loop.
  - id: rain-near-ends
    type: effect
    description: >-
      Under 2 s, once. The same for the rain in front of them, until the last drops have splashed.
  - id: splatter
    type: effect
    description: >-
      A loop. Raindrops that burst on something that stands in the rain. It follows the head, the shoulder and the arm of each robot.
    with: [object:arena#rain-near]
  - id: lightning
    type: effect
    description: >-
      427x240, behind the robots. Forked bolts strike down in the sky in a double flash that lights the clouds, for the game to play now and then.
  - id: rain-sound
    type: sfx
    description: >-
      A loop of 20 s or more. Steady, heavy rain on a metal platform.
    with: [object:arena#rain-far, object:arena#rain-near]
  - id: thunder-near
    type: sfx
    description: >-
      3 to 4 s. A sharp crack right overhead, then a deep, rolling boom.
    with: object:arena#lightning
  - id: thunder-far
    type: sfx
    description: >-
      4 to 5 s. A low, slow rumble from far off.
    with: object:arena#lightning
states:
  - id: rooftop
    pieces:
      - {shows: object:arena#arena}
  - id: raining
    description: The rain in front of everything, with its sound.
    pieces:
      - {shows: object:arena#rain-near}
      - {shows: object:arena#rain-sound, volume: 0.25}
  - id: rain-stopping
    description: The rain in front of everything gets thinner and quieter, until it's over.
    pieces:
      - {shows: object:arena#rain-near-ends}
      - {shows: object:arena#rain-sound, ms: 600, volume: 0.1}
      - {shows: object:arena#rain-sound, ms: 1100, volume: 0.09}
      - {shows: object:arena#rain-sound, ms: 1600, volume: 0.06}
---
