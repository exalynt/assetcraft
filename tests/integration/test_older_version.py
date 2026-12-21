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
    older.run("sequence crate/fall")  # whose pictures are found from where it is now
    assert re.search("break +sfx +published +art/break.mp3", older.run("list"))
    assert '".assetcraft/assets/crate/idea-s1.png"' in older.read(".assetcraft/assets/crate/prompts.jsonl")


def test_what_has_to_be_written_again_is_told(older):
    said = older.run("init Sheds")
    assert "plan.md" in said and "no frontmatter: .assetcraft/collections/yard.md" in said


@pytest.fixture
def with_scenes(game):
    """Accepted, as it was called, when a sequence was called a scene, and worked on since."""
    crate = blocks(((150, 100, 50), (6, 10, 26, 30)), size=(32, 32))
    game.write(".assetcraft/.gitignore", "/assets/*/*\n!/assets/*/animation/\n!/assets/*/scene/\n")
    kept = game.assets("crate") / "scene" / "fall"
    (kept / "fall").mkdir(parents=True)
    crate.save(kept / "fall" / "crate.png")
    game.write(".assetcraft/assets/crate/scene/fall/fall.yaml", "{name: crate/fall, things: [{sprite: fall/crate.png, until: 9, throw: {}}]}\n")
    game.write(".assetcraft/assets/crate/scene/fall/source.json", json.dumps(
        {"name": "crate/fall", "kind": "scene", "accepted": "2026-01-01", "to": "art/fall.webp", "from": "fall", "game": {"art/fall.webp": ""}}, indent=1))
    game.write("art/fall.webp", "")
    return game


def test_what_was_kept_of_a_scene_is_a_sequence(with_scenes):
    assert "`assetcraft init` moves it" in with_scenes.run("validate")
    with_scenes.run("init Sheds")
    assert "!/assets/*/sequence/" in with_scenes.read(".assetcraft/.gitignore") and "scene" not in with_scenes.read(".assetcraft/.gitignore")
    assert with_scenes.states() == {"crate/fall": "published"} and not (with_scenes.assets("crate") / "scene").exists()
    with_scenes.run("sequence crate/fall")
    with_scenes.git("add", "art")
    with_scenes.git("commit", "-qm", "the game's")
    assert "WARNING" not in with_scenes.run("publish crate/fall")


def test_throwing_drafts_away_leaves_what_was_kept_of_a_scene(with_scenes):
    with_scenes.write(".assetcraft/assets/crate/notes.txt", "a draft")
    with_scenes.run("clean crate --yes")
    assert (with_scenes.assets("crate") / "scene/fall/source.json").is_file()


def test_a_draft_of_a_scene_has_to_be_made_again(with_scenes):
    with_scenes.run("init Sheds")
    with_scenes.run("sequence crate/fall")
    log = with_scenes.read(".assetcraft/assets/crate/prompts.jsonl")
    with_scenes.write(".assetcraft/assets/crate/prompts.jsonl", log.replace('"sequence"', '"scene"'))
    assert "assetcraft sequence" in with_scenes.refuses("publish crate/fall")


def test_the_status_that_docs_had_is_taken_out(older):
    toad = "---\nassetcraft: object\nid: toad\nname: Toad\ndescription: Fat.\nassets:\n  - id: croak\n    type: sfx\n{}---\n"
    older.run("init Sheds")
    older.write(".assetcraft/toad.md", toad.format("    status: accepted\n"))
    assert older.states()["toad/croak"] == "not published", "only the files say so"
    assert "toad.md: has a `status`" in older.call("validate").stdout
    older.run("init")
    assert older.read(".assetcraft/toad.md") == toad.format("") and "status" not in older.call("validate").stdout
