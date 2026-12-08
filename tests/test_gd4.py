"""Kiểm GĐ4 bằng worker giả, WAV nhỏ và font hệ thống."""
import json
import wave
from pathlib import Path

import numpy as np
import pytest
from PIL import ImageFont

import make_video as mv
import ui
from pipeline import align, render, scene, subtitles, tts, validity
from test_omnivoice import omni  # fixture môi trường OmniVoice giả


@pytest.mark.parametrize("engine", ["vieneu", "piper", "say", "omnivoice"])
def test_tach_hangul_giu_ky_tu(engine, monkeypatch):
    monkeypatch.setattr(tts, "OMNIVOICE_MIXED_MODE", "split")
    text = "  Seoul2026서울, 안녕! Tiếp KTX한.  "
    parts = tts.reading_segments(text, engine)
    assert "".join(s["text_goc"] for s in parts) == text
    assert [s["lang"] for s in parts] == ["vi", "ko", "vi", "ko"]
    assert "2026" in parts[0]["text_goc"]
    assert parts[1]["text_doc"] == "서울, 안녕!"
    assert parts[3]["text_doc"] == "한."
    assert all(s["engine"] == "omnivoice" and s["language"] == "ko" for s in parts[1::2])


def test_nhap_fixture_giu_cue_va_chu(tmp_path, omni, monkeypatch):
    _, ref = omni
    monkeypatch.setenv("OMNIVOICE_KO_VOICE", str(ref))
    monkeypatch.setattr(mv, "isolated", lambda *args: pytest.fail("Fixture có đủ trường"))
    raw = Path("tests/fixtures/gd4-tieng-han.json").read_text()
    job, warnings = mv.import_script(raw, tmp_path / "job")
    assert not warnings
    assert [{k: v for k, v in s.items() if k != "subtitle_source"} for s in
            validity.load_script(job)["scenes"]] == json.loads(raw)["scenes"]


def test_dau_video_va_trang_thai_canh_hangul(tmp_path, omni, monkeypatch):
    _, ref = omni
    monkeypatch.setenv("OMNIVOICE_KO_VOICE", str(ref))
    monkeypatch.setattr(ui, "JOBS", tmp_path)
    job = tmp_path / "job"
    d = validity.scene_dir(job, 0)
    d.mkdir(parents=True)
    raw = {"narration": "Chào 서울!", "cue": "서울", "on_screen_text": "Ga 서울"}
    validity.write_json(job / "script.json", {"scenes": [raw]})
    (d / "image.png").write_bytes(b"anh")
    config = validity.scene_config(d, raw)
    assert (config["narration"], config["cues"], config["text"]) == ("Chào 서울!", ["서울"], "Ga 서울")
    voice = validity.voice_inputs(config)
    temp = d / "temp"
    temp.write_bytes(b"giong")
    validity.publish(temp, d / "voice.wav", "voice.json", voice, segment_frames=[[0, 1], [1, 2]])
    wav = validity.valid(d / "voice.wav", "voice.json", voice)
    inputs = validity.scene_inputs(d, config, wav)
    assert inputs["render"]["hangul_font"][:2] == list(subtitles.KOREAN_FONT)
    temp.write_bytes(b"video")
    validity.publish(temp, d / "scene.mp4", "build.json", inputs)
    assert validity.scene_mark(d, config)
    assert "| 1 | ✓ | Đã dựng |" in ui.status(job.name)


def test_giong_han_uu_tien_bien_moi_truong_roi_clone_va_mac_dinh(omni, monkeypatch):
    _, ref = omni
    default = ref.with_name("han.wav")
    monkeypatch.setenv("OMNIVOICE_KO_VOICE", str(default))
    assert tts.korean_voice("vieneu", str(ref)) == str(default)
    monkeypatch.delenv("OMNIVOICE_KO_VOICE")
    assert tts.korean_voice("vieneu", str(ref)) == str(ref)
    sc = {"narration": "안녕!"}
    with pytest.raises(ValueError, match=r"assets/voices/han\.wav.*assets/voices/han\.txt"):
        validity.voice_inputs(sc)
    default.write_bytes(b"mau Han")
    with pytest.raises(ValueError, match=r"Cần transcript.*assets/voices/han\.txt"):
        validity.voice_inputs(sc)
    default.with_suffix(".txt").write_text("안녕!", encoding="utf-8")
    assert validity.voice_inputs(sc)["korean"]["ref_text"] == "안녕!"


def test_doi_cach_doc_chi_lech_dau_canh_tron(omni, monkeypatch):
    _, ref = omni
    opts = {"engine": "omnivoice", "voice": str(ref)}
    plain = {"narration": "Chào bạn.", "tts": opts}
    mixed = {"narration": "Chào 안녕!", "tts": opts}
    monkeypatch.setattr(tts, "OMNIVOICE_MIXED_MODE", "split")
    plain_base, split = validity.voice_inputs(plain), validity.voice_inputs(mixed)
    monkeypatch.setenv("OMNIVOICE_MIXED_MODE", "auto")
    assert validity.voice_inputs(mixed) == split
    monkeypatch.setattr(tts, "OMNIVOICE_MIXED_MODE", "vi")
    whole_vi = validity.voice_inputs(mixed)
    monkeypatch.setattr(tts, "OMNIVOICE_MIXED_MODE", "auto")
    auto = validity.voice_inputs(mixed)
    assert whole_vi != auto and split != whole_vi
    assert whole_vi["segments"][0]["language"] == "vi"
    assert auto["segments"][0]["language"] is None
    assert auto["segments"][0]["text_doc"] == mixed["narration"]
    assert validity.voice_inputs(plain) == plain_base


