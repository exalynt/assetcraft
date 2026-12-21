"""Where ComfyUI is, and what's cleaned up there, with stand-ins for it. One that's slow or off is in unit/."""
import json

import pytest
from games import NOWHERE
from stand_ins import SomethingElse


class TestConnect:
    @pytest.fixture
    def connect(self, game):
        """Each test says where ComfyUI is, so nothing says it beforehand."""
        game.env.pop("COMFYUI_URL")
        game.saved = game.data / "settings.json"
        return game

    @pytest.fixture
    def connected(self, connect, comfyui):
        connect.run(f"connect {comfyui.address}")  # without http://
        return connect

    def test_an_address_is_kept(self, connected, comfyui):
        assert json.loads(connected.saved.read_text()) == {"comfyui": f"http://{comfyui.address}"}
        assert f"http://{comfyui.address}" in connected.run("connect")

    def test_what_is_not_there_or_not_comfyui_is_not_kept(self, connected):
        before = connected.saved.read_text()
        with SomethingElse() as other:
            for wrong in (NOWHERE, other.address):
                connected.refuses(f"connect {wrong}")
        assert connected.saved.read_text() == before

    def test_the_variable_goes_first(self, connected):
        connected.refuses("connect", env={"COMFYUI_URL": NOWHERE})

    def test_back_to_this_computer(self, connected):
        connected.run("connect --here")
        assert json.loads(connected.saved.read_text()) == {}

class TestClean:
    GOES = ["temp/ref-0123456789ab.png", "temp/ref-0123456789ab.png", "temp/one.png"]
    # Someone else's, or from an older assetcraft, which put them in folders that only a person can empty.
    STAYS = ["temp/two.png", "temp/holiday.png", "input/cut-0123456789ab.png", "input/holiday.png", "output/assetcraft/audio_00001.mp3",
             "output/mine/audio_00001.mp3"]

    @pytest.fixture
    def used(self, game, comfyui):
        comfyui.job("a", "assetcraft-1")
        comfyui.job("b", "2")
        jobs = {"temp/one.png": "a", "temp/two.png": "b", "output/assetcraft/audio_00001.mp3": "a", "output/mine/audio_00001.mp3": "b"}
        for name in self.GOES + self.STAYS:
            comfyui.has(name, jobs.get(name), sent=name.startswith("temp/ref"))
        game.env["COMFYUI_URL"] = f"http://{comfyui.address}"
        return game

    def test_it_only_says_what_would_go(self, used, comfyui):
        used.run("clean --comfyui")
        assert comfyui.names() == self.GOES + self.STAYS and len(comfyui.history) == 2

    def test_nothing_goes_while_it_is_making_something(self, used, comfyui):
        comfyui.busy = True
        used.refuses("clean --comfyui --yes")
        assert comfyui.names() == self.GOES + self.STAYS

    def test_only_what_is_ours_goes(self, used, comfyui):
        used.run("clean --comfyui --yes")
        assert comfyui.names() == self.STAYS and list(comfyui.history) == ["b"]
