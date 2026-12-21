"""Giving a doc other values, with the rest of its text as it was."""
import copy

import pytest
import yaml

from assetcraft.shared.rewrite import flow, rewritten

ROBOT = """assetcraft: object
id: robot
name: Robot
description: It kicks.  # and more
states:
  # How it is.
  - id: standing
    pieces:
      - {shows: object:robot#stand}  # calm
  # The best one.
  - id: kicking
    pieces:
      - {shows: object:robot#kick}
      # Its crash.
      - {shows: object:robot#crash, volume: 0.6}
      - {shows: object:combat#spark, at: [99, 91], after: kick.hit}
"""


def after(change, text=ROBOT):
    """The text once it says what `change` makes of it. It always says just that."""
    new = yaml.safe_load(text)
    change(new)
    out = rewritten(text, copy.deepcopy(new))
    assert yaml.safe_load(out) == new
    return out


def pieces(data, n=1):
    return data["states"][n]["pieces"]


def test_nothing_changes_when_it_says_so_already():
    assert after(lambda d: None) == ROBOT


def test_only_the_setting_that_changed_is_written():
    assert after(lambda d: pieces(d)[2].update(at=[5, 6])) == ROBOT.replace("[99, 91]", "[5, 6]")
    assert after(lambda d: pieces(d)[1].update(after=300)) == ROBOT.replace("0.6}", "0.6, after: 300}")
    assert after(lambda d: d.update(description="It waits.")) == ROBOT.replace("It kicks.", "It waits.")


def test_a_piece_that_goes_takes_its_comment_along():
    assert after(lambda d: pieces(d).pop(1)) == ROBOT.replace("      # Its crash.\n      - {shows: object:robot#crash, volume: 0.6}\n", "")


def test_a_new_piece_is_written_as_the_others_are():
    new = {"shows": "object:robot#dust", "after": "kick.hit - 40"}
    assert after(lambda d: pieces(d).append(new)) == ROBOT + "      - {shows: object:robot#dust, after: kick.hit - 40}\n"
    assert after(lambda d: pieces(d).insert(1, new)) == ROBOT.replace(
        "      # Its", "      - {shows: object:robot#dust, after: kick.hit - 40}\n      # Its")


def test_another_asset_in_the_place_of_one_keeps_the_rest_of_its_line():
    assert after(lambda d: pieces(d, 0)[0].update(shows="object:robot#idle")) == ROBOT.replace("#stand}", "#idle}")


def test_states_in_another_order_take_their_comments_along():
    top, rest = ROBOT.split("  # How it is.\n")
    first, second = rest.split("  # The best one.\n")
    assert after(lambda d: d["states"].reverse()) == f"{top}  # The best one.\n{second}  # How it is.\n{first}"


def test_a_new_state_has_a_line_for_each_setting():
    new = {"id": "waiting", "description": "It waits: for you.", "pieces": [{"shows": "object:robot#stand"}, {"shows": "object:robot#hum", "volume": 0.5}]}
    said = '  - id: waiting\n    description: "It waits: for you."\n    pieces:\n      - {shows: object:robot#stand}\n' \
           '      - {shows: object:robot#hum, volume: 0.5}\n'
    assert after(lambda d: d["states"].append(new)) == ROBOT + said
    assert after(lambda d: d.update(states=[new]), "id: robot\nname: Robot\n") == "id: robot\nname: Robot\nstates:\n" + said


def test_the_last_state_goes_with_its_list():
    assert "states" not in after(lambda d: d.pop("states"))


SCENE = """objects: # from back to front
  - {shows: object:toad}
script:
  # It goes.
  - toad: {play: walking, to: [1, 2], ms: 300}
  # It hops, twice.
  - toad:
      - {play: hopping}
      - {play: hopping, flip: true}
    add: {shows: object:toad#splash, after: toad.land}
  - wait: 500
"""


@pytest.mark.parametrize("change", [
    lambda d: d["script"].pop(1), lambda d: d["script"].reverse(), lambda d: d["script"][1]["toad"].pop(0), lambda d: d["script"][1].pop("add"),
    lambda d: d["script"].insert(1, {"toad": {"play": "hopping"}, "frog": [{"play": "sitting"}, {"flip": True}]}),
    lambda d: d["script"][0].update(toad=[{"play": "walking"}, {"play": "hopping"}]), lambda d: d["script"][1].update(toad={"play": "hopping"}),
    lambda d: d["objects"].insert(0, {"shows": "object:pond", "wears": {"mud": 1}}), lambda d: d.update(repeat=True, objects=[]),
])
def test_a_script_says_what_it_should_after_any_change(change):
    assert after(change, SCENE).startswith("objects: ")


def test_a_step_that_goes_takes_its_comment_along():
    assert "twice" not in after(lambda d: d["script"].pop(1), SCENE)


def test_what_has_nothing_yet_is_filled_in():
    assert after(lambda d: d.update(description="A toad.", collections=["collection:swamp"]), "id: toad\nlook: fat\ndescription:\n") == \
        "id: toad\nlook: fat\ndescription: A toad.\ncollections: [collection:swamp]\n"


def test_a_list_in_brackets_stays_in_them():
    assert after(lambda d: d["a"].insert(1, {"id": "z"}), "a: [{id: x, n: [1, 2]}, {id: y}]\n") == "a: [{id: x, n: [1, 2]}, {id: z}, {id: y}]\n"


def test_long_text_is_folded():
    long = "It walks up to the door and knocks, " * 6 + "and waits."
    assert "description: >-\n  It walks" in after(lambda d: d.update(description=long), ROBOT.replace("  # and more", ""))
    assert after(lambda d: d.update(description=long)) == ROBOT.replace("It kicks.", f"{flow(long)}"), "but not in front of a comment"


@pytest.mark.parametrize("text", ["yes", "12", "a, b", "#1", "a: b", "kick.hit - 40", "it's", "", " x", "{a", "- a", "ünder", "two\nlines", "a #b", "null"])
def test_any_text_is_read_as_what_it_is(text):
    assert yaml.safe_load(f"{{a: {flow(text)}}}") == {"a": text}
    assert after(lambda d: d.update(description=text))
