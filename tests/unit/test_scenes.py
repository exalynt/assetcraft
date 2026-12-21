"""What a scene's doc can say, and what is where at each moment when it plays."""
import pytest
from pond import FROG, STOCK, TOAD, asset, point_at, scene, starts, tracks

from assetcraft.scenes.place import placed
from assetcraft.scenes.preview import cell_at
from assetcraft.scenes.script import wrong_in

# ---------------------------------------------------------------- what it can say

@pytest.mark.parametrize("data, says", [
    ({"objects": [TOAD]}, "needs a `size`"),
    ({"size": [200, 100]}, "needs `objects`"),
    ({"size": [200, 100], "objects": [{"at": [1, 2]}]}, "object 1 needs `shows`"),
    ({"size": [200, 100], "objects": [{**TOAD, "where": 3}]}, "where, which isn't one of"),
    ({"size": [200, 100], "objects": [{**TOAD, "at": 5}]}, "`at` is a place"),
    ({"size": [200, 100], "objects": [{**TOAD, "id": "wait"}]}, "not add, wait or view"),
    ({"size": [200, 100], "objects": [TOAD], "repeat": "always"}, "`repeat` is true or false"),
    ({"size": [200, 100], "objects": [TOAD], "script": {"toad": 1}}, "a list of steps"),
    ({"size": [200, 100], "objects": [TOAD], "script": [{"newt": {"play": "hop"}}]}, "names newt, and the scene has toad"),
    ({"size": [200, 100], "objects": [TOAD], "script": [{"toad": {"ms": 100}}]}, "it has to do something"),
    ({"size": [200, 100], "objects": [TOAD], "script": [{"toad": {"at": [1, 2], "to": [3, 4]}}]}, "Give it one"),
    ({"size": [200, 100], "objects": [TOAD], "script": [{"add": {"shows": "object:toad#splash", "follows": "newt"}}]}, "`follows` names newt"),
])
def test_what_is_not_right_is_told(data, says):
    assert any(says in wrong for wrong in wrong_in(data)), list(wrong_in(data))


@pytest.mark.parametrize("script, says", [
    ([{"toad": {"play": "dance"}}], "no object:toad#dance"),
    ([{"toad": {"play": "walk"}}], "goes on and on, so say for how many `ms`"),
    ([{"toad": {"play": "sign"}}], "is a still picture, so say for how many `ms`"),
    ([{"toad": {"to": [1, 2]}}], "say in how many `ms`"),
    ([{"toad": {"play": "croak"}}], "which is a sound. Put it under `add`"),
    ([{"frog": {"play": "hop", "after": "toad.land"}}], "needs toad to play something in the same step"),
    ([{"toad": {"play": "hop"}, "frog": {"play": "hop", "after": "toad.burp"}}], "with no cue `burp`"),
    ([{"toad": {"play": "hop", "after": "frog.land"}, "frog": {"play": "hop", "after": "toad.land"}}], "waits for something that waits for"),
    ([{"toad": {"play": "hop", "wears": {"mud": 4}}}], "there are 3 versions"),
    ([{"toad": {"play": "hop", "wears": {"hop": 1}}}], "isn't an overlay"),
    ([{"toad": {"play": "hop", "wears": {"belly": 1}}}], "`follows: toad.belly`"),
    ([{"add": {"shows": "object:toad#glow"}}], "or `stay: true`"),
    ([{"add": {"shows": "object:toad#splash", "follows": "toad.nose"}}], "isn't a spot"),
])
def test_what_cannot_be_played_is_told(script, says):
    assert any(says in wrong for wrong in scene(script)["wrong"]), scene(script)["wrong"]


def test_an_object_that_is_not_there_is_told_once():
    found = scene([{"newt": {"play": "hop"}}], [{"shows": "object:newt#idle"}, FROG])
    assert found["wrong"] == ["there's no object:newt#idle. `assetcraft list` has what there is"] and len(found["still"]) == 1


