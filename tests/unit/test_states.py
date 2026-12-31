"""How an object's assets are put together in its states, by themselves and in a scene."""
from pathlib import Path

import pytest
from pond import FROG, STOCK, TOAD, asset, point_at, scene, tracks

from assetcraft.canvas.shown import REST
from assetcraft.scenes.preview import cell_at
from assetcraft.scenes.script import objects_in
from assetcraft.scenes.states import State, all_states, wrong_states
from assetcraft.scenes.timeline import alone
from assetcraft.shared.docs import Doc, Docs

IDLE, HOP, WALK = ({"shows": f"object:toad#{name}"} for name in ("idle", "hop", "walk"))
CROAK, SPLASH, GLOW = ({"shows": f"object:toad#{name}"} for name in ("croak", "splash", "glow"))


def toad(**states):
    """The toad's doc, with these states, each a list of its pieces."""
    return Doc(Path("toad.md"), "object", {"id": "toad", "states": [{"id": id.replace("_", "-"), "pieces": pieces} for id, pieces in states.items()]})


def states(**more):
    return all_states(Docs(Path("/not/here"), {"object:toad": toad(**more)}))


def by_itself(*pieces, stock=STOCK):
    return alone(Path("/not/here"), states(it=list(pieces))["toad/it"], stock, states(it=list(pieces)))


def comes(played, name):
    return [t["at"] for t in tracks(played, name)] or [s["at"] for s in played["script"]["sounds"] if s["name"] == name]


# ---------------------------------------------------------------- what it can say

SITTING = {"id": "sitting", "pieces": [IDLE, GLOW]}
WRONG = {
    "no pieces": {"id": "sitting"},
    "no ID": {"pieces": [IDLE]},
    "an asset's ID": {"id": "idle", "pieces": [IDLE]},
    "no such field": {**SITTING, "look": "wet"},
    "the first has a place": {"id": "sitting", "pieces": [{**IDLE, "at": [1, 2]}]},
    "shows nothing": {"id": "sitting", "pieces": [IDLE, {"after": 100}]},
    "shows an object": {"id": "sitting", "pieces": [IDLE, {"shows": "object:toad"}]},
    "no such setting": {"id": "sitting", "pieces": [IDLE, {**GLOW, "to": [1, 2]}]},
    "a place and a spot": {"id": "sitting", "pieces": [IDLE, {**GLOW, "at": [1, 2], "follows": "belly"}]},
    "an offset from no spot": {"id": "sitting", "pieces": [IDLE, {**GLOW, "offset": [1, 2]}]},
    "an offset that isn't one": {"id": "sitting", "pieces": [IDLE, {**GLOW, "follows": "belly", "offset": 3}]},
    "a spot of an object": {"id": "sitting", "pieces": [IDLE, {**GLOW, "follows": "toad.belly"}]},
}


def wrong_with(*states):
    return list(wrong_states(Doc(Path("toad.md"), "object", {"id": "toad", "assets": [{"id": "idle"}], "states": list(states)})))


# docqet:verifies capability:put-together-state
@pytest.mark.parametrize("state", WRONG.values(), ids=WRONG)
def test_what_is_not_right_is_told(state):
    assert not wrong_with(SITTING)
    assert len(wrong_with(state)) == 1


def test_two_states_cannot_have_one_id():
    assert len(wrong_with(SITTING, SITTING)) == 1


APART = {
    "no such asset": [{"shows": "object:toad#dance"}],
    "a sound comes first": [CROAK, IDLE],
    "no such cue": [HOP, {**CROAK, "after": "hop.burp"}],
    "waits for no piece of it": [HOP, {**CROAK, "after": "walk.step"}],
    "two wait for each other": [HOP, {**CROAK, "after": "splash.end"}, {**SPLASH, "after": "croak.end"}],
    "no such spot": [HOP, {**SPLASH, "follows": "nose"}],
}


@pytest.mark.parametrize("pieces", APART.values(), ids=APART)
def test_what_cannot_be_put_together_is_told(pieces):
    assert by_itself(*pieces)["wrong"]


# ---------------------------------------------------------------- when each piece comes on

