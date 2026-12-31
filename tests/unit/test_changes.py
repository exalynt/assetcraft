"""What would break something in a project is refused, and then nothing is written."""
from types import SimpleNamespace

import pytest
from street import OBJECT, ROBOT_MD, SCENE, STREET

from assetcraft.project import balance, change, delete, rename
from assetcraft.scenes import place, tune
from assetcraft.shared.files import repo


@pytest.fixture
def street(tmp_path, monkeypatch):
    for name, text in ((OBJECT, ROBOT_MD), (SCENE, STREET)):
        (tmp_path / name).parent.mkdir(parents=True)
        (tmp_path / name).write_text(text)
    monkeypatch.setattr("assetcraft.shared.files.game_here", lambda: tmp_path)
    repo.cache_clear()  # it looks which project it's in only once
    yield tmp_path
    repo.cache_clear()


def new(what, at=None, **says):
    return change.new, {"what": what, "at": at, "says": says}


def changed(what, at=None, **says):
    return change.change, {"what": what, "at": at, "says": says}


def renamed(old, new):
    return rename.rename, {"old": old, "new": new}


def deleted(what):
    return delete.delete, {"asset": what, "yes": True, "kind": None}


def tuned(setting, state="robot/sliding"):
    return tune.tune, {"state": state, "settings": [setting]}


def loud(name, volume=0.5):
    return balance.balance, {"sounds": [(name, volume)]}


def placed(where, scene="street"):
    return place.place, {"scene": scene, "places": [where]}


PIECES = [{"shows": "object:robot#slide"}]
FINE = {
    "a new object": new("object:lamp", name="Lamp", description="It glows."),
    "a new state": new("object:robot#humming", pieces=PIECES),
    "a state shows something else": changed("object:robot#sliding", pieces=PIECES),
    "a cue goes to another frame": changed("object:robot#slide", cues={"there": 1}),
    "a state gets another ID": renamed("object:robot#sliding", "object:robot#gliding"),
    "a scene goes": deleted("scene:street"),
    "a piece is tuned": tuned("beep.volume=0.5"),
    "a sound gets another volume": loud("robot/beep"),
    "something stands somewhere else": placed("robot=1,2"),
}


@pytest.mark.parametrize("does, args", FINE.values(), ids=FINE)
def test_what_breaks_nothing_is_written(street, does, args):
    """Without this, those below could be refused for anything, such as how they're called here."""
    before = {p: p.read_text() for p in street.rglob("*.md")}
    does(SimpleNamespace(**args))
    assert {p: p.read_text() for p in street.rglob("*.md")} != before


REFUSED = {
    "a new object with no description": new("object:lamp", name="Lamp"),
    "a new object that's there": new("object:robot", description="x"),
    "a new state that's led by a sound": new("object:robot#humming", pieces=[{"shows": "object:robot#beep"}]),
    "a new state with an asset's ID": new("object:robot#beep", pieces=PIECES),
    "a state shows what isn't there": changed("object:robot#sliding", pieces=[{"shows": "object:robot#gone"}]),
    "an ID": changed("object:robot#sliding", id="x"),
    "a state that isn't there": changed("object:robot#gone", description="x"),
    "a field that isn't one": changed("object:robot", shape="round"),
    "all the assets that a state shows": changed("object:robot", assets=None),
    "a cue that a state waits for": changed("object:robot#slide", cues={"out": 1}),
    "a place that isn't in the list": changed("object:robot#sliding", at=9, description="x"),
    "a state gets another state's ID": renamed("object:robot#sliding", "object:robot#waiting"),
    "a state gets an asset's ID": renamed("object:robot#sliding", "object:robot#beep"),
    "an asset gets another ID": renamed("object:robot#slide", "object:robot#x"),
    "an object that isn't there gets another ID": renamed("object:frog", "object:toad"),
    "a state that a scene plays goes": deleted("robot/sliding"),
    "a state that a scene starts with goes": deleted("robot/waiting"),
    "an object that a scene shows goes": deleted("object:robot"),
    "an asset that a state shows goes": deleted("robot/slide"),
    "a piece that isn't there is tuned": tuned("boop.volume=1"),
    "a piece gets too loud": tuned("beep.volume=5"),
    "a state that isn't there is tuned": tuned("beep.volume=1", "robot/flying"),
    "a sound that isn't there gets another volume": loud("robot/slide"),
    "something that isn't in the scene is placed": placed("toad=1,2"),
    "something is placed nowhere": placed("robot=left"),
    "a scene that isn't there": placed("robot=1,2", "feud"),
}


# docqet:verifies rule:breaking-change-refused
@pytest.mark.parametrize("does, args", REFUSED.values(), ids=REFUSED)
def test_what_breaks_something_is_refused_and_nothing_is_written(street, does, args):
    before = {p: p.read_text() for p in street.rglob("*.md")}
    with pytest.raises(SystemExit):
        does(SimpleNamespace(**args))
    assert {p: p.read_text() for p in street.rglob("*.md")} == before
