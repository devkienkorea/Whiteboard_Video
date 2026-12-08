"""Bước 2: đọc lời thoại tiếng Việt thành file WAV (chạy offline).

Engine:
  vieneu VieNeu-TTS v3 Turbo (mặc định): tự nhiên, 48kHz, 25 giọng 3 miền, chạy ONNX trên CPU.
         Clone giọng riêng: bỏ 1 file ghi âm sạch 5–15s vào assets/voices/, dùng --voice assets/voices/ten.wav
  omnivoice clone offline qua venv riêng, cần file giọng mẫu và transcript cùng tên
  piper  giọng Piper (models/piper/<voice>.onnx), nhanh, nhẹ, hơi đều đều
  say    giọng "Linh" có sẵn trong macOS, không cần tải gì

Chạy: python -m pipeline.tts "Xin chào các bạn" --out jobs/demo/voice.wav [--engine piper] [--voice "Ngọc Huyền"]
      python -m pipeline.tts --list-voices
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import wave
from functools import lru_cache
from importlib.metadata import distributions
from pathlib import Path

import numpy as np

SAMPLE_RATE = 22050  # cho piper/say; vieneu giữ nguyên 48kHz
ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models" / "piper"
VIENEU_ONNX = ROOT / "models" / "vieneu" / "onnx_update"
VIENEU_CODEC = ROOT / "models" / "moss-codec"
OMNIVOICE = ROOT / "models" / "omnivoice"
OMNIVOICE_MODEL = "k2-fsa/OmniVoice"
OMNIVOICE_MIXED_MODE = "split"
# Ghi các thiết lập thực gửi worker vào dấu WAV, theo mặc định OmniVoice 0.2.1.
# num_step 16 thay 32: nhanh gấp 2 lần, người dùng nghe chất lượng tương đương (GĐ3, 2026-12-08).
OMNIVOICE_GENERATION = {
    "normalize_text": False, "num_step": 16, "guidance_scale": 2.0,
    "t_shift": 0.1, "layer_penalty_factor": 5.0, "position_temperature": 5.0,
    "class_temperature": 0.0, "denoise": True, "preprocess_prompt": True,
    "postprocess_output": True, "audio_chunk_duration": 15.0, "audio_chunk_threshold": 30.0,
    "pad_duration": 0.1, "fade_duration": 0.1,
}
VOICES = ROOT / "assets" / "voices"  # file ghi âm giọng riêng để clone
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}
DEFAULT_VOICE = {"vieneu": "Ngọc Huyền", "piper": "vi_VN-vais1000-medium", "say": "Linh", "omnivoice": None}

DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
UNITS = [(10**9, "tỷ"), (10**6, "triệu"), (1000, "nghìn")]
# Ký hiệu đơn vị đứng sau số → chữ cho Piper và say.
MEASURES = {"°C": "độ C", "°F": "độ F", "°": "độ", "km/h": "ki-lô-mét một giờ", "km": "ki-lô-mét",
            "cm": "xen-ti-mét", "mm": "mi-li-mét", "kg": "ki-lô-gam", "mg": "mi-li-gam", "ml": "mi-li-lít"}
MEASURE_RE = re.compile(r"(\d)\s*(" + "|".join(re.escape(u) for u in MEASURES) + r")(?![\w/])")


def _below_1000(n, full):
    """Đọc số 0–999. full=True thì đọc đủ "không trăm", "lẻ" (khi đứng sau hàng lớn hơn)."""
    h, t, u = n // 100, n // 10 % 10, n % 10
    words = []
    if h or full:
        words += [DIGITS[h], "trăm"]
    if t == 0:
        if u and (h or full):
            words.append("lẻ")
    elif t == 1:
        words.append("mười")
    else:
        words += [DIGITS[t], "mươi"]
    if u:
        if u == 1 and t >= 2:
            words.append("mốt")
        elif u == 5 and t >= 1:
            words.append("lăm")
        elif u == 4 and t >= 2:
            words.append("tư")
        else:
            words.append(DIGITS[u])
    return words


def number_to_words(n):
    if n == 0:
        return "không"
    words, started = [], False
    for value, name in UNITS:
        if n >= value:
            words += number_to_words(n // value).split() + [name]
            n %= value
            started = True
    if n:
        words += _below_1000(n, full=started)
    return " ".join(words)


def normalize(text):
    """Đổi số, %, ký hiệu thành chữ để TTS đọc đúng."""
    text = re.sub(r"(\d+)\s*%", lambda m: m.group(1) + " phần trăm", text)
    text = MEASURE_RE.sub(lambda m: f"{m.group(1)} {MEASURES[m.group(2)]}", text)
    # 1.000.000 → 1000000 (dấu chấm phân cách hàng nghìn kiểu Việt)
    text = re.sub(r"\d{1,3}(?:\.\d{3})+(?!\d)", lambda m: m.group(0).replace(".", ""), text)
    text = re.sub(r"(\d+),(\d+)", lambda m: f"{number_to_words(int(m.group(1)))} phẩy {number_to_words(int(m.group(2)))}", text)
    text = re.sub(r"\d+", lambda m: number_to_words(int(m.group(0))), text)
    for sym, word in (("&", " và "), ("+", " cộng "), ("=", " bằng "), ("/", " trên ")):
        text = text.replace(sym, word)
    return re.sub(r"\s+", " ", text).strip()


_vieneu = None


def load_vieneu():
    """Nạp VieNeu 1 lần. Model đọc từ models/ (file thật) vì onnxruntime mới chặn
    file .data nằm sau symlink trong cache HuggingFace."""
    global _vieneu
    if _vieneu is None:
        if not VIENEU_ONNX.exists() or not VIENEU_CODEC.exists():
            from huggingface_hub import snapshot_download
            snapshot_download("pnnbao-ump/VieNeu-TTS-v3-Turbo", local_dir=ROOT / "models" / "vieneu",
                              allow_patterns=["onnx_update/*", "*.json"])
            snapshot_download("OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX", local_dir=VIENEU_CODEC,
                              allow_patterns=["moss_audio_tokenizer_*", "codec_browser_onnx_meta.json"])
        import vieneu._v3_turbo_engine.onnx_runtime_lite as orl
        from vieneu import Vieneu

        # Vieneu() không chuyển codec_dir xuống engine → gán mặc định ở đây
        init = orl.OnnxV3LiteEngine.__init__
        if not getattr(init, "_patched", False):
            def patched(self, *a, **k):
                k.setdefault("codec_dir", str(VIENEU_CODEC))
                init(self, *a, **k)
            patched._patched = True
            orl.OnnxV3LiteEngine.__init__ = patched
        _vieneu = Vieneu(onnx_dir=str(VIENEU_ONNX))
    return _vieneu


def custom_voices():
    """Các file giọng riêng trong assets/voices/, dạng đường dẫn tương đối dùng được cho `voice`."""
    if not VOICES.exists():
        return []
    return [str(p.relative_to(ROOT)) for p in sorted(VOICES.iterdir()) if p.suffix.lower() in AUDIO_EXT]


def _synth_vieneu(sentences, voice_name, speed):
    tts = load_vieneu()
    # voice là file ghi âm → clone giọng đó (VieNeu tự cache theo nội dung file); còn lại là tên giọng có sẵn
    if Path(voice_name).suffix.lower() in AUDIO_EXT:
        ref = ROOT / voice_name
        if not ref.exists():
            raise FileNotFoundError(f"Không thấy file giọng mẫu: {ref}")
        kw = {"ref_audio": str(ref)}
    else:
        kw = {"voice": voice_name}
    clips = [np.asarray(tts.infer(s, **kw), np.float32) for s in sentences]
    if speed != 1.0:
        clips = [_change_speed(c, speed, tts.sample_rate) for c in clips]
    return clips, tts.sample_rate


def _change_speed(audio, speed, sr):
    """Đổi tốc độ giữ cao độ bằng ffmpeg atempo."""
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "a.wav", Path(d) / "b.wav"
        _write_wav(src, audio, sr)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter:a", f"atempo={speed}", dst], check=True)
        return _read_wav(dst, sr)


@lru_cache(maxsize=1)
def _load_piper(voice_name):
    from piper import PiperVoice

    return PiperVoice.load(MODELS / f"{voice_name}.onnx")


def _synth_piper(sentences, voice_name, speed):
    from piper import SynthesisConfig

    voice = _load_piper(voice_name)
    cfg = SynthesisConfig(length_scale=1.0 / speed)
    out = []
    for s in sentences:
        with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
            with wave.open(tmp.name, "wb") as wf:
                voice.synthesize_wav(s, wf, syn_config=cfg)
            out.append(_read_wav(tmp.name))
    return out, SAMPLE_RATE


def _synth_say(sentences, voice_name, speed):
    out = []
    for s in sentences:
        with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
            subprocess.run(["say", "-v", voice_name, "-r", str(int(175 * speed)), "-o", tmp.name,
                            "--file-format=WAVE", f"--data-format=LEI16@{SAMPLE_RATE}", s], check=True)
            out.append(_read_wav(tmp.name))
    return out, SAMPLE_RATE


def _read_wav(path, target_sr=SAMPLE_RATE):
    with wave.open(str(path), "rb") as wf:
        sr, ch = wf.getframerate(), wf.getnchannels()
        data = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    if ch > 1:
        data = data.reshape(-1, ch).mean(1)
    if sr != target_sr:
        x = np.linspace(0, len(data) - 1, int(len(data) * target_sr / sr))
        data = np.interp(x, np.arange(len(data)), data)
    return data.astype(np.float32)


def _trim(audio, thresh=0.01):
    idx = np.nonzero(np.abs(audio) > thresh)[0]
    return audio[idx[0]:idx[-1] + 1] if idx.size else audio


def _write_wav(path, audio, sr):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())


def options(opts):
    engine = opts.get("engine", "vieneu")
    return {"engine": engine, "voice": opts.get("voice") or DEFAULT_VOICE[engine],
            "speed": opts.get("speed", 1.0), "pause": opts.get("pause", 0.25)}


def _patch_vieneu(text):
    text = re.sub(r"(?<=\w)[ \t]*—[ \t]*(?=\w)", ", ", text)
    text = re.sub(r"(?<![\w./])(\d+)\.(\d{1,2})(?=\s+lít\b)", r"\1,\2", text, flags=re.I)
    text = re.sub(r"(?<![\w$])\$(\d+)(?![\w,]|\.\d)", r"\1 đô la Mỹ", text)
    return re.sub(r"\bQ([1-4])/(\d{4})\b", r"quý \1 năm \2", text, flags=re.I)


def omnivoice_settings(voice):
    """Kiểm môi trường local và lấy thông tin cần để nhận diện WAV."""
    venv = OMNIVOICE / ".venv"
    if not os.access(venv / "bin/python", os.X_OK):
        raise FileNotFoundError(f"Thiếu Python trong venv OmniVoice: {venv / 'bin/python'}")
    release = next((d.version for d in distributions(
        name="omnivoice", path=list((venv / "lib").glob("python*/site-packages"))
    )), None)
    if release is None:
        raise FileNotFoundError(f"Chưa cài gói OmniVoice trong venv: {venv}")
    weights = OMNIVOICE / "weights"
    model_files = {}
    for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors",
                 "audio_tokenizer/config.json", "audio_tokenizer/preprocessor_config.json",
                 "audio_tokenizer/model.safetensors"):
        path = weights / name
        if not path.is_file() or not (stat := path.stat()).st_size:
            raise FileNotFoundError(f"Thiếu trọng số hoặc cấu hình OmniVoice: {path}")
        model_files[name] = [stat.st_size, stat.st_mtime_ns]
    ref = ROOT / voice if voice else None
    if ref is None:
        raise FileNotFoundError("Thiếu file giọng mẫu OmniVoice: chọn giọng mẫu hoặc truyền --voice")
    if ref.suffix.lower() not in AUDIO_EXT or not ref.is_file():
        raise FileNotFoundError(f"Thiếu file giọng mẫu OmniVoice: đặt mẫu tại {ref} và transcript tại "
                                f"{ref.with_suffix('.txt')}")
    try:
        ref_text = ref.with_suffix(".txt").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError) as e:
        raise ValueError(f"Cần transcript UTF-8 cho giọng mẫu OmniVoice: {ref.with_suffix('.txt')}") from e
    if not ref_text:
        raise ValueError(f"Transcript giọng mẫu OmniVoice trống: {ref.with_suffix('.txt')}")
    device = os.environ.get("OMNIVOICE_DEVICE", "auto")
    if device not in {"auto", "cpu"}:
        raise ValueError("OMNIVOICE_DEVICE chỉ nhận auto hoặc cpu")
    with ref.open("rb") as f:
        reference = hashlib.file_digest(f, "sha256").hexdigest()
    return {"model": OMNIVOICE_MODEL, "release": release, "model_files": model_files,
            "reference_sha256": reference, "ref_text": ref_text, "device": device,
            "generation": dict(OMNIVOICE_GENERATION)}


HANGUL = re.compile(r"[\u1100-\u11ff\u3130-\u318f\ua960-\ua97f\uac00-\ud7ff\uffa0-\uffdc]")


def korean_voice(engine, voice):
    """Lấy mẫu OmniVoice nếu cảnh cần đọc Hangul."""
    if engine == "omnivoice":
        return voice
    return os.environ.get("OMNIVOICE_KO_VOICE") or (
        voice if voice and Path(voice).suffix.lower() in AUDIO_EXT else "assets/voices/han.wav"
    )


def reading_segments(text, engine):
    """Tách câu và hệ chữ, giữ nguyên mọi ký tự trong text_goc."""
    readers = {"vieneu": _patch_vieneu, "piper": normalize, "say": normalize,
               "omnivoice": lambda part: vieneu_transcript(_patch_vieneu(part.strip()))}
    segments = []
    for sentence in re.split(r"(?<=[.!?…])(?=\s+\S)", text):
        if not sentence.strip():
            continue
        has_korean = HANGUL.search(sentence)
        mode = OMNIVOICE_MIXED_MODE if engine == "omnivoice" and has_korean else "split"
        if mode not in {"split", "vi", "auto"}:
            raise ValueError("OMNIVOICE_MIXED_MODE chỉ nhận split, vi hoặc auto")
        if mode != "split":
            segments.append({"lang": "mixed", "engine": engine, "language": "vi" if mode == "vi" else None,
                             "text_goc": sentence, "text_doc": sentence.strip()})
            continue
        parts = []
        start = 0
        lang = None
        for match in re.finditer(r"\w", sentence):
            current = "ko" if HANGUL.fullmatch(match[0]) else "vi"
            if lang and lang != current:
                parts.append((lang, sentence[start:match.start()]))
                start = match.start()
            lang = current
        parts.append((lang or "vi", sentence[start:]))
        for lang, part in parts:
            reader = "omnivoice" if lang == "ko" else engine
            segment = {"lang": lang, "engine": reader, "text_goc": part,
                       "text_doc": part.strip() if lang == "ko" else readers[reader](part)}
            if reader == "omnivoice":
                segment["language"] = lang
            segments.append(segment)
    return segments


@lru_cache(maxsize=1024)
def vieneu_transcript(text):
    """Lấy chữ ngay trước G2P, cùng bước chuẩn hoá với VieNeu v3 Turbo."""
    from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps

    chunks, _ = normalize_to_chunks_v3_with_gaps(text)
    normalizer = _vieneu_normalizer()
    parts = [normalizer.normalize(fragment, punc_norm="<|emotion_" not in chunk)
             for chunk in chunks for fragment in re.split(r"<\|emotion_\d+\|>", chunk) if fragment.strip()]
    return re.sub(r"</?en>", "", " ".join(parts))


@lru_cache(maxsize=1)
def _vieneu_normalizer():
    from sea_g2p import Normalizer

    return Normalizer(lang="vi")


def _join_clips(out, clips, sr, pause, *, frames=None, segments=None):
    """Ghép các đoạn ở rate gốc và trả thời lượng WAV."""
    gap = np.zeros(int(pause * sr), np.float32)
    pieces = [np.zeros(int(0.15 * sr), np.float32)]
    offset = len(pieces[0])
    for i, clip in enumerate(clips):
        clip = _trim(clip)
        if frames is not None:
            frames.append([offset, offset + len(clip)])
        # Chỗ đổi hệ chữ trong cùng câu chỉ nghỉ ngắn.
        next_gap = gap
        if segments and i + 1 < len(segments):
            if segments[i]["lang"] != segments[i + 1]["lang"] and not segments[i]["text_goc"].rstrip().endswith((".", "!", "?", "…")):
                next_gap = gap[:int(0.06 * sr)]
        pieces += [clip, next_gap]
        offset += len(clip) + len(next_gap)
    audio = np.concatenate(pieces)
    audio = audio / max(1e-6, np.abs(audio).max()) * 0.9
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    _write_wav(out, audio, sr)
    return len(audio) / sr


def _run_omnivoice(request, report_path):
    subprocess.run(
        [str(OMNIVOICE / ".venv/bin/python"), str(ROOT / "tools/omnivoice_worker.py"), str(report_path)],
        input=json.dumps(request, ensure_ascii=False), text=True, encoding="utf-8", check=True,
    )
    return json.loads(report_path.read_text(encoding="utf-8"))


def omnivoice_batch(items):
    """Đọc các đoạn OmniVoice trong một worker, sau đó đọc và ghép các đoạn còn lại."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        request = {"weights": str(OMNIVOICE / "weights"), "cache": str(ROOT / "jobs/.omnivoice-prompts"),
                   "device": items[0][2].get("korean", items[0][2])["device"], "references": {}, "segments": []}
        scenes = []
        for i, (out, voice, inputs) in enumerate(items):
            omni = inputs.get("korean", inputs)
            prompt_key = {k: omni[k] for k in ("model", "release", "model_files", "ref_text")}
            prompt_key.update(sha256=omni["reference_sha256"],
                              preprocess_prompt=omni["generation"]["preprocess_prompt"])
            reference = {"audio": str((ROOT / voice).resolve()), "prompt_key": prompt_key}
            key = json.dumps(prompt_key, sort_keys=True)
            request["references"].setdefault(key, reference)
            parts = []
            for j, part in enumerate(inputs["segments"], 1):
                if part["engine"] != "omnivoice":
                    continue
                id_ = f"{i}:{j}"
                wav = tmp / f"{i}-{j}.wav"
                request["segments"].append({"id": id_, "reference": key, "out": str(wav),
                                            "text": part["text_doc"], "generation": {
                                                **omni["generation"], "language": part["language"], "speed": inputs["speed"],
                                            }})
                parts.append((id_, wav))
            scenes.append(parts)
        try:
            report = _run_omnivoice(request, tmp / "result.json")
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            report = {"error": f"Không chạy được worker OmniVoice: {e}"}
        results = []
        for (out, _, inputs), parts in zip(items, scenes):
            result = {"seconds": 0.0}
            results.append(result)
            try:
                if "error" in report:
                    raise ValueError(report["error"])
                if not parts:
                    raise ValueError("Lời thoại không có đoạn để đọc")
                rows = [report["results"][id_] for id_, _ in parts]
                result["seconds"] = sum(row["seconds"] for row in rows)
                errors = [f"đoạn {id_.split(':')[1]}: {row['error']}"
                          for (id_, _), row in zip(parts, rows) if "error" in row]
                if errors:
                    raise ValueError("; ".join(errors))
                segments = inputs["segments"]
                local = [s["text_doc"] for s in segments if s["engine"] != "omnivoice"]
                sr = report["sample_rate"]
                local_clips = []
                if local:
                    start = time.perf_counter()
                    local_clips, sr = _synth_local(inputs["engine"], local, inputs["voice_path"], inputs["speed"])
                    result["seconds"] += time.perf_counter() - start
                local_iter = iter(local_clips)
                paths = iter(wav for _, wav in parts)
                clips = []
                for segment in segments:
                    if segment["engine"] != "omnivoice":
                        clips.append(next(local_iter))
                        continue
                    wav = next(paths)
                    with wave.open(str(wav), "rb") as f:
                        if not f.getnframes() or f.getsampwidth() != 2:
                            raise ValueError(f"WAV OmniVoice không hợp lệ: {wav.name}")
                    clips.append(_read_wav(wav, sr))
                frames = [] if any(s["lang"] != "vi" for s in segments) else None
                _join_clips(out, clips, sr, inputs["pause"], frames=frames, segments=segments)
                if frames is not None:
                    result["segment_frames"] = frames
            except Exception as e:
                result["error"] = str(e) or type(e).__name__
        return results, report


