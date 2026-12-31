"""What `validate` finds wrong in what a project's docs say. What a state and a scene can say is in test_states.py and test_scenes.py."""
import copy
from pathlib import Path

import pytest
import yaml
from street import ROBOT_MD, STREET

from assetcraft.game.export import keys_in
from assetcraft.project.validate import place_notes, wrong_in
from assetcraft.shared.destinations import destinations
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


# docqet:verifies capability:check-descriptions
@pytest.mark.parametrize("data, change", CHANGED.values(), ids=CHANGED)
def test_one_thing_that_is_wrong_is_found(data, change):
    assert len(wrong(data | change)) == 1


SITE = {"id": "site", "path": "site/{object}/{asset}"}
CDN = {"id": "cdn", "bucket": "art", "endpoint": "https://s3.example.com", "url": "https://art.example.com", "path": "bog/{object}/{asset}",
       "manifest": "src/cdn.json", "public": True, "packs": True}
PLACES = {
    "no path": [CDN | {"path": None}],
    "no place for each asset": [CDN | {"path": "bog/{object}"}],
    "starts with a slash": [CDN | {"path": "/bog/{object}/{asset}"}],
    "an ending": [CDN | {"path": "bog/{object}/{asset}.png"}],
    "no such setting": [CDN | {"key": "secret"}],
    "the same ID twice": [CDN, SITE | {"id": "cdn"}],
    "the same folder twice": [SITE, SITE | {"id": "other"}],
    "the project's own folder": [SITE | {"path": "art/{object}/{asset}"}],
    "said twice": [SITE | {"id": "local"}],
    "a manifest that isn't JSON": [CDN | {"manifest": "src/cdn.txt"}],
    "a folder with an address": [SITE | {"url": "https://art.example.com"}],
    "an endpoint that's no address": [CDN | {"endpoint": "s3.example.com"}],
    "a manifest without an address": [{k: v for k, v in CDN.items() if k != "url"}],
    "no endpoint and no region": [{k: v for k, v in CDN.items() if k != "endpoint"}],
}


@pytest.fixture
def anywhere(monkeypatch):
    """A project whose manifest can go anywhere in it, with no repository to ask."""
    monkeypatch.setattr("assetcraft.project.manifest.may_go", lambda root, path: True)


def test_a_project_can_have_several_destinations(anywhere, tmp_path):
    data = BOG | {"export": "art/{object}/{asset}", "destinations": [SITE, CDN]}
    assert not wrong(data, tmp_path)


@pytest.mark.parametrize("those", PLACES.values(), ids=PLACES)
def test_one_thing_that_is_wrong_in_a_destination_is_found(anywhere, those, tmp_path):
    assert len(wrong(BOG | {"export": "art/{object}/{asset}", "destinations": those}, tmp_path)) == 1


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


SOUNDS = [{"id": id, "type": type} for id, type in (("good-1", "voice"), ("good-2", "voice"), ("hello", "voice"), ("theme", "music"))]
PACKS = {
    "true": True,
    "none in the list": [],
    "no ID": [{"sounds": ["hello"]}],
    "the same ID twice": [{"id": "a", "sounds": ["hello"]}, {"id": "a", "sounds": ["good-*"]}],
    "no sounds": [{"id": "a", "sounds": []}],
    "no such setting": [{"id": "a", "sounds": ["hello"], "size": 5}],
    "no such sound": [{"id": "a", "sounds": ["hello", "goodbye"]}],
    "a pattern for nothing": [{"id": "a", "sounds": ["hello", "bad-*"]}],
    "music": [{"id": "a", "sounds": ["theme"]}],
    "a sound in two": [{"id": "a", "sounds": ["good-*"]}, {"id": "b", "sounds": ["hello", "good-2"]}],
}


@pytest.mark.parametrize("packs", [False, [{"id": "a", "sounds": ["good-*", "good-1"]}, {"id": "b", "sounds": ["hello"]}]], ids=["none", "two"])
def test_an_object_can_say_which_sounds_load_together(packs):
    assert not wrong(TOAD | {"assets": SOUNDS, "packs": packs})


@pytest.mark.parametrize("packs", PACKS.values(), ids=PACKS)
def test_one_thing_that_is_wrong_in_the_packs_is_found(packs):
    assert len(wrong(TOAD | {"assets": SOUNDS, "packs": packs})) == 1


@pytest.mark.parametrize("place", ["src/art", "src/art.txt", "package.json"])
def test_a_manifest_cannot_go_everywhere(tmp_path, monkeypatch, place):
    monkeypatch.setattr("assetcraft.project.manifest.may_go", lambda root, path: True)
    (tmp_path / "package.json").write_text("{}")
    assert not wrong(BOG | {"manifest": "src/art/assets.json"}, tmp_path)
    assert len(wrong(BOG | {"manifest": place}, tmp_path)) == 1


@pytest.mark.parametrize("sent, notes", [((), 1), (("sfx",), 1), (("animation",), 1), (("sfx", "animation"), 0)])
def test_an_animation_and_its_sound_of_one_name_are_each_looked_for(monkeypatch, sent, notes):
    monkeypatch.setattr("assetcraft.project.validate.ignored", lambda root, names: set())
    data = BOG | {"destinations": [CDN]}
    docs = Docs(Path("/not/here"), {"project": Doc(Path("project.md"), "project", data)})
    published = []
    for kind, file in (("animation", "hop.webp"), ("sfx", "hop.mp3")):
        record = {"kind": kind, "name": "toad/hop", "finished": {f"toad/{file}": "a" * 40}}
        keys = keys_in(destinations(docs)[1], record)
        published.append(record | {"exported": {"cdn": dict.fromkeys(keys, "a" * 40)} if kind in sent else {}})
    assert len(place_notes(Path("/not/here"), docs, published)) == notes
