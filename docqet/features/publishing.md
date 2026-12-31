---
docqet: feature
id: publishing
name: Publishing
description: >-
  Choosing one version of an asset, clearing the others, and keeping enough to
  change it later.
within: area:delivery
solves:
  - problem: problem:small-change-starts-over
    how: >-
      What each asset was made from is kept with it, so a change starts from
      there and leaves the rest as it was.
    through: [capability:publish-asset, capability:change-published-asset]
  - problem: problem:tries-piling-up
    how: >-
      Settling on one version clears the others away, and what isn't wanted
      can be thrown away at any time.
    through:
      - capability:publish-asset
      - capability:discard-drafts
      - capability:delete-asset
  - problem: problem:existing-art-left-out
    how: Finished art from elsewhere is taken in as it is, and published like the rest.
    through: [capability:add-outside-art]
---
