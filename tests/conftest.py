"""What every test can use: a game in a folder of its own, with a home of its own, so nothing of the user's is read or changed."""
import os
import sys
import tempfile
from pathlib import Path

import pytest
from filelock import FileLock
from stand_ins import ComfyUI

# Each process of the tests does its own work, and with a thread for each core in all of them, they only wait for each other. NumPy reads these once.
os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
# Before anything imports assetcraft, which looks where its own folder is right then.
OWN_HOME = tempfile.TemporaryDirectory(prefix="assetcraft-tests-")
os.environ["ASSETCRAFT_HOME"] = OWN_HOME.name

from games import Game  # noqa: E402

from assetcraft.install.pixelfx import PIXELFX_COMMIT, PIXELFX_PATCH  # noqa: E402
from assetcraft.install.version import git  # noqa: E402
from assetcraft.shared.files import digest  # noqa: E402


def pytest_addoption(parser):
    parser.addoption("--command", type=Path, help="the assetcraft to test, such as one that `uv tool install` made (default: this repository's)")


@pytest.fixture(scope="session")
def command(request):
    path = request.config.getoption("--command") or Path(sys.executable).with_name("assetcraft")
    assert path.is_file(), f"there's no {path}. Run the tests with `uv run pytest`"
    return path.absolute()


@pytest.fixture(scope="session")
def pixelfx(request, command, tmp_path_factory):
    """The real one, as `assetcraft install` gets it. It's kept for the next run, and every test uses this copy and leaves it as it is."""
    place = request.config.cache.mkdir("pixelfx") / f"{PIXELFX_COMMIT[:7]}-{digest(PIXELFX_PATCH)[:7]}"
    with FileLock(f"{place}.lock"):  # the tests run in several processes
        if not place.is_dir():
            home = tmp_path_factory.mktemp("installs")
            Game(home / "game", home / "home", command, PIXELFX_DIR=place).run("install --agent claude")
    yield place
    assert git(place, "diff", "HEAD") == (place / ".git" / "assetcraft.diff").read_text(), "something changed pixelfx"
    assert git(place, "ls-files", "--others") == "", "something was left in pixelfx"


@pytest.fixture
def game(tmp_path, command):
    """An empty game, whose folder is called `game`. It has no pixelfx, no ComfyUI and no Aseprite."""
    return Game(tmp_path / "game", tmp_path / "home", command)


@pytest.fixture
def comfyui():
    with ComfyUI() as server:
        yield server
