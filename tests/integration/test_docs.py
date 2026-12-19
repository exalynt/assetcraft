"""The commands that read a game's docs, and what's written in them as its assets are made."""
import json
import re

import pytest

SWAMP = """---
assetcraft: group
id: swamp
name: The swamp
kind: level
description: Murky greens.
colors: ['#203010', '#80a040']
---
"""
TOAD = """---
assetcraft: object
id: toad
name: Bog toad  # he's fat
description: A fat toad that blocks the path.
groups: [group:swamp]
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
    """A collection, and two docs in no particular place."""
    game.run('init "Bog and Ember"')
    collection = ".assetcraft/collections/bog-and-ember.md"
    game.replace(collection, "^description:$", "description: A sleepy bog that is up to something.")
    game.replace(collection, "^# never:", "never:")
    game.write(".assetcraft/any/where/1.md", SWAMP)
    game.write(".assetcraft/toad.md", TOAD)
    return game


def croaks(game):
    from assetcraft.shared.docs import working_on
    for seed in (1, 2):
        game.made("toad", f"croak-s{seed}.mp3", b"croak %d" % seed, kind="sfx", what="croak", text="a croak", seed=seed)
    working_on(game.root, "toad", "croak", "sfx")  # as `log` does when a model makes one


def test_a_new_collection_still_needs_a_description(game):
    game.run('init "Bog and Ember"')
    assert "it needs a `description`" in game.refuses("validate")


def test_docs_can_be_anywhere(bog):
    assert "3 docs, nothing wrong" in bog.run("validate")


def test_other_markdown_is_only_noted(bog):
    bog.write(".assetcraft/notes.md", "# Notes\n")
    assert "note: .assetcraft/notes.md: isn't one of the docs" in bog.run("validate")


@pytest.mark.parametrize("says", ["A sleepy bog", "never:.*blood.*collection:bog-and-ember", "palette '#203010,#80a040'", "gold eyes",
                                  "croak +sfx +to make", "He never jumps"])
def test_show_has_everything_an_object_has_to_fit(bog, says):
    assert re.search(says, bog.run("show toad"))


@pytest.mark.parametrize("old, new, says", [
    ("group:swamp", "group:castle", "group:castle, which there's no doc for"),
    ("type: animation", "type: cartoon", "#idle needs a `type`"),
    ("#idle'", "#hop'", "no entry for"),
    ("^look:", "looks:", "`looks` isn't a field"),
    ("type: animation", "type: animation\n    status: accepted", "says it's accepted, and nothing was"),
    ("^name:.*", "name: [", "isn't YAML"),
    ("id: croak", "id: idle", "#idle is in it twice"),
])
def test_validate_finds_what_is_wrong(bog, old, new, says):
    bog.replace(".assetcraft/toad.md", old, new)
    assert says in bog.refuses("validate")


def test_validate_finds_an_id_used_twice(bog):
    bog.write(".assetcraft/copy.md", TOAD)
    assert "is .assetcraft/copy.md already" in bog.refuses("validate")


def test_a_draft_and_then_the_accepted_one_are_written_in_the_doc(bog):
    croaks(bog)
    assert bog.read(".assetcraft/toad.md") == TOAD.replace("type: sfx,", "type: sfx, status: draft,")
    assert re.search("croak +sfx +draft +2 versions", bog.run("list --group swamp --type sfx"))
    bog.run("accept .assetcraft/assets/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    assert bog.read(".assetcraft/toad.md") == TOAD.replace("type: sfx,", "type: sfx, status: accepted,")
    assert bog.read("art/toad/croak.mp3") == "croak 2"
    assert bog.states() == {"toad/idle": "to make", "toad/croak": "accepted"}


def test_an_id_is_renamed_everywhere(bog):
    croaks(bog)
    bog.run("accept .assetcraft/assets/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    bog.run("rename object:toad object:bog-toad")
    bog.run("rename group:swamp group:the-swamp")
    bog.run("validate")
    text = bog.read(".assetcraft/bog-toad.md")
    assert "See object:bog-toad#croak" in text and "with: 'object:bog-toad#idle'" in text and "[group:the-swamp]" in text
    source = json.loads(bog.read(".assetcraft/assets/bog-toad/sfx/croak/source.json"))
    assert list(source["game"]) == ["art/toad/croak.mp3"], "the game's own path is the game's to change"
    assert "a croak" in bog.run("show bog-toad/croak")


def test_what_is_not_there_cannot_be_renamed(bog):
    bog.refuses("rename object:frog object:toad")
