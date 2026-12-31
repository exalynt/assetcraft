"""Sizes, colors, names of files, addresses, and what a command line becomes."""
import json
import subprocess

import numpy as np
import pytest
import typer

from assetcraft.cli import command
from assetcraft.game.made import LABEL, labels, logged, made_from_version
from assetcraft.pictures.ui import rgb_of
from assetcraft.shared import palette
from assetcraft.shared.comfyui import as_url
from assetcraft.shared.files import free_name, game_here, portable
from assetcraft.shared.sizes import fit_size


@pytest.mark.parametrize("lengths, size", [((1,), 16), ((64,), 64), ((65, 20), 96), ((20, 500), 512)])
def test_the_smallest_standard_size_it_fits(lengths, size):
    assert fit_size(*lengths) == size


def test_what_fits_no_standard_size_is_refused():
    with pytest.raises(SystemExit):
        fit_size(513)


def test_oklab_and_back():
    colors = np.array([[0, 0, 0], [255, 255, 255], [190, 120, 60], [3, 200, 250]])
    assert (rgb_of(palette.oklab(colors)) == colors).all()


def test_the_nearest_color():
    colors = np.array([[0, 0, 0], [250, 10, 10], [240, 240, 240]])
    assert palette.nearest(np.array([[[200, 30, 20], [255, 255, 255], [20, 20, 20]]]), colors).tolist() == [[1, 2, 0]]


def test_a_picture_with_few_colors_keeps_them_all():
    pixels = np.array([[1, 2, 3], [1, 2, 3], [200, 100, 0]])
    assert palette.pick_palette(pixels, 8).tolist() == [[1, 2, 3], [200, 100, 0]]


def test_a_name_that_is_taken_gets_a_number(tmp_path):
    assert free_name(tmp_path, "growl", ".mp3").name == "growl.mp3"
    (tmp_path / "growl.mp3").touch()
    (tmp_path / "growl-2.mp3").touch()
    assert free_name(tmp_path, "growl", ".mp3").name == "growl-3.mp3"


def test_no_folder_of_this_computer_is_in_a_path_that_is_kept(tmp_path):
    assert portable(tmp_path, str(tmp_path / "art" / "toad.webp")) == "art/toad.webp"
    assert portable(tmp_path, "/somewhere/else/toad.webp") == "toad.webp"
    assert portable(tmp_path, "art/toad.webp") == "art/toad.webp"


def test_the_game_is_the_nearest_folder_with_an_assetcraft_of_its_own(tmp_path, monkeypatch):
    repository = tmp_path / "repository"
    inner = repository / "examples" / "robots"
    for folder in (tmp_path / ".assetcraft", repository / "src", inner / ".assetcraft", inner / "art"):  # the first is outside of it
        folder.mkdir(parents=True)
    monkeypatch.setattr("subprocess.run", lambda *a, **k: subprocess.CompletedProcess(a, 0, f"{repository.resolve()}\n", ""))
    found = {}
    for place in (repository / "src", inner, inner / "art"):
        monkeypatch.chdir(place)
        found[place.name] = game_here()
    assert found == {"src": repository.resolve(), "robots": inner.resolve(), "art": inner.resolve()}


@pytest.mark.parametrize("text, url", [
    ("gpu-computer", "http://gpu-computer:8188"), ("192.168.1.50:8000", "http://192.168.1.50:8000"),
    ("https://comfy.home/", "https://comfy.home"), (" http://box:1/api/ ", "http://box:1/api"),
])
def test_an_address_as_the_user_gives_it(text, url):
    assert as_url(text) == url


@pytest.mark.parametrize("text", ["ftp://somewhere", "host:port", "http://", "http://host?a=1"])
def test_what_is_not_an_address_is_refused(text):
    with pytest.raises(ValueError):
        as_url(text)


