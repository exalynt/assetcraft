"""What sways, turns, scrolls and shines in a scene and in a state, and where that puts it. player.test.ts has the same places for the canvas."""
from pathlib import Path

import pytest
from PIL import Image
from pond import STOCK, TOAD, asset, point_at, scene, tracks

from assetcraft.scenes.moving import place_at, places_of
from assetcraft.scenes.preview import lit, turned_to
from assetcraft.scenes.script import wrong_in
from assetcraft.scenes.states import all_states
from assetcraft.scenes.timeline import alone
from assetcraft.shared.docs import Doc, Docs

IDLE, GLOW = {"shows": "object:toad#idle"}, {"shows": "object:toad#glow", "at": [32, 32]}
SIGN = {"shows": "object:toad#sign"}
HILL = {"shows": "object:toad#hill", "at": [50, 100]}
WIDE = [*STOCK, asset("toad", "hill", type="backdrop", size=80)]


def states(*pieces):
    toad = Doc(Path("toad.md"), "object", {"id": "toad", "states": [{"id": "it", "pieces": list(pieces)}]})
    return all_states(Docs(Path("/not/here"), {"object:toad": toad}))


def by_itself(*pieces, stock=STOCK):
    return alone(Path("/not/here"), states(*pieces)["toad/it"], stock, states(*pieces))


def pivoted(name, **more):
    return [a | more if a["name"] == name else a for a in STOCK]


def rounded(place):
    return tuple(round(n, 3) for n in place)


# ---------------------------------------------------------------- what can be said

@pytest.mark.parametrize("script, says", [
    ([{"view": {"ms": 100}}], "Give it one"),
    ([{"view": {"play": "hop"}}], "the view has play, which isn't one of"),
    ([{"view": {"at": [1, 2], "ease": "in"}}], "so it needs a `to`"),
    ([{"toad": {"play": "hop", "ease": "out"}}], "it needs a `to` or a `turn`"),
    ([{"toad": {"to": [1, 2], "ms": 9, "ease": "slowly"}}], "`ease` is in for a slow start"),
    ([{"toad": {"turn": "left"}}], "`turn` is how many degrees"),
    ([{"add": {"shows": "object:toad#splash", "follows": "toad", "scroll": 0.5}}], "scrolls as that does"),
    ([{"view": {"to": [1, 2]}}], None),
])
def test_what_is_not_right_is_told(script, says):
    wrong = list(wrong_in({"size": [200, 100], "objects": [TOAD], "script": script}))
    assert any(says in w for w in wrong) if says else not wrong
    if not says:
        assert "the view goes to [1, 2], so say in how many `ms`" in scene(script)["wrong"][0]


def test_an_object_cannot_be_called_what_moves_the_view():
    data = {"size": [200, 100], "objects": [{"shows": "object:view#open"}]}
    assert not list(wrong_in(data)) and any("Give it an `id` of its own" in w for w in wrong_in(data | {"script": [{"wait": 9}]}))


@pytest.mark.parametrize("sways", [{"ms": 100}, {"by": [0, 2]}, {"by": 2, "ms": 100}, {"turn": 4, "ms": 0}, {"turn": 4, "ms": 9, "far": 1}, 5])
def test_what_sways_says_how_far_and_in_how_long(sways):
    assert "`sways` is how far it goes to and fro" in by_itself({**IDLE, "sways": sways})["wrong"][0]


# ---------------------------------------------------------------- the view

def test_the_view_moves_everything_by_how_much_it_scrolls():
    objects = [TOAD | {"id": id, "scroll": scroll} for id, scroll in (("sky", 0.25), ("rider", 0))] + [TOAD]
    found = scene([{"view": {"to": [40, 0], "ms": 1000}}, {"wait": 100}], objects)
    where = {t["owner"]: [point_at(t, ms)[0] for ms in (0, 500, 1050)] for t in found["script"]["tracks"]}
    assert where == {"sky": [18, 13, 8], "rider": [18, 18, 18], "toad": [18, -2, -22]}
    assert point_at(found["still"][0], 0) == [18, 36] and found["script"]["steps"] == [0, 1000]
    assert found["script"]["says"][0] == [0, "the view goes to 40,0"]


