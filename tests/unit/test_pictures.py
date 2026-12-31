"""Pictures from the models, with a stand-in for what they draw."""
from types import SimpleNamespace

import pytest
from PIL import Image

from assetcraft.pictures import cutout, image, recolor


# docqet:verifies capability:draw-picture
@pytest.mark.parametrize("width, height, size", [
    pytest.param(None, None, (1024, 512), id="as the reference is"),
    pytest.param(1920, None, (1920, 960), id="only a width"),
    pytest.param(None, 768, (1536, 768), id="only a height"),
    pytest.param(1920, 1088, (1920, 1088), id="both"),
])
def test_a_side_that_is_asked_for_is_kept_and_the_other_goes_by_the_reference(tmp_path, monkeypatch, width, height, size):
    Image.new("RGB", (1024, 512)).save(tmp_path / "ref.png")
    asked = []
    monkeypatch.setattr(image, "drawer", lambda prompt, w, h, *_: asked.append((w, h)) or (lambda seeds: []))
    image.make_images(SimpleNamespace(name="toad/toad", out=str(tmp_path), ref=[str(tmp_path / "ref.png")], width=width, height=height, prompt="", lora=1,
                                      keep_box=None, keep_mask=None, threshold=40, seed=1, n=1))
    assert asked == [size]


# docqet:verifies rule:changed-picture-is-another-version
def test_a_cutout_never_goes_over_the_picture_it_is_from(tmp_path, monkeypatch):
    path = tmp_path / "toad.png"
    Image.new("RGB", (8, 8), "#5a9de0").save(path)
    before = path.read_bytes()
    monkeypatch.setattr(cutout, "cut_out_each", lambda paths: [Image.new("RGBA", (8, 8)) for _ in paths])
    with pytest.raises(SystemExit):
        cutout.cut_out_all(SimpleNamespace(input=[str(path)], output=str(path)))
    assert path.read_bytes() == before
    cutout.cut_out_all(SimpleNamespace(input=[str(path)], output=str(tmp_path / "cut.png")))
    assert (tmp_path / "cut.png").is_file()


def test_a_drawing_that_is_held_twice_is_a_frame_each_time():
    sheet = Image.new("RGBA", (4, 2), "#ff0000")
    sheet.paste("#0000ff", (2, 0, 4, 2))
    told, facts = recolor.in_order(sheet, {"w": 2, "h": 2, "frames": 2, "ms": 40, "loop": False, "steps": [(0, 80), (1, 40), (0, 120)]})
    assert facts == {"w": 2, "h": 2, "frames": 3, "ms": [80, 40, 120], "loop": False}
    assert [told.getpixel((x, 0))[:3] for x in (0, 2, 4)] == [(255, 0, 0), (0, 0, 255), (255, 0, 0)]
