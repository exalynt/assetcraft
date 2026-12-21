"""How loud sounds are beside each other, on a game's files."""
import json

import pytest

POND = """---
assetcraft: object
id: pond
name: The pond
description: It's wet.
assets:
  # the frogs
  - {id: croak, type: sfx, description: Low.}
  - id: song  # by the reeds
    type: music
    volume: 0.4
---
"""
WHERE = ".assetcraft/objects/pond.md"


@pytest.fixture
def pond(game):
    game.write(WHERE, POND)
    game.write(".assetcraft/objects/reed.md", POND.replace("id: pond", "id: reed").split("assets:")[0] + "---\n")
    game.made("reed", "rustle-s1.mp3", b"rustle", kind="sfx", what="rustle", text="rustle", seed=1)
    return game


def test_it_says_how_loud_each_sound_is(pond):
    assert [line.split() for line in pond.run("balance").splitlines()] == [
        ["pond/croak", "sfx", "1"], ["pond/song", "music", "0.4"], ["reed/rustle", "sfx", "1"]]


def test_several_are_changed_and_the_rest_of_their_files_stays(pond):
    pond.run("balance pond/croak=0.55 reed/rustle=0.2 pond/song=1")
    assert pond.read(WHERE) == POND.replace("description: Low.", "description: Low., volume: 0.55").replace("    volume: 0.4\n", "")
    assert pond.read(".assetcraft/objects/reed.md").endswith("assets:\n  - id: rustle\n    type: sfx\n    volume: 0.2\n---\n")
    assert "nothing wrong" in pond.run("validate")
    assert json.loads(pond.run("show pond/croak --json"))[0]["volume"] == 0.55


@pytest.mark.parametrize("line, says", [("pond/croak=1.5", "from 0 to 1"), ("pond/croak", "from 0 to 1"),
                                         ("pond/croak=0.5 pond/fish=0.2", "no sound called pond/fish")])
def test_what_is_not_right_is_refused_and_nothing_is_written(pond, line, says):
    assert says in pond.refuses(f"balance {line}")
    assert pond.read(WHERE) == POND


def test_a_sound_whose_object_has_no_doc_says_how_to_start_it(pond):
    pond.made("mud", "slop-s1.mp3", b"slop", kind="sfx", what="slop", text="slop", seed=1)
    assert "assetcraft new object:mud" in pond.refuses("balance mud/slop=0.5")


@pytest.mark.parametrize("old, new, says", [("volume: 0.4", "volume: 4", "from 0 to 1"), ("type: sfx", "type: effect, volume: 0.5", "only for sounds")])
def test_validate_finds_a_volume_that_is_not_right(pond, old, new, says):
    pond.replace(WHERE, old, new)
    assert says in pond.refuses("validate")
