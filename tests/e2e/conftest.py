"""Everything here is the real thing, but for ComfyUI: the command as it's installed, and pixelfx in Node.js."""
import pytest
from games import Game


@pytest.fixture
def game(tmp_path, command, pixelfx):
    return Game(tmp_path / "game", tmp_path / "home", command, PIXELFX_DIR=pixelfx)


@pytest.fixture(scope="module")
def new_game(tmp_path_factory, command, pixelfx):
    """Makes a game for a whole file to start from. Each test changes a copy."""
    def make(name):
        place = tmp_path_factory.mktemp(name)
        return Game(place / "game", place / "home", command, PIXELFX_DIR=pixelfx)
    return make
