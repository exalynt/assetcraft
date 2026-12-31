"""Which of an object's sounds load together."""
from pathlib import Path

import pytest

from assetcraft.shared.docs import Doc
from assetcraft.shared.packs import group_for, packs_without


def toad(**said):
    sounds = [{"id": id, "type": type} for id, type in (("good-1", "voice"), ("good-2", "voice"), ("hello", "voice"), ("theme", "music"))]
    return Doc(Path("toad.md"), "object", {"id": "toad", "assets": sounds, **said})


@pytest.mark.parametrize("said, id, group", [
    ({}, "hello", None), ({"packs": False}, "hello", False), ({"packs": [{"id": "a", "sounds": ["good-*"]}]}, "good-2", "a"),
    ({"packs": [{"id": "a", "sounds": ["good-*"]}]}, "hello", False), ({}, "theme", False)],
    ids=["its object's", "none at all", "by a pattern", "in none of them", "music that was made elsewhere"])
def test_a_sound_goes_where_its_doc_says(said, id, group):
    found = group_for(toad(**said), {"kind": "sound", "name": f"toad/{id}"})
    assert found == group and type(found) is type(group)


@pytest.mark.parametrize("packs, left", [
    ([{"id": "a", "sounds": ["hello", "good-*"]}], [{"id": "a", "sounds": ["good-*"]}]),
    ([{"id": "a", "sounds": ["hel*"]}, {"id": "b", "sounds": ["good-1"]}], [{"id": "b", "sounds": ["good-1"]}]),
    ([{"id": "a", "sounds": ["hello"]}], False), ([{"id": "a", "sounds": ["good-*"]}], None), (False, None)],
    ids=["one name of several", "all of a pack", "all of the only pack", "in none", "none packed"])
def test_a_sound_that_is_deleted_leaves_nothing_wrong_behind(packs, left):
    assert packs_without(toad(packs=packs), "hello") == left
