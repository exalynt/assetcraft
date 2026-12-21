---
assetcraft: object
id: hud
name: The interface
description: What's on the screen in a fight, and its menu.
look: >-
  Riveted dark steel with yellow edges, lit from the top left
assets:
  - id: health-frame
    type: ui
    description: >-
      A riveted steel frame for a health bar, dark and empty inside, that stretches.
  - id: health-fill-full
    type: ui
    description: >-
      What fills the frame, 7 pixels high, green, down to half of the health. It stretches sideways.
  - id: health-fill-half
    type: ui
    description: >-
      What fills the frame, 7 pixels high, yellow, down to a quarter. It stretches sideways.
  - id: health-fill-low
    type: ui
    description: >-
      What fills the frame, 7 pixels high, red, for the last quarter. It stretches sideways.
  - id: health-loss
    type: effect
    description: >-
      A hit on a health bar. The 34 pixels that were lost flash white with a burst of sparks, and then drain away toward what's left.
  - id: round-1-title
    type: effect
    description: >-
      427 wide, 1.4 s. ROUND 1 slams in, in blue steel letters on a dark band, gets a shine and tears apart sideways.
  - id: fight-title
    type: effect
    description: >-
      The same for FIGHT!, larger, and in gold and orange.
  - id: ko-title
    type: effect
    description: >-
      The same for K.O.!, the largest, in gold and orange.
  - id: button
    type: ui
    description: >-
      A chunky steel menu button with a yellow edge, blank, with its four states.
  - id: panel
    type: ui
    description: >-
      A riveted dark steel panel for menus, with bolts in its corners.
  - id: volt-portrait
    type: sprite
    description: >-
      48x48. Volt's head and shoulders, facing right.
  - id: wrecker-portrait
    type: sprite
    description: >-
      48x48. Wrecker's head and shoulders, facing right.
states:
  - id: full-health
    description: The left bar. A game flips the one on the right.
    pieces:
      - {shows: object:hud#health-frame, size: [146, 17]}
      - {shows: object:hud#health-fill-full, size: [134, 6], at: [73, 12]}
  - id: most-health
    description: After the first hit. Every hit takes a quarter, and has health-loss where the health ends then.
    pieces:
      - {shows: object:hud#health-frame, size: [146, 17]}
      - {shows: object:hud#health-fill-full, size: [100, 6], at: [56, 12]}
  - id: some-health
    description: Down to half.
    pieces:
      - {shows: object:hud#health-frame, size: [146, 17]}
      - {shows: object:hud#health-fill-half, size: [66, 6], at: [39, 12]}
  - id: low-health
    description: The last quarter.
    pieces:
      - {shows: object:hud#health-frame, size: [146, 17]}
      - {shows: object:hud#health-fill-low, size: [32, 6], at: [22, 12]}
  - id: no-health
    description: It's over.
    pieces:
      - {shows: object:hud#health-frame, size: [146, 17]}
  - id: volt-face
    pieces:
      - {shows: object:hud#panel, size: [52, 52]}
      - {shows: object:hud#volt-portrait, at: [26, 48]}
  - id: wrecker-face
    pieces:
      - {shows: object:hud#panel, size: [52, 52]}
      - {shows: object:hud#wrecker-portrait, at: [26, 48]}
---

