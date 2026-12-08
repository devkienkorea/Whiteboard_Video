"""Nghiệm thu nhập JSON qua CLI và UI, không nạp model."""
import json
import sys

import pytest

import make_video as mv
import ui
from pipeline import script_llm as sl


@pytest.fixture
def script():
    return {"title": "Nghỉ mắt", "scenes": [
        {"narration": f"  Cảnh {i}: nghỉ 8 tiếng.\n  ", "image_subject": "a clock",
         "elements": [{"cue": "8 tiếng", "object": "clock"}], "on_screen_text": ""}
        for i in range(1, 13)
    ]}


def test_nt1_cli_va_ui_giu_12_canh(script, tmp_path, monkeypatch, capsys):
    script["scenes"][10]["narration"] += "Nghỉ " * 46
    raw = json.dumps(script, ensure_ascii=False)
    src = tmp_path / "script.json"
    src.write_text(raw)
    cli_job = tmp_path / "cli"
    monkeypatch.setattr(sl.ScriptWriter, "__init__", lambda self: pytest.fail("JSON đủ khóa không cần Qwen"))
    monkeypatch.setattr(mv, "gen_images", lambda *args: None)
    monkeypatch.setattr(mv, "build_scenes", lambda *args, **kwargs: None)
    monkeypatch.setattr(mv, "finish", lambda job, *args, **kwargs: job / "final.mp4")
    monkeypatch.setattr(sys, "argv", ["make_video.py", "--script", str(src), "--job", str(cli_job)])
    mv.main()
    assert "Cảnh 11" in capsys.readouterr().out

    monkeypatch.setattr(mv, "ROOT", tmp_path)
    monkeypatch.setattr(ui, "JOBS", tmp_path / "jobs")
    warnings = []
    monkeypatch.setattr(ui.gr, "Warning", warnings.append)
    result = ui.import_job(raw, None)
    assert result["value"] == "nghi-mat"
    assert len(warnings) == 1 and "Cảnh 11" in warnings[0]
    loaded = mv.load_script(cli_job)
    assert loaded == mv.load_script(ui.JOBS / result["value"])
    assert len(loaded["scenes"]) == 12
    for expected, actual in zip(script["scenes"], loaded["scenes"]):
        assert {key: actual[key] for key in expected} == expected


def test_nt2_chi_dien_khoa_thieu_va_bao_loi_neu_doi_loi(script, tmp_path, monkeypatch):
    sc = script["scenes"][2]
    del sc["image_subject"]
    answer = {"image_subject": "a clock", "on_screen_text": "Qwen đổi"}
    prompts = []
    monkeypatch.setattr(sl.ScriptWriter, "__init__", lambda self: None)

    def ask(self, messages):
        prompts.append(messages[0]["content"])
        return json.dumps(answer)

    def isolate(fn, *args):
        assert fn is mv._fill_script
        return fn(*args)

    monkeypatch.setattr(sl.ScriptWriter, "ask", ask)
    monkeypatch.setattr(mv, "isolated", isolate)
    raw = json.dumps(script)
    mv.import_script(raw, tmp_path)
    assert len(prompts) == 1 and "còn thiếu của cảnh whiteboard: image_subject." in prompts[0]
    actual = mv.load_script(tmp_path)["scenes"][2]
    assert actual["on_screen_text"] == ""
    assert actual["narration"] == sc["narration"]
    assert actual["image_subject"] == "a clock"
    before = (tmp_path / "script.json").read_bytes()
    answer["narration"] = sc["narration"].strip()
    with pytest.raises(ValueError, match="Cảnh 3: Qwen đã đổi lời gốc"):
        mv.import_script(raw, tmp_path)
    assert (tmp_path / "script.json").read_bytes() == before


@pytest.mark.parametrize("field, value, error", [
    ("narration", "Việt(한글), Anh.", "Hangul"),
    ("narration", "Việt(한).", "Hangul"),
    ("on_screen_text", "한글", "on_screen_text.*Hangul"),
    ("elements", [{"cue": "한글", "object": "clock"}], "cue.*Hangul"),
    ("narration", 42, "narration"),
    ("elements", [None], "elements"),
    ("image_subject", None, "image_subject"),
])
def test_nt3_bao_canh_loi_truoc_qwen(script, tmp_path, monkeypatch, field, value, error):
    del script["scenes"][0]["image_subject"]
    script["scenes"][5][field] = value
    monkeypatch.setattr(mv, "isolated", lambda *args: pytest.fail("Phải kiểm đầu vào trước Qwen"))
    with pytest.raises(ValueError, match=f"Cảnh 6: .*{error}"):
        mv.import_script(json.dumps(script), tmp_path / "job")
    assert not (tmp_path / "job").exists()


