"""What's made of a ComfyUI that's slow, and of one that isn't there. Nothing here waits or connects, so it goes the same on a slow computer."""
import json
import socket
import urllib.error
from contextlib import nullcontext

import pytest

from assetcraft.shared import comfyui

DONE = {"a": {"status": {"completed": True}, "outputs": {"out": {"images": [{"filename": "a.png", "type": "temp"}]}}}}
SLOW = TimeoutError("timed out")


def fails(monkeypatch, error, connects=True):
    """Every request ends in this, and connecting by itself works or not."""
    def stops(error):
        def stop(*args, **more):
            raise error
        return stop
    monkeypatch.setattr("urllib.request.urlopen", stops(error))
    monkeypatch.setattr(socket, "create_connection", (lambda *args, **more: nullcontext_socket()) if connects else stops(SLOW))


def nullcontext_socket():
    return type("Socket", (nullcontext,), {"close": lambda self: None})()


@pytest.mark.parametrize("error", [SLOW, urllib.error.URLError(SLOW)], ids=["no answer", "takes no file"])
def test_one_that_is_slow_is_busy(monkeypatch, error):
    fails(monkeypatch, error)
    with pytest.raises(comfyui.Busy):
        comfyui.call("/history/a")


@pytest.mark.parametrize("error, connects", [(urllib.error.URLError(ConnectionRefusedError()), True), (urllib.error.URLError(SLOW), False)],
                         ids=["it's off", "it can't be connected to, as with a firewall"])
def test_one_that_is_not_there_is_not_busy(monkeypatch, error, connects):
    fails(monkeypatch, error, connects)
    with pytest.raises(SystemExit) as stopped:
        comfyui.call("/queue")
    assert stopped.type is SystemExit


@pytest.fixture
def clock(monkeypatch):
    """Time goes by only when something waits."""
    now = [0]
    monkeypatch.setattr(comfyui.time, "time", lambda: now[0])
    monkeypatch.setattr(comfyui.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))


def busy_for(monkeypatch, times):
    """It takes a job at once, and is then too busy to say how that's going so many times."""
    left = [times]

    def call(path, *args, **more):
        if path == "/prompt":
            return json.dumps({"prompt_id": "a"})
        if path.startswith("/view"):
            return b"a picture"
        left[0] -= 1
        if left[0] >= 0:
            raise comfyui.Busy("busy")
        return json.dumps(DONE)
    monkeypatch.setattr(comfyui, "call", call)


def test_a_job_that_is_queued_is_waited_for(monkeypatch, clock):
    busy_for(monkeypatch, 2)
    assert comfyui.run({}) == [("a.png", b"a picture")]


def test_but_no_longer_than_the_job_may_take(monkeypatch, clock):
    busy_for(monkeypatch, 100)
    with pytest.raises(SystemExit):
        comfyui.run({}, timeout=5)
