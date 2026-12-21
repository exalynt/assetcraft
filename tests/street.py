"""A robot with its states, and the street that it slides by in, as docs for the tests to change."""

ROBOT_MD = """---
assetcraft: object
id: robot
name: Robot
description: It slides.
assets:
  - {id: robot, type: sprite}
  - {id: slide, type: animation, cues: {there: 2}}
  - {id: beep, type: sfx}
states:
  # How it is.
  - id: waiting
    pieces:
      - {shows: object:robot#robot}
  - id: sliding
    pieces:
      - {shows: object:robot#slide}
      - {shows: object:robot#beep, after: slide.there}  # as it stops
---
"""
STREET = """---
assetcraft: scene
id: street
name: The street
description: It slides by.
size: [160, 90]
objects:
  - {shows: object:robot, at: [40, 80]}
script:
  - robot: {play: sliding}
---
"""
OBJECT, SCENE = ".assetcraft/objects/robot.md", ".assetcraft/scenes/street.md"