def test_the_same_object_twice_needs_ids_for_the_script():
    assert "more than one toad" in scene([{"toad": {"play": "hop"}}], [TOAD, TOAD])["wrong"][0]
    assert not scene([{"toad": {"play": "hop"}, "second": {"play": "hop"}}], [TOAD, {**TOAD, "id": "second"}])["wrong"]


# ---------------------------------------------------------------- what comes when

def test_without_a_script_everything_stands_and_goes_on():
    found = scene()
    assert "script" not in found and [(t["every"], t["until"]) for t in found["still"]] == [(400, None)] * 2


def test_steps_are_one_after_another_and_what_is_in_one_starts_together():
    found = scene([{"toad": {"play": "hop"}, "frog": {"play": "hop"}}, {"wait": 250}, {"toad": {"play": "hop"}}])
    assert starts(found, "toad") == [("hop", 0), ("idle", 400), ("hop", 650)]
    assert starts(found, "frog") == [("hop", 0), ("idle", 400)]
    assert (found["script"]["steps"], found["script"]["length"]) == ([0, 400, 650], 1050)


def test_one_with_nothing_in_it_yet_is_fine():
    found = scene(None, [])
    assert not found["wrong"] and (found["objects"], found["still"]) == ([], [])
    assert not scene([{"wait": 200}], [])["wrong"]


def test_it_says_when_each_thing_in_a_step_comes_and_for_how_long():
    found = scene([{"wait": 100}, {"toad": [{"play": "hop"}, {"flip": True}], "add": [
        {"shows": "object:toad#splash", "after": "toad.land", "ms": 50}, {"shows": "object:toad#glow", "stay": True}]}])["script"]
    first, second = found["parts"]
    assert first == {"at": 0, "ends": 100, "acts": [], "adds": []}
    assert (second["at"], second["ends"]) == (100, 500) and second["acts"] == [
        {"who": "toad", "n": 0, "at": 100, "ms": 400, "cues": {"land": 300}}, {"who": "toad", "n": 1, "at": 500, "ms": 0, "cues": {}}]
    assert second["adds"] == [{"at": 400, "ms": 50}, {"at": 100, "ms": None}]
    assert {t["asset"].split("/")[1]: t["part"] for t in found["tracks"] if "part" in t} == {"splash": [1, 0], "glow": [1, 1]}


def test_a_list_is_a_queue():
    found = scene([{"toad": [{"play": "hop"}, {"play": "hop", "after": 100}], "frog": {"play": "hop"}}])
    assert starts(found, "toad") == [("hop", 0), ("idle", 400), ("hop", 500)] and found["script"]["length"] == 900


def test_a_cue_is_waited_for():
    found = scene([{"wait": 100}, {"toad": {"play": "hop"}, "frog": {"play": "hop", "after": "toad.land"}}])
    assert starts(found, "frog") == [("idle", 0), ("hop", 400)]


def test_walking_goes_by_whole_pixels_and_ends_there():
    [walk] = tracks(scene([{"toad": {"play": "walk", "to": [60, 100], "ms": 1000}}]), "walk")
    assert walk["every"] == 400 and [p[1] for p in walk["points"]] == [50 - 32 + n for n in range(10)]
    last = tracks(scene([{"toad": {"to": [60, 100], "ms": 1000}}, {"wait": 10}]), "idle")[0]
    assert point_at(last, 1000) == [60 - 32, 100 - 64]


def test_one_can_wait_until_so_long_before_a_cue_or_after_it():
    for after, at in (("toad.land - 50", 250), ("toad.land + 50", 350)):
        assert ("hop", at) in starts(scene([{"toad": {"play": "hop"}, "frog": {"play": "hop", "after": after}}]), "frog")


def test_it_shows_its_own_again_after_it_played_unless_it_stays():
    assert starts(scene([{"toad": {"play": "hop"}}, {"wait": 50}]), "toad") == [("hop", 0), ("idle", 400)]
    [hop] = tracks(scene([{"toad": {"play": "hop", "stay": True}}, {"wait": 50}]), "hop")
    assert cell_at(hop, 440) == 3 and starts(scene([{"toad": {"play": "hop", "stay": True}}, {"wait": 50}]), "toad") == [("hop", 0)]


