---
docqet: feature
id: asset-hosting
name: Asset hosting
description: >-
  Keeping published assets in storage of the user's own, where the finished
  project loads them from.
within: area:delivery
solves:
  - problem: problem:project-too-large-to-share
    how: >-
      Finished assets can stay out of the project's history, since they're in
      storage and can be had back from there.
    through: [capability:host-published-assets, capability:restore-published-files]
  - problem: problem:too-many-small-files
    how: Small sounds are joined, so a few files are loaded and not hundreds.
    through: [capability:pack-small-sounds, capability:host-published-assets]
---
