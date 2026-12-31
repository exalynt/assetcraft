"""The commands that read a game's docs, and what's written in them as its assets are made."""
import json

import pytest
from games import ROBOT

from assetcraft.shared.kept import copies

PROJECT = ".assetcraft/project.md"
SWAMP = """---
assetcraft: collection
id: swamp
name: The swamp
description: Murky greens.
colors: ['#203010', '#80a040']
---
"""
TOAD = """---
assetcraft: object
id: toad
name: Bog toad  # he's fat
description: A fat toad that blocks the path.
collections: [collection:swamp]
look: a fat green toad with gold eyes
assets:
  - id: idle
    type: animation
  # the one everybody hears
  - {id: croak, type: sfx, with: 'object:toad#idle'}
---
He never jumps. See object:toad#croak.
"""


@pytest.fixture
def bog(game):
    """The project, and two docs in no particular place."""
    game.run('init "Bog and Ember"')
    game.replace(PROJECT, "^description:$", "description: A sleepy bog that is up to something.")
    game.replace(PROJECT, "^# never:", "never:")
    game.write(".assetcraft/any/where/1.md", SWAMP)
    game.write(".assetcraft/toad.md", TOAD)
    return game


def croaks(game):
    for seed in (1, 2):
        game.made("toad", f"croak-s{seed}.mp3", b"croak %d" % seed, kind="sfx", what="croak", text="a croak", seed=seed)


def test_a_project_is_started_once(bog):
    before = bog.read(PROJECT)
    bog.run("init Another")
    assert bog.read(PROJECT) == before


# docqet:verifies capability:learn-what-fits
def test_show_has_what_is_written_under_all_that_an_object_belongs_to(bog):
    bog.write(PROJECT, bog.read(PROJECT) + "A pixel is 3 on the screen.\n")
    bog.write(".assetcraft/any/where/1.md", SWAMP + "Frogs are 64 wide.\n")
    said = bog.run("show toad")
    places = [said.index(part) for part in ("A sleepy bog", "A pixel is 3", "Frogs are 64", "gold eyes", "He never jumps")]
    assert places[1] < places[2] < places[4]
    assert [d["notes"] for d in json.loads(bog.run("show toad --json"))["over"]] == ["A pixel is 3 on the screen.", "Frogs are 64 wide."]


# docqet:verifies rule:status-told-by-files
def test_whether_it_is_published_is_told_by_the_files_and_never_written_in_the_doc(bog):
    assert bog.states() == {"toad/idle": "not published", "toad/croak": "not published"}
    croaks(bog)
    assert "croak" in bog.run("list --collection swamp --type sfx --status draft")
    bog.run("publish .assetcraft/drafts/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    assert bog.read("art/toad/croak.mp3") == "croak 2"
    assert bog.states() == {"toad/idle": "not published", "toad/croak": "published"}
    assert bog.read(".assetcraft/toad.md") == TOAD


def test_one_that_is_published_stays_so_while_newer_versions_are_tried(bog):
    croaks(bog)
    bog.run("publish .assetcraft/drafts/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    assert "croak" not in bog.run("list --status draft")
    croaks(bog)
    assert bog.states()["toad/croak"] == "published"
    for status in ("draft", "published"):
        assert "croak" in bog.run(f"list --status {status}")
    assert "croak" not in bog.run('list --status "not published"')


# docqet:verifies capability:find-asset
def test_an_asset_is_found_by_the_words_it_was_made_with(bog):
    croaks(bog)
    bog.made("newt", "hiss.mp3", b"hiss", kind="sfx", what="hiss", text="a wet hiss, close and dry")
    bog.run("publish newt/hiss")
    assert "hiss" in (said := bog.run("list --find 'dry hiss'")) and "croak" not in said
    [toad] = json.loads(bog.run("list toad --find 'a croak' --json"))["objects"]
    assert toad["id"] == "toad" and [x["name"] for x in toad["assets"]] == ["toad/croak"]
    assert "hiss" not in bog.run("list toad --find hiss")
    bog.refuses("list frog")


# docqet:verifies capability:rename-in-project
def test_an_id_is_renamed_everywhere(bog):
    croaks(bog)
    bog.run("publish .assetcraft/drafts/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    ROBOT.save(bog.root / "skin.png")
    bog.run("add skin.png --name toad/skin")
    bog.run("publish toad/skin")
    bog.run("change collection:swamp '{colors: .assetcraft/published/toad/skin.png}'")
    bog.run("rename object:toad object:bog-toad")
    bog.run("rename collection:swamp collection:the-swamp")
    bog.run("validate")
    text = bog.read(".assetcraft/bog-toad.md")
    assert "See object:bog-toad#croak" in text and "with: 'object:bog-toad#idle'" in text and "[collection:the-swamp]" in text
    assert "colors: .assetcraft/published/bog-toad/skin.png" in bog.read(".assetcraft/any/where/1.md")
    source = bog.record("bog-toad/croak", "sfx")
    assert list(source["finished"]) == [".assetcraft/published/bog-toad/croak.mp3"]
    assert list(copies(source)) == ["art/toad/croak.mp3"], "the game's own path is the game's to change"
    assert "a croak" in bog.run("show bog-toad/croak")
