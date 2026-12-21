# Moving from an older version

## From a version with groups, or with `.assetcraft/assets/`

The project has a doc of its own now, collections do what groups did, and drafts, published files and what they're made
from each have their own folder. Nothing moves an older project over: ask your agent to do it by hand, by
[the file format](format.md), and to run `assetcraft validate` when it's done.

- The collection that was the whole project is `.assetcraft/project.md`, with `assetcraft: project` and no `id`.
- Each group is a collection. An object's `groups` and `within` are its `collections`, and a doc has no `status`.
- In `.assetcraft/assets/<object>/`, the files are drafts, so they go to `.assetcraft/drafts/<object>/`. What's in
  `<kind>/<asset>/` with a `source.json` goes to `.assetcraft/sources/<object>/<kind>/<asset>/`.
- Then publish each asset again, which puts its finished file in `.assetcraft/published/`.

`assetcraft accept` is `assetcraft publish`, `assetcraft reopen` is gone, and `assetcraft scene <file>.yaml` is
`assetcraft sequence <file>.yaml`.

## From a clone, before 0.2.0

assetcraft used to link the skills and the command to a clone. Run
`./bin/assetcraft remove` in that clone first, so the old command is out of the
way, then [install it](getting-started.md#install). A link left over is replaced by a copy. You can
delete the clone afterwards.
