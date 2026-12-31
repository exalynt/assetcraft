# Moving from an older version

## From a version before 0.4.0

What your assets were made from is now kept in far fewer files: one records file for each object, and each drawing once. Until a project is
converted, assetcraft stops and tells you to do this:

1. Update assetcraft on every computer that works on the project. An older version would find nothing published.
2. Commit `.assetcraft/`, so that git has the old files.
3. Run `assetcraft convert`. It tries the conversion, checks every record and file, and changes nothing.
4. Run `assetcraft convert --yes`, and commit `.assetcraft/` again.

Published files, your project's copies and the manifest stay the same. If a branch from before the conversion adds or changes assets, convert
that branch too before you merge it.

## From a version with groups, or with `.assetcraft/assets/`

The project now has its own file, collections replace groups, and drafts, published files and sources have separate folders. There's no
automatic migration. Ask your agent to make these changes by following [the file format](format.md), and then run `assetcraft validate`:

1. Turn the collection that described the whole project into `.assetcraft/project.md`, with `assetcraft: project` and no `id`.
2. Turn each group into a collection. Replace an object's `groups` and `within` with `collections`, and remove any `status`.
3. Move the drafts in `.assetcraft/assets/<object>/` to `.assetcraft/drafts/<object>/`.
4. Move each `<kind>/<asset>/` folder that has a `source.json` to `.assetcraft/sources/<object>/<kind>/<asset>/`.
5. Commit `.assetcraft/`, and [convert it](#from-a-version-before-040).
6. Publish each asset again, which puts the finished file in `.assetcraft/published/`.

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
