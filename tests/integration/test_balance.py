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


# docqet:verifies capability:balance-sounds
def test_several_are_changed_and_the_rest_of_their_files_stays(pond):
    pond.run("balance pond/croak=0.55 reed/rustle=0.2 pond/song=1")
    assert pond.read(WHERE) == POND.replace("description: Low.", "description: Low., volume: 0.55").replace("    volume: 0.4\n", "")
    assert pond.read(".assetcraft/objects/reed.md").endswith("assets:\n  - id: rustle\n    type: sfx\n    volume: 0.2\n---\n")
    pond.run("validate")
    assert json.loads(pond.run("show pond/croak --json"))[0]["volume"] == 0.55
