"""Starting, changing, renaming and deleting objects, states and scenes with commands."""
import pytest
from games import ROBOT, Game, slides
from street import OBJECT, ROBOT_MD, SCENE, STREET


@pytest.fixture
def game(game: Game):
    ROBOT.save(game.root / "sprite.png")
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    game.write(OBJECT, ROBOT_MD)
    game.write(SCENE, STREET)
    game.run("init")
    game.replace(".assetcraft/project.md", "^description:.*", "description: Robots.")
    game.run("validate")
    return game


# docqet:verifies capability:describe-project
def test_an_object_is_started_and_filled_in(game):
    game.run("new object:lamp '{name: Lamp, description: It glows., collections: []}'")
    assert "description: It glows." in game.read(".assetcraft/objects/lamp.md")
    game.run("change object:lamp '{description: It flickers., collections: null, look: Brass.}'")
    text = game.read(".assetcraft/objects/lamp.md")
    assert "description: It flickers." in text and "look: Brass." in text and "collections" not in text
    game.run("validate")


def test_states_go_in_another_order(game):
    game.run("change object:robot#sliding '{}' --at 1")
    text = game.read(OBJECT)
    assert text.index("sliding") < text.index("How it is") < text.index("waiting") and text.count("as it stops") == 1


def test_an_asset_gets_another_cue_and_one_is_described_before_it_is_made(game):
    game.run("change object:robot#slide '{cues: {there: 2, out: 1}}'")
    game.run("new object:robot#hum '{type: sfx, description: A low hum.}'")
    text = game.read(OBJECT)
    assert "cues: {there: 2, out: 1}" in text and "  - {id: hum, type: sfx, description: A low hum.}\n" in text
    assert game.states()["robot/hum"] == "not published"


def test_a_state_is_deleted_once_nothing_plays_it(game):
    game.run("delete scene:street --yes")
    game.run("delete object:robot#sliding --yes")
    assert not (game.root / SCENE).exists() and "sliding" not in game.read(OBJECT) and "id: beep" in game.read(OBJECT)
    game.run("delete robot/waiting --yes")
    assert "states" not in game.read(OBJECT)


def test_an_object_goes_with_its_assets(game):
    game.run("publish robot/slide")
    game.run("change object:robot '{colors: .assetcraft/published/robot/slide.webp}'")
    game.commit()
    game.run("delete scene:street --yes")
    game.run("delete object:robot")
    assert (game.root / OBJECT).exists(), "nothing goes without --yes"
    game.run("delete object:robot --yes")
    assert not (game.root / OBJECT).exists() and "robot" not in game.states() and not any(f.startswith("robot/") for f in game.files("published"))
    assert "object:robot" not in game.run("list")
