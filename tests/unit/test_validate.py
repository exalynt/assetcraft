"""What `validate` finds wrong in what a project's docs say. What a state and a scene can say is in test_states.py and test_scenes.py."""
import copy
from pathlib import Path

import pytest
import yaml
from street import ROBOT_MD, STREET

from assetcraft.project.validate import wrong_in
from assetcraft.shared.docs import Doc, Docs

ROBOT, SCENE = (yaml.safe_load(text.split("---\n")[1]) for text in (ROBOT_MD, STREET))
BOG = {"assetcraft": "project", "name": "Bog", "description": "A sleepy bog."}
TOAD = {"assetcraft": "object", "id": "toad", "name": "Toad", "description": "It hops.", "collections": ["collection:swamp"], "assets": [
    {"id": "hop", "type": "animation", "cues": {"land": 2}, "light": True, "pivot": [32, 40.5]}, {"id": "croak", "type": "sfx", "with": "object:toad#hop"}]}


def wrong(data, root=Path("/not/here")):
    """What's wrong in this one, in a project with a swamp."""
    doc = Doc(Path("it.md"), data["assetcraft"], data)
    return list(wrong_in(root, Docs(root, {"collection:swamp": Doc(Path("swamp.md"), "collection", {"id": "swamp"}), doc.ref: doc}), doc))


@pytest.mark.parametrize("data", [BOG, TOAD, ROBOT, SCENE], ids=["project", "object", "states", "scene"])
def test_there_is_nothing_wrong_with_one_that_is_right(data):
    assert not wrong(data)


CHANGED = {
    "no name": (TOAD, {"name": None}),
    "no description": (BOG, {"description": None}),
    "no such field": (TOAD, {"looks": "fat"}),
    "a scene has no look": (SCENE, {"look": "grim"}),
    "no such collection": (TOAD, {"collections": ["collection:castle"]}),
    "no place for each asset": (BOG, {"export": "art/{object}"}),
    "no place for each object": (BOG, {"export": "art/{asset}"}),
    "no such mark": (BOG, {"export": "art/{kind}/{object}-{asset}"}),
    "several voices": (TOAD, {"voice": ["Low"]}),
}


@pytest.mark.parametrize("data, change", CHANGED.values(), ids=CHANGED)
def test_one_thing_that_is_wrong_is_found(data, change):
    assert len(wrong(data | change)) == 1


ENTRIES = {
    "no such type": (0, {"type": "cartoon"}),
    "the same ID twice": (1, {"id": "hop", "with": "object:toad#hop"}),
    "goes with nothing": (1, {"with": "object:toad#leap"}),
    "a cue that's no frame": (0, {"cues": {"land": "soon"}}),
    "light that's a number": (0, {"light": 3}),
    "a pivot that's no place": (0, {"pivot": 5}),
    "too loud": (1, {"volume": 4}),
    "the volume of a picture": (0, {"volume": 0.5}),
}


@pytest.mark.parametrize("n, change", ENTRIES.values(), ids=ENTRIES)
def test_one_thing_that_is_wrong_in_an_entry_is_found(n, change):
    toad = copy.deepcopy(TOAD)
    toad["assets"][n] |= change
    assert len(wrong(toad)) == 1


@pytest.mark.parametrize("place", ["src/art", "src/art.txt", "package.json"])
def test_a_manifest_cannot_go_everywhere(tmp_path, monkeypatch, place):
    monkeypatch.setattr("assetcraft.project.manifest.may_go", lambda root, path: True)
    (tmp_path / "package.json").write_text("{}")
    assert not wrong(BOG | {"manifest": "src/art/assets.json"}, tmp_path)
    assert len(wrong(BOG | {"manifest": place}, tmp_path)) == 1
