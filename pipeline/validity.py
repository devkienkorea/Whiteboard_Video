"""Dấu hợp lệ theo đầu vào và nội dung sản phẩm của một job."""
import hashlib
import json
import math
import platform
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import NamedTemporaryFile

from pipeline import tts

TRANSITION = "slideleft"  # hiệu ứng giấy trượt, None để cắt thẳng
RENDER_LEAD = 0.2
TRANSITION_SECONDS = 0.4
MUSIC_VOLUME = 0.2


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_json(path):
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_json(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _stamp(media, inputs, segment_frames=None):
    if not media.stat().st_size:
        return None
    stamp = {"version": 1, "inputs": inputs, "output_sha256": digest(media)}
    if segment_frames is not None:
        stamp["segment_frames"] = segment_frames
    return stamp


def valid(media, mark, inputs):
    saved = read_json(media.with_name(mark))
    if inputs is None or not saved or saved.get("version") != 1 or saved.get("inputs") != inputs:
        return None
    if mark == "voice.json" and any(s["lang"] != "vi" for s in inputs.get("segments", [])):
        frames = saved.get("segment_frames")
        if not isinstance(frames, list) or len(frames) != len(inputs["segments"]):
            return None
    try:
        return saved if saved == _stamp(media, inputs, saved.get("segment_frames")) else None
    except OSError:
        return None


def publish(temp, media, mark, inputs, *, segment_frames=None):
    stamp = _stamp(temp, inputs, segment_frames)
    if stamp is None:
        raise ValueError(f"Sản phẩm rỗng: {temp}")
    temp.replace(media)
    write_json(media.with_name(mark), stamp)


def video_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True,
    )
    seconds = float(result.stdout.strip())
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"Video không có thời lượng hợp lệ: {path}")
    return seconds


def scene_dir(job, i):
    return Path(job) / f"scene_{i + 1:02}"


def load_script(job):
    return json.loads((Path(job) / "script.json").read_text())


def elements(sc):
    """Kịch bản cũ chỉ có cue và dùng một vật thể không định vị."""
    return sc.get("elements") or [{"cue": sc.get("cue", ""), "object": ""}]


def regions(d, sc):
    objects = [e["object"] for e in elements(sc)]
    cached = read_json(d / "regions.json")
    if (all(objects) and cached.get("objects") == objects and (d / "image.png").is_file()
            and cached.get("image_sha256") == digest(d / "image.png")):
        return cached.get("boxes")
    return None


def scene_tts(saved, voice=None, tts_engine=None):
    opts = saved.get("tts", {})
    # Mặc định dùng thiết lập cảnh. Chọn engine khác thì lấy giọng mặc định của engine đó.
    if tts_engine is not None or voice is not None:
        engine = tts_engine or opts.get("engine", "vieneu")
        if voice is not None or engine != opts.get("engine", "vieneu"):
            opts = {**opts, "engine": engine, "voice": voice}
    return tts.options(opts)


def scene_config(d, sc, voice=None, style=None, *, tts_engine=None):
    saved = read_json(d / "scene.json")
    els = elements(sc)
    config = {"image": "image.png", "narration": sc["narration"], "cues": [e["cue"] for e in els],
              "objects": [e["object"] for e in els], "regions": regions(d, sc),
              "text": sc.get("on_screen_text", ""), "style": style or saved.get("style") or "color",
              "tts": scene_tts(saved, voice, tts_engine)}
    if tts.HANGUL.search(sc["narration"] + sc.get("text", "")):
        from pipeline.subtitles import KOREAN_FONT

        path, index = KOREAN_FONT
        font = Path(path)
        render["hangul_font"] = [path, index, font.stat().st_mtime_ns if font.is_file() else None]
    if sc.get("subtitle_source") == "original":
        config["subtitle_source"] = "original"
    return config


