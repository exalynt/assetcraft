"""Where ComfyUI is, and what's cleaned up there, with stand-ins for it."""
import json
import socket
from functools import partial

import pytest
from games import NOWHERE
from stand_ins import Slow, SomethingElse

from assetcraft.shared import comfyui as api


class TestConnect:
    @pytest.fixture
    def connect(self, game):
        """Each test says where ComfyUI is, so nothing says it beforehand."""
        game.env.pop("COMFYUI_URL")
        game.saved = game.data / "settings.json"
        return game

    @pytest.fixture
    def connected(self, connect, comfyui):
        assert "ComfyUI 1.2.3 answers" in connect.run(f"connect {comfyui.address}")  # without http://
        return connect

    def test_without_being_told_it_is_this_computer(self, connect):
        r = connect.call("connect")
        assert "at http://127.0.0.1:8188, this computer" in r.stdout + r.stderr

    def test_an_address_is_kept(self, connected, comfyui):
        assert json.loads(connected.saved.read_text()) == {"comfyui": f"http://{comfyui.address}"}
        assert connected.run("connect") == (f"ComfyUI is looked for at http://{comfyui.address}, from assetcraft connect\n"
                                            "ComfyUI 1.2.3 answers there\n")

    @pytest.mark.parametrize("wrong", ["ftp://somewhere", "host:port", NOWHERE])
    def test_what_is_not_there_is_not_kept(self, connected, wrong):
        before = connected.saved.read_text()
        connected.refuses(f"connect {wrong}")
        assert connected.saved.read_text() == before

    def test_what_is_not_comfyui_is_not_kept(self, connected):
        before = connected.saved.read_text()
        with SomethingElse() as other:
            assert "isn't ComfyUI" in connected.refuses(f"connect {other.address}")
        assert connected.saved.read_text() == before

    def test_the_variable_goes_first(self, connected):
        with SomethingElse() as other:
            said = connected.refuses("connect", env={"COMFYUI_URL": other.address})
            assert f"at http://{other.address}, from COMFYUI_URL" in said and "isn't ComfyUI" in said
        assert "change COMFYUI_URL" in connected.refuses("connect", env={"COMFYUI_URL": "http://host:port"})

    def test_back_to_this_computer(self, connected):
        connected.run("connect --here")
        assert json.loads(connected.saved.read_text()) == {}

    def test_settings_that_cannot_be_read_are_as_good_as_none(self, connected):
        connected.saved.write_text("not json")
        r = connected.call("connect")
        assert "this computer" in r.stdout + r.stderr


class TestNoAnswer:
    """What's said when it's slow, and when it isn't there. These call the functions, since a command waits much longer."""

    @pytest.fixture
    def impatient(self, monkeypatch):
        """Has every request go to an address, and give up soon."""
        return lambda address: monkeypatch.setattr(api, "call", partial(api.call, base=f"http://{address}", timeout=0.2))

    def test_one_that_is_slow_is_said_to_be_busy(self, impatient):
        with Slow(times=1) as slow:
            impatient(slow.address)
            with pytest.raises(SystemExit, match="is there, at .* busy with another job, so wait and run the same command again"):
                api.call("/history/a")

    def test_one_too_busy_to_take_a_file_is_too(self, impatient):
        with socket.create_server(("127.0.0.1", 0)) as never_reads:
            impatient(f"127.0.0.1:{never_reads.getsockname()[1]}")
            with pytest.raises(SystemExit, match="busy with another job"):
                api.call("/upload/image", raw=bytes(30_000_000))

    def test_one_that_is_off_is_not(self, impatient):
        with socket.create_server(("127.0.0.1", 0)) as was_here:
            port = was_here.getsockname()[1]
        impatient(f"127.0.0.1:{port}")
        with pytest.raises(SystemExit, match="isn't reachable at .* Start it and wait for it to load"):
            api.call("/queue")

    def test_nor_is_one_that_cannot_be_connected_to_in_time(self, monkeypatch):
        """As with a firewall, or a closed port in WSL2."""
        def connect(*args, **kwargs):
            raise TimeoutError("timed out")
        monkeypatch.setattr(socket, "create_connection", connect)
        with pytest.raises(SystemExit, match="isn't reachable"):
            api.call("/queue", base="http://127.0.0.1:9")

    def test_a_job_that_is_queued_is_waited_for(self, impatient):
        with Slow(times=2) as slow:
            impatient(slow.address)
            assert api.run({}) == [("a.png", b"a picture")]
            assert slow.asked == 3

    def test_but_no_longer_than_the_job_may_take(self, impatient):
        with Slow(times=100) as slow:
            impatient(slow.address)
            with pytest.raises(SystemExit, match="took over 0.5s on prompt a"):
                api.run({}, timeout=0.5)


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
        said = used.run("clean --comfyui")
        assert "2 temporary files of assetcraft's" in said and "2 files from an older assetcraft" in said
        assert comfyui.names() == self.GOES + self.STAYS and len(comfyui.history) == 2

    def test_nothing_goes_while_it_is_making_something(self, used, comfyui):
        comfyui.busy = True
        assert "still making something" in used.refuses("clean --comfyui --yes")
        assert comfyui.names() == self.GOES + self.STAYS

    def test_only_what_is_ours_goes(self, used, comfyui):
        used.run("clean --comfyui --yes")
        assert comfyui.names() == self.STAYS and list(comfyui.history) == ["b"]