def test_when_the_first_piece_plays_once_so_do_the_others():
    found = by_itself(HOP, {**CROAK, "after": "hop.land"}, {**SPLASH, "at": [32, 64], "after": 100})
    assert (comes(found, "croak"), comes(found, "splash")) == ([300], [100])
    assert found["script"]["length"] == 400 + 600 and [s["loop"] for s in found["script"]["sounds"]] == [False]


def test_one_that_goes_on_and_on_is_there_until_the_first_is_over():
    in_scene = scene([{"toad": {"play": "glowing"}}, {"wait": 500}], states=states(glowing=[HOP, GLOW]))
    [glow] = tracks(in_scene, "glow")
    assert (glow["at"], glow["until"], glow["every"]) == (0, 400, 200)


def test_in_a_loop_what_waits_comes_in_every_round_and_the_rest_goes_on_by_itself():
    walk = asset("toad", "march", [100] * 4, loop=True, cues={"step": 200})
    marching = states(marching=[{"shows": "object:toad#march"}, {**CROAK, "after": "march.step"}, GLOW])
    found = scene([{"toad": {"play": "marching", "ms": 1000}}, {"wait": 1000}], states=marching, stock=[*STOCK, walk])
    assert comes(found, "croak") == [200, 600] and [s["until"] for s in found["script"]["sounds"]] == [700, 1100], "the last one ends by itself"
    assert [(t["at"], t["until"]) for t in tracks(found, "glow")] == [(0, 1000)]


def test_with_a_still_picture_first_everything_goes_on_and_on():
    found = by_itself({"shows": "object:toad#sign"}, GLOW, CROAK)
    assert found["script"]["length"] == 3000 and [(s["until"], s["loop"]) for s in found["script"]["sounds"]] == [(3000, True)]


def test_a_loop_by_itself_is_played_for_whole_rounds():
    assert by_itself(WALK)["script"]["length"] == 3200


def test_while_it_only_stands_there_the_pieces_come_in_every_round():
    found = scene(objects=[{"shows": "object:toad", "at": [50, 100]}], states=states(hopping=[HOP, {**SPLASH, "after": "hop.land"}]))
    [splash] = tracks({"script": {"tracks": found["still"]}}, "splash")
    assert splash["every"] == 400 + REST
    assert [cell_at(splash, t) for t in (299, 300, 499, 500, 400 + REST + 300)] == [None, 0, 3, None, 0]


def test_one_that_is_longer_than_a_round_is_there_twice_at_a_time():
    quick = asset("toad", "quick", [50] * 2, loop=True)
    found = scene(objects=[{"shows": "object:toad", "at": [50, 100]}], states=states(quick=[{"shows": "object:toad#quick"}, {**SPLASH, "after": 0}]),
                  stock=[*STOCK, quick])
    splashes = tracks({"script": {"tracks": found["still"]}}, "splash")
    assert [(t["at"], t["every"]) for t in splashes] == [(0, 200), (100, 200)] and all(cell_at(t, 1000) is not None for t in splashes)


# ---------------------------------------------------------------- where it is

def test_a_piece_is_in_the_first_ones_frame_and_goes_along_and_mirrors_with_it():
    splashing = states(splashing=[WALK, {**SPLASH, "at": [40, 64], "after": 0}])
    walks = {"play": "splashing", "to": [60, 100], "ms": 400}
    plain, turned = (tracks(scene([{"toad": {**walks, **more}}], states=splashing), "splash")[0] for more in ({}, {"flip": True}))
    assert (point_at(plain, 0), point_at(plain, 199)) == ([50 + 8 - 32, 100 - 40], [54 + 8 - 32, 100 - 40])
    assert point_at(turned, 0) == [50 - 8 - 32, 100 - 40] and turned["flip"]


def test_one_can_follow_a_spot_also_while_it_only_stands_there():
    found = scene(objects=[{"shows": "object:toad", "at": [50, 100]}], states=states(hopping=[HOP, {**GLOW, "follows": "belly"}]))
    [glow] = tracks({"script": {"tracks": found["still"]}}, "glow")
    assert glow["round"] == 400 + REST and [point_at(glow, t)[0] for t in (0, 100, 400 + REST + 100)] == [50 - 32 + 10 - 32 + n for n in (0, 1, 1)]


