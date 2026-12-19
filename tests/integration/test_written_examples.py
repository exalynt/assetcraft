"""What the docs and the skills tell people and agents to write is right, and so are the commands they name."""
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = sorted((REPO / "kit").glob("*/SKILL.md"))
COMMAND = re.compile(r"^assetcraft ((?:(?:animate|effect|voice-profile|backdrop|ui) )?[a-z-]+)", re.M)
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
        game.write(f".assetcraft/{n}.md", re.sub(r" +status: .*\n", "", text))  # nothing here was accepted
    for id, kind in NOT_SHOWN.items():
        if any(f"group:{id}" in text for text in examples) and not any(f"\nid: {id}\n" in text for text in examples):
            game.write(f".assetcraft/{id}.md", f"---\nassetcraft: group\nid: {id}\nname: {id}\nkind: {kind}\ndescription: more\n---\n")
    game.run("validate")