def _synth_local(engine, texts, voice, speed):
    synth = {"vieneu": _synth_vieneu, "piper": _synth_piper, "say": _synth_say}[engine]
    return synth(texts, voice, speed)


def synthesize(text, out, engine="vieneu", voice=None, speed=1.0, pause=0.25):
    """Đọc text → WAV. Trả về thời lượng (giây)."""
    voice = voice or DEFAULT_VOICE[engine]
    if engine == "omnivoice" or HANGUL.search(text):
        from pipeline import validity

        inputs = validity.voice_inputs({"narration": text, "tts": {
            "engine": engine, "voice": voice, "speed": speed, "pause": pause,
        }})
        ref = korean_voice(engine, voice)
        [result], _ = omnivoice_batch([(out, ref, {**inputs, "voice_path": voice})])
        if "error" in result:
            raise ValueError(result["error"])
        with wave.open(str(out), "rb") as f:
            return f.getnframes() / f.getframerate()
    segments = reading_segments(text, engine)
    clips, sr = _synth_local(engine, [part["text_doc"] for part in segments], voice, speed)
    return _join_clips(out, clips, sr, pause)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?", help="lời thoại, hoặc @file.txt")
    ap.add_argument("--out")
    ap.add_argument("--engine", choices=list(DEFAULT_VOICE), default="vieneu")
    ap.add_argument("--voice", help='vd. "Ngọc Huyền" (vieneu), vi_VN-vais1000-medium (piper), Linh (say)')
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--list-voices", action="store_true", help="liệt kê giọng VieNeu")
    args = ap.parse_args()
    if args.list_voices:
        for label, _ in load_vieneu().list_preset_voices():
            print(label)
        for path in custom_voices():
            print(f"(giọng riêng) {path}")
        return
    if not args.text or not args.out:
        ap.error("cần text và --out")
    text = Path(args.text[1:]).read_text() if args.text.startswith("@") else args.text
    secs = synthesize(text, args.out, args.engine, args.voice, args.speed)
    print(f"{args.out} ({secs:.1f}s)")


if __name__ == "__main__":
    main()
