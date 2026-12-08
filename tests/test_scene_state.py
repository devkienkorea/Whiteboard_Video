"""Trạng thái video cảnh trong UI suy ra từ file: thiếu / cũ / ok."""
import json
import os

import pytest

pytest.importorskip("gradio")
import ui  # noqa: E402
from pipeline import validity  # noqa: E402


def stamp_scene(job, i):
    d = validity.scene_dir(job, i)
    sc = validity.scene_config(d, validity.load_script(job)["scenes"][i])
    wav = d / "voice.tmp.wav"
    wav.write_bytes(b"wav")
    validity.publish(wav, d / "voice.wav", "voice.json", validity.voice_inputs(sc))
    voice = validity.valid(d / "voice.wav", "voice.json", validity.voice_inputs(sc))
    video = d / "scene.tmp.mp4"
    video.write_bytes(b"mp4")
    validity.publish(video, d / "scene.mp4", "build.json", validity.scene_inputs(d, sc, voice))


@pytest.fixture
def job(tmp_path):
    sc = {"narration": "Uống một cốc nước.", "image_subject": "a glass", "cue": "cốc nước", "on_screen_text": "Nước"}
    (tmp_path / "script.json").write_text(json.dumps({"title": "t", "scenes": [sc]}, ensure_ascii=False))
    d = tmp_path / "scene_01"
    d.mkdir()
    (d / "image.png").write_bytes(b"x")
    (d / "scene.json").write_text(json.dumps({"narration": sc["narration"], "cues": [sc["cue"]], "text": "Nước"}))
    (d / "scene.mp4").write_bytes(b"x")
    stamp_scene(tmp_path, 0)
    return tmp_path


def edit_script(job, **kv):
    s = json.loads((job / "script.json").read_text())
    s["scenes"][0].update(kv)
    (job / "script.json").write_text(json.dumps(s))


def test_ok(job):
    assert ui.scene_state(job, 0) == "ok"


def test_thieu_video(job):
    (job / "scene_01" / "scene.mp4").unlink()
    assert ui.scene_state(job, 0) == "missing"


def test_doi_anh_giu_mtime(job):
    image = job / "scene_01" / "image.png"
    before = image.stat()
    image.write_bytes(b"y")
    os.utime(image, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert ui.scene_state(job, 0) == "stale"


@pytest.mark.parametrize("field, value", [("narration", "Lời khác."), ("cue", "nước"), ("on_screen_text", "Khác")])
def test_sua_kich_ban(job, field, value):
    edit_script(job, **{field: value})
    assert ui.scene_state(job, 0) == "stale"


@pytest.fixture
def job2(tmp_path):
    """Kịch bản dạng mới: nhiều vật thể, đã định vị (regions.json) và dựng xong."""
    els = [{"cue": "cốc nước", "object": "glass"}, {"cue": "đồng hồ", "object": "clock"}]
    sc = {"narration": "Uống cốc nước cạnh đồng hồ.", "image_subject": "a glass and a clock", "elements": els}
    (tmp_path / "script.json").write_text(json.dumps({"title": "t", "scenes": [sc]}, ensure_ascii=False))
    d = tmp_path / "scene_01"
    d.mkdir()
    boxes = [[0.1, 0.1, 0.5, 0.9], None]
    (d / "image.png").write_bytes(b"x")
    (d / "regions.json").write_text(json.dumps({"objects": ["glass", "clock"], "boxes": boxes,
                                                "image_sha256": validity.digest(d / "image.png")}))
    (d / "scene.json").write_text(json.dumps({"narration": sc["narration"], "cues": ["cốc nước", "đồng hồ"],
                                              "regions": boxes}))
    (d / "scene.mp4").write_bytes(b"x")
    stamp_scene(tmp_path, 0)
    return tmp_path


def test_nhieu_vat_the_ok(job2):
    assert ui.scene_state(job2, 0) == "ok"


def test_doi_ten_vat_the_thi_cu(job2):
    edit_script(job2, elements=[{"cue": "cốc nước", "object": "cup"}, {"cue": "đồng hồ", "object": "clock"}])
    assert ui.scene_state(job2, 0) == "stale"


def test_doi_cue_thi_cu(job2):
    edit_script(job2, elements=[{"cue": "cốc nước", "object": "glass"}])
    assert ui.scene_state(job2, 0) == "stale"


def test_o_bang_vat_the_qua_lai():
    els = [{"cue": "cốc nước", "object": "glass of water"}, {"cue": "đồng hồ", "object": ""}]
    assert ui.format_elements(els) == "cốc nước = glass of water; đồng hồ"
    assert ui.parse_elements(" cốc nước=glass of water ;đồng hồ; ") == els


def test_bang_trang_thai_ghi_chu(tmp_path, monkeypatch):
    """Cột Video cảnh ghi chữ; cột Ảnh giữ ký hiệu."""
    sc = {"narration": "Uống một cốc nước.", "image_subject": "a glass", "cue": "cốc nước"}
    job = tmp_path / "j"
    job.mkdir()
    (job / "script.json").write_text(json.dumps({"title": "t", "scenes": [sc] * 3}, ensure_ascii=False))
    for i in (2, 3):  # cảnh 1 thiếu ảnh và video
        d = job / f"scene_{i:02d}"
        d.mkdir()
        (d / "image.png").write_bytes(b"x")
        (d / "scene.json").write_text(json.dumps({"narration": sc["narration"], "cues": [sc["cue"]]}))
        (d / "scene.mp4").write_bytes(b"x")
    stamp_scene(job, 2)
    monkeypatch.setattr(ui, "JOBS", tmp_path)
    assert ui.status("j").splitlines()[2:] == [
        "| 1 | – | Chưa dựng |",
        "| 2 | ✓ | cũ, cần dựng lại |",
        "| 3 | ✓ | Đã dựng |",
    ]


def test_chi_doi_giong_giu_engine_da_luu(job):
    d = job / "scene_01"
    saved = validity.read_json(d / "scene.json")
    saved["tts"] = {"engine": "piper", "voice": "vi_VN-vais1000-medium"}
    validity.write_json(d / "scene.json", saved)
    sc = validity.load_script(job)["scenes"][0]
    opts = validity.scene_config(d, sc, voice="giong-khac")["tts"]
    assert opts["engine"] == "piper"
    assert opts["voice"] == "giong-khac"