def test_what_is_added_holds_nothing_up_unless_it_is_alone():
    splash = {"shows": "object:toad#splash", "at": [10, 10]}
    beside = scene([{"toad": {"at": [20, 100]}, "add": splash}, {"toad": {"play": "hop"}}])
    alone = scene([{"add": splash}, {"toad": {"play": "hop"}}])
    assert (beside["script"]["steps"], alone["script"]["steps"]) == ([0, 0], [0, 200])


# ---------------------------------------------------------------- how it looks

def test_it_stands_on_the_place_and_an_effect_has_its_origin_there():
    found = scene([{"add": {"shows": "object:toad#splash", "at": [10, 90]}}])
    assert tracks(found, "idle")[0]["points"] == [[0, 50 - 32, 100 - 64]]
    assert tracks(found, "splash")[0]["points"] == [[0, 10 - 32, 90 - 40]]


def test_it_stays_mirrored_until_it_is_turned_back():
    found = scene([{"toad": {"play": "hop", "flip": True}}, {"toad": {"play": "hop"}}, {"toad": {"flip": False}}, {"wait": 10}])
    assert [t["flip"] for t in found["script"]["tracks"] if t["owner"] == "toad"] == [True, True, False]


def test_damage_stays_on_whatever_it_does_next():
    found = scene([{"toad": {"play": "hop", "wears": {"mud": 2}}}, {"wait": 10}])
    assert [(t["file"], t["steps"][0][0], t["at"]) for t in tracks(found, "mud")] == [("toad/hop-mud.webp", 4, 0), ("toad/idle-mud.webp", 4, 400)]


def test_what_it_wears_is_gone_while_there_is_none_for_what_it_plays():
    found = scene([{"toad": {"play": "walk", "ms": 400, "wears": {"mud": 1}}}])
    assert not tracks(found, "mud") and "isn't on walk" in found["notes"][0]


def test_an_effect_follows_a_spot_wherever_it_goes_and_on_both_sides():
    splash = {"shows": "object:toad#splash", "follows": "toad.belly"}
    plain = tracks(scene([{"toad": {"play": "hop"}, "add": splash}]), "splash")[0]
    assert plain["points"] == [[0, 50 - 32 + 10 - 32, 100 - 64 + 20 - 40], [100, 50 - 32 + 11 - 32, 100 - 64 + 20 - 40]]
    other = tracks(scene([{"toad": {"play": "hop", "flip": True}, "add": splash}]), "splash")[0]
    middle = [x + 32 for _, x, _ in plain["points"]], [x + 32 for _, x, _ in other["points"]]
    assert other["flip"] and [a - 50 for a in middle[0]] == [50 - b for b in middle[1]]


def test_something_that_is_added_can_fly_somewhere():
    glow = {"shows": "object:toad#glow", "at": [10, 50], "to": [14, 50], "ms": 400}
    [track] = tracks(scene([{"add": glow}]), "glow")
    assert track["points"] == [[100 * n, 10 + n - 32, 50 - 32] for n in range(5)] and (track["until"], track["every"]) == (400, 200)
    assert any("not along with an object" in w for w in scene([{"add": {**glow, "follows": "toad"}}])["wrong"])


def test_what_goes_behind_is_drawn_before_it():
    found = scene([{"add": {"shows": "object:toad#splash", "at": [1, 1], "behind": "frog"}}])
    assert [t["asset"] for t in found["script"]["tracks"]] == ["toad/idle/animation", "toad/splash/effect", "frog/idle/animation"]


