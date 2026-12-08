"""Kiểm GĐ3 qua giao thức worker giả, không nạp model."""
import hashlib
import json
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest

import batch
import make_video as mv
import ui
from pipeline import scene, tts, validity
from tools.omnivoice_worker import clone_prompt


@pytest.fixture
def omni(tmp_path, monkeypatch):
    root = tmp_path / "models/omnivoice"
    monkeypatch.setattr(tts, "OMNIVOICE", root)
    monkeypatch.setattr(tts, "ROOT", tmp_path)
    monkeypatch.delenv("OMNIVOICE_DEVICE", raising=False)
    python = root / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.symlink_to(sys.executable)
    info = root / ".venv/lib/python3.11/site-packages/omnivoice-0.2.1.dist-info/METADATA"
    info.parent.mkdir(parents=True)
    info.write_text("Name: omnivoice\nVersion: 0.2.1\n")
    for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors",
                 "audio_tokenizer/config.json", "audio_tokenizer/preprocessor_config.json",
                 "audio_tokenizer/model.safetensors"):
        target = root / "weights" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"x")
    ref = tmp_path / "assets/voices/ref.wav"
    monkeypatch.setattr(tts, "VOICES", ref.parent)
    ref.parent.mkdir(parents=True)
    ref.write_bytes(b"mau")
    ref.with_suffix(".txt").write_text("Mẫu đọc.", encoding="utf-8")
    return root, ref


def test_gom_worker_giu_wav_thanh_cong_va_rate(tmp_path, omni, monkeypatch):
    root, ref = omni
    calls = []

    def worker(command, *, input, **kwargs):
        assert command[:2] == [str(root / ".venv/bin/python"), str(tmp_path / "tools/omnivoice_worker.py")]
        request = json.loads(input)
        calls.append(request)
        result = {"sample_rate": 16000, "results": {}}
        for part in request["segments"]:
            row = result["results"][part["id"]] = {"seconds": 0.1}
            if part["text"] == "lỗi.":
                row["error"] = "lỗi giả"
            else:
                with wave.open(part["out"], "wb") as wav:
                    wav.setparams((1, 2, 16000, 0, "NONE", ""))
                    wav.writeframes(b"\x00\x40" * 1600)
        Path(command[2]).write_text(json.dumps(result))

    monkeypatch.setattr(tts.subprocess, "run", worker)
    items = []
    for i, text in enumerate(("Giá $12. Đọc tiếp!", "Chào. Lỗi.", "Cảnh sau.")):
        folder = tmp_path / f"scene_{i}"
        folder.mkdir()
        sc = {"narration": text, "tts": {"engine": "omnivoice", "voice": str(ref), "speed": 1.2}}
        items.append((folder, sc, validity.voice_inputs(sc)))
    results = scene.build_voices(items)
    assert len(calls) == len(calls[0]["references"]) == 1
    assert [s["text"] for s in calls[0]["segments"]] == [
        "giá mười hai đô la mỹ.", "đọc tiếp.", "chào.", "lỗi.", "cảnh sau.",
    ]
    assert all(s["generation"]["speed"] == 1.2 for s in calls[0]["segments"])
    assert "đoạn 2" in results["scene_1"]["error"]
    for i in (0, 2):
        folder, _, inputs = items[i]
        assert validity.valid(folder / "voice.wav", "voice.json", inputs)
        with wave.open(str(folder / "voice.wav"), "rb") as wav:
            assert wav.getframerate() == 16000
            assert wav.getnframes() == 2400 + (2 if i == 0 else 1) * (1600 + 4000)
    assert not (items[1][0] / "voice.json").exists()


def test_dau_wav_phan_biet_dau_vao(omni, monkeypatch):
    root, ref = omni
    sc = {"narration": "Giá $12.", "tts": {"engine": "omnivoice", "voice": str(ref)}}

    def inputs():
        return validity.voice_inputs(sc)

    base = inputs()
    assert base["release"] == "0.2.1"
    assert base["reference_sha256"] == hashlib.sha256(ref.read_bytes()).hexdigest()
    assert validity.voice_inputs({**sc, "tts": {"engine": "piper"}}) != base
    ref.write_bytes(b"moi")
    assert inputs()["reference_sha256"] != base["reference_sha256"]
    ref.with_suffix(".txt").write_text("Mẫu mới.")
    assert inputs()["ref_text"] != base["ref_text"]
    sc["tts"]["speed"] = 1.1
    assert inputs()["speed"] != base["speed"]
    monkeypatch.setitem(tts.OMNIVOICE_GENERATION, "num_step", 32)
    assert inputs()["generation"] != base["generation"]
    (root / "weights/model.safetensors").write_bytes(b"x2")
    assert inputs()["model_files"] != base["model_files"]