@pytest.mark.parametrize("line, out", [
    ("--paint a.png b.png --at 3", "--paint a.png --paint b.png --at 3"),
    ("--paint a.png --paint b.png", "--paint a.png --paint b.png"),
    ("--nudge -3,2 4,5", "--nudge -3,2 --nudge 4,5"),  # a number below zero isn't an option
    ("--paint a.png -- b.png", "--paint a.png -- b.png"),
    ("b.png --paint a.png", "b.png --paint a.png"),
])
def test_an_option_that_takes_several_values(line, out):
    assert command.several(line.split(), {"--paint", "--nudge"}) == out.split()


def test_an_option_with_set_values():
    size = command.one_of((16, 32))
    assert size("32") == 32
    for wrong in ("17", "big"):
        with pytest.raises(typer.BadParameter):
            size(wrong)


def test_a_palette_of_many_colors_is_not_taken_for_a_file():
    """A line of them is longer than a file's name can be, which stopped it."""
    assert len(palette.read_palette(",".join(f"#{n:06x}" for n in range(60)))) == 60


def test_each_version_keeps_its_label_when_another_goes(tmp_path):
    lines = [{"file": "growl-s1.mp3", "what": "growl"}, {"file": "growl-choices.png", "what": "growl"}, {"file": "growl-s2.mp3", "what": "growl"},
             {"file": "roar-s1.mp3", "what": "roar"}, {"file": "growl-s3.mp3", "what": "growl"}, {"for": "growl-s3.mp3", "label": "low growl"},
             {"file": "growl-s1.mp3", "what": "growl"}]
    (tmp_path / "prompts.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
    assert labels(tmp_path) == {"growl-s1.mp3": "A", "growl-s2.mp3": "B", "roar-s1.mp3": "A", "growl-s3.mp3": "low growl"}


def test_a_new_version_never_gets_a_label_that_another_has(tmp_path):
    lines = [{"file": "growl-s1.mp3", "what": "growl"}, {"file": "growl-s2.mp3", "what": "growl"}, {"for": "growl-s2.mp3", "label": "c"},
             {"file": "roar-s1.mp3", "what": "roar"}, {"file": "growl-s3.mp3", "what": "growl"}, {"for": "growl-s2.mp3", "label": "low growl"},
             {"file": "growl-s4.mp3", "what": "growl"}]
    (tmp_path / "prompts.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
    assert labels(tmp_path) == {"growl-s1.mp3": "A", "growl-s2.mp3": "low growl", "roar-s1.mp3": "A", "growl-s3.mp3": "D", "growl-s4.mp3": "E"}


@pytest.mark.parametrize("text, fits", [
    pytest.param("big ears", True, id="a few words"),
    pytest.param("v1.5", True, id="with a dot"),
    pytest.param("12", False, id="only a number is a frame"),
    pytest.param("low/high", False, id="a slash names a file"),
    pytest.param("big@ears", False, id="an at names a version"),
    pytest.param(" ears", False, id="a space at its start"),
    pytest.param("", False, id="nothing"),
    pytest.param("x" * 41, False, id="over 40 letters"),
])
def test_what_a_version_can_be_called(text, fits):
    assert bool(LABEL.fullmatch(text)) is fits


def test_a_version_is_made_from_another_only_when_that_is_its_file(tmp_path):
    folder = tmp_path / ".assetcraft" / "drafts" / "volt"
    folder.mkdir(parents=True)
    lines = [{"file": "volt.png", "what": "volt"}, {"file": "volt-2.png", "what": "volt", "from": [".assetcraft/drafts/volt/volt.png"]},
             {"file": "volt-3.png", "what": "volt", "from": ["volt.png"]}]  # one beside the project's docs, of the same name
    (folder / "prompts.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
    for e in lines:
        (folder / e["file"]).write_bytes(b"")
    log_of, names = logged(folder), labels(folder)
    assert [made_from_version(folder, e["file"], log_of, names) for e in lines] == [None, "A", None]
