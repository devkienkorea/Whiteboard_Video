"""Kiểm lịch vẽ và chọn ảnh GĐ5 bằng dữ liệu giả, không nạp model."""

import cv2
import numpy as np
import pytest

import make_video
from pipeline import image_gen, locate, render, scene, strokes, validity
from tools.gd5_moc_cham import close_cues, first_contacts


def element(i, path):
    return {"id": i, "strokes": [path] if path else [], "has_color": False, "bbox": [0, 0, 0, 0]}


def test_cue_som_chu_viet_sau_khi_tat_tay():
    meta = {"canvas": [1080, 1920], "elements": [element(1, [[20, 30], [260, 30]])]}
    lines = [(10, 200, 4, 20, 12)]
    steps = render.drawing_steps(meta, lines, [0.1], 3)
    assert [kind for kind, _, _ in steps][:2] == ["wait", "draw"]
    assert first_contacts(steps) == {1: 0.1}
    assert all(kind != "travel" for kind, _, _ in steps)
    assert any(kind == "write" for kind, _, _ in steps)
    early_text = render.drawing_steps(meta, lines, [1.5], 3)
    assert early_text[0][0] == "write"
    assert first_contacts(early_text) == {1: 1.5}


def test_bat_lai_tay_doi_lich_va_dau_canh(tmp_path, monkeypatch):
    meta = {"canvas": [1080, 1920], "elements": [element(1, [[20, 30], [260, 30]])]}
    (tmp_path / "image.png").write_bytes(b"anh")
    sc = {"image": "image.png", "narration": "Lời"}
    stamp = validity.scene_inputs(tmp_path, sc, {})["render"]
    assert stamp["version"] == 4 and stamp["show_hand"] is False

    monkeypatch.setattr(render, "SHOW_HAND", True)
    steps = render.drawing_steps(meta, [(10, 200, 4, 20, 12)], [0.1], 3)
    assert first_contacts(steps) == {1: 0.1}
    assert tuple(render.initial_pen(steps)) == (20, 30)
    assert steps[-1][:2] == ("travel", 0.5)
    assert validity.scene_inputs(tmp_path, sc, {})["render"] == {**stamp, "show_hand": True}


def test_vat_the_dai_khong_day_moc_tiep_theo():
    path = [[100, 200], [1000, 200]] * 100
    meta = {"canvas": [1080, 1920], "elements": [element(1, path), element(2, [[220, 200], [240, 230]])]}
    steps = render.drawing_steps(meta, [], [0, 0.4], 3)
    assert first_contacts(steps) == {1: 0.0, 2: 0.4}
    assert [data for kind, _, data in steps if kind == "flush"] == [1, 2]
    assert all(duration >= 0 for _, duration, _ in steps)


def test_cue_gap_va_vat_the_thieu_net_khong_lech_nhom_sau():
    path = [[0, 0], [9, 9]]
    meta = {"canvas": [1080, 1920], "elements": [element(1, path), element(2, [])]}
    ink = np.ones((1, 168), np.uint8)
    labels = np.array([[1] * 100 + [2] * 68], np.uint16)
    sc = {"cues": ["a", "b", "c"], "objects": ["người", "ghế", "bàn"],
          "regions": [[0, 0, 0.4, 0.4], None, [0.547, 0.909, 0.674, 0.947]]}
    words = [{"word": w, "start": i * 0.2} for i, w in enumerate("a x b x c".split())]
    rows = scene.cue_rows(sc, meta, words, ink, labels)
    assert [r["element"] for r in rows] == [1, None, 2]
    assert [r["ink_pixels"] for r in rows] == [100, 0, 68]
    assert [bool(r["warning"]) for r in rows] == [False, True, True]
    assert scene.cue_starts(meta, rows, 0.2) == pytest.approx([0, 0.6])
    assert close_cues(rows)
    assert not close_cues(rows[::2])
    assert not strokes.drawable_region([0, 0, 0.05, 0.05], element(1, path), 1000, meta["canvas"])
    assert not strokes.drawable_region([0, 0, 0.5, 0.5], element(1, path), 99, meta["canvas"])


