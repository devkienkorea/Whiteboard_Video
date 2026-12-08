"""Nghiệm thu GĐ0 bằng job tạm, không dùng model hoặc encoder thật."""
import io
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
import pytest

import batch
import make_video as mv
from pipeline import align, render, scene, tts, validity as v


@pytest.fixture
def job(tmp_path):
    path = tmp_path / "job"
    for i in range(2):
        d = v.scene_dir(path, i)
        d.mkdir(parents=True)
        (d / "image.png").write_bytes(f"ảnh {i}".encode())
    v.write_json(path / "script.json", {"scenes": [{"narration": f"Lời {i}.", "cue": "Lời"} for i in range(2)]})
    (path / "cover.jpg").touch()
    return path


@pytest.fixture
def calls(monkeypatch):
    calls = []

    def isolate(fn, *args):
        calls.append(fn.__name__)
        return fn(*args)

    def synth(text, out, **opts):
        calls.append(("tts", text))
        with wave.open(str(out), "wb") as f:
            f.setparams((1, 2, 8000, 0, "NONE", ""))
            f.writeframes(text.encode() * 2)

    def render_scene(d, out, **opts):
        calls.append(("render", d.name))
        out.write_bytes((d / "scene.json").read_bytes())

    def concat(clips, out, transition, seconds):
        calls.append("concat")
        out.write_bytes(b"".join(clip.read_bytes() for clip in clips))
        return "h264_videotoolbox"

    def audio(video, out, music):
        calls.append("audio")
        out.write_bytes(video.read_bytes() + (Path(music).read_bytes() if music else b""))

    monkeypatch.setattr(mv, "isolated", isolate)
    monkeypatch.setattr(mv, "concat", concat)
    monkeypatch.setattr(mv, "finish_audio", audio)
    monkeypatch.setattr(v, "video_duration", lambda path: 1.0)
    monkeypatch.setattr(tts, "synthesize", synth)
    monkeypatch.setattr(scene.align, "align_segments", lambda *args: ([], 1))
    monkeypatch.setattr(scene.align, "find_cue", lambda *args: 0)
    monkeypatch.setattr(scene.render, "render", render_scene)
    monkeypatch.setattr(scene.cv2, "imread", lambda *args: None)
    monkeypatch.setattr(scene.cv2, "imwrite", lambda *args: True)
    monkeypatch.setattr(scene.strokes, "extract",
                        lambda _, box, regions: (None, None, None, {"elements": [], "box": box}))
    monkeypatch.setattr(scene.strokes, "draw_preview", lambda *args: None)
    return calls


def test_nt3_chay_lai_sua_mot_canh_doi_nhac(job, calls):
    mv.make("job", job=job)
    assert calls == ["build_voices", ("tts", "Lời 0."), ("tts", "Lời 1."), "_build_scenes",
                     ("render", "scene_01"), ("render", "scene_02"), "concat", "audio"]
    calls.clear()
    mv.make("job", job=job)
    assert calls == []
    timings = v.read_json(job / "timings.json")
    assert timings["steps"] == dict.fromkeys(("script", "images", "tts", "locate", "render"), 0.0)
    assert timings["final"]["reason"] == "Final hợp lệ"
    assert timings["scenes"]["scene_02"]["render"]["reason"] == "Cảnh hợp lệ"

    script = v.load_script(job)
    script["scenes"][1]["narration"] = "Lời mới."
    v.write_json(job / "script.json", script)
    mv.make("job", job=job)
    assert calls == ["build_voices", ("tts", "Lời mới."), "_build_scenes", ("render", "scene_02"), "concat", "audio"]
    calls.clear()
    music = job / "music.wav"
    music.write_bytes(b"nhac")
    mv.make("job", job=job, music=music)
    assert calls == ["concat", "audio"]
    timings = v.read_json(job / "timings.json")
    assert timings["final"]["backend"] == "h264_videotoolbox"
    assert timings["final"]["audio_seconds"] >= 0
    assert timings["scenes"]["scene_02"]["tts"]["reason"] == "WAV hợp lệ"


@pytest.mark.parametrize("media, mark", [
    ("voice.wav", "voice.json"), ("scene.mp4", "build.json"), ("final.mp4", "final.json"),
])
def test_nt1_dau_thieu_hong_lech(tmp_path, media, mark):
    temp, dest = tmp_path / "temp", tmp_path / media
    dest.write_bytes(b"du lieu tu job cu")
    assert not v.valid(dest, mark, {"i": 0})
    temp.write_bytes(b"du lieu da dung")
    v.publish(temp, dest, mark, {"i": 0})
    assert v.valid(dest, mark, {"i": 0})
    assert not v.valid(dest, mark, {"i": 1})
    dest.write_bytes(b"du lieu bi thay")
    assert not v.valid(dest, mark, {"i": 0})
    (tmp_path / mark).write_text("{")
    assert not v.valid(dest, mark, {"i": 0})


