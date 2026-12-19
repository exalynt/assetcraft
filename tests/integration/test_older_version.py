"""What an assetcraft from before 0.3 left is moved."""
import json
import re

import pytest
from games import blocks


@pytest.fixture
def older(game):
    crate = blocks(((150, 100, 50), (6, 10, 26, 30)), size=(32, 32))
    for folder in (game.root / "art", game.root / ".assets" / "crate"):
        folder.mkdir(parents=True)
        crate.save(folder / "crate.png")
    made = {"kind": "pixelate", "what": "crate", "file": "crate.png", "from": [".assets/crate/idea-s1.png"]}
    game.write(".assets/crate/prompts.jsonl", json.dumps(made) + "\n")
    game.write(".assets/crate/fall.yaml", "{name: crate/fall, things: [{sprite: ../../art/crate.png, until: 9, throw: {}}, {sprite: crate.png, until: 9}]}\n")
    game.write("art/break.mp3", "broken")
    game.write(".assetcraft/sources/crate/sfx/break/source.json", json.dumps(
        {"name": "crate/break", "kind": "sfx", "accepted": "2026-01-01", "to": "art/break.mp3", "from": "break", "file": "break-s1.mp3",
         "game": {"art/break.mp3": ""}}))
    game.write(".assetcraft/sources/crate/plan.md", "- no nails\n")
    game.write(".assetcraft/collections/yard.md", "# Yard\nCovers: the yard\n")
    return game


def test_everything_is_moved_and_still_works(older):
    older.run("init Sheds")
    assert not (older.root / ".assets").exists() and not (older.root / ".assetcraft" / "sources").exists()
    older.run("scene crate/fall")  # whose pictures are found from where it is now
    assert re.search("break +sfx +accepted +art/break.mp3", older.run("list"))
    assert '".assetcraft/assets/crate/idea-s1.png"' in older.read(".assetcraft/assets/crate/prompts.jsonl")


def test_what_has_to_be_written_again_is_told(older):
    said = older.run("init Sheds")
    assert "plan.md" in said and "no frontmatter: .assetcraft/collections/yard.md" in said