def test_prompt_va_chon_seed_qua_dinh_vi(tmp_path, monkeypatch):
    calls = []

    class Generator:
        name = "giả"

        def __init__(self, _):
            calls.append("nạp sinh ảnh")

        def generate(self, prompt, seed, path):
            assert "alarm clock" in prompt and "sleeping person" in prompt
            img = np.full((80, 100, 3), 255, np.uint8)
            cv2.line(img, (10, 10), (90, 10), (0, 0, 0), 3)
            cv2.line(img, (10, 70), (90, 70), (0, 0, 0), 3)
            cv2.imwrite(str(path), img)
            calls.append(f"sinh {seed}")

    class Locator:
        def __init__(self):
            calls.append("nạp định vị")

        def find(self, path, objects):
            assert objects == ["alarm clock", "sleeping person"]
            calls.append(f"định vị {path.stem}")
            return [[0, 0, 1, 0.4], None if path.stem == "seed_1" else [0, 0.6, 1, 1]]

    points = iter([100, 80, 90])
    monkeypatch.setattr(image_gen, "Generator", Generator)
    monkeypatch.setattr(locate, "Locator", Locator)
    monkeypatch.setattr(image_gen.quality, "assess", lambda _: {"score": next(points), "n_strokes": 2})
    monkeypatch.setattr(make_video, "isolated", lambda fn, *args: fn(*args))
    sc = {"image_subject": "alarm clock by a sleeping person",
          "elements": [{"object": "alarm clock"}, {"object": "sleeping person"}]}
    validity.write_json(tmp_path / "script.json", {"scenes": [sc]})

    make_video.gen_images(tmp_path, [0], seeds=2)
    d = validity.scene_dir(tmp_path, 0)
    rows = validity.read_json(d / "gen" / "scores.json")["results"]
    assert [r["coverage"] for r in rows] == [1, 2]
    assert validity.regions(d, sc) == rows[1]["boxes"]
    assert calls == ["nạp sinh ảnh", "sinh 1", "sinh 2", "nạp định vị", "định vị seed_1", "định vị seed_2"]
    calls.clear()
    make_video.gen_images(tmp_path, [0], seeds=1, style="ink")
    assert calls == ["nạp sinh ảnh", "sinh 3", "nạp định vị", "định vị seed_3"]
    assert [r["seed"] for r in validity.read_json(d / "gen" / "scores.json")["results"]] == [3]


def test_render_giu_du_net_o_khung_cuoi(tmp_path, monkeypatch):
    W, H = 128, 128
    paths = [[[10, 20], [115, 20]], [[10, 70], [115, 70]]]
    meta = {"canvas": [W, H], "brush": 3, "elements": [element(i, p) for i, p in enumerate(paths, 1)]}
    validity.write_json(tmp_path / "strokes.json", meta)
    labels = np.zeros((H, W), np.uint16)
    for i, path in enumerate(paths, 1):
        cv2.line(labels, *map(tuple, path), i, 2)
    cv2.imwrite(str(tmp_path / "labels.png"), labels)
    cv2.imwrite(str(tmp_path / "ink.png"), ((labels > 0) * 255).astype(np.uint8))
    color = np.full((H, W, 3), 255, np.uint8)
    color[labels > 0] = 0
    cv2.imwrite(str(tmp_path / "color.png"), color)
    frames = []

    class Writer:
        @property
        def stdin(self):
            return self

        def write(self, frame):
            frames.append(np.frombuffer(frame, np.uint8).reshape(H, W, 3))

        def close(self):
            pass

        def wait(self):
            return 0

    def fail_hand(*args):
        pytest.fail("Chế độ mặc định không được tạo hay ghép bàn tay")

    monkeypatch.setattr(render, "open_writer", lambda *args: Writer())
    alpha = np.zeros((H, W), np.float32)
    alpha[5, 10:110] = 1
    monkeypatch.setattr(render, "text_layer", lambda *args: (alpha, [(10, 110, 4, 7, 10)]))
    monkeypatch.setattr(render, "make_hand", fail_hand)
    monkeypatch.setattr(render, "overlay_hand", fail_hand)
    render.render(tmp_path, tmp_path / "giả.mp4", starts=[0.0, 0.5], duration=3.0, draw_speed=1, text="Chữ")
    assert len(frames) == 90
    assert np.all(frames[0][5, 10:110] > 40)
    assert any(0 < np.count_nonzero(f[5, 10:110, 0] == 40) < 100 for f in frames)
    assert np.all(frames[-1][5, 10:110] == 40)
    assert np.any(frames[0][labels == 1] == 0)
    assert np.all(frames[14][labels == 2] > 0)
    assert np.any(frames[15][labels == 2] == 0)
    assert np.all(frames[-1][labels > 0] == 0)


def test_cue_vat_da_gop_khong_gioi_han_lich_nhom_truoc():
    path = [[10, 10], [110, 10]]
    meta = {"canvas": [1080, 1920], "elements": [element(1, path), element(2, None)],
            "merged_elements": {"2": 1}}
    sc = {"cues": ["người", "cốc"], "objects": ["person", "cup"]}
    words = [{"word": "người", "start": 0.0}, {"word": "cốc", "start": 0.4}]
    ink = np.zeros((2, 2), np.uint8)
    rows = scene.cue_rows(sc, meta, words, ink, ink)
    assert rows[1]["merged_into"] == 1
    assert "đã gộp" in rows[1]["warning"]
    assert scene.cue_starts(meta, rows, 0) == [0, None]


def test_dem_mang_muc_bi_chia():
    from tools.gd5_moc_cham import split_ink_stats

    ink = np.array([[1, 0, 0, 1], [0, 1, 0, 1], [0, 1, 0, 0]], np.uint8)
    labels = np.array([[1, 0, 0, 2], [0, 2, 0, 2], [0, 3, 0, 0]], np.uint16)
    assert split_ink_stats(ink, labels) == (1, 2)
    assert split_ink_stats(ink * 0, labels) == (0, 0)