@pytest.mark.parametrize("media, mark", [
    ("voice.wav", "voice.json"), ("scene.mp4", "build.json"), ("final.mp4", "final.json"),
])
def test_nt2_dung_giua_hai_rename(tmp_path, monkeypatch, media, mark):
    temp, dest = tmp_path / "temp", tmp_path / media
    old, new = {"i": 0}, {"i": 1}
    temp.write_bytes(b"cu")
    v.publish(temp, dest, mark, old)
    temp.write_bytes(b"moi")
    replace = Path.replace

    def stop_before_mark(path, target):
        if target.name == mark:
            raise KeyboardInterrupt
        return replace(path, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", stop_before_mark)
        with pytest.raises(KeyboardInterrupt):
            v.publish(temp, dest, mark, new)
    assert dest.read_bytes() == b"moi"
    assert v.read_json(tmp_path / mark)["inputs"] == old
    assert not v.valid(dest, mark, old)
    assert not v.valid(dest, mark, new)
    temp.write_bytes(b"dung lai voi cau hinh cu")
    v.publish(temp, dest, mark, old)
    assert v.valid(dest, mark, old)


def test_nt1_doi_giong_mau_va_batch(job, calls, monkeypatch):
    ref = job / "sample.wav"
    ref.write_bytes(b"mot")
    opts = {"job": job, "voice": str(ref)}
    monkeypatch.setattr(batch, "log", lambda msg: None)
    assert batch.run(["job"], **opts) == (["job"], [], [])
    calls.clear()
    assert batch.run(["job"], **opts) == ([], ["job"], [])
    assert calls == []
    ref.write_bytes(b"hai")
    assert not v.final_valid(job, voice=str(ref))
    assert batch.run(["job"], **opts) == (["job"], [], [])
    assert calls.count("build_voices") == 1


def test_nt3_gom_wav_theo_engine(job, calls):
    for i, engine in enumerate(("piper", "say")):
        v.write_json(v.scene_dir(job, i) / "scene.json", {"tts": {"engine": engine}})
    mv.build_scenes(job, range(2), voice=None)
    assert calls[:5] == ["build_voices", ("tts", "Lời 0."), "build_voices", ("tts", "Lời 1."), "_build_scenes"]


@pytest.mark.parametrize("ffprobe_error", [False, True])
def test_nt4_loi_render_hoac_probe(job, calls, monkeypatch, ffprobe_error):
    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, "ffprobe" if ffprobe_error else "ffmpeg")

    if ffprobe_error:
        monkeypatch.setattr(v, "video_duration", fail)
    else:
        monkeypatch.setattr(scene.render, "render", fail)
    with pytest.raises(RuntimeError, match=r"scene_01: .*non-zero exit status 1"):
        mv.make("job", job=job)
    d = v.scene_dir(job, 0)
    assert (d / "voice.json").is_file()
    assert not (d / "build.json").exists()
    assert not (d / "scene.mp4").exists()


