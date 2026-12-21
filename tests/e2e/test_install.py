"""The skills in each agent's folder: put there, checked, updated and taken away."""
import json
import re
import shutil
from pathlib import Path

import pytest
from games import Game

from assetcraft.install.skills import kit, read_folder

AGENTS = (".claude/skills", ".agents/skills")


@pytest.fixture
def installed(game):
    game.run("install --agent claude --agent codex")
    return game


def test_the_skills_are_copies(installed):
    for folder in AGENTS:
        have = {p.name: read_folder(p) for p in (installed.home / folder).iterdir()}  # None for a link
        assert have == kit() and have
    installed.run("check")


def test_installing_again_changes_nothing(installed):
    assert not re.search("^(added|updated|removed|kept) ", installed.run("install"), re.M)


def test_a_changed_skill_is_found_and_put_right(installed):
    skill = installed.home / ".agents/skills/assetcraft-publish/SKILL.md"
    skill.write_text(skill.read_text() + "changed\n")
    assert "differs" in installed.refuses("check")
    assert re.search("^updated .*assetcraft-publish$", installed.run("update --skills-only"), re.M)
    installed.run("check")


def test_every_command_says_when_the_skills_are_from_another_version(installed):
    lock = installed.data / "install.json"
    assert installed.call("effect list dust").stderr == ""
    lock.write_text(json.dumps(json.loads(lock.read_text()) | {"kit": "older"}))
    assert "assetcraft update --skills-only" in installed.call("effect list dust").stderr
    assert "not this one" in installed.call("status").stdout.splitlines()[0]
    installed.run("update --skills-only")
    assert installed.call("effect list dust").stderr == ""


def test_someone_elses_skill_with_one_of_its_names_stops_it(installed):
    mine = installed.home / ".codeium/windsurf/skills/assetcraft-publish/SKILL.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("mine")
    installed.refuses("install --agent windsurf")
    assert mine.read_text() == "mine" and len(list(mine.parents[1].iterdir())) == 1
    assert sorted(json.loads(installed.run("check --json"))["targets"]) == ["agents", "claude"]


def test_removed_nothing_is_left_in_the_agents_folders(installed):
    installed.run("remove")
    assert not any(p for folder in AGENTS for p in (installed.home / folder).iterdir())
    assert not (installed.data / "install.json").exists()


def test_pixelfx_is_in_its_own_folder_unless_the_user_names_one(tmp_path, command, pixelfx):
    game = Game(tmp_path / "game", tmp_path / "home", command)
    shutil.copytree(pixelfx, game.data / "pixelfx", symlinks=True)
    assert re.search(f"^ok .*{game.data / 'pixelfx'}$", game.run("install --agent claude").replace("~", str(game.home)), re.M)
    assert game.run("effect where").strip() == str(game.data / "pixelfx")
    assert "export const meta" in Path(game.run("effect where fire/torch").strip()).read_text()


def test_it_has_a_version(game):
    assert re.match(r"\d+\.\d+\.\d+", game.run("version"))
