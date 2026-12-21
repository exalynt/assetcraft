"""What the docs and the skills tell people and agents to write is right, and so are the commands they name."""
import re
from pathlib import Path

import pytest
import yaml

from assetcraft.scenes.script import wrong_in
from assetcraft.scenes.states import wrong_state

REPO = Path(__file__).resolve().parents[2]
SKILLS = sorted((REPO / "kit").glob("*/SKILL.md"))
COMMAND = re.compile(r"^assetcraft ((?:(?:animate|effect|voice-profile|backdrop|ui|scene) )?[a-z-]+)", re.M)
NOT_SHOWN = {"swamp": "level", "enemies": "role"}  # the groups an example names without showing their docs


@pytest.mark.parametrize("line", sorted({m for path in SKILLS for m in COMMAND.findall(path.read_text())}))
def test_every_command_the_skills_name_is_there(game, line):
    assert "Usage:" in game.run(f"{line} --help")


@pytest.mark.parametrize("file", ["docs/format.md", "README.md", "kit/assetcraft-organize/SKILL.md", "kit/assetcraft-recommend/SKILL.md"])
def test_the_examples_of_the_format_are_valid(game, file):
    examples = re.findall(r"```markdown\n(---\n.*?)```", (REPO / file).read_text(), re.S)
    assert examples
    game.write("art/palette.png", "")
    for n, text in enumerate(examples):
        if "assetcraft: scene" in text:
            continue  # what it shows isn't made here. See below
        game.write(f".assetcraft/{n}.md", re.sub(r" +status: .*\n", "", text))  # nothing here was accepted
    for id, kind in NOT_SHOWN.items():
        if any(f"group:{id}" in text for text in examples) and not any(f"\nid: {id}\n" in text for text in examples):
            game.write(f".assetcraft/{id}.md", f"---\nassetcraft: group\nid: {id}\nname: {id}\nkind: {kind}\ndescription: more\n---\n")
    game.run("validate")


@pytest.mark.parametrize("file", ["docs/format.md", "README.md", "kit/assetcraft-scenes/SKILL.md"])
def test_the_examples_of_scenes_can_be_played(file):
    examples = [t.strip("-\n") for t in re.findall(r"```(?:markdown|yaml)\n(.*?)```", (REPO / file).read_text(), re.S) if "\nobjects:" in t]
    assert examples
    for text in examples:
        assert not list(wrong_in(yaml.safe_load(text)))


@pytest.mark.parametrize("file", ["docs/format.md", "README.md", "kit/assetcraft-organize/SKILL.md"])
def test_the_examples_of_states_are_right(file):
    examples = [t for t in re.findall(r"```yaml\n(.*?)```", (REPO / file).read_text(), re.S) if t.startswith("states:")]
    assert examples
    for state in (s for text in examples for s in yaml.safe_load(text)["states"]):
        assert not list(wrong_state(state))