def test_nt4_loi_tts_theo_canh(job, calls, monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError("giọng lỗi")

    monkeypatch.setattr(tts, "synthesize", fail)
    with pytest.raises(RuntimeError, match="scene_01: giọng lỗi.*scene_02: giọng lỗi"):
        mv.make("job", job=job)
    assert "_build_scenes" not in calls
    assert not (v.scene_dir(job, 0) / "voice.json").exists()


@pytest.mark.parametrize("stderr, fallback", [
    ("[h264_videotoolbox @ 0x1] Error: cannot create compression session: -12908", True),
    ("Unknown encoder 'h264_videotoolbox'", True),
    ("[Parsed_xfade_0] Failed to configure output pad", False),
    ("input-h264_videotoolbox.mp4: No such file or directory", False),
])
def test_nt5_fallback_va_timings(job, calls, monkeypatch, stderr, fallback):
    # Dùng hàm ghép thật và giả đúng điểm gọi ffmpeg.
    concat = _concat
    monkeypatch.setattr(mv, "concat", concat)
    monkeypatch.setattr(mv, "duration", lambda path: 2)
    codecs = []

    def run(cmd, **kwargs):
        codec = cmd[cmd.index("-c:v") + 1]
        codecs.append(codec)
        if codec == "h264_videotoolbox":
            raise subprocess.CalledProcessError(1, cmd, stderr=stderr)
        Path(cmd[-1]).write_bytes(b"joined")
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(mv.subprocess, "run", run)
    if fallback:
        mv.make("job", job=job)
        assert codecs == ["h264_videotoolbox", "libx264"]
        assert v.read_json(job / "timings.json")["final"]["backend"] == "libx264"
    else:
        with pytest.raises(subprocess.CalledProcessError):
            mv.make("job", job=job)
        assert codecs == ["h264_videotoolbox"]
        assert not (job / "final.json").exists()


_concat = mv.concat
_render = render.render
_align = align.align_segments
_find_cue = align.find_cue


def test_nt4_render_kiem_ma_thoat(tmp_path, monkeypatch):
    class Writer:
        stdin = io.BytesIO()
        args = ["ffmpeg"]

        def wait(self):
            assert self.stdin.closed
            return 7

    v.write_json(tmp_path / "strokes.json", {"canvas": [2, 2], "brush": 1})
    monkeypatch.setattr(render.cv2, "imread",
                        lambda _, flag=None: np.zeros((2, 2, 3) if flag is None else (2, 2), np.uint8))
    monkeypatch.setattr(render, "make_hand", lambda *args: (None, None))
    monkeypatch.setattr(render, "open_writer", lambda *args: Writer())
    # Timeline rỗng dùng một bước kết thúc không phát frame.
    monkeypatch.setattr(render, "build_timeline", lambda *args, **kwargs: ([], ("flush", 0, 0)))
    with pytest.raises(subprocess.CalledProcessError) as error:
        _render(tmp_path, tmp_path / "test.mp4")
    assert error.value.returncode == 7


def test_nt1_doi_toc_do_va_thu_tu_canh(job, calls):
    mv.make("job", job=job)
    scene_path = v.scene_dir(job, 0) / "scene.json"
    config = v.read_json(scene_path)
    config["tts"]["speed"] = 1.2
    v.write_json(scene_path, config)
    assert v.scene_state(job, 0) == "stale"
    assert not v.final_valid(job)
    calls.clear()
    mv.make("job", job=job)
    assert calls == ["build_voices", ("tts", "Lời 0."), "_build_scenes", ("render", "scene_01"), "concat", "audio"]
    assert v.final_valid(job)
    script = v.load_script(job)
    script["scenes"].reverse()
    v.write_json(job / "script.json", script)
    assert not v.final_valid(job)


def test_gd2_doi_cach_viet_doi_chuoi_gui_vieneu(job, calls):
    script = v.load_script(job)
    script["scenes"][0]["narration"] = "Uống 1 cốc nước."
    v.write_json(job / "script.json", script)
    mv.make("job", job=job)
    calls.clear()
    script["scenes"][0]["narration"] = "Uống một cốc nước."
    v.write_json(job / "script.json", script)
    mv.make("job", job=job)
    assert calls == ["build_voices", ("tts", "Uống một cốc nước."), "_build_scenes",
                     ("render", "scene_01"), "concat", "audio"]


def test_nt2_loi_chuan_am_luong_giu_final_cu(job, calls, monkeypatch):
    final = mv.make("job", job=job)
    previous = final.read_bytes()
    music = job / "music.wav"
    music.write_bytes(b"nhac")

    def fail(joined, out, music):
        out.write_bytes(b"ghi do")
        raise subprocess.CalledProcessError(1, "ffmpeg")

    monkeypatch.setattr(mv, "finish_audio", fail)
    with pytest.raises(subprocess.CalledProcessError):
        mv.make("job", job=job, music=music)
    assert final.read_bytes() == previous
    assert v.final_valid(job)
    assert not v.final_valid(job, music=music)


def test_gd1_nt4_nhap_lai_doi_canh_va_so_canh(job, calls, monkeypatch):
    def gen_images(job, indices, *args):
        calls.append(("ảnh", list(indices)))
        for i in indices:
            d = v.scene_dir(job, i)
            d.mkdir()
            (d / "image.png").write_bytes(b"anh moi")

    def locate(items):
        for image, objects, out, sha in items:
            v.write_json(Path(out), {"objects": objects, "boxes": [None], "image_sha256": sha})
        return {Path(out).parent.name: 0 for _, _, out, _ in items}

    concat = mv.concat

    def track_concat(clips, *args):
        calls.append(("ghép", [p.parent.name for p in clips]))
        return concat(clips, *args)

    monkeypatch.setattr(mv, "gen_images", gen_images)
    monkeypatch.setattr(mv, "_locate", locate)
    monkeypatch.setattr(mv, "concat", track_concat)
    script = {"title": "Nghỉ mắt", "scenes": [
        {"narration": f"Cảnh {i} có đồng hồ.", "image_subject": "a clock",
         "elements": [{"cue": "đồng hồ", "object": "clock"}], "on_screen_text": ""}
        for i in range(1, 4)
    ]}
    src = job.parent / "nhap.json"

    def write_source():
        v.write_json(src, script)

    write_source()
    mv.make(job=job, script_path=src)
    assert ("ảnh", [2]) in calls
    assert all(v.scene_state(job, i) == "ok" for i in range(3))
    calls.clear()

    script["scenes"][1]["narration"] = "  Cảnh 2 có đồng hồ.  "
    write_source()
    mv.import_script(src.read_text(), job)
    assert [v.scene_state(job, i) for i in range(3)] == ["ok", "stale", "ok"]
    mv.make(job=job, script_path=src)
    assert calls == ["build_voices", ("tts", "  Cảnh 2 có đồng hồ.  "), "_build_scenes",
                     ("render", "scene_02"), ("ghép", ["scene_01", "scene_02", "scene_03"]),
                     "concat", "audio"]
    calls.clear()

    script["scenes"][1]["elements"][0]["cue"] = "hồ"
    write_source()
    mv.import_script(src.read_text(), job)
    assert [v.scene_state(job, i) for i in range(3)] == ["ok", "stale", "ok"]
    script["scenes"] = script["scenes"][:1]
    write_source()
    mv.make(job=job, script_path=src)
    assert calls == [("ghép", ["scene_01"]), "concat", "audio"]
    assert (v.scene_dir(job, 2) / "image.png").is_file()
    assert len(v.read_json(job / "final.json")["inputs"]["scenes"]) == 1


def test_gd1_nt5_phu_de_chu_goc(job, calls, monkeypatch):
    narration = "  Ngủ 8 tiếng ngày 8/12/2026, dành 10.000đ.  "
    raw = json.dumps({"title": "Nghỉ", "scenes": [
        {"narration": narration, "image_subject": "a clock",
         "elements": [{"cue": "8 tiếng", "object": "clock"}], "on_screen_text": "Ngủ đủ 8 tiếng"}
    ]})
    mv.import_script(raw, job)
    d = v.scene_dir(job, 0)
    v.write_json(d / "regions.json", {"objects": ["clock"], "boxes": [None],
                                     "image_sha256": v.digest(d / "image.png")})

    def transcribe(audio, prompt):
        assert prompt == tts.vieneu_transcript(narration)
        return [{"word": word, "start": i / 4, "end": (i + 1) / 4}
                for i, word in enumerate(prompt.split())]

    def render_scene(d, out, **opts):
        assert opts["text"] == "Ngủ đủ 8 tiếng"
        assert [w["word"] for w in opts["words"]] == narration.split()
        out.write_bytes(b"video")

    monkeypatch.setattr(scene.align, "align_segments", _align)
    monkeypatch.setattr(scene.align, "find_cue", _find_cue)
    monkeypatch.setattr(align, "transcribe", transcribe)
    monkeypatch.setattr(scene.render, "render", render_scene)
    mv.make("Nghỉ", job=job)
    assert v.voice_inputs(v.read_json(d / "scene.json"))["segments"] == tts.reading_segments(narration, "vieneu")
    assert "8/12/2026," in (d / "subs.srt").read_text()
    assert "10.000đ." in (d / "subs.srt").read_text()


def test_gd2_engine_chi_dung_lai_canh_lech_dau(job, calls, monkeypatch):
    import ui

    mv.make("job", job=job, tts_engine="vieneu")
    mv.build_scenes(job, [0], tts_engine="piper")
    calls.clear()
    monkeypatch.setattr(ui, "JOBS", job.parent)
    monkeypatch.setattr(ui, "scene_view", lambda *_: ())
    assert [ui.scene_state(job, i, tts_engine="piper") for i in range(2)] == ["ok", "stale"]
    ui.build(job.name, 1, None, "pending", "piper")
    assert [call for call in calls if isinstance(call, tuple)] == [("tts", "Lời 1."), ("render", "scene_02")]
    for i in range(2):
        config = v.read_json(v.scene_dir(job, i) / "scene.json")
        assert config["tts"]["voice"] == tts.DEFAULT_VOICE["piper"]
    mv.finish(job)
    calls.clear()
    monkeypatch.setattr(batch, "log", lambda msg: None)
    assert batch.run(["job"], job=job, tts_engine="piper") == ([], ["job"], [])
    assert not calls
    assert batch.run(["job"], job=job, tts_engine="vieneu") == (["job"], [], [])
    assert calls.count("build_voices") == 1


def test_gd2_dau_wav_cu_thieu_doan_dung_lai_mot_lan(job, calls):
    mv.make("job", job=job)
    d = v.scene_dir(job, 0)
    stamp = v.read_json(d / "voice.json")
    stamp["inputs"]["sentences"] = ["Lời không."]
    del stamp["inputs"]["segments"]
    v.write_json(d / "voice.json", stamp)
    calls.clear()
    mv.make("job", job=job)
    assert ("tts", "Lời 0.") in calls
    assert ("tts", "Lời 1.") not in calls
    calls.clear()
    mv.make("job", job=job)
    assert not calls