def voice_inputs(sc):
    opts = tts.options(sc.get("tts", {}))
    engine, voice = opts["engine"], opts["voice"]
    narration = sc["narration"]
    has_korean = tts.HANGUL.search(narration)
    omni = None
    if engine == "omnivoice" or has_korean:
        try:
            omni = tts.omnivoice_settings(tts.korean_voice(engine, voice))
        except (OSError, ValueError) as e:
            if has_korean:
                raise ValueError(f"Lời có Hangul cần OmniVoice: {e}") from e
            raise
    segments = tts.reading_segments(narration, engine)
    if engine == "omnivoice":
        return {**opts, **omni, "voice": None, "segments": segments}
    reference = None
    package = {"vieneu": "vieneu", "piper": "piper-tts", "say": None}[engine]
    model = {"vieneu": "VieNeu-TTS-v3-Turbo/onnx_update+MOSS-Audio-Tokenizer-Nano-ONNX",
             "piper": voice, "say": "macOS say"}[engine]
    if package:
        try:
            release = version(package)
        except PackageNotFoundError:
            release = None
    else:
        release = platform.mac_ver()[0]
    normalizer_release = version("sea-g2p") if engine == "vieneu" and release else None
    if engine == "vieneu" and Path(voice).suffix.lower() in tts.AUDIO_EXT:
        reference = digest(tts.ROOT / voice)
    return {**opts, "voice": voice if reference is None else None, "reference_sha256": reference,
            "model": model, "release": release, "normalizer_release": normalizer_release,
            "segments": segments, **({"korean": omni} if omni is not None else {})}


def scene_inputs(d, sc, wav, lead=RENDER_LEAD):
    strokes = d / "strokes.json"
    render = {"version": 2, "lead": lead}  # AAC mono 48 kHz cho ghép cắt thẳng
    if tts.HANGUL.search(sc["narration"] + sc.get("text", "")):
        from pipeline.subtitles import KOREAN_FONT

        path, index = KOREAN_FONT
        font = Path(path)
        render["hangul_font"] = [path, index, font.stat().st_mtime_ns if font.is_file() else None]
    if sc.get("subtitle_source") == "original":
        render["subtitle_source"] = "original"
    return {"voice": wav, "image_sha256": digest(d / sc["image"]), "narration": sc["narration"],
            "cues": sc.get("cues", []), "objects": sc.get("objects", []), "regions": sc.get("regions"),
            "text": sc.get("text", "").strip(), "style": sc.get("style", "color"),
            "strokes_sha256": digest(strokes) if strokes.is_file() else None,
            "render": render}


def scene_mark(d, sc):
    if not (d / sc["image"]).is_file() or not (d / "scene.mp4").is_file():
        return None
    if all(sc["objects"]) and sc["regions"] is None:
        return None
    try:
        wav = valid(d / "voice.wav", "voice.json", voice_inputs(sc))
        return valid(d / "scene.mp4", "build.json", scene_inputs(d, sc, wav)) if wav else None
    except (OSError, KeyError, TypeError, ValueError):
        return None


def scene_state(job, i, voice=None, *, tts_engine=None):
    d = scene_dir(job, i)
    if not (d / "image.png").is_file() or not (d / "scene.mp4").is_file():
        return "missing"
    sc = scene_config(d, load_script(job)["scenes"][i], voice, tts_engine=tts_engine)
    return "ok" if scene_mark(d, sc) else "stale"


def final_inputs(job, music=None, voice=None, style=None, *, tts_engine=None):
    script = load_script(job)
    stamps = []
    for i, sc in enumerate(script["scenes"]):
        d = scene_dir(job, i)
        stamp = scene_mark(d, scene_config(d, sc, voice, style, tts_engine=tts_engine))
        if not stamp:
            return None
        stamps.append(stamp)
    return {"scenes": stamps, "music_sha256": digest(music) if music else None,
            "music_volume": MUSIC_VOLUME, "transition": TRANSITION, "transition_seconds": TRANSITION_SECONDS}


def final_valid(job, music=None, voice=None, style=None, *, tts_engine=None):
    job = Path(job)
    if not (job / "final.json").is_file():
        return False
    try:
        return bool(valid(job / "final.mp4", "final.json", final_inputs(job, music, voice, style, tts_engine=tts_engine)))
    except (OSError, KeyError, TypeError, ValueError):
        return False
