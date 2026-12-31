---
docqet: gap
id: uncommitted-version-replaced-silently
name: No warning when an uncommitted version is replaced
kind: product
on: [capability:publish-asset]
impact: damaging
likelihood: possible
reach: some
description: >-
  Publishing over a version that was never committed loses it, and nobody is
  told. That assumes the agent forgets to say so, as it's asked to.
---
