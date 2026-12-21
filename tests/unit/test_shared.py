"""Sizes, colors, names of files, addresses, and what a command line becomes."""
import subprocess

import numpy as np
import pytest
import typer

from assetcraft.cli import command
from assetcraft.pictures.ui import rgb_of
from assetcraft.shared import palette
from assetcraft.shared.comfyui import as_url
from assetcraft.shared.files import free_name, game_here, portable
from assetcraft.shared.sizes import fit_size


@pytest.mark.parametrize("lengths, size", [((1,), 16), ((64,), 64), ((65, 20), 96), ((20, 500), 512)])
def test_the_smallest_standard_size_it_fits(lengths, size):
    assert fit_size(*lengths) == size


def test_what_fits_no_standard_size_is_refused():
    with pytest.raises(SystemExit, match="over the largest size, 512"):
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
    with pytest.raises(ValueError, match="isn't an address"):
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
        with pytest.raises(typer.BadParameter, match="isn't one of 16, 32"):
            size(wrong)


def test_a_palette_of_many_colors_is_not_taken_for_a_file():
    """A line of them is longer than a file's name can be, which stopped it."""
    assert len(palette.read_palette(",".join(f"#{n:06x}" for n in range(60)))) == 60