def test_sounds_come_in_time_and_one_of_its_objects_is_there_all_along():
    found = scene([{"toad": {"play": "hop"}, "add": {"shows": "object:toad#croak", "after": "toad.land", "volume": 0.5}}],
                  [TOAD, {"id": "rain", "shows": "object:toad#croak"}])
    assert [(s["at"], s["until"], s["loop"], s["volume"]) for s in found["script"]["sounds"]] == [(0, 800, True, 1), (300, 800, False, 0.5)]


# ---------------------------------------------------------------- what there isn't, and what's tried

def test_what_is_not_published_is_an_outline_that_takes_as_long():
    found = scene([{"toad": {"play": "hop"}}], mode="published")
    [hop] = tracks(found, "hop")
    assert hop["todo"] == "hop" and "file" not in hop and found["script"]["length"] == 400
    assert "object:toad#hop isn't published yet" in found["notes"]


def test_what_waits_for_something_that_is_not_here_comes_when_it_starts():
    told = scene([{"toad": {"play": "leap", "after": 200}, "add": {"shows": "object:toad#splash", "at": [1, 2], "after": "toad.land"}}])
    assert not told["wrong"] and starts(told) == [("splash", 200)]
    assert "object:toad#leap isn't published, and there are no drafts of it on this computer" in told["notes"]


def test_nothing_follows_a_spot_that_there_is_nothing_of_here():
    told = scene([{"toad": {"play": "hop"}, "add": {"shows": "object:toad#splash", "follows": "toad.tail"}}])
    assert not told["wrong"] and not starts(told) and any("nothing that follows it is shown" in n for n in told["notes"])


def test_what_is_not_here_is_no_mistake_but_a_cue_that_its_doc_does_not_name_is():
    unmade = [{**asset("toad", name), "items": [], "cues": cues} for name, cues in (("punch", []), ("kick", ["hit"]), ("nose", []))]
    added = {"shows": "object:toad#splash", "follows": "toad.nose", "after": "toad.hit"}
    for move in ("punch", "kick"):
        told = scene([{"toad": {"play": move, "after": 200}, "frog": {"play": "hop", "after": "toad.hit"}, "add": added}], stock=STOCK + unmade)
        assert not told["wrong"] and starts(told, "frog")[1] == ("hop", 200)
        assert any("toad#nose isn't published" in n for n in told["notes"])
    queue = scene([{"toad": [{"play": "punch"}, {"play": "hop"}], "frog": {"play": "hop", "after": "toad.land"}}], stock=STOCK + unmade)
    assert starts(queue, "frog")[1] == ("hop", 900), "the one that has it says when"
    typo = scene([{"toad": {"play": "kick"}, "frog": {"play": "hop", "after": "toad.hut"}}], stock=STOCK + unmade)
    assert any("no cue `hut`" in w for w in typo["wrong"])


def test_something_can_be_tried_in_place_of_what_is_written():
    found = scene([{"toad": {"to": [60, 80], "ms": 100}}], over={"toad": {"at": [60, 90], "shows": "walk", "wears": {"mud": 1}, "flip": True}})
    [toad] = [o for o in found["objects"] if o["key"] == "toad"]
    assert (toad["at"], toad["shows"], toad["flip"]) == ([60, 90], "toad/walk/animation", True)


# ---------------------------------------------------------------- writing where it stands

@pytest.mark.parametrize("text, wanted", [
    ("- {shows: object:toad#idle, at: [1, 2], flip: true}  # him\n", "- {shows: object:toad#idle, at: [7, 8], flip: true}  # him\n"),
    ("- {shows: object:toad#idle, flip: true}\n", "- {shows: object:toad#idle, at: [7, 8], flip: true}\n"),
    ("- shows: object:toad#idle  # him\n  flip: true\n", "- shows: object:toad#idle  # him\n  at: [7, 8]\n  flip: true\n"),
    ("- shows: object:toad#idle\n  at:\n    - 1\n    - 2\n  flip: true\n", "- shows: object:toad#idle\n  at: [7, 8]\n  flip: true\n"),
])
def test_only_the_place_is_written(text, wanted):
    import yaml
    assert placed(text, yaml.compose(text).value[0], [7, 8]) == wanted
