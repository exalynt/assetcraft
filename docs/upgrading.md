# Moving from an older version

## From a version with groups, or with `.assetcraft/assets/`

The project now has its own file, collections replace groups, and drafts, published files and sources have separate folders. There's no
automatic migration. Ask your agent to make these changes by following [the file format](format.md), and then run `assetcraft validate`:

1. Turn the collection that described the whole project into `.assetcraft/project.md`, with `assetcraft: project` and no `id`.
2. Turn each group into a collection. Replace an object's `groups` and `within` with `collections`, and remove any `status`.
3. Move the drafts in `.assetcraft/assets/<object>/` to `.assetcraft/drafts/<object>/`.
4. Move each `<kind>/<asset>/` folder that has a `source.json` to `.assetcraft/sources/<object>/<kind>/<asset>/`.
5. Publish each asset again, which puts the finished file in `.assetcraft/published/`.

Some commands changed too:

| Before | Now |
| --- | --- |
| `assetcraft accept` | `assetcraft publish` |
| `assetcraft reopen` | Removed. [Work on the asset again](publishing.md#change-it-later) instead |
| `assetcraft scene <file>.yaml` | `assetcraft sequence <file>.yaml` |

## From a clone, before 0.2.0

assetcraft used to link its skills and command to a clone.

1. Run `./bin/assetcraft remove` in that clone, to remove the old command.
2. [Install assetcraft](getting-started.md#install). This replaces any leftover links with copies.
3. Delete the clone, if you don't need it.