def test_what_is_added_scrolls_too_and_goes_along_with_what_it_follows():
    adds = [{"shows": "object:toad#glow", "at": [50, 50], "ms": 900}, {"shows": "object:toad#glow", "at": [50, 50], "ms": 900, "scroll": 0},
            {"shows": "object:toad#glow", "follows": "toad", "ms": 900}]
    found = scene([{"view": {"to": [40, 0], "ms": 800}, "add": adds}, {"wait": 100}], [TOAD | {"scroll": 0.5}])
    assert [point_at(t, 850)[0] - point_at(t, 0)[0] for t in sorted(tracks(found, "glow"), key=lambda t: t["part"])] == [-40, 0, -20]


def test_one_that_repeats_is_there_as_often_as_the_picture_is_wide():
    found = scene([{"view": {"to": [100, 0], "ms": 1000}}, {"wait": 9}], [HILL | {"repeats": True}], stock=WIDE)
    [hill] = found["script"]["tracks"]
    assert [x for x, _, _ in places_of(hill, 0)] == [-70, 10, 90, 170]
    assert [x for x, _, _ in places_of(hill, 1005)] == [-10, 70, 150], "100 to the left"


# ---------------------------------------------------------------- slow starts and ends

@pytest.mark.parametrize("ease, halfway", [(None, 100), ("in", 75), ("out", 125), ("both", 100)])
def test_it_can_start_slowly_and_end_slowly(ease, halfway):
    how = {"to": [150, 100], "ms": 1000, **({"ease": ease} if ease else {})}
    [idle] = scene([{"toad": how}], [TOAD])["script"]["tracks"]
    assert abs(point_at(idle, 500)[0] + 32 - halfway) <= 1 and point_at(idle, 999)[0] + 32 >= 149
    [seen] = scene([{"view": how}], [TOAD])["script"]["tracks"]
    assert abs(18 - point_at(seen, 500)[0] - (halfway - 50) * 1.5) <= 1, "the view from 0 to 150"


# ---------------------------------------------------------------- swaying

def test_a_state_sways_with_all_that_is_in_it():
    pieces = {**IDLE, "sways": {"by": [3, 2], "ms": 400, "after": 100}}, {**GLOW, "sways": {"by": [0, 5], "ms": 400}}
    for flip, side in ((False, 1), (True, -1)):
        found = scene([{"wait": 800}], [{"shows": "object:toad", "at": [50, 100], "flip": flip}], states=states(*pieces))
        at = {name: [point_at(tracks(found, name)[0], t) for t in (100, 200, 300, 600)] for name in ("idle", "glow")}
        (x, y), (gx, gy) = at["idle"][0], at["glow"][0]
        assert at["idle"] == [[x, y], [x + 3 * side, y + 2], [x, y], [x + 3 * side, y + 2]]
        assert at["glow"][1:3] == [[gx + 3 * side, gy + 2 - 5], [gx, gy - 5 - 5]], "its own comes on top"


def test_it_goes_on_swaying_while_the_object_does_something_else():
    two = states({**IDLE, "sways": {"by": [0, 9], "ms": 1000}})
    two["toad/hopping"] = type(two["toad/it"])("toad", "hopping", "", [{"shows": "object:toad#hop", "sways": {"by": [0, 9], "ms": 1000}}], [])
    found = scene([{"wait": 250}, {"toad": {"play": "hopping"}}], [{"shows": "object:toad", "at": [50, 100]}], states=two)
    assert point_at(tracks(found, "idle")[0], 249)[1] == point_at(tracks(found, "hop")[0], 250)[1] == 36 + 9