def test_it_can_be_somewhat_off_that_spot_and_is_mirrored_with_it():
    pieces = HOP, {**GLOW, "follows": "belly", "after": 100}
    plain, moved = by_itself(*pieces), tried({"glow": {"offset": [4, -2]}}, *pieces)
    assert (plain["pieces"][1]["place"], moved["pieces"][1]["place"]) == ([11, 20], [15, 18])

    def at(offset, **toad):
        its = states(hopping=[HOP, {**GLOW, "follows": "belly", "offset": offset}])
        found = scene([{"toad": {"play": "hopping"}}], objects=[{**TOAD, **toad}], states=its)
        return point_at(tracks(found, "glow")[0], 0)
    for flip, by in ((False, 4), (True, -4)):
        assert at([4, -2], flip=flip) == [at([0, 0], flip=flip)[0] + by, at([0, 0], flip=flip)[1] - 2]


def test_one_that_goes_behind_is_drawn_first():
    found = by_itself(HOP, {**SPLASH, "behind": True}, GLOW)
    assert [t["asset"].split("/")[1] for t in found["script"]["tracks"]] == ["splash", "hop", "glow"]


def test_by_itself_it_is_as_large_as_all_that_is_shown():
    found = by_itself(HOP, {**SPLASH, "at": [64, 64]})
    assert found["size"] == [96, 88] and found["objects"][0]["at"] == [32, 64]


# ---------------------------------------------------------------- in a scene

def test_an_object_by_itself_is_in_its_first_state_and_goes_back_to_it():
    found = scene([{"toad": {"play": "hopping"}}, {"wait": 100}], [{**TOAD, "shows": "object:toad"}, FROG], states=states(sitting=[IDLE, GLOW], hopping=[HOP]))
    assert not found["wrong"] and found["objects"][0]["state"] == "sitting"
    assert (comes(found, "hop"), comes(found, "glow")) == ([0], [400])


def test_an_object_without_states_has_to_say_which_asset():
    assert scene(objects=[{"shows": "object:frog"}])["wrong"]


def test_a_cue_of_a_state_is_its_first_pieces():
    found = scene([{"toad": {"play": "hopping"}, "frog": {"play": "hop", "after": "toad.land"}}], states=states(hopping=[HOP, CROAK]))
    assert [t["at"] for t in tracks(found, "hop") if t["owner"] == "frog"] == [300]


def test_a_picture_in_a_scene_says_which_state_it_is_of():
    playing = states(hopping=[HOP, {**SPLASH, "at": [32, 64]}], leaping=[HOP])
    found = scene([{"toad": [{"play": "hopping"}, {"play": "leaping"}, {"play": "hop"}]}], states=playing)
    assert [t.get("state") for t in tracks(found, "hop")] == ["hopping", "leaping", None]
    assert all("state" not in t for t in tracks(found, "splash"))


def test_a_state_is_not_something_to_add():
    assert scene([{"add": {"shows": "object:toad#hopping"}}], states=states(hopping=[HOP]))["wrong"]


def test_what_it_wears_stays_on_in_any_state():
    found = scene([{"toad": {"play": "hopping", "wears": {"mud": 1}}}], states=states(hopping=[HOP]))
    assert tracks(found, "mud")


def test_a_scene_uses_the_objects_that_its_states_have_pieces_of():
    doc = Doc(Path("pond.md"), "scene", {"objects": [TOAD], "script": [{"toad": {"play": "riding"}}]})
    riding = State("toad", "riding", "", [{"shows": "object:horse#trot"}, IDLE], [])
    assert objects_in(doc, {"toad/riding": riding}) == {"toad", "horse"} and objects_in(doc, {}) == {"toad"}


