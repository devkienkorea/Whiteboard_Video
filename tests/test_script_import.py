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
    answer = {"narration": sc["narration"], "image_subject": "a clock", "on_screen_text": "Qwen đổi"}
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
    answer["narration"] = answer["narration"].strip()
    with pytest.raises(ValueError, match="Cảnh 3: Qwen đã đổi lời gốc"):
        mv.import_script(raw, tmp_path)
    assert (tmp_path / "script.json").read_bytes() == before


@pytest.mark.parametrize("field, value, error", [
    ("narration", "Việt(한글), Anh.", "Hangul"),
    ("narration", "Việt(한).", "Hangul"),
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