def test_nt6_qwen_viet_theo_chu_de_giu_gioi_han(script, monkeypatch):
    writer = object.__new__(sl.ScriptWriter)
    monkeypatch.setattr(writer, "ask", lambda *args, **kwargs: json.dumps(script))
    with pytest.raises(RuntimeError, match="cần 5–8 cảnh"):
        writer.write("Nghỉ mắt", retries=1)
    script["scenes"] = script["scenes"][:5]
    script["scenes"][0]["narration"] += "Nghỉ " * 46
    with pytest.raises(RuntimeError, match="cảnh 1: narration có 51 từ"):
        writer.write("Nghỉ mắt", retries=1)


def test_nt6_validate_giu_khoang_trang_loi(script):
    sc = script["scenes"][0]
    original = sc["narration"]
    sl.validate({"scenes": [sc]}, 1, 8, 0, 100)
    assert sc["narration"] == original


@pytest.mark.parametrize("last_cue", ["8 tiếng", "nghỉ"])
def test_r2_dien_lai_cue_va_gioi_han_ba_lan(script, monkeypatch, last_cue):
    writer = object.__new__(sl.ScriptWriter)
    sc = script["scenes"][2]
    del sc["elements"]
    cues = iter(["cách nhau", last_cue, last_cue])
    prompts = []

    def ask(messages):
        prompts.append(messages[-1]["content"])
        assert "elements" not in sc
        cue = next(cues)
        elements = [{"cue": cue, "object": "clock"}]
        if cue == "nghỉ":
            elements.append({"cue": "8 tiếng", "object": "clock"})
        return json.dumps({"elements": elements})

    monkeypatch.setattr(writer, "ask", ask)
    writer.fill(script)
    assert "không có nguyên văn trong narration" in prompts[1]
    assert len(prompts) == (3 if last_cue == "nghỉ" else 2)
    assert sc["elements"][0]["cue"] == last_cue


def test_r2_khong_nhan_cue_sai_sau_ba_lan(script, monkeypatch):
    writer = object.__new__(sl.ScriptWriter)
    sc = script["scenes"][2]
    del sc["elements"]
    prompts = []

    def ask(messages):
        prompts.append(messages[-1]["content"])
        return json.dumps({"elements": [{"cue": "cách nhau", "object": "clock"}]})

    monkeypatch.setattr(writer, "ask", ask)
    with pytest.raises(ValueError, match="Cảnh 3: .*không có nguyên văn"):
        writer.fill(script)
    assert len(prompts) == 3
    assert "elements" not in sc


def test_r3_cue_sat_chi_canh_bao_nhung_loi_khac_van_chan(script, tmp_path):
    sc = script["scenes"][2]
    sc["elements"].insert(0, {"cue": "nghỉ", "object": "clock"})
    _, warnings = mv.import_script(json.dumps(script), tmp_path)
    assert len(warnings) == 1 and "cảnh 3: cue" in warnings[0] and "cách nhau" in warnings[0]
    before = (tmp_path / "script.json").read_bytes()
    sc["elements"].append({"cue": "cách nhau", "object": "clock"})
    with pytest.raises(ValueError, match="cảnh 3: cue 'cách nhau' không có nguyên văn"):
        mv.import_script(json.dumps(script), tmp_path)
    assert (tmp_path / "script.json").read_bytes() == before


def test_r4_luu_so_dong_va_giu_khoa_phu_theo_chi_so(script, tmp_path, monkeypatch):
    script["scenes"] = script["scenes"][:2]
    mv.import_script(json.dumps(script), tmp_path)
    monkeypatch.setattr(ui, "JOBS", tmp_path.parent)
    monkeypatch.setattr(ui.gr, "Info", lambda *args: None)
    title, rows, _, _ = ui.open_job(tmp_path.name)
    rows.append(["Thêm đồng hồ.", "a clock", "đồng hồ = clock", "Đồng hồ"])
    ui.save_script(tmp_path.name, title, rows)
    scenes = mv.load_script(tmp_path)["scenes"]
    assert len(scenes) == 3 and scenes[2]["narration"] == "Thêm đồng hồ."
    assert [sc.get("subtitle_source") for sc in scenes] == ["original", "original", None]

    ui.save_script(tmp_path.name, title, rows[1:])
    scenes = mv.load_script(tmp_path)["scenes"]
    assert len(scenes) == 2
    assert [sc["narration"] for sc in scenes] == [row[0] for row in rows[1:]]
    assert [sc["subtitle_source"] for sc in scenes] == ["original", "original"]


def test_r6_dan_lai_script_da_luu(script, tmp_path):
    mv.import_script(json.dumps(script), tmp_path)
    path = tmp_path / "script.json"
    saved = path.read_text()
    assert sl.parse_import(saved) == script
    mv.import_script(saved, tmp_path)
    assert path.read_text() == saved


@pytest.mark.parametrize("location", ["root", "scene", "element"])
def test_r6_van_chan_khoa_la(script, location):
    target = {"root": script, "scene": script["scenes"][0],
              "element": script["scenes"][0]["elements"][0]}[location]
    target["unknown"] = True
    with pytest.raises(ValueError):
        sl.parse_import(json.dumps(script))