def test_a_piece_that_comes_once_the_first_is_over_is_in_a_scene_too_unless_that_is_cut_short():
    late = states(hopping=[HOP, {**CROAK, "after": 500}])
    whole = scene([{"toad": {"play": "hopping"}}], states=late)
    assert comes(whole, "croak") == [500] and whole["script"]["length"] == 1000
    assert comes(by_itself(HOP, {**CROAK, "after": 2000}), "croak") == [2000]
    assert comes(scene([{"toad": {"play": "hopping", "ms": 200}}], states=late), "croak") == []


# ---------------------------------------------------------------- moving its pieces

def test_a_piece_can_come_so_long_before_a_cue_or_after_it_and_never_before_the_start():
    for after, at in (("hop.land - 40", 260), ("hop.land + 40", 340), ("hop.land - 900", 0)):
        assert comes(by_itself(HOP, {**CROAK, "after": after}), "croak") == [at]
    assert by_itself(HOP, {**CROAK, "after": "hop.land-40"})["wrong"], "which a cue can be called"


def tried(over, *pieces, stock=STOCK):
    return alone(Path("/not/here"), states(it=list(pieces))["toad/it"], stock, states(it=list(pieces)), over=over)


# docqet:verifies capability:line-up-state
def test_what_is_tried_of_a_piece_is_shown_and_none_is_as_if_it_was_not_said():
    pieces = HOP, {**CROAK, "after": 100, "volume": 0.5}, {**CROAK, "after": "hop.land"}, {**SPLASH, "at": [32, 64]}
    found = tried({"croak": {"after": None, "volume": 0.2}, "croak:2": {"after": "hop.land - 100"}, "splash": {"at": [10, 20], "behind": True}}, *pieces)
    assert [(s["at"], s["volume"]) for s in found["script"]["sounds"]] == [(0, 0.2), (200, 1)]
    assert [(p["key"], p["comes"]) for p in found["pieces"]] == [("hop", 0), ("croak", 0), ("croak:2", 200), ("splash", 0)]
    assert found["pieces"][3]["place"] == [10, 20] and [t["asset"].split("/")[1] for t in found["script"]["tracks"]] == ["splash", "hop"]


# docqet:verifies rule:waiting-moves-with-its-moment
def test_moving_a_cue_moves_all_that_waits_for_it():
    hop = asset("toad", "jump", [100] * 4, cues={"land": 300}, numbers=[0, 2, 5, 9])
    pieces = {"shows": "object:toad#jump"}, {**CROAK, "after": "jump.land"}, {**SPLASH, "after": "jump.land - 50"}
    found = tried({"jump": {"cues": {"land": 5}}}, *pieces, stock=[*STOCK, hop])
    assert (comes(found, "croak"), comes(found, "splash")) == ([200], [150]) and found["pieces"][0]["cues"] == {"land": 200}


UNTRIED = {
    "no such piece": {"tail": {"at": [1, 2]}},
    "too loud": {"croak": {"volume": 5}},
    "another asset": {"croak": {"shows": "object:toad#hop"}},
    "the first has a place": {"hop": {"at": [1, 2]}},
    "a cue that's no frame": {"hop": {"cues": {"land": "soon"}}},
}


@pytest.mark.parametrize("over", UNTRIED.values(), ids=UNTRIED)
def test_what_cannot_be_tried_is_told(over):
    assert tried(over, HOP, CROAK)["wrong"]


def test_a_pieces_place_can_be_found_in_the_picture():
    found = by_itself(HOP, {**SPLASH, "at": [40, 20]}, {**GLOW, "follows": "belly", "offset": [3, 1]})

    def pixel(name, piece):
        return [a + b for a, b in zip(point_at(tracks(found, name)[0], 0), piece["by"])]
    hop, *rest = found["pieces"]
    for name, piece in zip(("splash", "glow"), rest):
        assert pixel(name, piece) == [a + b for a, b in zip(pixel("hop", hop), piece["place"])]


def test_a_piece_says_where_it_is_in_the_first_ones_frame():
    pieces = by_itself(HOP, {**SPLASH, "at": [40, 20]}, GLOW, {**GLOW, "follows": "belly", "after": 100}, CROAK)["pieces"]
    assert [p.get("place") for p in pieces[1:]] == [[40, 20], [32, 64], [11, 20], None] and pieces[0]["starts"] == [0, 100, 200, 300]
