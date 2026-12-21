"""What the docs and the skills tell people and agents to write is right, and so are the commands they name."""
import json
import re
from pathlib import Path

import pytest
import yaml

from assetcraft.scenes.script import wrong_in
from assetcraft.scenes.states import wrong_state

REPO = Path(__file__).resolve().parents[2]
SKILLS = sorted((REPO / "kit").glob("*/SKILL.md"))
COMMAND = re.compile(r"^assetcraft ((?:(?:animate|effect|voice-profile|backdrop|ui|scene) )?[a-z-]+)", re.M)
NOT_SHOWN = ("swamp", "enemies")  # the collections an example names without showing their docs


@pytest.mark.parametrize("line", sorted({m for path in SKILLS for m in COMMAND.findall(path.read_text())}))
def test_every_command_the_skills_name_is_there(game, line):
    assert "Usage:" in game.run(f"{line} --help")


@pytest.mark.parametrize("file", ["docs/format.md", "docs/workflow.md", "kit/assetcraft-organize/SKILL.md", "kit/assetcraft-recommend/SKILL.md"])
def test_the_examples_of_the_format_are_valid(game, file):
    examples = re.findall(r"```markdown\n(---\n.*?)```", (REPO / file).read_text(), re.S)
    assert examples
    game.write("art/palette.png", "")
    for n, text in enumerate(examples):
        if "assetcraft: scene" in text:
            continue  # what it shows isn't made here. See below
        game.write(f".assetcraft/{n}.md", text)
    for id in NOT_SHOWN:
        if any(f"collection:{id}" in text for text in examples) and not any(f"\nid: {id}\n" in text for text in examples):
            game.write(f".assetcraft/{id}.md", f"---\nassetcraft: collection\nid: {id}\nname: {id}\ndescription: more\n---\n")
    game.run("validate")


@pytest.mark.parametrize("file", ["docs/format.md", "docs/canvas.md", "kit/assetcraft-scenes/SKILL.md"])
def test_the_examples_of_scenes_can_be_played(file):
    examples = [t.strip("-\n") for t in re.findall(r"```(?:markdown|yaml)\n(.*?)```", (REPO / file).read_text(), re.S) if "\nobjects:" in t]
    assert examples
    for text in examples:
        assert not list(wrong_in(yaml.safe_load(text)))


@pytest.mark.parametrize("file", ["docs/format.md", "docs/canvas.md", "kit/assetcraft-organize/SKILL.md"])
def test_the_examples_of_states_are_right(file):
    examples = [t for t in re.findall(r"```yaml\n(.*?)```", (REPO / file).read_text(), re.S) if t.startswith("states:")]
    assert examples
    for state in (s for text in examples for s in yaml.safe_load(text)["states"]):
        assert not list(wrong_state(state))


@pytest.mark.parametrize("page", ["README.md", "docs/in-your-game.md"])
def test_the_state_that_the_docs_show_is_the_examples(page):
    shown = re.search(r'```json\n("volt/heavy-attack": .*?)\n```', (REPO / page).read_text(), re.S)[1]
    states = json.loads((REPO / "examples/robot-fight/web/assets.json").read_text())["states"]
    assert json.loads("{" + shown + "}")["volt/heavy-attack"] == states["volt/heavy-attack"]


def anchors(page):
    """What GitHub calls each heading of a page."""
    text = re.sub(r"^```.*?^```", "", page.read_text(), flags=re.S | re.M)
    return {re.sub(r"[^\w\- ]", "", re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", h)).strip().lower().replace(" ", "-") for h in re.findall(r"^#+ (.*)", text, re.M)}


@pytest.mark.parametrize("page", [REPO / "README.md", *sorted((REPO / "docs").glob("*.md")), *sorted((REPO / "examples").glob("*/README.md"))],
                         ids=lambda page: str(page.relative_to(REPO)))
def test_every_link_and_picture_of_a_page_is_there(page):
    text = re.sub(r"^```.*?^```", "", page.read_text(), flags=re.S | re.M)
    for link in re.findall(r"\]\(([^)\s]+)\)|src=\"([^\"]+)\"", text):
        link = link[0] or link[1]
        if "://" in link:
            continue
        path, _, heading = link.partition("#")
        to = (page.parent / path).resolve() if path else page
        assert to.exists(), link
        assert not heading or heading in anchors(to), link