def test_job_gom_worker_va_can_theo_mau(tmp_path, omni, monkeypatch):
    _, ref = omni
    monkeypatch.setenv("OMNIVOICE_KO_VOICE", str(ref))
    monkeypatch.setattr(tts, "OMNIVOICE_MIXED_MODE", "split")
    calls = []

    def worker(request, _report):
        calls.append(request)
        results = {}
        for part in request["segments"]:
            # Hai kênh 8000 Hz, dài 800 mẫu; đầu cuối lặng để kiểm trim sau đổi rate.
            audio = np.pad(np.full(600, 8192, dtype=np.int16), 100)
            with wave.open(part["out"], "wb") as wav:
                wav.setparams((2, 2, 8000, 0, "NONE", ""))
                wav.writeframes(np.repeat(audio, 2).tobytes())
            results[part["id"]] = {"seconds": 0.1}
        return {"sample_rate": 16000, "results": results}

    monkeypatch.setattr(tts, "_run_omnivoice", worker)
    monkeypatch.setattr(tts, "_synth_vieneu", lambda texts, *_: (
        [np.pad(np.full(1200, 0.5, dtype=np.float32), 200) for _ in texts], 16000
    ))
    items = []
    for i, (engine, narration) in enumerate([("vieneu", "2026서울 역!"), ("omnivoice", "안녕!")]):
        d = validity.scene_dir(tmp_path, i)
        d.mkdir()
        sc = {"narration": narration, "tts": {"engine": engine, "voice": str(ref) if i else None}}
        items.append((d, sc, validity.voice_inputs(sc)))
    results = scene.build_voices(items)
    assert not any("error" in row for row in results.values())
    assert len(calls) == 1
    assert [p["generation"]["language"] for p in calls[0]["segments"]] == ["ko", "ko"]
    d, _, inputs = items[0]
    audio = d / "voice.wav"
    stamp = validity.valid(audio, "voice.json", inputs)
    first, second = stamp["segment_frames"]
    assert first == [2400, 3600]
    assert second == [4560, 5762]
    with wave.open(str(audio), "rb") as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getnframes()) == (16000, 1, 9762)

    def recognize(path, prompt):
        assert "서울" not in prompt
        with wave.open(str(path), "rb") as wav:
            assert wav.getnframes() == 1200
        return [{"word": token, "start": 0.0, "end": 0.06} for token in prompt.split()]

    monkeypatch.setattr(align, "transcribe", recognize)
    words, _ = align.align_segments(audio, inputs["segments"], d / "words.json",
                                    segment_frames=stamp["segment_frames"])
    assert words == [
        {"word": "2026서울", "start": 0.15, "end": 0.323, "uoc_luong": True},
        {"word": "역!", "start": 0.323, "end": 0.36, "uoc_luong": True},
    ]
    assert align.find_cue(words, "역") == 0.323


def test_nguyen_cau_noi_suy_hai_token_han(tmp_path, monkeypatch):
    monkeypatch.setattr(tts, "OMNIVOICE_MIXED_MODE", "auto")
    audio = tmp_path / "voice.wav"
    tts._write_wav(audio, np.zeros(3000), 1000)
    monkeypatch.setattr(align, "transcribe", lambda *a, **k: [
        {"word": "Nói", "start": 0.2, "end": 0.6}, {"word": "nhé.", "start": 2.6, "end": 2.9},
    ])
    parts = tts.reading_segments("Nói 서울역 어디예요 nhé.", "omnivoice")
    words, ratio = align.align_segments(audio, parts, tmp_path / "words.json", segment_frames=[[0, 3000]])
    assert ratio == 1
    assert words[1:3] == [
        {"word": "서울역", "start": 0.6, "end": 1.6, "uoc_luong": True},
        {"word": "어디예요", "start": 1.6, "end": 2.6, "uoc_luong": True},
    ]


def test_font_hangul_do_wrap_va_ve():
    for path in (subtitles.FONT, subtitles.KOREAN_FONT[0], render.TEXT_FONT[0]):
        if not Path(path).is_file():
            pytest.skip(f"Thiếu font hệ thống {path}")
    font = subtitles.MixedFont(ImageFont.truetype(subtitles.FONT, 76))
    assert [f for _, f in font.runs("Seoul서울!")] == [font.primary, font.korean, font.primary]
    assert bytes(font.korean.getmask("서울")) != bytes(font.korean.getmask("감사"))
    texts = ["Ga", "Seoul서울", "KTX"]
    limit = font.getlength("Ga Seoul서울") + 1
    lines = subtitles.wrap(texts, font, limit)
    assert [[x[1] for x in line] for line in lines] == [texts[:2], texts[2:]]
    alpha, _ = render.text_layer("Ga Seoul서울 KTX", 1080, 1920)
    y, x = np.nonzero(alpha)
    assert 0.08 * 1080 <= x.min() <= x.max() <= 0.92 * 1080
    assert 0.09 * 1920 <= y.min() <= y.max() <= 0.21 * 1920