def test_by_itself_a_state_has_room_to_sway_and_starts_over_without_a_jump():
    still = by_itself({**SIGN, "sways": {"by": [4, 0], "ms": 700}})
    assert still["size"] == [64 + 8, 64] and still["script"]["length"] == 3500
    assert by_itself({**IDLE, "sways": {"by": [4, 0], "ms": 600}})["script"]["length"] == 3600, "a round of both"
    swings = by_itself({**SIGN, "sways": {"turn": 90, "ms": 1000}})
    assert swings["size"] == [144, 104], "as far as its corners go, around the middle of its bottom"


# ---------------------------------------------------------------- turning

def test_an_object_turns_around_where_it_stands_or_its_pivot():
    around = {"bottom": STOCK, "middle": pivoted("idle", pivot=[32, 32])}
    where = {name: rounded(place_at(scene(objects=[TOAD | {"turn": 90}], stock=stock)["still"][0], 0)) for name, stock in around.items()}
    # Its left top corner is 32 to the left of 50,100 and 64 up, and then right of that place, and above it.
    assert where == {"bottom": (50 + 64, 100 - 32, 90), "middle": (50 + 32, 100 - 64, 90)}


def test_it_turns_over_time_and_from_where_it_was():
    found = scene([{"toad": [{"turn": 90, "ms": 1000}, {"turn": 0, "ms": 500, "ease": "in"}, {"turn": -10}]}, {"wait": 100}], [TOAD])
    [idle] = found["script"]["tracks"]
    assert [rounded(place_at(idle, t))[2] for t in (0, 500, 1000, 1250, 1550)] == [0, 45, 90, 67.5, -10]
    assert [said for _, said in found["script"]["says"]] == ["toad turns to 90°", "toad turns to 0°", "toad is turned to -10°"]


def test_a_piece_turns_by_itself_and_then_with_its_object():
    hand = {**GLOW, "turn": 90}
    alone_, both = (tracks(scene([{"wait": 100}], [{"shows": "object:toad", "at": [50, 100], **more}], states=states(IDLE, hand)), "glow")[0]
                    for more in ({}, {"turn": 90}))
    # Its origin is at 32,32 in the toad's frame, which is 32 above where the toad stands.
    assert rounded(place_at(alone_, 0)) == (50 + 32, 68 - 32, 90)
    assert rounded(place_at(both, 0)) == (50 + 32 + 32, 100 + 32, 180), "its origin is right of where the toad stands now"


def test_a_mirrored_state_is_turned_the_other_way_and_the_scenes_own_turn_is_not():
    leaning = states({**IDLE, "turn": 30})
    def turn(**more):  # noqa: E306
        return place_at(scene(objects=[{"shows": "object:toad", "at": [50, 100], **more}], states=leaning)["still"][0], 0)[2]
    assert (turn(), turn(flip=True), turn(flip=True, turn=10)) == (30, -30, -20)


def test_a_turned_picture_goes_where_its_corners_do():
    picture = Image.new("RGBA", (4, 2), (255, 0, 0, 255))
    picture.putpixel((0, 0), (0, 255, 0, 255))
    turned, at = turned_to(picture, 10, 20, 90)
    assert (turned.size, at) == ((2, 4), (8, 20)) and turned.getpixel((1, 0)) == (0, 255, 0, 255) and turned.getpixel((0, 3)) == (255, 0, 0, 255)


# ---------------------------------------------------------------- light

def test_light_is_added_to_what_is_behind_it():
    found = scene(objects=[{"shows": "object:toad#glow", "at": [50, 50]}, TOAD], stock=pivoted("glow", light=True))
    assert [t.get("light") for t in found["still"]] == [True, None]
    page, light = Image.new("RGBA", (1, 1), (100, 200, 0, 255)), Image.new("RGBA", (1, 1), (100, 100, 100, 128))
    assert lit(page, light).getpixel((0, 0)) == (150, 250, 50, 255)