@pytest.mark.parametrize(("missing", "message"), [
    (".venv/bin/python", "Thiếu Python"),
    ("weights/audio_tokenizer/model.safetensors", "Thiếu trọng số"),
    ("ref.wav", "Thiếu file giọng mẫu"),
    ("ref.txt", "Cần transcript"),
])
def test_thieu_dau_vao_truoc_buoc_nang(tmp_path, omni, monkeypatch, missing, message):
    root, ref = omni
    path = ref.with_name(missing) if missing.startswith("ref.") else root / missing
    path.unlink()
    monkeypatch.setattr(mv, "isolated", lambda *a: pytest.fail("đã gọi bước nặng"))
    with pytest.raises((ValueError, FileNotFoundError), match=message):
        mv.make("Chủ đề", job=tmp_path / "new", tts_engine="omnivoice", voice=str(ref))


def test_cache_prompt_theo_mau_va_chu(tmp_path):
    ref = tmp_path / "ref.wav"
    ref.write_bytes(b"giong")
    cache = tmp_path / "cache"
    calls = []

    class Prompt:
        def save(self, path):
            Path(path).write_text("prompt")

        @staticmethod
        def load(path):
            return Path(path).read_text()

    def create(path, ref_text, preprocess_prompt):
        calls.append((Path(path).read_bytes(), ref_text, preprocess_prompt))
        return Prompt()

    model = SimpleNamespace(create_voice_clone_prompt=create)
    reference = {"audio": str(ref), "prompt_key": {"sha256": hashlib.sha256(ref.read_bytes()).hexdigest(),
                                                   "ref_text": "A", "preprocess_prompt": True}}
    clone_prompt(model, reference, cache, Prompt)
    assert clone_prompt(model, reference, cache, Prompt) == "prompt"
    reference["prompt_key"]["ref_text"] = "B"
    clone_prompt(model, reference, cache, Prompt)
    ref.write_bytes(b"giong moi")
    reference["prompt_key"]["sha256"] = hashlib.sha256(ref.read_bytes()).hexdigest()
    clone_prompt(model, reference, cache, Prompt)
    assert calls == [(b"giong", "A", True), (b"giong", "B", True), (b"giong moi", "B", True)]


def test_chon_engine_cli_batch_ui(tmp_path, omni, monkeypatch):
    _, ref = omni
    argv = ["--tts-engine", "omnivoice"]
    calls = []
    monkeypatch.setattr(mv, "make", lambda *args, **kwargs: calls.append(kwargs["tts_engine"]))
    monkeypatch.setattr(sys, "argv", ["make_video.py", "Chủ đề", *argv, "--voice", str(ref)])
    mv.main()
    topics = tmp_path / "topics.txt"
    topics.write_text("Chủ đề")
    monkeypatch.setattr(batch, "run", lambda *args, **kwargs: calls.append(kwargs["tts_engine"]))
    monkeypatch.setattr(sys, "argv", ["batch.py", str(topics), *argv, "--voice", str(ref)])
    batch.main()

    def build_ui(voices, engine):
        calls.append(engine)
        assert voices is None
        return SimpleNamespace(queue=lambda: SimpleNamespace(launch=lambda **kw: None))

    monkeypatch.setattr(ui, "build_ui", build_ui)
    monkeypatch.setattr(sys, "argv", ["ui.py", *argv])
    ui.main()
    assert calls == ["omnivoice"] * 3
    assert [value for _, value in ui.voice_choices([], "omnivoice")] == ["assets/voices/ref.wav"]


def test_job_dung_tiep_canh_da_co_wav(tmp_path, omni, monkeypatch):
    _, ref = omni
    for i in range(2):
        validity.scene_dir(tmp_path, i).mkdir()
    validity.write_json(tmp_path / "script.json", {"scenes": [{"narration": "Chào."}, {"narration": "Lỗi."}]})
    rendered = []

    def isolated(fn, items):
        if fn is scene.build_voices:
            assert len(items) == 2
            return {items[0][0].name: {"seconds": 0.1}, items[1][0].name: {"error": "đoạn 1 lỗi"}}
        assert fn is mv._build_scenes
        rendered.extend(path.parent for path in items)
        return {path.parent.name: {"seconds": 0.1} for path in items}

    monkeypatch.setattr(mv, "isolated", isolated)
    with pytest.raises(RuntimeError, match="đoạn 1 lỗi"):
        mv.build_scenes(tmp_path, range(2), str(ref), tts_engine="omnivoice")
    assert rendered == [validity.scene_dir(tmp_path, 0)]
